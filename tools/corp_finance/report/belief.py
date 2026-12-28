"""Belief-space valuation, implied probability, simplex, and scenario strip (U2-U7).

Implements Section 2.3 of Analysis Report Template v1.0:
  - U2: build_regime_anchors()
  - U3: compute_implied_probability()
  - U4: compute_belief_simplex() (handles both P_mkt >= V_base and V_lower <= P_mkt < V_base)
  - U5: compute_breakeven_mixes()
  - U6: map_mc_ev_to_equity_ps() (supports fixed-bridge for low-leverage firms & optional
        re-solve hook for levered firms)
  - U7: build_scenario_strip()
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Sequence


def build_regime_anchors(
    *,
    upper: Dict[str, Any],
    base: Dict[str, Any],
    lower: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    """U2: Validate and package the three regime anchors (strictly ordered V_lower < V_base < V_upper)."""
    v_lo = float(lower["equity_ps_diluted"])
    v_ba = float(base["equity_ps_diluted"])
    v_hi = float(upper["equity_ps_diluted"])
    if not (v_lo < v_ba < v_hi):
        raise ValueError(
            f"Regime anchors must satisfy V_lower < V_base < V_upper; got {v_lo}, {v_ba}, {v_hi}"
        )
    out: Dict[str, Dict[str, Any]] = {}
    for key, src in (("upper", upper), ("base", base), ("lower", lower)):
        out[key] = {
            "key": key,
            "label": str(src["label"]),
            "ev_unlevered_b": round(float(src["ev_unlevered_b"]), 2),
            "equity_b": round(float(src["equity_b"]), 2),
            "equity_ps_diluted": round(float(src["equity_ps_diluted"]), 2),
            "model_spread_bps": round(float(src["model_spread_bps"]), 2),
            "dh21_spread_bps": round(float(src.get("dh21_spread_bps", 0.0)), 2),
        }
    return out


def compute_implied_probability(
    anchors: Dict[str, Dict[str, Any]],
    *,
    close_price_ps: float,
    after_hours_price_ps: Optional[float] = None,
) -> Dict[str, Any]:
    """U3: Two-regime implied upper-regime probability at close (and optional after-hours)."""
    v_base = float(anchors["base"]["equity_ps_diluted"])
    v_upper = float(anchors["upper"]["equity_ps_diluted"])
    span = v_upper - v_base
    if span <= 0.0:
        raise ValueError("V_upper must exceed V_base.")

    p_close = (close_price_ps - v_base) / span * 100.0
    flags: List[str] = []
    if p_close < 0.0 or p_close > 100.0:
        flags.append("P_IMPLIED_OUTSIDE_TWO_REGIME_RANGE")

    res: Dict[str, Any] = {
        "p_lower_pct": 0,
        "p_implied_upper_pct_close": p_close,
        "flags": flags,
    }
    if after_hours_price_ps is not None:
        p_ah = (after_hours_price_ps - v_base) / span * 100.0
        res["p_implied_upper_pct_after_hours"] = p_ah
        if (p_ah < 0.0 or p_ah > 100.0) and "P_IMPLIED_OUTSIDE_TWO_REGIME_RANGE" not in flags:
            flags.append("P_IMPLIED_OUTSIDE_TWO_REGIME_RANGE")
    return res


def _compute_iso_line(
    anchors: Dict[str, Dict[str, Any]],
    *,
    price_label: str,
    price_ps: float,
) -> Optional[Dict[str, Any]]:
    """Compute a simplex-clipped market-price iso-line for V_lower <= P_mkt <= V_upper."""
    v_lo = float(anchors["lower"]["equity_ps_diluted"])
    v_ba = float(anchors["base"]["equity_ps_diluted"])
    v_hi = float(anchors["upper"]["equity_ps_diluted"])
    if price_ps < v_lo or price_ps > v_hi:
        return None

    # Endpoint on simplex hypotenuse (p_base = 0 => p_upper + p_lower = 100%)
    p_upper_edge = (price_ps - v_lo) / (v_hi - v_lo) * 100.0
    p_lower_edge = 100.0 - p_upper_edge

    if price_ps >= v_ba:
        p_upper_start = (price_ps - v_ba) / (v_hi - v_ba) * 100.0
        start = {"p_upper_pct": p_upper_start, "p_lower_pct": 0.0}
    else:
        # P_mkt in [V_lower, V_base): iso-line enters on p_upper = 0 edge
        p_lower_start = (v_ba - price_ps) / (v_ba - v_lo) * 100.0
        start = {"p_upper_pct": 0.0, "p_lower_pct": p_lower_start}

    return {
        "price_label": price_label,
        "price_ps": round(price_ps, 2),
        "start": start,
        "end": {"p_upper_pct": p_upper_edge, "p_lower_pct": p_lower_edge},
        "clipped_at_simplex_boundary": True,
    }


def compute_belief_simplex(
    anchors: Dict[str, Dict[str, Any]],
    *,
    close_price_ps: float,
    after_hours_price_ps: Optional[float] = None,
    step_pct: int = 10,
) -> Dict[str, Any]:
    """U4: 3-regime probability simplex grids (equity & linear-expectation spread) + iso-lines."""
    if step_pct <= 0 or 100 % step_pct != 0:
        raise ValueError(f"step_pct must divide 100 evenly, got {step_pct}")

    axis = list(range(0, 101, step_pct))
    v_hi = float(anchors["upper"]["equity_ps_diluted"])
    v_ba = float(anchors["base"]["equity_ps_diluted"])
    v_lo = float(anchors["lower"]["equity_ps_diluted"])

    s_hi = float(anchors["upper"]["model_spread_bps"])
    s_ba = float(anchors["base"]["model_spread_bps"])
    s_lo = float(anchors["lower"]["model_spread_bps"])

    eq_grid: List[List[Optional[float]]] = []
    sp_grid: List[List[Optional[float]]] = []
    for p_lo_pct in axis:
        eq_row: List[Optional[float]] = []
        sp_row: List[Optional[float]] = []
        for p_hi_pct in axis:
            if p_hi_pct + p_lo_pct > 100:
                eq_row.append(None)
                sp_row.append(None)
            else:
                w_hi = p_hi_pct / 100.0
                w_lo = p_lo_pct / 100.0
                w_ba = 1.0 - w_hi - w_lo
                eq_row.append(round(w_hi * v_hi + w_ba * v_ba + w_lo * v_lo, 2))
                sp_row.append(round(w_hi * s_hi + w_ba * s_ba + w_lo * s_lo, 2))
        eq_grid.append(eq_row)
        sp_grid.append(sp_row)

    slope = (v_ba - v_lo) / (v_hi - v_ba)
    iso_lines: List[Dict[str, Any]] = []
    iso_close = _compute_iso_line(anchors, price_label="close", price_ps=close_price_ps)
    if iso_close is not None:
        iso_lines.append(iso_close)
    if after_hours_price_ps is not None:
        iso_ah = _compute_iso_line(
            anchors, price_label="after_hours", price_ps=after_hours_price_ps
        )
        if iso_ah is not None:
            iso_lines.append(iso_ah)

    return {
        "grid_step_pct": step_pct,
        "p_upper_axis_pct": axis,
        "p_lower_axis_pct": axis,
        "equity_ps_grid": eq_grid,
        "spread_bps_grid": sp_grid,
        "iso_lines": iso_lines,
        "slope_dp_upper_dp_lower": slope,
        "spread_grid_note": (
            "Linear belief-weighted expectation of regime spreads; credit spreads are "
            "convex in firm value, so this is not a re-priced mixture bond."
        ),
    }


def compute_breakeven_mixes(
    anchors: Dict[str, Dict[str, Any]],
    *,
    prices: Sequence[tuple[str, float]],
    p_lower_grid_pct: Sequence[int] = (0, 10, 20, 30, 40),
) -> List[Dict[str, Any]]:
    """U5: Break-even (p_lower, p_upper, p_base) mixes reproducing each market price."""
    v_hi = float(anchors["upper"]["equity_ps_diluted"])
    v_ba = float(anchors["base"]["equity_ps_diluted"])
    v_lo = float(anchors["lower"]["equity_ps_diluted"])
    slope = (v_ba - v_lo) / (v_hi - v_ba)

    out: List[Dict[str, Any]] = []
    for label, price_ps in prices:
        p_imp = (price_ps - v_ba) / (v_hi - v_ba) * 100.0
        rows: List[Dict[str, float]] = []
        for p_lo in p_lower_grid_pct:
            p_hi = p_imp + slope * p_lo
            p_ba = 100.0 - p_hi - p_lo
            if p_hi >= -1e-9 and p_ba >= -1e-9 and p_hi <= 100.0 + 1e-9:
                rows.append(
                    {
                        "p_lower_pct": float(p_lo),
                        "p_upper_pct": round(max(0.0, p_hi), 2),
                        "p_base_pct": round(max(0.0, p_ba), 2),
                    }
                )
        out.append({"price_label": label, "price_ps": round(price_ps, 2), "rows": rows})
    return out


def map_mc_ev_to_equity_ps(
    mc_ev_b: Dict[str, float],
    *,
    tb_base_b: float,
    bc_base_b: float,
    cash_b: float,
    debt_lt_base_b: float,
    shares_diluted_b: float,
    bcw_drag_b: float = 0.0,
    resolve_fn: Optional[Callable[[float], float]] = None,
) -> Dict[str, float]:
    """U6: Map MC EV percentiles (p10/p50/p90) to equity per diluted share.

    Uses fixed base-anchor bridge adjustment (matching Section 2.3.4 / Micron fixture)
    when ``resolve_fn`` is None; pass ``resolve_fn(ev_b) -> equity_b`` for levered firms
    to preserve limited-liability curvature across EV quantiles.
    """
    adj_b = tb_base_b - bc_base_b - bcw_drag_b + cash_b - debt_lt_base_b
    out: Dict[str, float] = {}
    for key in ("p10", "p50", "p90"):
        ev_q = float(mc_ev_b[key])
        eq_b = resolve_fn(ev_q) if resolve_fn is not None else (ev_q + adj_b)
        out[key] = round(eq_b / shares_diluted_b, 2)
    return out


def build_scenario_strip(
    *,
    anchors: Dict[str, Dict[str, Any]],
    stress_rows: Sequence[Dict[str, Any]],
    mc_ps_diluted: Dict[str, float],
    close_price_ps: float,
    after_hours_price_ps: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """U7: Assemble ascending valuation strip (model rows sorted ascending; market refs tagged)."""
    model_rows: List[Dict[str, Any]] = []
    seen_labels: set[str] = set()

    for key in ("lower", "base", "upper"):
        a = anchors[key]
        lbl = str(a["label"])
        seen_labels.add(lbl)
        model_rows.append(
            {
                "label": lbl,
                "equity_ps_diluted": round(float(a["equity_ps_diluted"]), 2),
                "kind": "model",
            }
        )

    for row in stress_rows:
        if row.get("is_counterfactual", False):
            continue
        lbl = str(row["scenario"])
        if lbl in seen_labels:
            continue
        seen_labels.add(lbl)
        model_rows.append(
            {
                "label": lbl,
                "equity_ps_diluted": round(float(row["ps_lt_diluted"]), 2),
                "kind": "model",
            }
        )

    for q_key, q_label in (("p10", "MC Base P10"), ("p50", "MC Base P50"), ("p90", "MC Base P90")):
        if q_key in mc_ps_diluted:
            model_rows.append(
                {
                    "label": q_label,
                    "equity_ps_diluted": round(float(mc_ps_diluted[q_key]), 2),
                    "kind": "mc_range",
                    "range_low_ps": round(float(mc_ps_diluted["p10"]), 2),
                    "range_mid_ps": round(float(mc_ps_diluted["p50"]), 2),
                    "range_high_ps": round(float(mc_ps_diluted["p90"]), 2),
                }
            )

    model_rows.sort(key=lambda r: r["equity_ps_diluted"])

    market_rows: List[Dict[str, Any]] = [
        {"label": "Market Close", "equity_ps_diluted": round(close_price_ps, 2), "kind": "market"}
    ]
    if after_hours_price_ps is not None:
        market_rows.append(
            {
                "label": "Market After-Hours",
                "equity_ps_diluted": round(after_hours_price_ps, 2),
                "kind": "market",
            }
        )
    market_rows.sort(key=lambda r: r["equity_ps_diluted"])
    return model_rows + market_rows


def compute_dilution_adjusted_anchors(
    anchors: Dict[str, Dict[str, Any]],
    *,
    shares_basic_b: float,
    antidilutive_shares_b: float,
    close_price_ps: float,
    participation_by_regime: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Compute state-contingent dilution-adjusted per-share anchors and implied belief.

    For loss-making growth issuers whose GAAP diluted EPS excludes anti-dilutive
    options, RSUs, and convertibles, applies regime-contingent participation
    (default: ``lower=0.0``, ``base=0.5``, ``upper=1.0``) to show how much
    equity upside is absorbed by the dilution overhang.
    """
    if shares_basic_b <= 0.0:
        raise ValueError("shares_basic_b must be strictly positive.")
    if antidilutive_shares_b < 0.0:
        raise ValueError("antidilutive_shares_b must be non-negative.")

    part = participation_by_regime or {"lower": 0.0, "base": 0.5, "upper": 1.0}
    adj_anchors: Dict[str, Dict[str, Any]] = {}
    haircuts: Dict[str, Dict[str, float]] = {}
    for key in ("lower", "base", "upper"):
        src = anchors[key]
        p_frac = max(0.0, min(1.0, float(part.get(key, 0.0))))
        eff_shares = shares_basic_b + antidilutive_shares_b * p_frac
        eq_b = float(src["equity_b"])
        ps_orig = float(src["equity_ps_diluted"])
        ps_adj = round(eq_b / eff_shares, 2)
        adj_anchors[key] = dict(src, equity_ps_diluted=ps_adj, effective_shares_b=round(eff_shares, 4))
        haircuts[key] = {
            "effective_shares_b": round(eff_shares, 4),
            "haircut_ps": round(ps_adj - ps_orig, 2),
            "haircut_pct": round(((ps_adj / ps_orig) - 1.0) * 100.0, 1) if ps_orig > 0 else 0.0,
        }

    imp_adj = compute_implied_probability(adj_anchors, close_price_ps=close_price_ps)
    return {
        "shares_basic_b": round(shares_basic_b, 4),
        "antidilutive_shares_b": round(antidilutive_shares_b, 4),
        "max_dilution_pct": round((antidilutive_shares_b / shares_basic_b) * 100.0, 1),
        "anchors_diluted": adj_anchors,
        "haircuts": haircuts,
        "implied_upper_pct_diluted": round(float(imp_adj["p_implied_upper_pct_close"]), 2),
    }
