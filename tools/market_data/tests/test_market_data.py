"""Offline unit tests for tools.market_data (zero network sockets)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import tempfile
import unittest

from tools.market_data.analytics import (
    daily_log_returns,
    equity_series_for_mle,
    realized_volatility,
    summarize_market_history,
    trailing_dividends,
)
from tools.market_data.cache import MarketDataCache, resolve_cache_dir
from tools.market_data.cli import fetch_and_summarize
from tools.market_data.client import MarketDataError, YahooMarketClient, parse_yahoo_chart


def _ts(y: int, m: int, d: int) -> int:
    return int(datetime(y, m, d, 16, 0, tzinfo=timezone.utc).timestamp())


def _sample_yahoo_payload() -> dict:
    return {
        "chart": {
            "result": [
                {
                    "meta": {
                        "currency": "USD",
                        "exchangeName": "NYQ",
                        "instrumentType": "EQUITY",
                    },
                    "timestamp": [
                        _ts(2025, 5, 1),
                        _ts(2025, 5, 2),
                        _ts(2025, 5, 5),
                        _ts(2025, 5, 6),
                        _ts(2025, 5, 7),
                    ],
                    "indicators": {
                        "quote": [
                            {
                                "open": [100.0, 102.0, None, 101.0, 104.0],
                                "high": [103.0, 104.0, None, 105.0, 106.0],
                                "low": [99.0, 101.0, None, 100.0, 103.0],
                                "close": [100.0, 102.0, None, 101.0, 105.0],
                                "volume": [1000, 1200, None, 1100, 1500],
                            }
                        ],
                        "adjclose": [{"adjclose": [99.0, 101.0, None, 100.0, 104.0]}],
                    },
                    "events": {
                        "dividends": {
                            "1": {"date": _ts(2024, 7, 10), "amount": 0.40},
                            "2": {"date": _ts(2024, 10, 10), "amount": 0.40},
                            "3": {"date": _ts(2025, 1, 10), "amount": 0.40},
                            "4": {"date": _ts(2025, 4, 10), "amount": 0.40},
                            # Older than 365 days before 2025-05-07 (excluded from TTM)
                            "0": {"date": _ts(2024, 4, 10), "amount": 0.40},
                        }
                    },
                }
            ],
            "error": None,
        }
    }


class TestMarketData(unittest.TestCase):
    def test_parse_chart_skips_nulls_and_tags_grade_b(self) -> None:
        hist = parse_yahoo_chart(
            "orcl",
            _sample_yahoo_payload(),
            source_url="https://query1.finance.yahoo.com/v8/finance/chart/ORCL",
        )
        self.assertEqual(hist.ticker, "ORCL")
        self.assertEqual(hist.grade, "B")
        self.assertEqual(hist.status, "secondary-confirmed")
        # 5 timestamps, 1 null bar -> 4 valid bars
        self.assertEqual(len(hist.bars), 4)
        self.assertEqual([b.trade_date for b in hist.bars], ["2025-05-01", "2025-05-02", "2025-05-06", "2025-05-07"])
        self.assertEqual(len(hist.dividends), 5)

        with self.assertRaises(MarketDataError):
            parse_yahoo_chart("BAD", {"chart": {"error": {"code": "Not Found"}, "result": None}}, source_url="x")

    def test_returns_vol_dividends_and_mle_series(self) -> None:
        hist = parse_yahoo_chart(
            "ORCL",
            _sample_yahoo_payload(),
            source_url="https://query1.finance.yahoo.com/v8/finance/chart/ORCL",
        )
        rets = daily_log_returns(hist.bars, use_adjusted=True)
        self.assertEqual(len(rets), 3)
        self.assertAlmostEqual(rets[0][1], math.log(101.0 / 99.0), places=12)

        vol = realized_volatility(hist.bars, window=252, trading_days_per_year=252)
        self.assertIsNotNone(vol)
        self.assertGreater(vol, 0.0)

        ttm = trailing_dividends(hist.dividends, as_of="2025-05-07")
        self.assertAlmostEqual(ttm, 1.60, places=12)

        mle = equity_series_for_mle(hist.bars, shares_outstanding=2_800_000_000.0, as_of="2025-05-06")
        self.assertEqual(len(mle), 3)
        self.assertAlmostEqual(mle[-1][1], 101.0 * 2_800_000_000.0, places=2)

        summary = summarize_market_history(hist.bars, hist.dividends, as_of="2025-05-07")
        self.assertAlmostEqual(summary["dividend_yield"], 1.60 / 105.0, places=12)

    def test_cache_and_end_to_end(self) -> None:
        pkg_dir = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            resolve_cache_dir(pkg_dir)

        hits: list[str] = []

        def fetcher(url: str, headers: dict, timeout: float) -> bytes:
            hits.append(url)
            return json.dumps(_sample_yahoo_payload()).encode("utf-8")

        client = YahooMarketClient(fetcher=fetcher, min_interval_sec=0.0)
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = MarketDataCache(tmpdir)
            r1 = fetch_and_summarize("ORCL", client=client, cache=cache)
            self.assertEqual(len(hits), 1)
            self.assertEqual(r1["summary"]["latest_close"], 105.0)

            r2 = fetch_and_summarize("ORCL", client=client, cache=cache)
            self.assertEqual(len(hits), 1)  # served from cache
            self.assertEqual(r2["summary"]["bar_count"], 4)


if __name__ == "__main__":
    unittest.main()
