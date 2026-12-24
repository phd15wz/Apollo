"""Structural APV & Credit-Spread Bridge connecting FirmProfile, DCF, and 16 Papers.

Strict anti-double-counting accounting identities:
  1. Growth Options: Unlevered firm value ``V_U`` comes from ``DcfResult.ev_unlevered``
     (which already partitions ``AiP + PVGO_IST`` when ``aip_nopat_steady`` is set).
     Never add a separate growth option value on top of a full-plan DCF.
  2. Default & Credit Risk: Total levered firm value is
       ``v_APV = V_U + pv_tax_shields - deadweight_distress - dilution_cost_dh21
                  - financing_friction_bcw11 - agency_haircut_nw14``
     Equity value is ``E_APV = v_APV + cash - debt_market_value`` (where
     ``debt_market_value = debt_par - expected_default_transfer``, or observed bond/SPV
     market value). Never subtract total credit-spread loss AND ``debt_market_value``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional

from tools.firm_profile.schema import FirmProfile
from tools.fred_credit.analytics import interpolate_yield

from .dcf_engine import DcfResult


@dataclass(frozen=True)
class StructuralInputs:
    """Distilled structural-model outputs feeding the APV & credit-spread bridge."""

    # --- Market-price calibration (Ericsson & Reneby 2005) ---
    v0_mle: Optional[float] = None             # Market-implied total asset value
    sigma_v_mle: Optional[float] = None        # Market-implied asset volatility

    # --- Deadweight friction & tax-shield PV adjustments (USD) ---
    pv_tax_shields: float = 0.0                # LT96 / GJL01 / Chen10 net tax-shield PV
    deadweight_distress: float = 0.0           # Bankruptcy / liquidation deadweight BC(V)
    dilution_cost_dh21: float = 0.0            # DeMarzo & He (2021) no-commitment dilution drag
    financing_friction_bcw11: float = 0.0      # Bolton, Chen & Wang (2011) external-finance drag
    agency_haircut_nw14: float = 0.0           # Nikolov & Whited (2014) tunneling/agency drag

    # --- Credit-spread attribution components (basis points) ---
    diffusion_spread_bps: float = 0.0          # Leland & Toft (1996) continuous diffusion spread
    jump_spread_bps: float = 0.0               # Chen & Kou (2009) downward jump spread
    dilution_spread_bps: float = 0.0           # DeMarzo & He (2021) issuance-dilution wedge
    macro_regime_spread_bps: float = 0.0       # Chen (2010) / fallen-angel regime premium
    spv_subordination_wedge_bps: float = 0.0   # Hackbarth & Mauer (2012) priority / GPU decay wedge

    # --- Debt market-value adjustment ---
    debt_market_value_override: Optional[float] = None
    expected_default_transfer: float = 0.0     # Par minus D_market (if D_market not overridden)


@dataclass(frozen=True)
class ApvBridgeResult:
    ticker: str
    as_of: str
    overall_grade: str
    ev_unlevered_dcf: float
    ev_aip_leg: Optional[float]
    pvgo_ist_leg: Optional[float]
    pv_tax_shields: float
    total_deadweight_frictions: float
    levered_firm_value_apv: float
    cash_usd: float
    debt_par_plus_leases_usd: float
    debt_market_value_usd: float
    equity_value_apv: float
    equity_per_share_apv: Optional[float]
    market_cap_usd: Optional[float]
    apv_vs_market_gap_pct: Optional[float]
    v0_mle: Optional[float]
    mle_minus_dcf_ev: Optional[float]
    rf_matched_maturity: Optional[float]
    model_total_spread_bps: float
    spread_attribution_bps: Dict[str, float]
    static_wacc_equity_overstatement: Optional[float]
    staleness_warnings: List[str] = field(default_factory=list)
    audit_flags: List[str] = field(default_factory=list)


def _resolve_rf(profile: FirmProfile) -> Optional[float]:
    curve_raw = profile.macro.treasury_curve
    if not curve_raw:
        return None
    curve = {float(k): float(v) for k, v in curve_raw.items()}
    mat = profile.weighted_avg_debt_maturity() or 10.0
    return interpolate_yield(curve, mat)


def run_structural_bridge(
    profile: FirmProfile,
    dcf: DcfResult,
    structural: StructuralInputs,
    *,
    static_wacc_equity: Optional[float] = None,
) -> ApvBridgeResult:
    """Combine FirmProfile, DCF, and structural model outputs via clean APV."""
    cash = profile.financials.total_cash or 0.0
    debt_par = profile.effective_debt_plus_leases() or 0.0

    if structural.debt_market_value_override is not None:
        debt_mkt = structural.debt_market_value_override
    else:
        debt_mkt = max(0.0, debt_par - structural.expected_default_transfer)

    total_frictions = (
        structural.deadweight_distress
        + structural.dilution_cost_dh21
        + structural.financing_friction_bcw11
        + structural.agency_haircut_nw14
    )
    v_apv = dcf.ev_unlevered + structural.pv_tax_shields - total_frictions
    e_apv = v_apv + cash - debt_mkt

    shares = profile.market.shares_outstanding or profile.financials.shares_outstanding
    e_per_share = (e_apv / shares) if (shares is not None and shares > 0.0) else None

    mcap = profile.market.market_cap_usd
    gap_pct = (
        (e_apv - mcap) / mcap
        if (mcap is not None and mcap > 0.0)
        else None
    )
    mle_gap = (
        (structural.v0_mle - dcf.ev_unlevered)
        if structural.v0_mle is not None
        else None
    )

    spread_attr = {
        "diffusion_lt96": structural.diffusion_spread_bps,
        "jump_ck09": structural.jump_spread_bps,
        "dilution_dh21": structural.dilution_spread_bps,
        "macro_regime_chen10": structural.macro_regime_spread_bps,
        "priority_spv_hm12": structural.spv_subordination_wedge_bps,
    }
    total_spread = sum(spread_attr.values())

    static_over = (
        (static_wacc_equity - e_apv)
        if static_wacc_equity is not None
        else None
    )

    flags = list(dcf.audit_flags)
    if profile.backlog and profile.backlog.top_customer_share and profile.backlog.top_customer_share >= 0.35:
        flags.append(
            f"CUSTOMER_CONCENTRATION: top customer = {profile.backlog.top_customer_share:.0%}"
        )
    if profile.macro.regime == "stress":
        flags.append("MACRO_STRESS_REGIME: FRED credit regime flagged as 'stress'")
    if e_apv <= 0.0:
        flags.append("EQUITY_DISTRESSED: APV equity value <= 0")

    return ApvBridgeResult(
        ticker=profile.ticker,
        as_of=profile.as_of,
        overall_grade=profile.overall_grade,
        ev_unlevered_dcf=dcf.ev_unlevered,
        ev_aip_leg=dcf.ev_aip_leg,
        pvgo_ist_leg=dcf.pvgo_ist_leg,
        pv_tax_shields=structural.pv_tax_shields,
        total_deadweight_frictions=total_frictions,
        levered_firm_value_apv=v_apv,
        cash_usd=cash,
        debt_par_plus_leases_usd=debt_par,
        debt_market_value_usd=debt_mkt,
        equity_value_apv=e_apv,
        equity_per_share_apv=e_per_share,
        market_cap_usd=mcap,
        apv_vs_market_gap_pct=gap_pct,
        v0_mle=structural.v0_mle,
        mle_minus_dcf_ev=mle_gap,
        rf_matched_maturity=_resolve_rf(profile),
        model_total_spread_bps=total_spread,
        spread_attribution_bps=spread_attr,
        static_wacc_equity_overstatement=static_over,
        staleness_warnings=list(profile.staleness_warnings),
        audit_flags=flags,
    )


def run_stress_scenarios(
    profile: FirmProfile,
    dcf: DcfResult,
    structural: StructuralInputs,
) -> Dict[str, ApvBridgeResult]:
    """Run standardized Oracle/CoreWeave credit & IST stress scenarios."""
    base = run_structural_bridge(profile, dcf, structural)
    fallen_jump = profile.macro.fallen_angel_jump_bps or 250.0

    # 1. Fallen-angel downgrade (BBB- -> BB+): higher distress + macro spread jump
    s_fallen = replace(
        structural,
        deadweight_distress=structural.deadweight_distress * 1.50,
        financing_friction_bcw11=structural.financing_friction_bcw11 * 1.40,
        macro_regime_spread_bps=structural.macro_regime_spread_bps + fallen_jump,
    )

    # 2. AI CapEx / IST reversal: PVGO compressed by 30%, dilution drag up 25%
    dcf_ist_hit = replace(
        dcf,
        ev_unlevered=(
            dcf.ev_aip_leg + 0.70 * dcf.pvgo_ist_leg
            if (dcf.ev_aip_leg is not None and dcf.pvgo_ist_leg is not None)
            else 0.85 * dcf.ev_unlevered
        ),
        pvgo_ist_leg=(0.70 * dcf.pvgo_ist_leg if dcf.pvgo_ist_leg is not None else None),
    )
    s_ist_hit = replace(
        structural,
        dilution_cost_dh21=structural.dilution_cost_dh21 * 1.25,
    )

    # 3. Combined credit squeeze + GPU/CapEx collateral haircut
    s_squeeze = replace(
        structural,
        deadweight_distress=structural.deadweight_distress * 1.75,
        dilution_cost_dh21=structural.dilution_cost_dh21 * 1.35,
        financing_friction_bcw11=structural.financing_friction_bcw11 * 1.50,
        macro_regime_spread_bps=structural.macro_regime_spread_bps + fallen_jump,
        spv_subordination_wedge_bps=structural.spv_subordination_wedge_bps + 150.0,
    )

    return {
        "base": base,
        "fallen_angel_downgrade": run_structural_bridge(profile, dcf, s_fallen),
        "ist_capex_slowdown": run_structural_bridge(profile, dcf_ist_hit, s_ist_hit),
        "severe_credit_squeeze": run_structural_bridge(profile, dcf_ist_hit, s_squeeze),
    }
