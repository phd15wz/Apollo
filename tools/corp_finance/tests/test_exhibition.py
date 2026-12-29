"""Offline unit tests for tools.corp_finance.report.exhibition."""

from __future__ import annotations

from datetime import date, timedelta
import math
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.corp_finance.report import (
    DEFAULT_TEMPLATE,
    ExhibitionError,
    build_exhibition_html,
    build_historical_series,
    payload_to_exhibition_packet,
    validate_exhibition_packet,
    verify_exhibition_html,
)
from tools.corp_finance.report.exhibition import PLACEHOLDER
from tools.corp_finance.tests.test_report import _micron_fixture_payload


class TestExhibitionWorkflow(unittest.TestCase):
    def test_template_is_company_agnostic_and_offline(self) -> None:
        self.assertTrue(DEFAULT_TEMPLATE.exists(), f"Missing template: {DEFAULT_TEMPLATE}")
        text = DEFAULT_TEMPLATE.read_text(encoding="utf-8")
        self.assertEqual(text.count(PLACEHOLDER), 1)
        low = text.lower()
        for forbidden in ("micron", "oracle", "/workspace", "/home/box", "http://", "https://"):
            self.assertNotIn(forbidden, low, f"Template contains forbidden token: {forbidden}")

    def test_validate_exhibition_packet_optional_after_hours_and_errors(self) -> None:
        payload = _micron_fixture_payload()
        packet = payload_to_exhibition_packet(payload)
        packet["meta"]["market"]["after_hours_price"] = None
        validate_exhibition_packet(packet)  # must not raise

        bad_ah = dict(packet)
        bad_ah["meta"] = dict(packet["meta"], market=dict(packet["meta"]["market"], after_hours_price="800"))
        with self.assertRaises(ExhibitionError):
            validate_exhibition_packet(bad_ah)

        bad_chapters = dict(packet)
        bad_chapters["meta"] = dict(packet["meta"], chapters=["Only", "Two"])
        with self.assertRaises(ExhibitionError):
            validate_exhibition_packet(bad_chapters)

        missing_top = dict(packet)
        missing_top.pop("belief_mixer")
        with self.assertRaises(ExhibitionError):
            validate_exhibition_packet(missing_top)

    def test_build_historical_series_aggregates_annual_quarterly_market(self) -> None:
        edgar_annual = {
            "revenue": [
                {"end_date": "2024-08-31", "value": 25.0e9},
                {"end_date": "2025-08-31", "value": 37.5e9},
            ],
            "operating_income": [
                {"end_date": "2024-08-31", "value": 2.5e9},
                {"end_date": "2025-08-31", "value": 11.25e9},
            ],
            "operating_cash_flow": [
                {"end_date": "2024-08-31", "value": 8.0e9},
                {"end_date": "2025-08-31", "value": 16.0e9},
            ],
            "capex": [
                {"end_date": "2024-08-31", "value": 7.0e9},
                {"end_date": "2025-08-31", "value": 10.0e9},
            ],
            "cash_and_equivalents": [
                {"end_date": "2024-08-31", "value": 9.0e9},
                {"end_date": "2025-08-31", "value": 12.0e9},
            ],
            "short_term_debt": [
                {"end_date": "2024-08-31", "value": 1.0e9},
                {"end_date": "2025-08-31", "value": 1.0e9},
            ],
            "long_term_debt": [
                {"end_date": "2024-08-31", "value": 12.0e9},
                {"end_date": "2025-08-31", "value": 9.0e9},
            ],
            "total_debt_combined": [
                {"end_date": "2025-08-31", "value": 10.5e9},
            ],
        }
        edgar_quarterly = {
            "revenue": [{"end_date": "2025-11-30", "value": 10.0e9}],
            "operating_cash_flow": [{"end_date": "2025-11-30", "value": 4.5e9}],
            "capex": [{"end_date": "2025-11-30", "value": 2.5e9}],
            "cash_and_equivalents": [{"end_date": "2025-11-30", "value": 14.0e9}],
            "short_term_debt": [{"end_date": "2025-11-30", "value": 0.5e9}],
            "long_term_debt": [{"end_date": "2025-11-30", "value": 8.5e9}],
        }

        # 265 synthetic business days so both 63d and 252d rolling vols populate on the final month
        bars = []
        d = date(2025, 1, 2)
        px = 100.0
        for i in range(265):
            while d.weekday() >= 5:
                d += timedelta(days=1)
            px *= math.exp(0.01 if i % 2 == 0 else -0.008)
            bars.append({"trade_date": d.isoformat(), "close": px, "adj_close": px})
            d += timedelta(days=1)

        last_ym = bars[-1]["trade_date"][:7]
        bbb_obs = [{"obs_date": f"{last_ym}-15", "value": 1.29}]
        ig_obs = [{"obs_date": f"{last_ym}-15", "value": 1.03}]

        hist = build_historical_series(
            edgar_annual_series=edgar_annual,
            edgar_quarterly_series=edgar_quarterly,
            price_bars=bars,
            bbb_oas_obs=bbb_obs,
            ig_oas_obs=ig_obs,
        )
        self.assertEqual(len(hist["annual"]), 2)
        self.assertEqual(hist["annual"][0]["p"], "FY24")
        self.assertAlmostEqual(hist["annual"][0]["fcf"], 1.0, places=2)
        self.assertAlmostEqual(hist["annual"][0]["net_cash"], -4.0, places=2)
        # FY25 uses total_debt_combined (10.5B) instead of ST+LT (10.0B)
        self.assertAlmostEqual(hist["annual"][1]["net_cash"], 1.5, places=2)
        self.assertAlmostEqual(hist["annual"][1]["om"], 30.0, places=1)

        self.assertEqual(len(hist["quarterly"]), 1)
        self.assertEqual(hist["quarterly"][0]["p"], "2025-11")
        self.assertAlmostEqual(hist["quarterly"][0]["fcf"], 2.0, places=2)
        self.assertAlmostEqual(hist["quarterly"][0]["debt"], 9.0, places=2)

        last_m = hist["market"][-1]
        self.assertEqual(last_m["m"], last_ym)
        self.assertIsNotNone(last_m["v63"])
        self.assertIsNotNone(last_m["v252"])
        self.assertAlmostEqual(last_m["bbb"], 129.0, places=1)
        self.assertAlmostEqual(last_m["ig"], 103.0, places=1)

    def test_payload_to_exhibition_packet_build_and_verify(self) -> None:
        payload = _micron_fixture_payload()
        packet = payload_to_exhibition_packet(payload)
        # Verify Page 2 chart metadata is fully populated (not empty dicts)
        hist = packet["historical"]
        for tab in ("annual", "quarterly", "market"):
            self.assertIn("title", hist[tab]["left"])
            self.assertIn("legends", hist[tab]["left"])
            self.assertIn("domain", hist[tab]["right"])
            self.assertIn("ticks", hist[tab]["right"])
        html_out = build_exhibition_html(packet)

        ok, checks = verify_exhibition_html(html_out, forbid=["Oracle"], require_node=False)
        failed = [c for c in checks if not c[1]]
        self.assertTrue(ok, f"Verification failed: {failed}")
        self.assertIn("<title>Micron Technology, Inc. (MU) — Apollo Research Exhibition</title>", html_out)

        # Negative checks: forbidden carry-over term & external URL
        ok_bad_word, checks_word = verify_exhibition_html(
            html_out + "<!-- Oracle -->", forbid=["Oracle"], require_node=False
        )
        self.assertFalse(ok_bad_word)
        self.assertTrue(any("forbidden term absent: 'Oracle'" in c[0] and not c[1] for c in checks_word))

        ok_bad_url, checks_url = verify_exhibition_html(
            html_out + "<!-- https://example.com -->", require_node=False
        )
        self.assertFalse(ok_bad_url)
        self.assertTrue(any("no external URLs" in c[0] and not c[1] for c in checks_url))

    def test_payload_adapter_handles_missing_after_hours(self) -> None:
        payload = _micron_fixture_payload()
        payload["executive"]["kpis"]["live_price"]["after_hours_price_ps"] = None
        packet = payload_to_exhibition_packet(payload)
        self.assertIsNone(packet["meta"]["market"]["after_hours_price"])
        html_out = build_exhibition_html(packet)
        ok, checks = verify_exhibition_html(html_out, require_node=False)
        self.assertTrue(ok, f"Checks failed: {[c for c in checks if not c[1]]}")

    def test_runtime_verifier_catches_empty_page2_and_run_study_config(self) -> None:
        from tools.corp_finance.report import run_study_from_config

        # Runtime verifier must fail if Page 2 chart metadata is empty
        payload = _micron_fixture_payload()
        packet = payload_to_exhibition_packet(payload)
        packet["historical"]["annual"]["left"] = {}
        bad_html = build_exhibition_html(packet)
        ok_bad, checks_bad = verify_exhibition_html(bad_html, require_node=False)
        self.assertFalse(ok_bad)
        self.assertTrue(any("runtime chart metadata" in c[0] and not c[1] for c in checks_bad))

        # Declarative single-command runner end-to-end check
        cfg = {
            "metadata": {
                "ticker": "DEMO",
                "entity_name": "Demo Infra Corp",
                "cik": "0000000001",
                "as_of": "2026-12-24T16:00:00-05:00",
                "price_session": "close",
                "fiscal_period": "Q3 FY26",
                "next_catalyst": {"label": "Q4 Earnings", "date": "2027-02-26", "source": "IR"},
                "sources": [{"name": "SEC EDGAR", "grade": "A"}],
                "overall_grade": "A",
                "staleness_warnings": [],
                "scope": "research_only",
            },
            "market": {
                "close_price_ps": 60.0,
                "shares_basic_b": 1.0,
                "antidilutive_shares_b": 0.15,
                "sigma_v": 0.45,
                "live_primary_spread_bps": 650.0,
            },
            "balance_sheet": {
                "debt_par_b": 30.0,
                "cash_b": 5.0,
                "coupon_rate": 0.08,
                "w_mat": 4.0,
                "rf_matched": 0.045,
                "rf_5y": 0.048,
                "rf_10y": 0.050,
                "delta_firm": 0.04,
                "tax_rate": 0.15,
            },
            "subordination": {
                "senior_debt_b": 20.0,
                "junior_debt_b": 10.0,
                "senior_coupon": 0.075,
                "junior_coupon": 0.09,
                "w_mat_senior": 3.5,
                "w_mat_junior": 5.0,
            },
            "fiscal_labels": ["FY27E", "FY28E", "FY29E", "FY30E", "FY31E"],
            "regimes": {
                "lower": {"label": "bear", "base_revenue": 10.0, "revenue_growth": [0.2, 0.15, 0.1, 0.05, 0.04], "ebit_margin": [0.15, 0.17, 0.18, 0.19, 0.20], "da_pct_rev": [0.2, 0.2, 0.18, 0.16, 0.15], "capex_pct_rev": [0.3, 0.25, 0.2, 0.18, 0.16], "delta_nwc_pct_rev": [0.01]*5, "g_inf": 0.025, "roic_inf": 0.13, "sigma_shift": 0.08, "macro_regime": "stress"},
                "base": {"label": "base", "base_revenue": 10.0, "revenue_growth": [0.35, 0.25, 0.18, 0.12, 0.08], "ebit_margin": [0.18, 0.21, 0.23, 0.24, 0.25], "da_pct_rev": [0.2, 0.18, 0.16, 0.15, 0.14], "capex_pct_rev": [0.32, 0.26, 0.2, 0.17, 0.15], "delta_nwc_pct_rev": [0.01]*5, "g_inf": 0.035, "roic_inf": 0.16},
                "upper": {"label": "bull", "base_revenue": 10.0, "revenue_growth": [0.5, 0.35, 0.25, 0.16, 0.11], "ebit_margin": [0.22, 0.26, 0.28, 0.30, 0.31], "da_pct_rev": [0.18, 0.16, 0.15, 0.14, 0.13], "capex_pct_rev": [0.30, 0.24, 0.19, 0.16, 0.14], "delta_nwc_pct_rev": [0.01]*5, "g_inf": 0.04, "roic_inf": 0.20, "sigma_shift": -0.05},
            },
            "primitive": {
                "name": "ai_capacity_cycle",
                "description": "AI compute utilization",
                "regime_labels": {"upper": "Bull", "base": "Base", "lower": "Bear"},
                "observable_evidence": [{"item": "Backlog", "value": "$50B", "source": "10-Q", "as_of": "2026-09-30"}],
            },
            "market_puzzle": "Demo puzzle.",
            "credit_ladder_rows": [{"label": "Live DEMO 2031", "spread_bps": 650.0, "category": "live_bond", "source": "TRACE", "as_of": "2026-12-24"}],
            "signposts": [
                {"id": "SP1", "category": "earnings_margin_durability", "metric": "Rev", "observation_date": "2027-02-26", "set_on": "2026-12-24", "source": "10-K", "baseline": {"value": 10.0, "unit": "$B"}, "upper_trigger": {"operator": ">=", "value": 11.0, "unit": "$B", "belief_shift": "toward_upper"}, "lower_trigger": {"operator": "<", "value": 9.0, "unit": "$B", "belief_shift": "toward_lower"}},
                {"id": "SP2", "category": "demand_prepayment_durability", "metric": "Backlog", "observation_date": "2027-02-26", "set_on": "2026-12-24", "source": "10-K", "baseline": {"value": 50.0, "unit": "$B"}, "upper_trigger": {"operator": ">=", "value": 55.0, "unit": "$B", "belief_shift": "toward_upper"}, "lower_trigger": {"operator": "<", "value": 45.0, "unit": "$B", "belief_shift": "toward_lower"}},
                {"id": "SP3", "category": "capital_allocation_liquidity_guardrail", "metric": "CapEx", "observation_date": "2027-02-26", "set_on": "2026-12-24", "source": "10-K", "baseline": {"value": 3.0, "unit": "$B"}, "upper_trigger": {"operator": "<=", "value": 3.0, "unit": "$B", "belief_shift": "toward_upper"}, "lower_trigger": {"operator": ">", "value": 4.0, "unit": "$B", "belief_shift": "toward_lower"}},
            ],
            "limitations": {"L1": "a", "L2": "b", "L3": "c", "L4": "d", "L5": "e"},
            "mc_sims": 100,
        }
        res = run_study_from_config(cfg, forbid=["Oracle", "Micron"])
        self.assertTrue(res["payload"]["audit"]["validation"]["passed"])
        self.assertTrue(res["exhibition_ok"])
        self.assertIsNotNone(res["subordination"])
        self.assertIsNotNone(res["dilution"])

    def test_editorial_overrides_customizes_copy_without_clobbering_math(self) -> None:
        payload = _micron_fixture_payload()
        base_pkt = payload_to_exhibition_packet(payload)
        orig_mid = base_pkt["belief_mixer"]["anchors"]["mid"]

        overrides = {
            "puzzle": {
                "title": "Custom Plain-English Hook",
                "lead_html": "<strong>Custom opening narrative.</strong>",
            },
            "historical": {
                "title": "From Bust to Breakout",
            },
            "determinants": {
                "cards": [
                    {
                        "value": "48.2% σV",
                        "sub": "ER05 structural asset volatility",
                        "visual": {"type": "bar_caption", "width_pct": 88, "color": "var(--coral)", "left": "Asset Vol", "right": "48.2%"},
                    }
                ],
                "flow": {
                    "engines": [{"metric": "48.2% σV"}],
                },
            },
            # Attempted quantitative override must be ignored
            "belief_mixer": {
                "title": "Your Belief, Your Valuation",
                "anchors": {"mid": 999999.0},
            },
        }
        ed_pkt = payload_to_exhibition_packet(payload, editorial_overrides=overrides)
        self.assertEqual(ed_pkt["puzzle"]["title"], "Custom Plain-English Hook")
        self.assertEqual(ed_pkt["puzzle"]["lead_html"], "<strong>Custom opening narrative.</strong>")
        self.assertEqual(ed_pkt["historical"]["title"], "From Bust to Breakout")
        self.assertEqual(ed_pkt["determinants"]["cards"][0]["value"], "48.2% σV")
        self.assertEqual(ed_pkt["determinants"]["cards"][0]["visual"]["width_pct"], 88)
        self.assertEqual(ed_pkt["determinants"]["flow"]["engines"][0]["metric"], "48.2% σV")
        self.assertEqual(ed_pkt["belief_mixer"]["title"], "Your Belief, Your Valuation")
        # Quantitative anchor untouched
        self.assertEqual(ed_pkt["belief_mixer"]["anchors"]["mid"], orig_mid)
        ok, checks = verify_exhibition_html(build_exhibition_html(ed_pkt), require_node=False)
        self.assertTrue(ok, f"Checks failed: {[c for c in checks if not c[1]]}")

    def test_payload_adapter_attaches_zh_overlay_without_duplicating_numbers(self) -> None:
        payload = _micron_fixture_payload()
        packet = payload_to_exhibition_packet(payload)
        self.assertIn("i18n", packet)
        zh = packet["i18n"]["zh"]
        self.assertEqual(zh["meta"]["chapters"][0], "谜题")
        self.assertIn("市场谜题", zh["puzzle"]["title"])
        self.assertEqual(zh["belief_mixer"]["title"], "交互式信念混合器")
        self.assertNotIn("anchors", zh.get("belief_mixer", {}))
        self.assertNotIn("rows", zh.get("historical", {}).get("annual", {}))
        self.assertEqual(packet["belief_mixer"]["anchors"]["mid"], payload["executive"]["belief_space"]["anchors"]["base"]["equity_ps_diluted"])
        html_out = build_exhibition_html(packet)
        self.assertIn('id="langToggle"', html_out)
        self.assertIn("中文", html_out)
        self.assertIn("zh-CN", html_out)
        ok, checks = verify_exhibition_html(html_out, require_node=False)
        self.assertTrue(ok, f"Checks failed: {[c for c in checks if not c[1]]}")
        self.assertTrue(any("language toggle" in c[0] and c[1] for c in checks))

    def test_zh_overlay_custom_override_and_english_fallback(self) -> None:
        payload = _micron_fixture_payload()
        packet = payload_to_exhibition_packet(
            payload,
            i18n_overrides={"zh": {"puzzle": {"title": "定制中文标题"}}},
        )
        self.assertEqual(packet["i18n"]["zh"]["puzzle"]["title"], "定制中文标题")
        # Unspecified Chinese fields keep the auto-generated translation.
        self.assertEqual(packet["i18n"]["zh"]["meta"]["chapters"][1], "历史")

        english_only = payload_to_exhibition_packet(payload)
        english_only.pop("i18n")
        validate_exhibition_packet(english_only)
        html_out = build_exhibition_html(english_only)
        ok, checks = verify_exhibition_html(html_out, require_node=False)
        self.assertTrue(ok, f"Checks failed: {[c for c in checks if not c[1]]}")

        bad = payload_to_exhibition_packet(payload)
        bad["i18n"] = {"zh": "not-an-object"}
        with self.assertRaises(ExhibitionError):
            validate_exhibition_packet(bad)

    def test_runtime_verifier_requires_language_toggle(self) -> None:
        payload = _micron_fixture_payload()
        html_out = build_exhibition_html(payload_to_exhibition_packet(payload))
        stripped = html_out.replace('id="langToggle"', 'id="langToggleMissing"', 1)
        ok, checks = verify_exhibition_html(stripped, require_node=False)
        self.assertFalse(ok)
        self.assertTrue(any("language toggle" in c[0] and not c[1] for c in checks))


if __name__ == "__main__":
    unittest.main()
