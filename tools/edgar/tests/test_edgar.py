"""Offline unit tests for tools.edgar (zero network sockets)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
import urllib.error

from tools.edgar.cache import EdgarCache, resolve_cache_dir
from tools.edgar.cli import fetch_and_summarize
from tools.edgar.client import (
    COMPANY_FACTS_URL_TMPL,
    COMPANY_TICKERS_URL,
    SUBMISSIONS_URL_TMPL,
    EdgarClient,
    MissingSecUserAgent,
    TickerNotFound,
    normalize_cik,
    parse_filings,
)
from tools.edgar.xbrl import (
    compute_derived_summary,
    extract_financials,
    extract_metric_series,
    latest_snapshot,
)


def _sample_tickers() -> dict:
    return {
        "0": {"cik_str": 1341439, "ticker": "ORCL", "title": "ORACLE CORP"},
        "1": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
    }


def _sample_submissions() -> dict:
    return {
        "cik": "0001341439",
        "name": "ORACLE CORP",
        "filings": {
            "recent": {
                "form": ["10-K", "8-K", "10-Q", "4"],
                "filingDate": ["2025-06-20", "2025-06-12", "2025-03-11", "2025-03-01"],
                "reportDate": ["2025-05-31", "2025-06-11", "2025-02-28", "2025-02-28"],
                "accessionNumber": [
                    "0000950170-25-000111",
                    "0000950170-25-000100",
                    "0000950170-25-000088",
                    "0000950170-25-000050",
                ],
                "primaryDocument": ["orcl-20250531.htm", "orcl-8k.htm", "orcl-10q.htm", "form4.xml"],
                "primaryDocDescription": ["10-K", "8-K", "10-Q", "FORM 4"],
            }
        },
    }


def _sample_company_facts() -> dict:
    return {
        "cik": 1341439,
        "entityName": "ORACLE CORP",
        "facts": {
            "dei": {
                "EntityCommonStockSharesOutstanding": {
                    "units": {
                        "shares": [
                            {
                                "end": "2025-05-31",
                                "val": 2800000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                }
            },
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "units": {
                        "USD": [
                            # Original FY2024 filing
                            {
                                "start": "2023-06-01",
                                "end": "2024-05-31",
                                "val": 52961000000,
                                "accn": "0000950170-24-000100",
                                "fy": 2024,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2024-06-20",
                            },
                            # Comparative restated FY2024 in FY2025 10-K (later filed date)
                            {
                                "start": "2023-06-01",
                                "end": "2024-05-31",
                                "val": 53000000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            },
                            # FY2025 annual
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 57400000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            },
                            # Q3 FY2025 standalone quarter (90 days)
                            {
                                "start": "2024-12-01",
                                "end": "2025-02-28",
                                "val": 14130000000,
                                "accn": "0000950170-25-000088",
                                "fy": 2025,
                                "fp": "Q3",
                                "form": "10-Q",
                                "filed": "2025-03-11",
                            },
                            # 9-month YTD in 10-Q (must be excluded by quarterly duration filter)
                            {
                                "start": "2024-06-01",
                                "end": "2025-02-28",
                                "val": 41500000000,
                                "accn": "0000950170-25-000088",
                                "fy": 2025,
                                "fp": "Q3",
                                "form": "10-Q",
                                "filed": "2025-03-11",
                            },
                        ]
                    }
                },
                # Lower-priority fallback tag present only in FY2023
                "Revenues": {
                    "units": {
                        "USD": [
                            {
                                "start": "2022-06-01",
                                "end": "2023-05-31",
                                "val": 49954000000,
                                "accn": "0000950170-23-000099",
                                "fy": 2023,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2023-06-20",
                            }
                        ]
                    }
                },
                "OperatingIncomeLoss": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 17600000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "DepreciationDepletionAndAmortization": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 6400000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "NetCashProvidedByUsedInOperatingActivities": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 20800000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "PaymentsToAcquirePropertyPlantAndEquipment": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 21200000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "CashAndCashEquivalentsAtCarryingValue": {
                    "units": {
                        "USD": [
                            {
                                "end": "2025-05-31",
                                "val": 10800000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "DebtCurrent": {
                    "units": {
                        "USD": [
                            {
                                "end": "2025-05-31",
                                "val": 7500000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "LongTermDebtNoncurrent": {
                    "units": {
                        "USD": [
                            {
                                "end": "2025-05-31",
                                "val": 85000000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "OperatingLeaseLiabilityNoncurrent": {
                    "units": {
                        "USD": [
                            {
                                "end": "2025-05-31",
                                "val": 12000000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "IncomeTaxExpenseBenefit": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 2400000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest": {
                    "units": {
                        "USD": [
                            {
                                "start": "2024-06-01",
                                "end": "2025-05-31",
                                "val": 15000000000,
                                "accn": "0000950170-25-000111",
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-06-20",
                            }
                        ]
                    }
                },
            },
        },
    }


class TestEdgarClient(unittest.TestCase):
    def test_normalize_cik(self) -> None:
        self.assertEqual(normalize_cik(1341439), "0001341439")
        self.assertEqual(normalize_cik("CIK0000320193"), "0000320193")
        with self.assertRaises(ValueError):
            normalize_cik("")

    def test_missing_user_agent_raises(self) -> None:
        with self.assertRaises(MissingSecUserAgent):
            EdgarClient(user_agent="   ")

    def test_lookup_cik_and_throttle_and_retry(self) -> None:
        calls: list[str] = []
        sleeps: list[float] = []
        now = [100.0]

        def clock() -> float:
            return now[0]

        def sleep(dt: float) -> None:
            sleeps.append(dt)
            now[0] += dt

        attempts = [0]

        def fetcher(url: str, headers: dict, timeout: float) -> bytes:
            self.assertEqual(headers["User-Agent"], "ApolloTest test@example.com")
            calls.append(url)
            attempts[0] += 1
            if attempts[0] == 1:
                raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
            return json.dumps(_sample_tickers()).encode("utf-8")

        client = EdgarClient(
            user_agent="ApolloTest test@example.com",
            fetcher=fetcher,
            min_interval_sec=0.15,
            sleep_fn=sleep,
            clock_fn=clock,
        )
        cik10, title = client.lookup_cik("orcl")
        self.assertEqual(cik10, "0001341439")
        self.assertEqual(title, "ORACLE CORP")
        self.assertEqual(len(calls), 2)
        self.assertGreaterEqual(len(sleeps), 1)

        with self.assertRaises(TickerNotFound):
            client.lookup_cik("ZZZZ", tickers_payload=_sample_tickers())

    def test_parse_filings(self) -> None:
        records = parse_filings(_sample_submissions(), forms=("10-K", "10-Q"))
        self.assertEqual([r.form for r in records], ["10-K", "10-Q"])
        self.assertEqual(records[0].grade, "A")
        self.assertEqual(records[0].status, "official")
        self.assertIn("/1341439/000095017025000111/orcl-20250531.htm", records[0].filing_url)


class TestEdgarXbrl(unittest.TestCase):
    def test_annual_priority_dedup_and_as_of(self) -> None:
        facts = _sample_company_facts()
        # Latest view: FY2023 (fallback Revenues), FY2024 (restated 53B), FY2025 (57.4B)
        rev = extract_metric_series(facts, "revenue", frequency="annual")
        self.assertEqual([p.end_date for p in rev], ["2023-05-31", "2024-05-31", "2025-05-31"])
        self.assertEqual(rev[0].xbrl_tag, "Revenues")
        self.assertEqual(rev[1].value, 53_000_000_000.0)
        self.assertEqual(rev[2].value, 57_400_000_000.0)
        self.assertEqual(rev[2].grade, "A")
        self.assertEqual(rev[2].status, "official")

        # Point-in-time as_of before FY2025 filing: sees original FY2024 (52.961B) and no FY2025
        rev_pit = extract_metric_series(
            facts, "revenue", frequency="annual", as_of="2024-12-31"
        )
        self.assertEqual([p.end_date for p in rev_pit], ["2023-05-31", "2024-05-31"])
        self.assertEqual(rev_pit[1].value, 52_961_000_000.0)

    def test_quarterly_excludes_ytd(self) -> None:
        facts = _sample_company_facts()
        q_rev = extract_metric_series(facts, "revenue", frequency="quarterly")
        self.assertEqual(len(q_rev), 1)
        self.assertEqual(q_rev[0].end_date, "2025-02-28")
        self.assertEqual(q_rev[0].value, 14_130_000_000.0)

    def test_derived_summary(self) -> None:
        facts = _sample_company_facts()
        series = extract_financials(facts, frequency="annual")
        snap = latest_snapshot(series)
        derived = compute_derived_summary(snap)
        self.assertEqual(derived["total_cash"], 10_800_000_000.0)
        self.assertEqual(derived["total_debt"], 92_500_000_000.0)
        self.assertEqual(derived["total_leases"], 12_000_000_000.0)
        self.assertEqual(derived["net_debt"], 81_700_000_000.0)
        self.assertEqual(derived["ebitda"], 24_000_000_000.0)
        self.assertEqual(derived["free_cash_flow"], -400_000_000.0)
        self.assertAlmostEqual(derived["effective_tax_rate"], 0.16, places=12)

    def test_newer_combined_debt_beats_stale_st_lt_and_ytd_differencing(self) -> None:
        from tools.edgar.xbrl import check_snapshot_alignment

        facts = {
            "cik": "0001769628",
            "entityName": "Test Infra Corp",
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [
                                {"form": "10-Q", "start": "2026-07-01", "end": "2026-09-30", "filed": "2026-11-12", "val": 3.66e9, "fy": 2026, "fp": "Q3", "accn": "a3"},
                            ]
                        }
                    },
                    "LongTermDebtCurrent": {
                        "units": {"USD": [{"form": "10-Q", "end": "2026-03-31", "filed": "2026-05-08", "val": 7.5e9, "fy": 2026, "fp": "Q1", "accn": "a1"}]}
                    },
                    "LongTermDebtNoncurrent": {
                        "units": {"USD": [{"form": "10-Q", "end": "2026-03-31", "filed": "2026-05-08", "val": 17.3e9, "fy": 2026, "fp": "Q1", "accn": "a1"}]}
                    },
                    "DebtInstrumentCarryingAmount": {
                        "units": {"USD": [{"form": "10-Q", "end": "2026-09-30", "filed": "2026-11-12", "val": 47.5e9, "fy": 2026, "fp": "Q3", "accn": "a3"}]}
                    },
                    "NetCashProvidedByUsedInOperatingActivities": {
                        "units": {
                            "USD": [
                                {"form": "10-Q", "start": "2026-01-01", "end": "2026-03-31", "filed": "2026-05-08", "val": 3.0e9, "fy": 2026, "fp": "Q1", "accn": "a1"},
                                {"form": "10-Q", "start": "2026-01-01", "end": "2026-06-30", "filed": "2026-08-10", "val": 4.2e9, "fy": 2026, "fp": "Q2", "accn": "a2"},
                                {"form": "10-Q", "start": "2026-01-01", "end": "2026-09-30", "filed": "2026-11-12", "val": 5.6e9, "fy": 2026, "fp": "Q3", "accn": "a3"},
                            ]
                        }
                    },
                }
            },
        }
        series = extract_financials(facts, frequency="quarterly")
        snap = latest_snapshot(series)
        derived = compute_derived_summary(snap)
        # Q3 DebtInstrumentCarryingAmount (47.5B) must beat stale Q1 ST+LT (24.8B)
        self.assertEqual(derived["total_debt"], 47.5e9)
        # Alignment check flags stale short_term_debt / long_term_debt vs Q3 revenue
        warns = check_snapshot_alignment(snap)
        self.assertTrue(any("short_term_debt" in w for w in warns))
        # YTD differencing recovers standalone Q1=3.0B, Q2=1.2B, Q3=1.4B
        ocf = series["operating_cash_flow"]
        self.assertEqual([p.end_date for p in ocf], ["2026-03-31", "2026-06-30", "2026-09-30"])
        self.assertAlmostEqual(ocf[1].value, 1.2e9, places=2)
        self.assertAlmostEqual(ocf[2].value, 1.4e9, places=2)


class TestEdgarCacheAndEndToEnd(unittest.TestCase):
    def test_refuses_package_directory(self) -> None:
        pkg_dir = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            resolve_cache_dir(pkg_dir)
        with self.assertRaises(ValueError):
            resolve_cache_dir(pkg_dir / "cache")

    def test_fetch_and_summarize_uses_cache_on_second_call(self) -> None:
        cik10 = "0001341439"
        routes = {
            COMPANY_TICKERS_URL: _sample_tickers(),
            SUBMISSIONS_URL_TMPL.format(cik10=cik10): _sample_submissions(),
            COMPANY_FACTS_URL_TMPL.format(cik10=cik10): _sample_company_facts(),
        }
        hits: list[str] = []

        def fetcher(url: str, headers: dict, timeout: float) -> bytes:
            hits.append(url)
            return json.dumps(routes[url]).encode("utf-8")

        client = EdgarClient(
            user_agent="ApolloTest test@example.com",
            fetcher=fetcher,
            min_interval_sec=0.0,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = EdgarCache(tmpdir)
            s1 = fetch_and_summarize("ORCL", client=client, cache=cache)
            self.assertEqual(len(hits), 3)
            self.assertEqual(s1["cik"], cik10)
            self.assertEqual(s1["derived"]["free_cash_flow"], -400_000_000.0)
            self.assertTrue(cache.summary_path("ORCL").exists())

            # Second call reads from cache (0 new HTTP hits)
            s2 = fetch_and_summarize("ORCL", client=client, cache=cache)
            self.assertEqual(len(hits), 3)
            self.assertEqual(s2["derived"]["net_debt"], 81_700_000_000.0)


if __name__ == "__main__":
    unittest.main()
