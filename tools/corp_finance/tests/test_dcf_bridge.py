"""Self-verifying unit tests for dcf_engine and structural_bridge."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.corp_finance.dcf_engine import (
    OperatingForecast,
    TwoFactorRates,
    monte_carlo_ev,
    run_dcf,
    sensitivity_grid,
    verify_constant_leverage_equivalence,
)
from tools.corp_finance.structural_bridge import (
    StructuralInputs,
    run_stress_scenarios,
    run_structural_bridge,
)
from tools.firm_profile.assembler import assemble_firm_profile
from tools.market_data.client import DividendEvent, MarketHistory, PriceBar


def _synthetic_firm_profile():
    edgar_summary = {
        "ticker": "ORCL",
        "cik": "0001341439",
        "entity_name": "ORACLE CORP",
        "retrieved_at": "2026-12-17T00:00:00Z",
        "grade": "A",
        "status": "official",
        "derived": {
            "total_cash": 31_289_000_000.0,
            "total_debt": 129_541_000_000.0,
            "total_leases": 37_891_000_000.0,
            "net_debt": 98_252_000_000.0,
            "ebitda": 28_229_000_000.0,
            "free_cash_flow": -23_686_000_000.0,
            "effective_tax_rate": 0.1914,
        },
        "latest": {
            "revenue": {"value": 60_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-22"},
            "operating_income": {"value": 18_000_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-22"},
            "shares_outstanding": {"value": 2_880_000_000.0, "end_date": "2026-05-31", "filed_date": "2026-06-22"},
        },
    }
    fred_summary = {
        "retrieved_at": "2026-12-17T00:00:00Z",
        "grade": "A",
        "status": "official",
        "treasury_curve": {"1.0": 0.0467, "5.0": 0.0466, "10.0": 0.0484, "30.0": 0.0524},
        "credit_regime": {
            "ig_oas_bps": 103.0,
            "bbb_oas_bps": 128.0,
            "hy_oas_bps": 391.0,
            "fallen_angel_jump_bps": 263.0,
            "vix": 25.4,
            "t10y2y_pct": 0.19,
            "regime": "stress",
            "latest_spread_date": "2026-12-15",
        },
    }
    mkt = MarketHistory(
        ticker="ORCL",
        currency="USD",
        exchange_name="NYQ",
        instrument_type="EQUITY",
        source_url="https://yahoo.example",
        retrieved_at="2026-12-17T00:00:00Z",
        bars=[
            PriceBar("ORCL", "2026-12-15", 110.0, 113.0, 109.0, 111.0, 111.0, 1000, "u", "t"),
            PriceBar("ORCL", "2026-12-16", 111.0, 114.0, 110.0, 112.42, 112.42, 1200, "u", "t"),
        ],
        dividends=[DividendEvent("ORCL", "2026-10-10", 1.60, "u", "t")],
    )
    override = {
        "cds_5y_bps": 350.0,
        "debt_tranches": [
            {
                "label": "Senior Notes Ladder",
                "principal_usd": 129_541_000_000.0,
                "coupon_rate": 0.052,
                "maturity_years": 8.5,
                "seniority": "senior_unsecured",
                "ring_fenced_spv": False,
            }
        ],
        "backlog": {
            "total_rpo_usd": 130_000_000_000.0,
            "top_customer_share": 0.40,
            "avg_contract_years": 5.0,
            "off_balance_sheet_leases_usd": 0.0,
        },
    }
    return assemble_firm_profile(
        edgar_summary, fred_summary, mkt, override=override, as_of="2026-12-16"
    )


class TestDcfInvariantsAndBridge(unittest.TestCase):
    def test_roic_equals_r_makes_ev_invariant_to_terminal_growth(self) -> None:
        # When ROIC_inf == r_term, TV = NOPAT_{T+1} * (1 - g/r) / (r - g) = NOPAT_{T+1} / r.
        # If explicit NOPAT_T is fixed (zero explicit growth or g_inf applied only from T+1),
        # wait: NOPAT_{T+1} = NOPAT_T * (1 + g_inf), so the value-driver formula
        # TV_T = NOPAT_T * (1 - g_inf/r) / (r - g_inf) * (1 + g_inf)? No: textbook invariant
        # holds when reinvestment earns r starting at T+1: NOPAT_{T+1} = NOPAT_T * (1 + g)
        # has higher base NOPAT_{T+1}, whereas pure terminal-value-driver invariance is
        # TV = NOPAT_T * (1 + g) * (1 - g/r) / (r - g) vs NOPAT_T / r * (1 + g)?
        # Specifically: (1 - g/r) / (r - g) = ((r - g)/r) / (r - g) = 1/r identically for all g!
        # Let's check exact identity on TV / (1 + g_inf) == NOPAT_T / r_term across g_inf.
        rates = TwoFactorRates(rf=0.045, gamma_x=0.055, gamma_z=-0.02, beta_x_aip=1.0)
        r_u = rates.r_aip  # 0.10
        base_fc = OperatingForecast(
            base_revenue=100.0,
            revenue_growth=(0.05, 0.05, 0.05),
            ebit_margin=(0.20, 0.20, 0.20),
            tax_rate=0.20,
            da_pct_rev=(0.04, 0.04, 0.04),
            capex_pct_rev=(0.06, 0.06, 0.06),
            delta_nwc_pct_rev=(0.01, 0.01, 0.01),
            g_inf=0.02,
            roic_inf=r_u,
            r_aip=r_u,
        )
        res_low_g = run_dcf(base_fc)
        res_high_g = run_dcf(replace(base_fc, g_inf=0.06))
        # Exact textbook invariant: when ROIC_inf == r_term, d(EV)/d(g_inf) == 0 identically.
        self.assertAlmostEqual(res_low_g.ev_unlevered, res_high_g.ev_unlevered, places=10)
        self.assertAlmostEqual(res_low_g.terminal_value, res_high_g.terminal_value, places=10)

    def test_constant_leverage_fcff_fcfe_equivalence(self) -> None:
        ev_wacc, eq_plus_d, diff = verify_constant_leverage_equivalence(
            fcff_series=(12.0, 15.0, 18.0, 20.0, 22.0),
            terminal_fcff_value=320.0,
            r_unlevered=0.095,
            r_debt=0.055,
            tax_rate=0.21,
            target_leverage=0.35,
        )
        self.assertLess(diff, 1e-10)
        self.assertAlmostEqual(ev_wacc, eq_plus_d, places=10)

    def test_kp_two_factor_rates_and_sensitivity(self) -> None:
        rates = TwoFactorRates(rf=0.048, gamma_x=0.055, gamma_z=-0.025, beta_x_aip=0.9, beta_x_growth=1.1, beta_z_growth=1.4)
        # r_aip = 0.048 + 0.0495 = 0.0975; r_growth = 0.048 + 0.0605 - 0.035 = 0.0735
        self.assertAlmostEqual(rates.r_aip, 0.0975, places=12)
        self.assertAlmostEqual(rates.r_growth, 0.0735, places=12)
        self.assertLess(rates.r_growth, rates.r_aip)

        fc = OperatingForecast(
            base_revenue=60_000.0,
            revenue_growth=(0.18, 0.16, 0.14, 0.11, 0.08),
            ebit_margin=(0.30, 0.29, 0.30, 0.32, 0.34),
            tax_rate=0.20,
            da_pct_rev=(0.10, 0.11, 0.11, 0.10, 0.09),
            capex_pct_rev=(0.35, 0.30, 0.22, 0.16, 0.12),
            delta_nwc_pct_rev=(0.01, 0.01, 0.01, 0.01, 0.01),
            g_inf=0.035,
            roic_inf=0.18,
            r_aip=rates.r_aip,
            r_growth=rates.r_growth,
            growth_share_of_tv=0.50,
            aip_nopat_steady=14_400.0,
        )
        dcf = run_dcf(fc)
        self.assertAlmostEqual(dcf.ev_aip_leg + dcf.pvgo_ist_leg, dcf.ev_unlevered, places=9)
        self.assertTrue(any("NEAR_TERM_CASH_BURN" in f for f in dcf.audit_flags))

        grid = sensitivity_grid(fc, roic_values=(0.12, 0.18, 0.24), g_values=(0.025, 0.035, 0.045))
        self.assertEqual(len(grid), 3)
        self.assertGreater(grid[2][2], grid[0][0])

        mc = monte_carlo_ev(fc, n_sims=200, seed=7)
        self.assertLessEqual(mc["p10"], mc["p50"])
        self.assertLessEqual(mc["p50"], mc["p90"])

        # Regression test for B5.4: r_growth < r_aip with growth_share_of_tv=1.0 must not crash
        fc_full_g = replace(fc, growth_share_of_tv=1.0, r_growth=0.055)
        mc_full_g = monte_carlo_ev(fc_full_g, n_sims=100, seed=11, growth_sd=0.04, r_sd=0.02)
        self.assertLessEqual(mc_full_g["p10"], mc_full_g["p90"])

    def test_structural_bridge_no_double_counting_and_stress(self) -> None:
        profile = _synthetic_firm_profile()
        rates = TwoFactorRates(rf=0.0484, gamma_x=0.055, gamma_z=-0.020)
        fc = OperatingForecast(
            base_revenue=60e9,
            revenue_growth=(0.18, 0.16, 0.14, 0.11, 0.08),
            ebit_margin=(0.30, 0.29, 0.30, 0.32, 0.34),
            tax_rate=0.1914,
            da_pct_rev=(0.10, 0.11, 0.11, 0.10, 0.09),
            capex_pct_rev=(0.35, 0.30, 0.22, 0.16, 0.12),
            delta_nwc_pct_rev=(0.01, 0.01, 0.01, 0.01, 0.01),
            g_inf=0.035,
            roic_inf=0.18,
            r_aip=rates.r_aip,
            r_growth=rates.r_growth,
            growth_share_of_tv=0.50,
            aip_nopat_steady=14.5e9,
        )
        dcf = run_dcf(fc)
        structural = StructuralInputs(
            v0_mle=465e9,
            sigma_v_mle=0.38,
            pv_tax_shields=24e9,
            deadweight_distress=14e9,
            dilution_cost_dh21=9e9,
            financing_friction_bcw11=5e9,
            agency_haircut_nw14=0.0,
            diffusion_spread_bps=115.0,
            jump_spread_bps=55.0,
            dilution_spread_bps=95.0,
            macro_regime_spread_bps=80.0,
            spv_subordination_wedge_bps=0.0,
            expected_default_transfer=6e9,
        )
        res = run_structural_bridge(profile, dcf, structural, static_wacc_equity=430e9)
        # Verify exact anti-double-counting APV identity:
        expected_v_apv = dcf.ev_unlevered + 24e9 - (14e9 + 9e9 + 5e9)
        expected_d_mkt = (129.541e9 + 37.891e9) - 6e9
        expected_e_apv = expected_v_apv + 31.289e9 - expected_d_mkt
        self.assertAlmostEqual(res.levered_firm_value_apv, expected_v_apv, places=2)
        self.assertAlmostEqual(res.debt_market_value_usd, expected_d_mkt, places=2)
        self.assertAlmostEqual(res.equity_value_apv, expected_e_apv, places=2)
        self.assertAlmostEqual(res.model_total_spread_bps, 345.0, places=6)
        self.assertAlmostEqual(res.mle_minus_dcf_ev, 465e9 - dcf.ev_unlevered, places=2)
        self.assertTrue(any("CUSTOMER_CONCENTRATION" in f for f in res.audit_flags))
        self.assertTrue(any("MACRO_STRESS_REGIME" in f for f in res.audit_flags))

        scenarios = run_stress_scenarios(profile, dcf, structural)
        self.assertLess(
            scenarios["severe_credit_squeeze"].equity_value_apv,
            scenarios["base"].equity_value_apv,
        )
        self.assertGreater(
            scenarios["fallen_angel_downgrade"].model_total_spread_bps,
            scenarios["base"].model_total_spread_bps,
        )

    def test_er2005_high_volatility_no_clip_and_bound_warning(self) -> None:
        import importlib.util
        import random
        import warnings

        er_path = (
            REPO_ROOT
            / "projects"
            / "dynamic-corp-finance"
            / "2005-ericsson-reneby-structural-mle"
            / "scripts"
            / "ericsson_reneby_2005.py"
        )
        spec = importlib.util.spec_from_file_location("er2005_test", er_path)
        er_mod = importlib.util.module_from_spec(spec)
        sys.modules["er2005_test"] = er_mod
        spec.loader.exec_module(er_mod)

        # Synthetic low-leverage high-vol firm (MU-like: N=5, V0=1000, true sigma_V=0.90)
        p = er_mod.LTParams(N=5.0, T=10.0, r=0.045, beta=0.01, k=0.20, tau_tax=0.20, coupon_rate=0.05, lam=0.3)
        rng = random.Random(2026)
        _, Es = er_mod.simulate_lt_path(1000.0, 252, 1.0 / 252.0, p, 0.90, rng)

        with warnings.catch_warnings(record=True) as w_ok:
            warnings.simplefilter("always")
            res_default = er_mod.estimate_lt_ml(Es, 1.0 / 252.0, p)
        self.assertFalse(res_default.hit_bound)
        self.assertGreater(res_default.sigma_hat, 0.80)
        self.assertEqual(len(w_ok), 0)

        with warnings.catch_warnings(record=True) as w_hit:
            warnings.simplefilter("always")
            res_tight = er_mod.estimate_lt_ml(Es, 1.0 / 252.0, p, sigma_bounds=(0.04, 0.50))
        self.assertTrue(res_tight.hit_bound)
        self.assertAlmostEqual(res_tight.sigma_hat, 0.50, places=3)
        self.assertGreaterEqual(len(w_hit), 1)


if __name__ == "__main__":
    unittest.main()
