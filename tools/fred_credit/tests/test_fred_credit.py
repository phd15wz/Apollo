"""Offline unit tests for tools.fred_credit (zero network sockets)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
import urllib.error

from tools.fred_credit.analytics import (
    build_treasury_curve,
    interpolate_yield,
    summarize_credit_regime,
)
from tools.fred_credit.cache import FredCreditCache, resolve_cache_dir
from tools.fred_credit.cli import fetch_and_summarize
from tools.fred_credit.client import (
    FredCreditClient,
    FredCreditError,
    Observation,
    parse_fred_csv,
    parse_fred_json,
)


class TestFredParsersAndClient(unittest.TestCase):
    def test_parse_csv_skips_dot_missing(self) -> None:
        csv_text = (
            "observation_date,DGS10\n"
            "2025-05-01,4.20\n"
            "2025-05-02,.\n"
            "2025-05-05,4.35\n"
        )
        obs = parse_fred_csv("DGS10", csv_text, source_url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10")
        self.assertEqual([o.obs_date for o in obs], ["2025-05-01", "2025-05-05"])
        self.assertEqual([o.value for o in obs], [4.20, 4.35])
        self.assertEqual(obs[0].grade, "A")
        self.assertEqual(obs[0].status, "official")

    def test_json_mode_redacts_api_key_in_source_and_errors(self) -> None:
        secret = "SUPER_SECRET_FRED_KEY_123"
        seen_urls: list[str] = []

        def fetcher_ok(url: str, headers: dict, timeout: float) -> bytes:
            seen_urls.append(url)
            payload = {
                "observations": [
                    {"date": "2025-05-01", "value": "1.25"},
                    {"date": "2025-05-02", "value": "."},
                ]
            }
            return json.dumps(payload).encode("utf-8")

        client = FredCreditClient(api_key=secret, fetcher=fetcher_ok, min_interval_sec=0.0)
        self.assertTrue(client.uses_api_key)
        obs = client.fetch_series("BAMLC0A4CBBB", observation_start="2025-01-01")
        self.assertEqual(len(obs), 1)
        self.assertNotIn(secret, obs[0].source_url)
        self.assertIn("api_key=" + secret, seen_urls[0])

        def fetcher_fail(url: str, headers: dict, timeout: float) -> bytes:
            raise urllib.error.HTTPError(url, 400, "Bad Request", {}, None)

        client_fail = FredCreditClient(api_key=secret, fetcher=fetcher_fail, min_interval_sec=0.0)
        with self.assertRaises(FredCreditError) as ctx:
            client_fail.fetch_series("DGS10")
        self.assertNotIn(secret, str(ctx.exception))


class TestFredAnalytics(unittest.TestCase):
    def _sample_map(self) -> dict[str, list[Observation]]:
        def _obs(sid: str, pairs: list[tuple[str, float]]) -> list[Observation]:
            return [
                Observation(sid, d, v, f"https://fred.stlouisfed.org/series/{sid}", "2026-01-01T00:00:00Z")
                for d, v in pairs
            ]

        return {
            "DGS1": _obs("DGS1", [("2025-05-01", 4.00), ("2025-06-01", 4.10)]),
            "DGS5": _obs("DGS5", [("2025-05-01", 4.20), ("2025-06-01", 4.30)]),
            "DGS10": _obs("DGS10", [("2025-05-01", 4.50), ("2025-06-01", 4.60)]),
            "BAMLC0A0CM": _obs("BAMLC0A0CM", [("2025-05-01", 0.95), ("2025-06-01", 1.10)]),
            "BAMLC0A4CBBB": _obs("BAMLC0A4CBBB", [("2025-05-01", 1.25), ("2025-06-01", 1.50)]),
            "BAMLH0A0HYM2": _obs("BAMLH0A0HYM2", [("2025-05-01", 3.50), ("2025-06-01", 5.20)]),
            "VIXCLS": _obs("VIXCLS", [("2025-05-01", 16.0), ("2025-06-01", 27.5)]),
            "T10Y2Y": _obs("T10Y2Y", [("2025-05-01", 0.35), ("2025-06-01", 0.50)]),
            "USREC": _obs("USREC", [("2025-05-01", 0.0), ("2025-06-01", 0.0)]),
        }

    def test_curve_interpolation_and_as_of(self) -> None:
        smap = self._sample_map()
        curve_latest = build_treasury_curve(smap)
        self.assertAlmostEqual(curve_latest[1.0], 0.041, places=10)
        self.assertAlmostEqual(curve_latest[10.0], 0.046, places=10)
        # 7.5Y midpoint between 5Y (4.30%) and 10Y (4.60%) -> 4.45%
        self.assertAlmostEqual(interpolate_yield(curve_latest, 7.5), 0.0445, places=10)
        # Flat extrapolation below 1Y and above 10Y
        self.assertAlmostEqual(interpolate_yield(curve_latest, 0.5), 0.041, places=10)
        self.assertAlmostEqual(interpolate_yield(curve_latest, 25.0), 0.046, places=10)

        # Point-in-time cutoff
        curve_may = build_treasury_curve(smap, as_of="2025-05-15")
        self.assertAlmostEqual(curve_may[10.0], 0.045, places=10)

    def test_credit_regime_expansion_vs_stress(self) -> None:
        smap = self._sample_map()
        reg_may = summarize_credit_regime(smap, as_of="2025-05-15")
        self.assertEqual(reg_may["regime"], "expansion")
        self.assertAlmostEqual(reg_may["bbb_oas_bps"], 125.0, places=6)
        self.assertAlmostEqual(reg_may["fallen_angel_jump_bps"], 225.0, places=6)

        reg_jun = summarize_credit_regime(smap)
        self.assertEqual(reg_jun["regime"], "stress")
        self.assertAlmostEqual(reg_jun["fallen_angel_jump_bps"], 370.0, places=6)


class TestFredCacheAndEndToEnd(unittest.TestCase):
    def test_refuses_package_dir(self) -> None:
        pkg_dir = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            resolve_cache_dir(pkg_dir)

    def test_fetch_and_summarize_caches(self) -> None:
        hits: list[str] = []

        def fetcher(url: str, headers: dict, timeout: float) -> bytes:
            hits.append(url)
            if "id=DGS10" in url:
                return b"observation_date,DGS10\n2025-06-01,4.40\n"
            if "id=BAMLC0A4CBBB" in url:
                return b"observation_date,BAMLC0A4CBBB\n2025-06-01,1.30\n"
            return b"observation_date,BAMLH0A0HYM2\n2025-06-01,3.80\n"

        client = FredCreditClient(api_key="", fetcher=fetcher, min_interval_sec=0.0)
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = FredCreditCache(tmpdir)
            sids = ("DGS10", "BAMLC0A4CBBB", "BAMLH0A0HYM2")
            res1 = fetch_and_summarize(client=client, cache=cache, series_ids=sids)
            self.assertEqual(len(hits), 3)
            self.assertAlmostEqual(res1["credit_regime"]["fallen_angel_jump_bps"], 250.0, places=6)

            res2 = fetch_and_summarize(client=client, cache=cache, series_ids=sids)
            self.assertEqual(len(hits), 3)  # served from cache
            self.assertAlmostEqual(res2["treasury_curve"]["10.0"], 0.044, places=12)

            # Live failure on refresh falls back to cached FRED with explicit warning
            def failing_fetcher(url: str, headers: dict, timeout: float) -> bytes:
                raise TimeoutError("simulated timeout")

            fail_client = FredCreditClient(api_key="", fetcher=failing_fetcher, min_interval_sec=0.0, max_retries=0)
            res3 = fetch_and_summarize(
                client=fail_client,
                cache=cache,
                series_ids=sids,
                refresh=True,
                fallback_to_cache=True,
            )
            self.assertAlmostEqual(res3["treasury_curve"]["10.0"], 0.044, places=12)
            self.assertEqual(len(res3["warnings"]), 3)


if __name__ == "__main__":
    unittest.main()
