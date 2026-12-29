"""Declarative single-command study runner for Apollo corporate finance.

Reads a compact JSON study config (company metadata, balance-sheet & market
anchors, optional 2-tier SPV/unsecured subordination spec, 3-regime KP (2014)
DCF inputs, stress shocks, signposts, and limitations) and runs the full stack:
  - ``run_dcf()``, ``monte_carlo_ev()``, ``sensitivity_grid()``
  - ``solve_structural_at_V()``, optional ``solve_two_tier_subordination()``
  - ``run_primitive_stress_matrix()`` + optional ``compute_broad_obligations_stress()``
  - optional ``compute_dilution_adjusted_anchors()``
  - ``build_analysis_report_payload()`` (V1-V15 validated)
  - ``render_report_markdown()``
  - ``payload_to_exhibition_packet()`` + ``build_exhibition_html()`` + ``verify_exhibition_html()``

Usage:
    python -m tools.corp_finance.report.run_study \\
        --config study_config.json --out-dir outputs/
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Sequence

from tools.corp_finance.dcf_engine import (
    OperatingForecast,
    TwoFactorRates,
    monte_carlo_ev,
    run_dcf,
    sensitivity_grid,
)

from .belief import compute_dilution_adjusted_anchors
from .exhibition import build_exhibition_html, payload_to_exhibition_packet, verify_exhibition_html
from .payload import build_analysis_report_payload, build_sensitivity_equity_grid
from .render import render_report_markdown
from .solver import (
    StressScenarioSpec,
    compute_broad_obligations_stress,
    run_primitive_stress_matrix,
    solve_structural_at_V,
    solve_two_tier_subordination,
)


def _trajectory_from_dcf(regime: str, res: Any, fc: OperatingForecast, fiscal_labels: Sequence[str]) -> Dict[str, Any]:
    years = [
        {
            "year": y.year,
            "fiscal_label": lbl,
            "rev_b": round(y.revenue, 2),
            "ebit_b": round(y.ebit, 2),
            "nopat_b": round(y.nopat, 2),
            "capex_b": round(y.capex, 2),
            "fcff_b": round(y.fcff, 2),
            "pv_fcff_b": round(y.pv_fcff, 2),
        }
        for y, lbl in zip(res.schedule, fiscal_labels)
    ]
    tv_pct = (res.pv_terminal / res.ev_unlevered * 100.0) if res.ev_unlevered > 0 else 0.0
    return {
        "regime": regime,
        "years": years,
        "pv_explicit_b": round(res.pv_explicit, 2),
        "pv_terminal_b": round(res.pv_terminal, 2),
        "ev_unlevered_b": round(res.ev_unlevered, 2),
        "tv_pct_of_ev": round(tv_pct, 1),
        "ev_aip_leg_b": round(res.ev_aip_leg, 2) if res.ev_aip_leg is not None else round(0.45 * res.ev_unlevered, 2),
        "pvgo_ist_leg_b": round(res.pvgo_ist_leg, 2) if res.pvgo_ist_leg is not None else round(0.55 * res.ev_unlevered, 2),
        "r_term_pct": round(fc.terminal_discount_rate * 100.0, 2),
    }


def _build_forecast(cfg: Dict[str, Any], *, tax_rate: float, r_aip: float, r_growth: float) -> OperatingForecast:
    r_shift = float(cfg.get("rate_shift", 0.0))
    return OperatingForecast(
        base_revenue=float(cfg["base_revenue"]),
        revenue_growth=tuple(float(x) for x in cfg["revenue_growth"]),
        ebit_margin=tuple(float(x) for x in cfg["ebit_margin"]),
        tax_rate=tax_rate,
        da_pct_rev=tuple(float(x) for x in cfg["da_pct_rev"]),
        capex_pct_rev=tuple(float(x) for x in cfg["capex_pct_rev"]),
        delta_nwc_pct_rev=tuple(float(x) for x in cfg["delta_nwc_pct_rev"]),
        r_aip=r_aip + r_shift,
        r_growth=r_growth + r_shift,
        growth_share_of_tv=float(cfg.get("growth_share_of_tv", 0.35)),
        g_inf=float(cfg["g_inf"]),
        roic_inf=float(cfg["roic_inf"]),
    )


def run_study_from_config(
    config: Dict[str, Any],
    *,
    out_dir: Optional[str | Path] = None,
    forbid: Sequence[str] = (),
) -> Dict[str, Any]:
    """Execute the complete Apollo DCF + structural bridge + report + HTML exhibition pipeline."""
    meta = config["metadata"]
    mkt = config["market"]
    bs = config["balance_sheet"]
    kp_cfg = config.get("kp_rates", {})
    regimes_cfg = config["regimes"]
    fiscal_labels = list(config["fiscal_labels"])

    rf_matched = float(bs["rf_matched"])
    rf_5y = float(bs["rf_5y"])
    rf_10y = float(bs["rf_10y"])
    debt_par_b = float(bs["debt_par_b"])
    cash_b = float(bs["cash_b"])
    coupon_rate = float(bs["coupon_rate"])
    w_mat = float(bs["w_mat"])
    delta_firm = float(bs["delta_firm"])
    tax_rate = float(bs["tax_rate"])
    sigma_v = float(mkt["sigma_v"])
    close_px = float(mkt["close_price_ps"])
    ah_px = mkt.get("after_hours_price_ps")
    shares_basic_b = float(mkt["shares_basic_b"])
    shares_dil_b = float(mkt.get("shares_diluted_b", shares_basic_b))

    kp = TwoFactorRates(
        rf=rf_10y,
        gamma_x=float(kp_cfg.get("gamma_x", 0.060)),
        gamma_z=float(kp_cfg.get("gamma_z", -0.025)),
        beta_x_aip=float(kp_cfg.get("beta_x_aip", 1.1)),
        beta_x_growth=float(kp_cfg.get("beta_x_growth", 1.3)),
        beta_z_growth=float(kp_cfg.get("beta_z_growth", 1.2)),
    )

    fc_map: Dict[str, OperatingForecast] = {}
    dcf_map: Dict[str, Any] = {}
    st_map: Dict[str, Dict[str, Any]] = {}
    anchors_raw: Dict[str, Dict[str, Any]] = {}

    for key in ("lower", "base", "upper"):
        rc = regimes_cfg[key]
        fc = _build_forecast(rc, tax_rate=tax_rate, r_aip=kp.r_aip, r_growth=kp.r_growth)
        dcf_res = run_dcf(fc)
        sig_k = max(0.05, sigma_v + float(rc.get("sigma_shift", 0.0)))
        st = solve_structural_at_V(
            V_b=dcf_res.ev_unlevered,
            sigma_v=sig_k,
            debt_par_b=debt_par_b,
            coupon_rate=coupon_rate,
            w_mat=w_mat,
            rf=rf_matched,
            rf_5y=rf_5y,
            delta_firm=delta_firm,
            tax_rate=tax_rate,
            macro_regime=str(rc.get("macro_regime", "expansion")),
        )
        eq_b = max(0.0, dcf_res.ev_unlevered + st["tb_lt_b"] - st["bc_lt_b"] + cash_b - st["lt_debt_val_b"])
        fc_map[key] = fc
        dcf_map[key] = dcf_res
        st_map[key] = st
        anchors_raw[key] = {
            "label": str(rc["label"]),
            "ev_unlevered_b": round(dcf_res.ev_unlevered, 2),
            "equity_b": round(eq_b, 2),
            "equity_ps_diluted": round(eq_b / shares_dil_b, 2),
            "model_spread_bps": round(st["total_model_spread_bps"], 2),
            "dh21_spread_bps": round(st["dh_spread_bps"], 2),
        }

    # Optional 2-tier SPV / unsecured subordination analysis at Base EV
    sub_res: Optional[Dict[str, Any]] = None
    if isinstance(config.get("subordination"), dict):
        scfg = config["subordination"]
        sub_res = solve_two_tier_subordination(
            V_b=dcf_map["base"].ev_unlevered,
            sigma_v=sigma_v,
            senior_debt_b=float(scfg["senior_debt_b"]),
            junior_debt_b=float(scfg["junior_debt_b"]),
            senior_coupon=float(scfg["senior_coupon"]),
            junior_coupon=float(scfg["junior_coupon"]),
            w_mat_senior=float(scfg["w_mat_senior"]),
            w_mat_junior=float(scfg["w_mat_junior"]),
            rf=rf_matched,
            delta_firm=delta_firm,
            tax_rate=tax_rate,
            apr_violation_share=float(scfg.get("apr_violation_share", 0.0)),
        )

    # Stress matrix
    specs: List[StressScenarioSpec] = [
        StressScenarioSpec(
            regimes_cfg[k]["label"],
            f"Regime {k}",
            ev_b=dcf_map[k].ev_unlevered,
            sigma_v=max(0.05, sigma_v + float(regimes_cfg[k].get("sigma_shift", 0.0))),
            debt_b=debt_par_b,
            rf=rf_matched,
            rf_5y=rf_5y,
            macro_regime=str(regimes_cfg[k].get("macro_regime", "expansion")),
        )
        for k in ("base", "upper", "lower")
    ]
    for sh in config.get("extra_stresses", []):
        specs.append(
            StressScenarioSpec(
                str(sh["scenario"]),
                str(sh["primitive_shock"]),
                ev_b=dcf_map["base"].ev_unlevered * float(sh.get("ev_mult", 1.0)),
                sigma_v=max(0.05, sigma_v + float(sh.get("sigma_shift", 0.0))),
                debt_b=float(sh.get("debt_b", debt_par_b)),
                rf=rf_matched + float(sh.get("rf_shift", 0.0)),
                rf_5y=rf_5y + float(sh.get("rf_shift", 0.0)),
                macro_regime=str(sh.get("macro_regime", "stress")),
            )
        )
    stress_matrix = run_primitive_stress_matrix(
        specs,
        coupon_rate=coupon_rate,
        w_mat=w_mat,
        delta_firm=delta_firm,
        tax_rate=tax_rate,
        cash_b=cash_b,
        shares_diluted_b=shares_dil_b,
    )
    if isinstance(config.get("broad_obligations"), dict):
        bo = config["broad_obligations"]
        stress_matrix.append(
            compute_broad_obligations_stress(
                scenario_name=str(bo.get("scenario_name", "broad_obligations_counterfactual")),
                base_ev_b=dcf_map["base"].ev_unlevered,
                base_sigma_v=sigma_v,
                on_bs_debt_b=debt_par_b,
                quasi_debt_obligations_b=float(bo["quasi_debt_b"]),
                coupon_rate=float(bo.get("coupon_rate", coupon_rate)),
                w_mat=float(bo.get("w_mat", w_mat)),
                rf=rf_matched,
                rf_5y=rf_5y,
                delta_firm=delta_firm,
                tax_rate=tax_rate,
                cash_b=cash_b,
                shares_diluted_b=shares_dil_b,
            )
        )

    # Monte Carlo & Sensitivity Grid
    mc_stats = monte_carlo_ev(fc_map["base"], n_sims=int(config.get("mc_sims", 500)), seed=42)
    roic_vals = [float(x) for x in config.get("roic_grid", [0.12, 0.16, 0.20, 0.24])]
    g_vals = [float(x) for x in config.get("g_grid", [0.025, 0.035, 0.045])]
    ev_mat = sensitivity_grid(fc_map["base"], roic_values=roic_vals, g_values=g_vals)
    bridge_adj_b = anchors_raw["base"]["equity_b"] - dcf_map["base"].ev_unlevered
    sens_grid = build_sensitivity_equity_grid(
        roic_inf_values=roic_vals,
        g_inf_values=g_vals,
        ev_grid_b=ev_mat,
        r_term_pct=round(fc_map["base"].terminal_discount_rate * 100.0, 2),
        bridge_adj_b=bridge_adj_b,
        shares_diluted_b=shares_dil_b,
    )

    # Credit ladder (auto-sorted descending for V10)
    credit_rows = list(config.get("credit_ladder_rows", []))
    credit_rows.append(
        {"label": "Base Consolidated Model (LT96+CK09+Macro)", "spread_bps": anchors_raw["base"]["model_spread_bps"], "category": "model", "source": "Apollo View B", "as_of": meta["as_of"][:10]}
    )
    if sub_res is not None and not sub_res["in_default"]:
        credit_rows.append(
            {"label": "2-Tier Junior Unsecured Model (APR)", "spread_bps": sub_res["junior_spread_bps"], "category": "model", "source": "Apollo HM12+LT96", "as_of": meta["as_of"][:10]}
        )
        credit_rows.append(
            {"label": "2-Tier Senior SPV Model (APR)", "spread_bps": sub_res["senior_spread_bps"], "category": "model", "source": "Apollo HM12+LT96", "as_of": meta["as_of"][:10]}
        )
    credit_rows.sort(key=lambda r: -float(r["spread_bps"]))

    payload = build_analysis_report_payload(
        metadata=meta,
        primitive=config["primitive"],
        market_puzzle=str(config["market_puzzle"]),
        close_price_ps=close_px,
        after_hours_price_ps=ah_px,
        shares_basic_b=shares_basic_b,
        shares_diluted_b=shares_dil_b,
        anchors_raw=anchors_raw,
        mc_ev_b={"p10": round(mc_stats["p10"], 2), "p50": round(mc_stats["p50"], 2), "p90": round(mc_stats["p90"], 2)},
        base_bridge_components={
            "tb_base_b": round(st_map["base"]["tb_lt_b"], 3),
            "bc_base_b": round(st_map["base"]["bc_lt_b"], 3),
            "cash_b": cash_b,
            "debt_lt_base_b": round(st_map["base"]["lt_debt_val_b"], 3),
        },
        stress_matrix=stress_matrix,
        credit_ladder_rows=credit_rows,
        live_primary_spread_bps=float(mkt["live_primary_spread_bps"]),
        signposts=config["signposts"],
        trajectories={
            "base": _trajectory_from_dcf("base", dcf_map["base"], fc_map["base"], fiscal_labels),
            "upper": _trajectory_from_dcf("upper", dcf_map["upper"], fc_map["upper"], fiscal_labels),
        },
        comparison_rows=config.get("comparison_rows", []),
        sensitivity_grid_data=sens_grid,
        limitations_details=config["limitations"],
        view_a_mle=config.get(
            "view_a_mle",
            {"v0_mle_b": round(dcf_map["base"].ev_unlevered, 2), "sigma_v_mle": sigma_v, "sigma_bounds": [0.04, 3.0], "hit_bound": False, "mle_window_days": 252},
        ),
    )

    # Optional state-contingent dilution overhang block
    dilution_res: Optional[Dict[str, Any]] = None
    antidil = float(mkt.get("antidilutive_shares_b", 0.0))
    if antidil > 0.0:
        dilution_res = compute_dilution_adjusted_anchors(
            payload["executive"]["belief_space"]["anchors"],
            shares_basic_b=shares_basic_b,
            antidilutive_shares_b=antidil,
            close_price_ps=close_px,
        )

    md_report = render_report_markdown(payload)
    exh_packet = payload_to_exhibition_packet(
        payload,
        historical=config.get("historical"),
        segments=config.get("segments"),
        balance_items=config.get("balance_items"),
        editorial_overrides=config.get("editorial_overrides"),
        i18n_overrides=config.get("i18n"),
    )
    exh_html = build_exhibition_html(exh_packet)
    exh_ok, exh_checks = verify_exhibition_html(exh_html, forbid=forbid, require_node=False)

    if out_dir is not None:
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)
        slug = meta["ticker"].lower()
        (od / f"{slug}_payload.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        (od / f"{slug}_report.md").write_text(md_report, encoding="utf-8")
        (od / f"{slug}_exhibition_packet.json").write_text(json.dumps(exh_packet, indent=2), encoding="utf-8")
        (od / f"{slug}_exhibition.html").write_text(exh_html, encoding="utf-8")

    return {
        "payload": payload,
        "markdown": md_report,
        "exhibition_html": exh_html,
        "exhibition_ok": exh_ok,
        "exhibition_checks": exh_checks,
        "subordination": sub_res,
        "dilution": dilution_res,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a declarative Apollo corporate finance study.")
    parser.add_argument("--config", required=True, help="Path to JSON study config")
    parser.add_argument("--out-dir", required=True, help="Directory to write report, payload, and HTML exhibition")
    parser.add_argument("--forbid", action="append", default=[], help="Carry-over terms forbidden in HTML output")
    args = parser.parse_args(argv)

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    res = run_study_from_config(cfg, out_dir=args.out_dir, forbid=args.forbid)
    val = res["payload"]["audit"]["validation"]
    print(f"Validation V1-V15: {'PASS' if val['passed'] else 'FAIL'} ({sum(1 for c in val['checks'] if c['passed'])}/{len(val['checks'])})")
    print(f"Exhibition HTML:   {'PASS' if res['exhibition_ok'] else 'FAIL'} ({sum(1 for c in res['exhibition_checks'] if c[1])}/{len(res['exhibition_checks'])})")
    return 0 if (val["passed"] and res["exhibition_ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
