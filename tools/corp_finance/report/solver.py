"""Promoted shared structural credit solver (U1, U9, U10).

Provides one canonical, internally consistent LT96 (commitment) + CK09 (jump) +
DH21 (no-commitment) solver at a given unlevered firm value ``V_b`` ($B),
eliminating duplication across per-firm case-study runners.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_paper_module(name: str, rel_path: str):
    if name in sys.modules:
        return sys.modules[name]
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@dataclass(frozen=True)
class StressScenarioSpec:
    """Firm-configurable primitive shock for re-solved stress testing (U10)."""

    scenario: str
    primitive_shock: str
    ev_b: float
    sigma_v: float
    debt_b: float
    rf: float
    rf_5y: Optional[float] = None
    macro_regime: str = "expansion"
    is_counterfactual: bool = False


def solve_structural_at_V(
    *,
    V_b: float,
    sigma_v: float,
    debt_par_b: float,
    coupon_rate: float,
    w_mat: float,
    rf: float,
    rf_5y: float,
    delta_firm: float,
    tax_rate: float,
    bankruptcy_loss: float = 0.20,
    jump_var_share: float = 0.20,
    macro_regime: Optional[str] = "expansion",
    macro_stress_bps: float = 35.0,
    macro_expansion_bps: float = 10.0,
    lt_mod: Any = None,
    ck_mod: Any = None,
    dh_mod: Any = None,
) -> Dict[str, Any]:
    """U1: Consistent LT96 (commitment) + CK09 (jump) + DH21 (no-commitment) solver at V_b."""
    if lt_mod is None:
        lt_mod = _load_paper_module(
            "apollo_lt1996",
            "projects/dynamic-corp-finance/1996-leland-toft-debt-maturity/scripts/leland_toft_1996.py",
        )
    if ck_mod is None:
        ck_mod = _load_paper_module(
            "apollo_ck2009",
            "projects/dynamic-corp-finance/2009-chen-kou-jump-credit-spreads/scripts/chen_kou_2009.py",
        )
    if dh_mod is None:
        dh_mod = _load_paper_module(
            "apollo_dh2021",
            "projects/dynamic-corp-finance/2021-demarzo-he-leverage-dynamics/scripts/demarzo_he_2021.py",
        )

    recovery_frac = 1.0 - bankruptcy_loss
    C_b = coupon_rate * debt_par_b
    lt_p = lt_mod.LTParams(
        r=rf,
        delta=delta_firm,
        sigma=sigma_v,
        alpha=bankruptcy_loss,
        tau=tax_rate,
        tax_cutoff=False,
    )
    vb_lt = lt_mod.endogenous_vb(C_b, debt_par_b, w_mat, lt_p)
    if V_b <= vb_lt:
        d_lt_val = recovery_frac * V_b
        v_lt_val = d_lt_val
        lt_port_spread_bps = float("nan")
        tb_lt_b = 0.0
        bc_lt_b = bankruptcy_loss * V_b
    else:
        d_lt_val = lt_mod.total_debt_value(V_b, vb_lt, C_b, debt_par_b, w_mat, lt_p)
        v_lt_val = lt_mod.firm_value(V_b, vb_lt, C_b, lt_p)
        y_lt = lt_mod.total_debt_yield(d_lt_val, C_b, debt_par_b, w_mat, rf)
        lt_port_spread_bps = (y_lt - rf) * 1e4
        x_ratio = vb_lt / V_b
        tb_lt_b = (tax_rate * C_b / rf) * (1.0 - (x_ratio ** lt_p.x))
        bc_lt_b = bankruptcy_loss * vb_lt * (x_ratio ** lt_p.x)

    # CK09: coupon rho = coupon_rate, calibrated jump_var_share of sigma_v^2
    pu, eta_u, eta_d = 0.20, 8.0, 3.0
    unit_jump_var = pu * 2.0 / (eta_u ** 2) + (1.0 - pu) * 2.0 / (eta_d ** 2)
    target_jump_var = jump_var_share * (sigma_v ** 2)
    lam_j = target_jump_var / unit_jump_var if jump_var_share > 0.0 else 0.0
    sig_diff = math.sqrt(max(0.05 ** 2, sigma_v ** 2 - target_jump_var))

    ck_diff_p = ck_mod.CKParams(
        sigma=sigma_v,
        kappa=tax_rate,
        r=rf_5y,
        alpha=recovery_frac,
        rho=coupon_rate,
        delta=delta_firm,
        V0=V_b,
        m=1.0 / w_mat,
        eta_u=eta_u,
        eta_d=eta_d,
        p_u=0.5,
        lam=0.0,
    )
    ck_jump_p = ck_mod.CKParams(
        sigma=sig_diff,
        kappa=tax_rate,
        r=rf_5y,
        alpha=recovery_frac,
        rho=coupon_rate,
        delta=delta_firm,
        V0=V_b,
        m=1.0 / w_mat,
        eta_u=eta_u,
        eta_d=eta_d,
        p_u=pu,
        lam=lam_j,
    )
    ck_diff = ck_mod.ChenKou2009Model(ck_diff_p)
    ck_jump = ck_mod.ChenKou2009Model(ck_jump_p)
    vb_ck_d = ck_diff.optimal_vb(debt_par_b)
    vb_ck_j = ck_jump.optimal_vb(debt_par_b)
    jump_floor_bound = False
    if V_b <= max(vb_ck_d, vb_ck_j):
        jump_wedge_bps = 0.0
        jump_floor_bound = True
    else:
        sp_ck_diff_bps = ck_diff.credit_spread(V_b, vb_ck_d, debt_par_b, 5.0) * 1e4
        sp_ck_jump_bps = ck_jump.credit_spread(V_b, vb_ck_j, debt_par_b, 5.0) * 1e4
        raw_wedge = sp_ck_jump_bps - sp_ck_diff_bps
        if raw_wedge < 0.0:
            jump_wedge_bps = 0.0
            jump_floor_bound = True
        else:
            jump_wedge_bps = raw_wedge

    # DH21 no-commitment equilibrium: alpha=0.0 (equity), beta=recovery_frac (debt)
    dh_p = dh_mod.ModelParams(
        r=rf,
        mu=max(0.01, rf - delta_firm),
        sigma=sigma_v,
        pi_bar=tax_rate,
        xi=1.0 / w_mat,
        c=coupon_rate,
        alpha=0.0,
        beta=recovery_frac,
    )
    dh_m = dh_mod.DeMarzoHe2021Model(dh_p)
    y_val = dh_m.y_from_debt_to_unlevered(debt_par_b / V_b)
    dh_spread_bps = dh_m.credit_spread(y_val) * 1e4
    y_grid, bc_grid, _ = dh_m.solve_expected_bankruptcy_cost()
    bc_frac = dh_m.eval_bc(y_val, y_grid, bc_grid)
    dh_bc_b = bankruptcy_loss * bc_frac * V_b
    dh_firm_val_b = dh_m.tev_over_unlevered(y_val) * V_b
    dh_debt_val_b = dh_m.debt_price(y_val) * debt_par_b
    dh_eq_val_b = max(0.0, dh_firm_val_b - dh_debt_val_b)

    macro_bps = macro_stress_bps if macro_regime == "stress" else macro_expansion_bps
    lt_plus_ck = lt_port_spread_bps + jump_wedge_bps
    total_model_spread = lt_plus_ck + macro_bps

    return {
        "V_b": V_b,
        "sigma_v": sigma_v,
        "debt_b": debt_par_b,
        "vb_lt_b": vb_lt,
        "lt_debt_val_b": d_lt_val,
        "lt_firm_val_b": v_lt_val,
        "lt_spread_bps": lt_port_spread_bps,
        "tb_lt_b": tb_lt_b,
        "bc_lt_b": bc_lt_b,
        "ck_jump_bps": jump_wedge_bps,
        "ck_jump_floor_bound": jump_floor_bound,
        "lt_plus_ck_bps": lt_plus_ck,
        "dh_spread_bps": dh_spread_bps,
        "dh_bc_b": dh_bc_b,
        "dh_firm_val_b": dh_firm_val_b,
        "dh_debt_val_b": dh_debt_val_b,
        "dh_eq_val_b": dh_eq_val_b,
        "macro_bps": macro_bps,
        "total_model_spread_bps": total_model_spread,
    }


def _to_stress_row(
    spec: StressScenarioSpec,
    st: Dict[str, Any],
    *,
    cash_b: float,
    shares_diluted_b: float,
    bcw_drag_b: float = 0.0,
) -> Dict[str, Any]:
    eq_lt_b = max(
        0.0,
        spec.ev_b + st["tb_lt_b"] - st["bc_lt_b"] - bcw_drag_b + cash_b - st["lt_debt_val_b"],
    )
    eq_dh_b = max(0.0, st["dh_eq_val_b"] + cash_b - bcw_drag_b)
    return {
        "scenario": spec.scenario,
        "primitive_shock": spec.primitive_shock,
        "ev_b": round(spec.ev_b, 2),
        "sigma_v": round(spec.sigma_v, 4),
        "debt_b": round(spec.debt_b, 2),
        "vb_lt_b": round(st["vb_lt_b"], 2),
        "eq_lt_b": round(eq_lt_b, 2),
        "ps_lt_diluted": round(eq_lt_b / shares_diluted_b, 2),
        "eq_dh_b": round(eq_dh_b, 2),
        "ps_dh_diluted": round(eq_dh_b / shares_diluted_b, 2),
        "lt_spread_bps": round(st["lt_spread_bps"], 2),
        "ck_jump_bps": round(st["ck_jump_bps"], 2),
        "lt_plus_ck_bps": round(st["lt_plus_ck_bps"], 2),
        "dh_spread_bps": round(st["dh_spread_bps"], 2),
        "macro_bps": round(st["macro_bps"], 2),
        "total_model_spread_bps": round(st["total_model_spread_bps"], 2),
        "is_counterfactual": spec.is_counterfactual,
    }


def compute_broad_obligations_stress(
    *,
    scenario_name: str,
    base_ev_b: float,
    base_sigma_v: float,
    on_bs_debt_b: float,
    quasi_debt_obligations_b: float,
    coupon_rate: float,
    w_mat: float,
    rf: float,
    rf_5y: float,
    delta_firm: float,
    tax_rate: float,
    cash_b: float,
    shares_diluted_b: float,
    bcw_drag_b: float = 0.0,
) -> Dict[str, Any]:
    """U9: Re-solve structural stack with debt = on-BS debt + quasi-debt obligations."""
    broad_debt = on_bs_debt_b + quasi_debt_obligations_b
    spec = StressScenarioSpec(
        scenario=scenario_name,
        primitive_shock=f"Debt basis expanded from ${on_bs_debt_b:.2f}B to ${broad_debt:.2f}B (+${quasi_debt_obligations_b:.2f}B quasi-debt)",
        ev_b=base_ev_b,
        sigma_v=base_sigma_v,
        debt_b=broad_debt,
        rf=rf,
        rf_5y=rf_5y,
        macro_regime="expansion",
        is_counterfactual=True,
    )
    st = solve_structural_at_V(
        V_b=spec.ev_b,
        sigma_v=spec.sigma_v,
        debt_par_b=spec.debt_b,
        coupon_rate=coupon_rate,
        w_mat=w_mat,
        rf=spec.rf,
        rf_5y=rf_5y,
        delta_firm=delta_firm,
        tax_rate=tax_rate,
        macro_regime=spec.macro_regime,
    )
    return _to_stress_row(
        spec, st, cash_b=cash_b, shares_diluted_b=shares_diluted_b, bcw_drag_b=bcw_drag_b
    )


def run_primitive_stress_matrix(
    specs: Sequence[StressScenarioSpec],
    *,
    coupon_rate: float,
    w_mat: float,
    delta_firm: float,
    tax_rate: float,
    cash_b: float,
    shares_diluted_b: float,
    bcw_drag_b: float = 0.0,
) -> List[Dict[str, Any]]:
    """U10: Re-solve every scenario in ``specs`` from primitives."""
    rows: List[Dict[str, Any]] = []
    for spec in specs:
        st = solve_structural_at_V(
            V_b=spec.ev_b,
            sigma_v=spec.sigma_v,
            debt_par_b=spec.debt_b,
            coupon_rate=coupon_rate,
            w_mat=w_mat,
            rf=spec.rf,
            rf_5y=spec.rf_5y if spec.rf_5y is not None else spec.rf,
            delta_firm=delta_firm,
            tax_rate=tax_rate,
            macro_regime=spec.macro_regime,
        )
        rows.append(
            _to_stress_row(
                spec,
                st,
                cash_b=cash_b,
                shares_diluted_b=shares_diluted_b,
                bcw_drag_b=bcw_drag_b,
            )
        )
    return rows


def solve_two_tier_subordination(
    *,
    V_b: float,
    sigma_v: float,
    senior_debt_b: float,
    junior_debt_b: float,
    senior_coupon: float,
    junior_coupon: float,
    w_mat_senior: float,
    w_mat_junior: float,
    rf: float,
    delta_firm: float,
    tax_rate: float,
    bankruptcy_loss: float = 0.20,
    apr_violation_share: float = 0.0,
    lt_mod: Any = None,
) -> Dict[str, Any]:
    """2-tier Hackbarth & Mauer (2012) absolute-priority subordination pricer on LT96 barrier.

    Splits consolidated default recovery ``(1 - bankruptcy_loss) * V_B`` across a
    senior/SPV tranche (paid first under APR) and a junior/parent-unsecured tranche
    (paid residual), preserving exact LT96 value additivity when maturities match.
    """
    if senior_debt_b <= 0.0 or junior_debt_b <= 0.0:
        raise ValueError("Both senior_debt_b and junior_debt_b must be strictly positive.")
    if not (0.0 <= apr_violation_share < 1.0):
        raise ValueError("apr_violation_share must be in [0, 1).")

    if lt_mod is None:
        lt_mod = _load_paper_module(
            "apollo_lt1996",
            "projects/dynamic-corp-finance/1996-leland-toft-debt-maturity/scripts/leland_toft_1996.py",
        )

    total_debt_b = senior_debt_b + junior_debt_b
    C_sen = senior_coupon * senior_debt_b
    C_jun = junior_coupon * junior_debt_b
    C_tot = C_sen + C_jun
    w_mat_tot = (senior_debt_b * w_mat_senior + junior_debt_b * w_mat_junior) / total_debt_b

    lt_cons = lt_mod.LTParams(
        r=rf,
        delta=delta_firm,
        sigma=sigma_v,
        alpha=bankruptcy_loss,
        tau=tax_rate,
        tax_cutoff=False,
    )
    vb_lt = lt_mod.endogenous_vb(C_tot, total_debt_b, w_mat_tot, lt_cons)
    total_recovery_b = (1.0 - bankruptcy_loss) * vb_lt

    # Strict APR waterfall with optional Chapter 11 deviation to junior creditors
    r_sen_apr = min(senior_debt_b, total_recovery_b)
    r_jun_apr = max(0.0, total_recovery_b - r_sen_apr)
    transfer = apr_violation_share * r_sen_apr
    r_sen_b = max(0.0, r_sen_apr - transfer)
    r_jun_b = min(junior_debt_b, r_jun_apr + transfer)

    if V_b <= vb_lt:
        return {
            "V_b": round(V_b, 2),
            "vb_lt_b": round(vb_lt, 2),
            "in_default": True,
            "consolidated_debt_val_b": round((1.0 - bankruptcy_loss) * V_b, 3),
            "senior_debt_val_b": round(min(senior_debt_b, (1.0 - bankruptcy_loss) * V_b), 3),
            "junior_debt_val_b": round(max(0.0, (1.0 - bankruptcy_loss) * V_b - senior_debt_b), 3),
            "consolidated_spread_bps": float("nan"),
            "senior_spread_bps": float("nan"),
            "junior_spread_bps": float("nan"),
            "subordination_wedge_bps": float("nan"),
            "senior_recovery_pct": round(r_sen_b / senior_debt_b * 100.0, 1),
            "junior_recovery_pct": round(r_jun_b / junior_debt_b * 100.0, 1),
        }

    # Exact LT96 recovery scaling: (1 - alpha_k) * vb_lt == r_k_b
    lt_sen = lt_mod.LTParams(
        r=rf,
        delta=delta_firm,
        sigma=sigma_v,
        alpha=1.0 - (r_sen_b / vb_lt),
        tau=tax_rate,
        tax_cutoff=False,
    )
    lt_jun = lt_mod.LTParams(
        r=rf,
        delta=delta_firm,
        sigma=sigma_v,
        alpha=1.0 - (r_jun_b / vb_lt),
        tau=tax_rate,
        tax_cutoff=False,
    )

    d_cons = lt_mod.total_debt_value(V_b, vb_lt, C_tot, total_debt_b, w_mat_tot, lt_cons)
    d_sen = lt_mod.total_debt_value(V_b, vb_lt, C_sen, senior_debt_b, w_mat_senior, lt_sen)
    d_jun = lt_mod.total_debt_value(V_b, vb_lt, C_jun, junior_debt_b, w_mat_junior, lt_jun)

    y_cons = lt_mod.total_debt_yield(d_cons, C_tot, total_debt_b, w_mat_tot, rf)
    y_sen = lt_mod.total_debt_yield(d_sen, C_sen, senior_debt_b, w_mat_senior, rf)
    y_jun = lt_mod.total_debt_yield(d_jun, C_jun, junior_debt_b, w_mat_junior, rf)

    sp_cons = (y_cons - rf) * 1e4
    sp_sen = (y_sen - rf) * 1e4
    sp_jun = (y_jun - rf) * 1e4

    return {
        "V_b": round(V_b, 2),
        "vb_lt_b": round(vb_lt, 2),
        "in_default": False,
        "consolidated_debt_val_b": round(d_cons, 3),
        "senior_debt_val_b": round(d_sen, 3),
        "junior_debt_val_b": round(d_jun, 3),
        "consolidated_spread_bps": round(sp_cons, 2),
        "senior_spread_bps": round(sp_sen, 2),
        "junior_spread_bps": round(sp_jun, 2),
        "subordination_wedge_bps": round(sp_jun - sp_cons, 2),
        "senior_recovery_pct": round(r_sen_b / senior_debt_b * 100.0, 1),
        "junior_recovery_pct": round(r_jun_b / junior_debt_b * 100.0, 1),
    }
