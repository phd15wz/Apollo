"""Offline unit tests for tools.firm_profile (zero network sockets)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from tools.firm_profile.assembler import (
    assemble_firm_profile,
    check_staleness,
    load_profile,
    save_profile,
)
from tools.firm_profile.schema import FirmProfile, weakest_grade
from tools.market_data.client import DividendEvent, MarketHistory, PriceBar


def _sample_edgar_summary() -> dict:
    return {
        "ticker": "TEST",
        "cik": "0001341439",
        "entity_name": "TEST CLOUD CORP",
        "retrieved_at": "2026-06-25T00:00:00Z",
        "grade": "A",
        "status": "official",
        "derived": {
            "total_cash": 10_000_000_000.0,
            "total_debt": 50_000_000_000.0,
            "total_leases": 8_000_000_000.0,
            "net_debt": 40_000_000_000.0,
            "ebitda": 18_000_000_000.0,
            "free_cash_flow": -5_000_000_000.0,
            "effective_tax_rate": 0.18,
        },
        "latest": {
            "revenue": {"value": 40_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "operating_income": {"value": 12_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "depreciation_amortization": {"value": 6_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "interest_expense": {"value": 3_200_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "operating_cash_flow": {"value": 15_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "capex": {"value": 20_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "total_assets": {"value": 110_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "stockholders_equity": {"value": 22_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
            "shares_outstanding": {"value": 1_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-20"},
        },
    }


def _sample_fred_summary() -> dict:
    return {
        "retrieved_at": "2026-06-25T00:00:00Z",
        "grade": "A",
        "status": "official",
        "treasury_curve": {"1.0": 0.041, "5.0": 0.043, "10.0": 0.046},
        "credit_regime": {
            "ig_oas_bps": 105.0,
            "bbb_oas_bps": 140.0,
            "hy_oas_bps": 390.0,
            "fallen_angel_jump_bps": 250.0,
            "vix": 18.5,
            "t10y2y_pct": 0.45,
            "regime": "expansion",
            "latest_spread_date": "2026-06-24",
        },
    }


def _sample_market_history() -> MarketHistory:
    bars = [
        PriceBar("TEST", "2026-06-22", 148.0, 151.0, 147.0, 150.0, 150.0, 1000, "https://yahoo.example", "2026-06-25T00:00:00Z"),
        PriceBar("TEST", "2026-06-23", 150.0, 154.0, 149.0, 153.0, 153.0, 1200, "https://yahoo.example", "2026-06-25T00:00:00Z"),
        PriceBar("TEST", "2026-06-24", 153.0, 155.0, 151.0, 152.0, 152.0, 1100, "https://yahoo.example", "2026-06-25T00:00:00Z"),
    ]
    divs = [
        DividendEvent("TEST", "2026-03-15", 1.50, "https://yahoo.example", "2026-06-25T00:00:00Z"),
    ]
    return MarketHistory(
        ticker="TEST",
        currency="USD",
        exchange_name="NYQ",
        instrument_type="EQUITY",
        source_url="https://yahoo.example",
        retrieved_at="2026-06-25T00:00:00Z",
        bars=bars,
        dividends=divs,
    )


class TestFirmProfile(unittest.TestCase):
    def test_weakest_grade_and_staleness(self) -> None:
        self.assertEqual(weakest_grade(["A", "A", "B"]), "B")
        self.assertEqual(weakest_grade(["A", "C", "B"]), "C")
        self.assertEqual(weakest_grade([]), "C")

        fresh = check_staleness(
            "2026-06-25",
            financial_filed_date="2026-06-20",
            market_latest_date="2026-06-24",
            macro_latest_date="2026-06-24",
        )
        self.assertEqual(fresh, [])

        stale = check_staleness(
            "2026-12-01",
            financial_filed_date="2026-06-20",
            market_latest_date="2026-11-20",
            macro_latest_date="2026-11-15",
        )
        self.assertEqual(len(stale), 3)

    def test_assemble_spv_and_round_trip(self) -> None:
        override = {
            "cds_5y_bps": 285.0,
            "debt_tranches": [
                {
                    "label": "GPU SPV DDTL 4.0",
                    "principal_usd": 30_000_000_000.0,
                    "coupon_rate": 0.068,
                    "maturity_years": 4.0,
                    "seniority": "senior_secured_spv",
                    "ring_fenced_spv": True,
                    "collateral_type": "gpu_cluster",
                    "collateral_half_life_years": 3.0,
                    "provenance": {
                        "source_name": "10-K Debt Footnote",
                        "source_url": "https://www.sec.gov/Archives/example",
                        "retrieved_at": "2026-06-25T00:00:00Z",
                        "grade": "A",
                        "status": "official",
                    },
                },
                {
                    "label": "HoldCo Senior Unsecured Notes",
                    "principal_usd": 20_000_000_000.0,
                    "coupon_rate": 0.095,
                    "maturity_years": 9.0,
                    "seniority": "senior_unsecured",
                    "ring_fenced_spv": False,
                    "market_yield": 0.112,
                },
            ],
            "backlog": {
                "total_rpo_usd": 120_000_000_000.0,
                "top_customer_share": 0.62,
                "avg_contract_years": 4.5,
                "off_balance_sheet_leases_usd": 15_000_000_000.0,
            },
            "notes": ["Synthetic test profile combining SPV + HoldCo tranches."],
        }

        profile = assemble_firm_profile(
            _sample_edgar_summary(),
            _sample_fred_summary(),
            _sample_market_history(),
            override=override,
            as_of="2026-06-25",
        )
        # Grade A (EDGAR) + Grade A (FRED) + Grade B (Yahoo) -> weakest-link B
        self.assertEqual(profile.overall_grade, "B")
        self.assertEqual(profile.staleness_warnings, [])
        self.assertAlmostEqual(profile.market.market_cap_usd, 152_000_000_000.0, places=2)
        self.assertEqual(len(profile.market.equity_mle_series), 3)
        self.assertAlmostEqual(profile.spv_debt_share(), 0.60, places=12)
        self.assertAlmostEqual(profile.weighted_avg_debt_maturity(), 6.0, places=12)
        self.assertAlmostEqual(profile.weighted_avg_coupon(), 0.0788, places=12)
        # 50B tranches + 8B on-BS leases + 15B off-BS leases = 73B
        self.assertAlmostEqual(profile.effective_debt_plus_leases(), 73_000_000_000.0, places=2)

        # Save / load round-trip + package-dir write refusal
        pkg_dir = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            save_profile(profile, pkg_dir / "bad.json")

        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = save_profile(profile, Path(tmpdir) / "TEST.json")
            reloaded = load_profile(out_path)
            self.assertIsInstance(reloaded, FirmProfile)
            self.assertEqual(reloaded.to_dict(), profile.to_dict())


if __name__ == "__main__":
    unittest.main()
