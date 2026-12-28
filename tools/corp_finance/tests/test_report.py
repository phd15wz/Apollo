"""Unit tests for AnalysisReportPayload v1.0 (U1-U16, V1-V15) against Micron Q1 FY27 fixture."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.corp_finance.report import (
    StressScenarioSpec,
    build_analysis_report_payload,
    build_regime_anchors,
    build_sensitivity_equity_grid,
    compute_belief_simplex,
    render_report_markdown,
    solve_structural_at_V,
    validate_report_payload,
)


def _micron_fixture_payload(*, hit_bound: bool = False) -> dict:
    anchors_raw = {
        "upper": {
            "label": "supercycle_bull",
            "ev_unlevered_b": 1374.70,
            "equity_b": 1489.47,
            "equity_ps_diluted": 1299.71,
            "model_spread_bps": 35.27,
            "dh21_spread_bps": 76.60,
        },
        "base": {
            "label": "base_mid_cycle",
            "ev_unlevered_b": 652.44,
            "equity_b": 767.22,
            "equity_ps_diluted": 669.47,
            "model_spread_bps": 60.11,
            "dh21_spread_bps": 80.04,
        },
        "lower": {
            "label": "memory_downcycle_asp_reset",
            "ev_unlevered_b": 358.84,
            "equity_b": 473.72,
            "equity_ps_diluted": 413.37,
            "model_spread_bps": 185.63,
            "dh21_spread_bps": 95.62,
        },
    }
    stress_matrix = [
        {"scenario": "base_mid_cycle", "primitive_shock": "Base", "ev_b": 652.44, "sigma_v": 0.876, "debt_b": 4.76, "vb_lt_b": 2.1, "eq_lt_b": 767.22, "ps_lt_diluted": 669.47, "eq_dh_b": 765.0, "ps_dh_diluted": 667.5, "lt_spread_bps": 47.05, "ck_jump_bps": 3.06, "lt_plus_ck_bps": 50.11, "dh_spread_bps": 80.04, "macro_bps": 10.0, "total_model_spread_bps": 60.11, "is_counterfactual": False},
        {"scenario": "supercycle_bull", "primitive_shock": "Bull", "ev_b": 1374.70, "sigma_v": 0.876, "debt_b": 4.76, "vb_lt_b": 2.1, "eq_lt_b": 1489.47, "ps_lt_diluted": 1299.71, "eq_dh_b": 1488.0, "ps_dh_diluted": 1298.4, "lt_spread_bps": 23.02, "ck_jump_bps": 2.25, "lt_plus_ck_bps": 25.27, "dh_spread_bps": 76.60, "macro_bps": 10.0, "total_model_spread_bps": 35.27, "is_counterfactual": False},
        {"scenario": "memory_downcycle_asp_reset", "primitive_shock": "Downcycle", "ev_b": 358.84, "sigma_v": 0.976, "debt_b": 4.76, "vb_lt_b": 2.5, "eq_lt_b": 473.72, "ps_lt_diluted": 413.37, "eq_dh_b": 470.0, "ps_dh_diluted": 410.1, "lt_spread_bps": 150.63, "ck_jump_bps": 0.0, "lt_plus_ck_bps": 150.63, "dh_spread_bps": 95.62, "macro_bps": 35.0, "total_model_spread_bps": 185.63, "is_counterfactual": False},
        {"scenario": "hbm_capex_overrun_margin_hit", "primitive_shock": "HBM overrun", "ev_b": 440.59, "sigma_v": 0.926, "debt_b": 4.76, "vb_lt_b": 2.3, "eq_lt_b": 555.42, "ps_lt_diluted": 484.66, "eq_dh_b": 552.0, "ps_dh_diluted": 481.7, "lt_spread_bps": 95.48, "ck_jump_bps": 1.63, "lt_plus_ck_bps": 97.11, "dh_spread_bps": 87.63, "macro_bps": 10.0, "total_model_spread_bps": 107.11, "is_counterfactual": False},
        {"scenario": "rates_plus_100bp_vol_spike", "primitive_shock": "+100bp/+15% vol", "ev_b": 582.46, "sigma_v": 1.026, "debt_b": 4.76, "vb_lt_b": 2.4, "eq_lt_b": 697.48, "ps_lt_diluted": 608.62, "eq_dh_b": 694.0, "ps_dh_diluted": 605.6, "lt_spread_bps": 134.80, "ck_jump_bps": 0.0, "lt_plus_ck_bps": 134.80, "dh_spread_bps": 99.32, "macro_bps": 35.0, "total_model_spread_bps": 169.80, "is_counterfactual": False},
        {"scenario": "ai_capex_air_pocket", "primitive_shock": "AI air-pocket", "ev_b": 451.52, "sigma_v": 0.976, "debt_b": 4.76, "vb_lt_b": 2.4, "eq_lt_b": 566.38, "ps_lt_diluted": 494.22, "eq_dh_b": 563.0, "ps_dh_diluted": 491.3, "lt_spread_bps": 128.19, "ck_jump_bps": 0.0, "lt_plus_ck_bps": 128.19, "dh_spread_bps": 93.43, "macro_bps": 35.0, "total_model_spread_bps": 163.19, "is_counterfactual": False},
        {"scenario": "broad_obligations_42b_counterfactual", "primitive_shock": "Debt $42.11B", "ev_b": 652.44, "sigma_v": 0.876, "debt_b": 42.11, "vb_lt_b": 18.0, "eq_lt_b": 735.26, "ps_lt_diluted": 641.59, "eq_dh_b": 728.0, "ps_dh_diluted": 635.2, "lt_spread_bps": 279.77, "ck_jump_bps": 0.0, "lt_plus_ck_bps": 279.77, "dh_spread_bps": 100.0, "macro_bps": 10.0, "total_model_spread_bps": 289.77, "is_counterfactual": True},
    ]
    credit_rows = [
        {"label": "FRED HY OAS", "spread_bps": 389.0, "category": "benchmark", "source": "FRED", "as_of": "2026-12-17"},
        {"label": "Broad obligations counterfactual", "spread_bps": 289.77, "category": "counterfactual", "source": "Apollo LT96+Macro", "as_of": "2026-12-17"},
        {"label": "Memory Downcycle stress", "spread_bps": 185.63, "category": "stress", "source": "Apollo", "as_of": "2026-12-17"},
        {"label": "Live MU 2033 Z-spread", "spread_bps": 169.3, "category": "live_bond", "source": "TRACE/Market", "as_of": "2026-12-17"},
        {"label": "Live MU 2033 G-spread", "spread_bps": 137.8, "category": "live_bond", "source": "TRACE/Market", "as_of": "2026-12-17"},
        {"label": "FRED BBB OAS", "spread_bps": 129.0, "category": "benchmark", "source": "FRED", "as_of": "2026-12-17"},
        {"label": "Live MU 2035 spread", "spread_bps": 126.5, "category": "live_bond", "source": "TRACE/Market", "as_of": "2026-12-17"},
        {"label": "FRED IG OAS", "spread_bps": 103.0, "category": "benchmark", "source": "FRED", "as_of": "2026-12-17"},
        {"label": "DH21 base", "spread_bps": 80.04, "category": "model", "source": "Apollo DH21", "as_of": "2026-12-17"},
        {"label": "Base LT96+CK09+Macro", "spread_bps": 60.11, "category": "model", "source": "Apollo", "as_of": "2026-12-17"},
        {"label": "View A LT96+CK09+Macro", "spread_bps": 44.79, "category": "model", "source": "Apollo", "as_of": "2026-12-17"},
        {"label": "Supercycle bull", "spread_bps": 35.27, "category": "model", "source": "Apollo", "as_of": "2026-12-17"},
    ]
    trajectories = {
        "base": {
            "regime": "base",
            "years": [
                {"year": 1, "fiscal_label": "FY27", "rev_b": 258.0, "ebit_b": 206.4, "nopat_b": 175.83, "capex_b": 54.18, "fcff_b": 124.23, "pv_fcff_b": 111.75},
                {"year": 2, "fiscal_label": "FY28", "rev_b": 245.1, "ebit_b": 151.96, "nopat_b": 129.46, "capex_b": 58.82, "fcff_b": 90.24, "pv_fcff_b": 73.01},
                {"year": 3, "fiscal_label": "FY29", "rev_b": 196.08, "ebit_b": 62.75, "nopat_b": 53.45, "capex_b": 43.14, "fcff_b": 35.81, "pv_fcff_b": 26.06},
                {"year": 4, "fiscal_label": "FY30", "rev_b": 205.88, "ebit_b": 61.76, "nopat_b": 52.62, "capex_b": 37.06, "fcff_b": 36.15, "pv_fcff_b": 23.66},
                {"year": 5, "fiscal_label": "FY31", "rev_b": 216.18, "ebit_b": 64.85, "nopat_b": 55.25, "capex_b": 34.59, "fcff_b": 42.28, "pv_fcff_b": 24.90},
            ],
            "pv_explicit_b": 259.38,
            "pv_terminal_b": 393.06,
            "ev_unlevered_b": 652.44,
            "tv_pct_of_ev": 60.2,
            "ev_aip_leg_b": 250.60,
            "pvgo_ist_leg_b": 401.84,
            "r_term_pct": 10.5,
        },
        "upper": {
            "regime": "upper",
            "years": [
                {"year": 1, "fiscal_label": "FY27", "rev_b": 266.38, "ebit_b": 218.43, "nopat_b": 186.08, "capex_b": 55.94, "fcff_b": 132.80, "pv_fcff_b": 119.46},
                {"year": 2, "fiscal_label": "FY28", "rev_b": 293.01, "ebit_b": 210.97, "nopat_b": 179.73, "capex_b": 64.46, "fcff_b": 129.91, "pv_fcff_b": 105.11},
                {"year": 3, "fiscal_label": "FY29", "rev_b": 278.36, "ebit_b": 153.10, "nopat_b": 130.43, "capex_b": 55.67, "fcff_b": 99.81, "pv_fcff_b": 72.64},
                {"year": 4, "fiscal_label": "FY30", "rev_b": 292.28, "ebit_b": 140.29, "nopat_b": 119.52, "capex_b": 52.61, "fcff_b": 90.29, "pv_fcff_b": 59.11},
                {"year": 5, "fiscal_label": "FY31", "rev_b": 306.90, "ebit_b": 138.10, "nopat_b": 117.65, "capex_b": 49.10, "fcff_b": 96.17, "pv_fcff_b": 56.63},
            ],
            "pv_explicit_b": 412.95,
            "pv_terminal_b": 961.75,
            "ev_unlevered_b": 1374.70,
            "tv_pct_of_ev": 70.0,
            "ev_aip_leg_b": 375.90,
            "pvgo_ist_leg_b": 998.80,
            "r_term_pct": 10.43,
        },
    }
    signposts = [
        {
            "id": "SP1",
            "category": "earnings_margin_durability",
            "metric": "Q2 FY27 Gross Margin",
            "observation_date": "2027-03-18",
            "set_on": "2026-12-17",
            "source": "MU Form 8-K Ex. 99.1",
            "baseline": {"value": 87.0, "unit": "%"},
            "upper_trigger": {"operator": ">=", "value": 87.0, "unit": "%", "belief_shift": "toward_upper"},
            "lower_trigger": {"operator": "<", "value": 82.0, "unit": "%", "belief_shift": "toward_lower"},
        },
        {
            "id": "SP2",
            "category": "demand_prepayment_durability",
            "metric": "Noncurrent customer contract liabilities",
            "observation_date": "2027-03-18",
            "set_on": "2026-12-17",
            "source": "MU Form 10-Q",
            "baseline": {"value": 26.551, "unit": "$B"},
            "upper_trigger": {"operator": ">=", "value": 28.0, "unit": "$B", "belief_shift": "toward_upper"},
            "lower_trigger": {"operator": "<", "value": 22.0, "unit": "$B", "belief_shift": "toward_lower"},
        },
        {
            "id": "SP3",
            "category": "capital_allocation_liquidity_guardrail",
            "metric": "Net cash balance",
            "observation_date": "2027-03-18",
            "set_on": "2026-12-17",
            "source": "MU Form 10-Q",
            "baseline": {"value": 114.39, "unit": "$B"},
            "upper_trigger": {"operator": ">=", "value": 110.0, "unit": "$B", "belief_shift": "toward_upper"},
            "lower_trigger": {"operator": "<", "value": 90.0, "unit": "$B", "belief_shift": "toward_lower"},
        },
    ]
    limitations = {
        "L1": "Memory ASPs are strongly cyclical; terminal mid-cycle margin anchors normalize peak HBM margins.",
        "L2": "Net cash ($114.39B) is added statically; bond liquidity premia and repurchase deployment are outside baseline LT96.",
        "L3": "Fab CapEx carries multi-year construction lags and irreversibility.",
        "L4": "High fixed fab depreciation amplifies downside asset volatility in ASP troughs.",
        "L5": "Customer contract liabilities ($26.55B) and purchase obligations ($10.8B) sit between debt and operating liabilities.",
    }
    sens = build_sensitivity_equity_grid(
        roic_inf_values=[0.14, 0.18, 0.22, 0.26],
        g_inf_values=[0.025, 0.035, 0.045],
        ev_grid_b=[
            [606.5, 623.0, 645.1],
            [624.8, 652.4, 689.2],
            [636.5, 671.2, 717.3],
            [644.6, 684.1, 736.8],
        ],
        r_term_pct=10.5,
        bridge_adj_b=114.782,
        shares_diluted_b=1.146,
    )
    return build_analysis_report_payload(
        metadata={
            "ticker": "MU",
            "entity_name": "Micron Technology, Inc.",
            "cik": "0000723125",
            "as_of": "2026-12-17T16:00:00-05:00",
            "price_session": "close",
            "fiscal_period": "Q1 FY27",
            "next_catalyst": {"label": "Q2 FY27 Earnings", "date": "2027-03-18", "source": "MU IR"},
            "sources": [{"name": "SEC EDGAR", "grade": "A"}, {"name": "FRED", "grade": "A"}, {"name": "Yahoo", "grade": "B"}],
            "overall_grade": "B",
            "staleness_warnings": [],
            "scope": "research_only",
        },
        primitive={
            "name": "memory_cycle_regime",
            "description": "HBM / DRAM memory cycle durability",
            "regime_labels": {"upper": "Supercycle", "base": "Normalized mid-cycle", "lower": "Downcycle"},
            "observable_evidence": [{"item": "Q2 FY27 GM guidance", "value": "87%", "source": "8-K", "as_of": "2026-12-17"}],
        },
        market_puzzle="Record Q1 FY27 results and 87% GM guidance vs. equity between mid-cycle and supercycle anchors and BBB+ bonds at 126.5 bps despite $114.39B net cash.",
        close_price_ps=859.81,
        after_hours_price_ps=800.41,
        shares_basic_b=1.135,
        shares_diluted_b=1.146,
        anchors_raw=anchors_raw,
        mc_ev_b={"p10": 529.6, "p50": 648.1, "p90": 837.4},
        base_bridge_components={
            "tb_base_b": 0.334,
            "bc_base_b": 0.116,
            "cash_b": 119.133,
            "debt_lt_base_b": 4.569,
        },
        stress_matrix=stress_matrix,
        credit_ladder_rows=credit_rows,
        live_primary_spread_bps=126.5,
        signposts=signposts,
        trajectories=trajectories,
        comparison_rows=[],
        sensitivity_grid_data=sens,
        limitations_details=limitations,
        view_a_mle={
            "v0_mle_b": 980.24,
            "sigma_v_mle": 0.876,
            "sigma_v_vr": 0.8789,
            "sigma_bounds": [0.04, 3.0],
            "hit_bound": hit_bound,
            "mle_window_days": 252,
        },
    )


class TestAnalysisReportPayload(unittest.TestCase):
    def test_micron_fixture_all_invariants_and_exact_regression(self) -> None:
        payload = _micron_fixture_payload(hit_bound=False)
        val = payload["audit"]["validation"]
        failed = [c for c in val["checks"] if not c["passed"]]
        self.assertTrue(val["passed"], f"Failed checks: {failed}")
        self.assertEqual(len(val["checks"]), 15)

        bs = payload["executive"]["belief_space"]
        self.assertAlmostEqual(bs["two_regime"]["p_implied_upper_pct_close"], 30.2012, places=2)
        self.assertAlmostEqual(bs["two_regime"]["p_implied_upper_pct_after_hours"], 20.7762, places=2)
        self.assertAlmostEqual(bs["simplex"]["slope_dp_upper_dp_lower"], 0.406353, places=5)

        iso_close = bs["simplex"]["iso_lines"][0]
        self.assertAlmostEqual(iso_close["end"]["p_upper_pct"], 50.37, places=2)
        self.assertAlmostEqual(iso_close["end"]["p_lower_pct"], 49.63, places=2)
        iso_ah = bs["simplex"]["iso_lines"][1]
        self.assertAlmostEqual(iso_ah["end"]["p_upper_pct"], 43.67, places=2)
        self.assertAlmostEqual(iso_ah["end"]["p_lower_pct"], 56.33, places=2)

        mc_rows = {r["label"]: r["equity_ps_diluted"] for r in bs["scenario_strip"] if r["kind"] == "mc_range"}
        self.assertAlmostEqual(mc_rows["MC Base P10"], 562.29, places=2)
        self.assertAlmostEqual(mc_rows["MC Base P50"], 665.69, places=2)
        self.assertAlmostEqual(mc_rows["MC Base P90"], 830.87, places=2)

        gaps = payload["executive"]["credit_ladder"]["gaps_bps"]
        self.assertAlmostEqual(gaps["live_vs_baseline_model"], 66.39, places=2)

        md = render_report_markdown(payload)
        self.assertIn("## TIER 1 — Executive Decision & Belief Layer", md)
        self.assertIn("## TIER 2 — Analytical Deep Dive", md)
        self.assertIn("### 2.10 Standardized Theoretical Limitations", md)

    def test_v13_fails_when_mle_hits_bound(self) -> None:
        payload = _micron_fixture_payload(hit_bound=True)
        val = payload["audit"]["validation"]
        self.assertFalse(val["passed"])
        v13 = next(c for c in val["checks"] if c["id"] == "V13")
        self.assertFalse(v13["passed"])
        self.assertIn("MLE_SIGMA_AT_BOUND", payload["audit"]["bridge_audit_flags"])

    def test_iso_line_handles_price_below_base(self) -> None:
        anchors = build_regime_anchors(
            upper={"label": "bull", "ev_unlevered_b": 200, "equity_b": 150, "equity_ps_diluted": 150.0, "model_spread_bps": 40},
            base={"label": "base", "ev_unlevered_b": 140, "equity_b": 100, "equity_ps_diluted": 100.0, "model_spread_bps": 80},
            lower={"label": "bear", "ev_unlevered_b": 90, "equity_b": 50, "equity_ps_diluted": 50.0, "model_spread_bps": 200},
        )
        sx = compute_belief_simplex(anchors, close_price_ps=75.0)
        iso = sx["iso_lines"][0]
        self.assertEqual(iso["start"]["p_upper_pct"], 0.0)
        self.assertAlmostEqual(iso["start"]["p_lower_pct"], 50.0, places=6)
        self.assertAlmostEqual(iso["end"]["p_upper_pct"], 25.0, places=6)
        self.assertAlmostEqual(iso["end"]["p_lower_pct"], 75.0, places=6)

    def test_promoted_shared_solver_runs_cleanly(self) -> None:
        st = solve_structural_at_V(
            V_b=652.44,
            sigma_v=0.876,
            debt_par_b=4.76,
            coupon_rate=0.0422,
            w_mat=8.47,
            rf=0.047,
            rf_5y=0.046,
            delta_firm=0.015,
            tax_rate=0.15,
        )
        self.assertGreater(st["lt_spread_bps"], 0.0)
        self.assertGreater(st["dh_spread_bps"], 0.0)
        self.assertAlmostEqual(
            st["total_model_spread_bps"],
            st["lt_spread_bps"] + st["ck_jump_bps"] + st["macro_bps"],
            places=8,
        )

    def test_two_tier_subordination_and_dilution_overhang(self) -> None:
        from tools.corp_finance.report import (
            compute_dilution_adjusted_anchors,
            solve_two_tier_subordination,
        )

        # Exact value additivity when maturities & coupons match
        sub_eq = solve_two_tier_subordination(
            V_b=73.0,
            sigma_v=0.48,
            senior_debt_b=33.5,
            junior_debt_b=14.0,
            senior_coupon=0.0875,
            junior_coupon=0.0875,
            w_mat_senior=3.4,
            w_mat_junior=3.4,
            rf=0.045,
            delta_firm=0.05,
            tax_rate=0.15,
        )
        self.assertFalse(sub_eq["in_default"])
        self.assertAlmostEqual(
            sub_eq["senior_debt_val_b"] + sub_eq["junior_debt_val_b"],
            sub_eq["consolidated_debt_val_b"],
            places=2,
        )
        self.assertGreater(sub_eq["junior_spread_bps"], sub_eq["consolidated_spread_bps"])
        self.assertGreater(sub_eq["consolidated_spread_bps"], sub_eq["senior_spread_bps"])
        self.assertGreater(sub_eq["subordination_wedge_bps"], 0.0)

        # State-contingent dilution overhang reduces upper anchor more than lower
        payload = _micron_fixture_payload()
        dil = compute_dilution_adjusted_anchors(
            payload["executive"]["belief_space"]["anchors"],
            shares_basic_b=1.146,
            antidilutive_shares_b=0.200,
            close_price_ps=859.81,
        )
        self.assertEqual(dil["haircuts"]["lower"]["haircut_pct"], 0.0)
        self.assertLess(dil["haircuts"]["upper"]["haircut_pct"], dil["haircuts"]["base"]["haircut_pct"])
        self.assertGreater(dil["implied_upper_pct_diluted"], payload["executive"]["belief_space"]["two_regime"]["p_implied_upper_pct_close"])


if __name__ == "__main__":
    unittest.main()
