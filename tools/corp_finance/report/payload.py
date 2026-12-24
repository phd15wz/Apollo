"""AnalysisReportPayload v1.0 assembly, credit ladder, signposts, limitations & validation (U8, U11-U15)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence

from .belief import (
    build_regime_anchors,
    build_scenario_strip,
    compute_belief_simplex,
    compute_breakeven_mixes,
    compute_implied_probability,
    map_mc_ev_to_equity_ps,
)

REQUIRED_SIGNPOST_CATEGORIES = frozenset(
    {
        "earnings_margin_durability",
        "demand_prepayment_durability",
        "capital_allocation_liquidity_guardrail",
    }
)

DEFAULT_LENSES: List[Dict[str, Any]] = [
    {
        "lens": "Growth options & investment",
        "mechanism": "Firm value splits into assets in place and growth options; IST shocks price growth options differently.",
        "citations": ["Kogan & Papanikolaou (2014)", "Berk, Green & Naik (1999)"],
    },
    {
        "lens": "Intangibles & economic rents",
        "mechanism": "Capitalizing R&D/SG&A separates unbooked intangible investment from durable market-power rents.",
        "citations": ["Peters & Taylor (2017)", "Crouzet & Eberly (2023)"],
    },
    {
        "lens": "Market-implied asset value",
        "mechanism": "Back out unobserved firm asset value and asset volatility from the equity price path via transformed-data MLE.",
        "citations": ["Ericsson & Reneby (2005)"],
    },
    {
        "lens": "Structural credit spreads & maturity",
        "mechanism": "Diffusion default risk, downward jumps, macro regimes, and maturity-driven bad-state deleveraging.",
        "citations": ["Leland & Toft (1996)", "Chen & Kou (2009)", "Chen (2010)", "Dangl & Zechner (2021)"],
    },
    {
        "lens": "No-commitment leverage",
        "mechanism": "Firms that cannot commit to future leverage issue debt that dilutes existing creditors.",
        "citations": ["DeMarzo & He (2021)"],
    },
    {
        "lens": "Liquidity, credit lines & covenants",
        "mechanism": "Cash is not negative debt when external finance is costly and covenants/collateral freeze credit lines in downturns.",
        "citations": ["Bolton, Chen & Wang (2011)", "Nikolov, Schmid & Steri (2019)"],
    },
]

STANDARD_LIMITATIONS_META: List[tuple[str, str, List[str]]] = [
    ("L1", "Cyclical mean reversion", ["Chen (2010)", "Berk, Green & Naik (1999)"]),
    ("L2", "Cash fungibility & liquidity spreads", ["Bolton, Chen & Wang (2011)", "DeMarzo & He (2021)", "Nikolov, Schmid & Steri (2019)"]),
    ("L3", "Irreversible CapEx & time-to-build", ["Bazdresch, Kahn & Whited (2018)", "Kogan & Papanikolaou (2014)"]),
    ("L4", "State-dependent asset volatility / operating leverage", ["Chen & Kou (2009)", "Chen (2010)"]),
    ("L5", "Quasi-debt obligations", ["Firm SEC filings"]),
]


def compute_credit_ladder(
    rows: Sequence[Dict[str, Any]],
    *,
    live_primary_spread_bps: float,
    baseline_model_spread_bps: float,
    dh21_base_spread_bps: float,
) -> Dict[str, Any]:
    """U8: Sort credit ladder descending by spread_bps and compute live-vs-model gaps."""
    cleaned = [
        {
            "label": str(r["label"]),
            "spread_bps": round(float(r["spread_bps"]), 2),
            "category": str(r["category"]),
            "source": str(r["source"]),
            "as_of": str(r["as_of"]),
        }
        for r in rows
    ]
    cleaned.sort(key=lambda r: r["spread_bps"], reverse=True)
    return {
        "rows": cleaned,
        "sorted": "descending_bps",
        "gaps_bps": {
            "live_vs_baseline_model": round(live_primary_spread_bps - baseline_model_spread_bps, 2),
            "live_vs_dh21": round(live_primary_spread_bps - dh21_base_spread_bps, 2),
        },
    }


def build_sensitivity_equity_grid(
    *,
    roic_inf_values: Sequence[float],
    g_inf_values: Sequence[float],
    ev_grid_b: Sequence[Sequence[Optional[float]]],
    r_term_pct: float,
    bridge_adj_b: float,
    shares_diluted_b: float,
) -> Dict[str, Any]:
    """U11: Convert EV sensitivity grid to equity ($B) and equity per diluted share."""
    cells: List[Dict[str, Any]] = []
    for i, roic in enumerate(roic_inf_values):
        for j, g in enumerate(g_inf_values):
            ev = ev_grid_b[i][j]
            if ev is None:
                continue
            eq = ev + bridge_adj_b
            cells.append(
                {
                    "roic_inf": float(roic),
                    "g_inf": float(g),
                    "ev_b": round(float(ev), 2),
                    "eq_b": round(float(eq), 2),
                    "ps_diluted": round(float(eq / shares_diluted_b), 2),
                }
            )
    return {
        "regime": "base",
        "r_term_pct": round(float(r_term_pct), 2),
        "roic_inf_values": list(roic_inf_values),
        "g_inf_values": list(g_inf_values),
        "cells": cells,
    }


def build_signposts(signposts: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """U12: Validate and normalize 3-4 dated, numeric, sourced falsifiable signposts."""
    if not (3 <= len(signposts) <= 4):
        raise ValueError(f"Expected 3 to 4 signposts, got {len(signposts)}")
    out: List[Dict[str, Any]] = []
    for sp in signposts:
        for req in ("id", "category", "metric", "observation_date", "set_on", "source", "baseline", "upper_trigger", "lower_trigger"):
            if req not in sp:
                raise ValueError(f"Signpost missing required field {req!r}")
        out.append(dict(sp))
    return out


def build_limitations_block(firm_details: Dict[str, str]) -> List[Dict[str, Any]]:
    """U13: Assemble standardized L1-L5 theoretical limitations checklist."""
    out: List[Dict[str, Any]] = []
    for lid, title, citations in STANDARD_LIMITATIONS_META:
        detail = firm_details.get(lid, "").strip()
        if not detail:
            raise ValueError(f"Missing firm-specific detail for limitation {lid}")
        out.append(
            {
                "id": lid,
                "title": title,
                "firm_detail": detail,
                "citations": list(citations),
            }
        )
    return out


def build_analysis_report_payload(
    *,
    metadata: Dict[str, Any],
    primitive: Dict[str, Any],
    market_puzzle: str,
    close_price_ps: float,
    shares_basic_b: float,
    shares_diluted_b: float,
    anchors_raw: Dict[str, Dict[str, Any]],
    mc_ev_b: Dict[str, float],
    base_bridge_components: Dict[str, float],
    stress_matrix: Sequence[Dict[str, Any]],
    credit_ladder_rows: Sequence[Dict[str, Any]],
    live_primary_spread_bps: float,
    signposts: Sequence[Dict[str, Any]],
    trajectories: Dict[str, Dict[str, Any]],
    comparison_rows: Sequence[Dict[str, Any]],
    sensitivity_grid_data: Dict[str, Any],
    limitations_details: Dict[str, str],
    view_a_mle: Dict[str, Any],
    after_hours_price_ps: Optional[float] = None,
    lenses: Optional[Sequence[Dict[str, Any]]] = None,
    bridge_audit_flags: Sequence[str] = (),
    dcf_audit_flags: Sequence[str] = (),
) -> Dict[str, Any]:
    """U14: Assemble full AnalysisReportPayload v1.0 and run V1-V15 validation."""
    anchors = build_regime_anchors(
        upper=anchors_raw["upper"],
        base=anchors_raw["base"],
        lower=anchors_raw["lower"],
    )
    two_reg = compute_implied_probability(
        anchors,
        close_price_ps=close_price_ps,
        after_hours_price_ps=after_hours_price_ps,
    )
    simplex = compute_belief_simplex(
        anchors,
        close_price_ps=close_price_ps,
        after_hours_price_ps=after_hours_price_ps,
    )
    price_pairs = [("close", close_price_ps)]
    if after_hours_price_ps is not None:
        price_pairs.append(("after_hours", after_hours_price_ps))
    breakevens = compute_breakeven_mixes(anchors, prices=price_pairs)

    mc_ps = map_mc_ev_to_equity_ps(
        mc_ev_b,
        tb_base_b=base_bridge_components["tb_base_b"],
        bc_base_b=base_bridge_components["bc_base_b"],
        cash_b=base_bridge_components["cash_b"],
        debt_lt_base_b=base_bridge_components["debt_lt_base_b"],
        shares_diluted_b=shares_diluted_b,
        bcw_drag_b=base_bridge_components.get("bcw_drag_b", 0.0),
    )
    strip = build_scenario_strip(
        anchors=anchors,
        stress_rows=stress_matrix,
        mc_ps_diluted=mc_ps,
        close_price_ps=close_price_ps,
        after_hours_price_ps=after_hours_price_ps,
    )
    base_spread = float(anchors["base"]["model_spread_bps"])
    dh21_base = float(anchors["base"]["dh21_spread_bps"])
    ladder = compute_credit_ladder(
        credit_ladder_rows,
        live_primary_spread_bps=live_primary_spread_bps,
        baseline_model_spread_bps=base_spread,
        dh21_base_spread_bps=dh21_base,
    )

    mcap_b = round(close_price_ps * shares_basic_b, 2)
    all_bridge_flags = list(bridge_audit_flags) + list(two_reg.get("flags", []))
    if view_a_mle.get("hit_bound", False):
        all_bridge_flags.append("MLE_SIGMA_AT_BOUND")

    payload: Dict[str, Any] = {
        "schema_version": "1.0",
        "metadata": dict(metadata),
        "primitive": dict(primitive),
        "executive": {
            "market_puzzle": market_puzzle,
            "kpis": {
                "live_price": {
                    "close_price_ps": round(close_price_ps, 2),
                    **({"after_hours_price_ps": round(after_hours_price_ps, 2)} if after_hours_price_ps is not None else {}),
                    "market_cap_b": mcap_b,
                    "shares_basic_b": shares_basic_b,
                },
                "implied_belief": {
                    "p_implied_upper_pct_close": round(two_reg["p_implied_upper_pct_close"], 2),
                    **(
                        {"p_implied_upper_pct_after_hours": round(two_reg["p_implied_upper_pct_after_hours"], 2)}
                        if "p_implied_upper_pct_after_hours" in two_reg
                        else {}
                    ),
                },
                "model_equity_range_ps": {
                    "lower": anchors["lower"]["equity_ps_diluted"],
                    "base": anchors["base"]["equity_ps_diluted"],
                    "upper": anchors["upper"]["equity_ps_diluted"],
                },
                "credit_gap": {
                    "live_primary_spread_bps": round(live_primary_spread_bps, 2),
                    "baseline_model_spread_bps": round(base_spread, 2),
                    "gap_bps": round(live_primary_spread_bps - base_spread, 2),
                },
            },
            "belief_space": {
                "anchors": anchors,
                "shares_diluted_b": shares_diluted_b,
                "two_regime": {
                    "p_lower_pct": 0,
                    "p_implied_upper_pct_close": two_reg["p_implied_upper_pct_close"],
                    **(
                        {"p_implied_upper_pct_after_hours": two_reg["p_implied_upper_pct_after_hours"]}
                        if "p_implied_upper_pct_after_hours" in two_reg
                        else {}
                    ),
                },
                "simplex": simplex,
                "breakeven_mixes": breakevens,
                "scenario_strip": strip,
            },
            "credit_ladder": ladder,
            "signposts": build_signposts(signposts),
        },
        "deep_dive": {
            "lenses": list(lenses) if lenses is not None else list(DEFAULT_LENSES),
            "trajectories": dict(trajectories),
            "comparison": {
                "rows": list(comparison_rows),
                "share_counts": {
                    "shares_basic_b": shares_basic_b,
                    "shares_diluted_b": shares_diluted_b,
                    "market_cap_basis": "basic",
                    "dcf_per_share_basis": "diluted",
                },
            },
            "sensitivity_grid": sensitivity_grid_data,
            "stress_matrix": list(stress_matrix),
            "limitations": build_limitations_block(limitations_details),
        },
        "audit": {
            "view_a_mle": dict(view_a_mle),
            "bridge_audit_flags": all_bridge_flags,
            "dcf_audit_flags": list(dcf_audit_flags),
            "validation": {"passed": False, "checks": []},
        },
    }
    payload["audit"]["validation"] = validate_report_payload(payload)
    return payload


def validate_report_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """U15: Run validation invariants V1-V15 on an AnalysisReportPayload v1.0."""
    checks: List[Dict[str, Any]] = []

    def _rec(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "passed": bool(ok), **({"detail": detail} if detail else {})})

    exec_layer = payload["executive"]
    bs = exec_layer["belief_space"]
    anchors = bs["anchors"]
    lp = exec_layer["kpis"]["live_price"]
    sh_dil = float(bs["shares_diluted_b"])

    # V1: market_cap_b == close_price_ps * shares_basic_b
    v1_diff = abs(lp["market_cap_b"] - lp["close_price_ps"] * lp["shares_basic_b"])
    _rec("V1", v1_diff <= 0.015, f"diff={v1_diff:.4f}")

    # V2: equity_ps_diluted == equity_b / shares_diluted_b for all anchors
    v2_ok = all(
        abs(a["equity_ps_diluted"] - a["equity_b"] / sh_dil) <= 0.02
        for a in anchors.values()
    )
    _rec("V2", v2_ok)

    # V3: V_lower < V_base < V_upper
    v_lo = float(anchors["lower"]["equity_ps_diluted"])
    v_ba = float(anchors["base"]["equity_ps_diluted"])
    v_hi = float(anchors["upper"]["equity_ps_diluted"])
    _rec("V3", v_lo < v_ba < v_hi)

    # V4: p_implied exact
    p_imp_exp = (lp["close_price_ps"] - v_ba) / (v_hi - v_ba) * 100.0
    v4_diff = abs(bs["two_regime"]["p_implied_upper_pct_close"] - p_imp_exp)
    _rec("V4", v4_diff <= 1e-4, f"diff={v4_diff:.2e}")

    # V5: simplex feasibility mask
    sx = bs["simplex"]
    axis_u = sx["p_upper_axis_pct"]
    axis_l = sx["p_lower_axis_pct"]
    v5_ok = True
    for i, pl in enumerate(axis_l):
        for j, pu in enumerate(axis_u):
            cell = sx["equity_ps_grid"][i][j]
            if pu + pl > 100 and cell is not None:
                v5_ok = False
            if pu + pl <= 100 and cell is None:
                v5_ok = False
    _rec("V5", v5_ok)

    # V6: iso-line endpoint on hypotenuse p_upper + p_lower == 100
    v6_ok = True
    for iso in sx["iso_lines"]:
        end = iso["end"]
        exp_u = (iso["price_ps"] - v_lo) / (v_hi - v_lo) * 100.0
        if abs((end["p_upper_pct"] + end["p_lower_pct"]) - 100.0) > 1e-6:
            v6_ok = False
        if abs(end["p_upper_pct"] - exp_u) > 1e-3:
            v6_ok = False
    _rec("V6", v6_ok)

    # V7: slope == (V_base - V_lower) / (V_upper - V_base)
    exp_slope = (v_ba - v_lo) / (v_hi - v_ba)
    _rec("V7", abs(sx["slope_dp_upper_dp_lower"] - exp_slope) <= 1e-9)

    # V8: break-even rows sum to 100 and reproduce price_ps
    v8_ok = True
    for bm in bs["breakeven_mixes"]:
        target_p = bm["price_ps"]
        for row in bm["rows"]:
            s_prob = row["p_upper_pct"] + row["p_base_pct"] + row["p_lower_pct"]
            p_re = (
                row["p_upper_pct"] * v_hi + row["p_base_pct"] * v_ba + row["p_lower_pct"] * v_lo
            ) / 100.0
            if abs(s_prob - 100.0) > 0.05 or abs(p_re - target_p) > 0.15:
                v8_ok = False
    _rec("V8", v8_ok)

    # V9: scenario_strip model rows non-decreasing by equity_ps_diluted
    m_vals = [r["equity_ps_diluted"] for r in bs["scenario_strip"] if r["kind"] != "market"]
    _rec("V9", all(a <= b for a, b in zip(m_vals, m_vals[1:])))

    # V10: credit_ladder rows non-increasing by spread_bps
    c_vals = [r["spread_bps"] for r in exec_layer["credit_ladder"]["rows"]]
    _rec("V10", all(a >= b for a, b in zip(c_vals, c_vals[1:])))

    # V11: trajectory identities
    v11_ok = True
    for tr in payload["deep_dive"]["trajectories"].values():
        pv_sum = sum(y["pv_fcff_b"] for y in tr["years"])
        if abs(pv_sum - tr["pv_explicit_b"]) > 0.05:
            v11_ok = False
        if abs((tr["pv_explicit_b"] + tr["pv_terminal_b"]) - tr["ev_unlevered_b"]) > 0.05:
            v11_ok = False
        if tr.get("ev_aip_leg_b") is not None and tr.get("pvgo_ist_leg_b") is not None:
            if abs((tr["ev_aip_leg_b"] + tr["pvgo_ist_leg_b"]) - tr["ev_unlevered_b"]) > 0.05:
                v11_ok = False
    _rec("V11", v11_ok)

    # V12: stress matrix spread identities
    v12_ok = True
    for row in payload["deep_dive"]["stress_matrix"]:
        if row["ck_jump_bps"] < -1e-9:
            v12_ok = False
        if abs((row["lt_spread_bps"] + row["ck_jump_bps"]) - row["lt_plus_ck_bps"]) > 0.05:
            v12_ok = False
        if abs((row["lt_plus_ck_bps"] + row["macro_bps"]) - row["total_model_spread_bps"]) > 0.05:
            v12_ok = False
    _rec("V12", v12_ok)

    # V13: hit_bound must be False
    hit_b = bool(payload["audit"]["view_a_mle"].get("hit_bound", False))
    _rec("V13", not hit_b, "MLE_SIGMA_AT_BOUND" if hit_b else "")

    # V14: L1-L5 present; 3-4 signposts covering all 3 categories
    lim_ids = {x["id"] for x in payload["deep_dive"]["limitations"]}
    sp_list = exec_layer["signposts"]
    sp_cats = {s["category"] for s in sp_list}
    v14_ok = (
        lim_ids == {"L1", "L2", "L3", "L4", "L5"}
        and 3 <= len(sp_list) <= 4
        and REQUIRED_SIGNPOST_CATEGORIES.issubset(sp_cats)
    )
    _rec("V14", v14_ok)

    # V15: as_of has timezone offset & scope == research_only
    md = payload["metadata"]
    tz_ok = False
    try:
        dt_parsed = datetime.fromisoformat(str(md["as_of"]))
        tz_ok = dt_parsed.tzinfo is not None and dt_parsed.utcoffset() is not None
    except ValueError:
        tz_ok = False
    _rec("V15", tz_ok and md.get("scope") == "research_only")

    return {"passed": all(c["passed"] for c in checks), "checks": checks}
