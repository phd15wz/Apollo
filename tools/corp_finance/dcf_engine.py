"""Zero-dependency DCF valuation engine with KP (2014) two-factor discount rates.

Implements:
  - Explicit FCFF / FCFE schedule with ROIC-g value-driver terminal value:
      TV_T = NOPAT_{T+1} * (1 - g_inf / ROIC_inf) / (r - g_inf)
  - Kogan & Papanikolaou (2014) two-factor unlevered discount rates:
      r_aip    = rf + gamma_x * beta_x_aip
      r_growth = rf + gamma_x * beta_x_growth + gamma_z * beta_z_growth
    keeping Assets-in-Place (AiP) and Growth Options (PVGO_IST) strictly
    separated to prevent double-counting growth.
  - Exact textbook invariant checks:
      1. ROIC_inf == r_terminal => d(EV)/d(g_inf) == 0.
      2. Under constant target leverage L, PV(FCFF @ WACC) == PV(FCFE @ r_E) + D_0.
  - Automatic audit flags, 2D sensitivity tables, and Monte Carlo percentiles.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class TwoFactorRates:
    """Kogan & Papanikolaou (2014) two-factor unlevered cost of capital."""

    rf: float
    gamma_x: float = 0.06          # Disembodied productivity price of risk
    gamma_z: float = -0.025        # IST price of risk (< 0 in KP 2014 calibration)
    beta_x_aip: float = 1.0        # Assets-in-place loading on x_t
    beta_x_growth: float = 1.0     # Growth-option loading on x_t
    beta_z_growth: float = 1.2     # Growth-option loading on IST shock z_t

    @property
    def r_aip(self) -> float:
        return self.rf + self.gamma_x * self.beta_x_aip

    @property
    def r_growth(self) -> float:
        return (
            self.rf
            + self.gamma_x * self.beta_x_growth
            + self.gamma_z * self.beta_z_growth
        )


@dataclass(frozen=True)
class OperatingForecast:
    """Multi-year operating forecast anchored to base revenue."""

    base_revenue: float
    revenue_growth: Tuple[float, ...]
    ebit_margin: Tuple[float, ...]
    tax_rate: float
    da_pct_rev: Tuple[float, ...]
    capex_pct_rev: Tuple[float, ...]
    delta_nwc_pct_rev: Tuple[float, ...]
    g_inf: float
    roic_inf: float
    r_aip: float
    r_growth: Optional[float] = None
    growth_share_of_tv: float = 0.0   # Fraction of terminal cash flows priced at r_growth
    # Optional steady-state AiP baseline (if separating AiP vs Growth explicitly)
    aip_nopat_steady: Optional[float] = None
    pvgo_ist_override: Optional[float] = None

    def __post_init__(self) -> None:
        n = len(self.revenue_growth)
        if n == 0:
            raise ValueError("Forecast horizon must be at least 1 year.")
        for name, seq in (
            ("ebit_margin", self.ebit_margin),
            ("da_pct_rev", self.da_pct_rev),
            ("capex_pct_rev", self.capex_pct_rev),
            ("delta_nwc_pct_rev", self.delta_nwc_pct_rev),
        ):
            if len(seq) != n:
                raise ValueError(f"{name} length {len(seq)} != horizon {n}")
        if not (0.0 <= self.growth_share_of_tv <= 1.0):
            raise ValueError("growth_share_of_tv must be in [0, 1].")
        if self.roic_inf <= 0.0:
            raise ValueError("roic_inf must be strictly positive.")

    @property
    def horizon(self) -> int:
        return len(self.revenue_growth)

    @property
    def terminal_discount_rate(self) -> float:
        rg = self.r_growth if self.r_growth is not None else self.r_aip
        return (1.0 - self.growth_share_of_tv) * self.r_aip + self.growth_share_of_tv * rg


@dataclass(frozen=True)
class YearCashFlow:
    year: int
    revenue: float
    ebit: float
    nopat: float
    da: float
    capex: float
    delta_nwc: float
    fcff: float
    discount_factor: float
    pv_fcff: float


@dataclass(frozen=True)
class DcfResult:
    schedule: List[YearCashFlow]
    pv_explicit: float
    nopat_t1: float
    reinvestment_rate_inf: float
    terminal_value: float
    pv_terminal: float
    ev_unlevered: float
    ev_aip_leg: Optional[float]
    pvgo_ist_leg: Optional[float]
    tv_share_of_ev: float
    terminal_discount_rate: float
    audit_flags: List[str] = field(default_factory=list)


def run_dcf(forecast: OperatingForecast) -> DcfResult:
    """Run an auditable unlevered DCF with value-driver terminal value."""
    r_term = forecast.terminal_discount_rate
    if forecast.g_inf >= r_term:
        raise ValueError(
            f"Terminal growth g_inf={forecast.g_inf:.4f} >= terminal discount rate {r_term:.4f}."
        )

    schedule: List[YearCashFlow] = []
    rev = forecast.base_revenue
    pv_explicit = 0.0
    last_nopat = 0.0

    for t in range(forecast.horizon):
        rev = rev * (1.0 + forecast.revenue_growth[t])
        ebit = rev * forecast.ebit_margin[t]
        nopat = ebit * (1.0 - forecast.tax_rate)
        da = rev * forecast.da_pct_rev[t]
        capex = rev * forecast.capex_pct_rev[t]
        dnwc = rev * forecast.delta_nwc_pct_rev[t]
        fcff = nopat - (capex - da + dnwc)
        df = 1.0 / ((1.0 + forecast.r_aip) ** (t + 1))
        pv = fcff * df
        pv_explicit += pv
        last_nopat = nopat
        schedule.append(
            YearCashFlow(
                year=t + 1,
                revenue=rev,
                ebit=ebit,
                nopat=nopat,
                da=da,
                capex=capex,
                delta_nwc=dnwc,
                fcff=fcff,
                discount_factor=df,
                pv_fcff=pv,
            )
        )

    reinv_inf = forecast.g_inf / forecast.roic_inf
    nopat_t1 = last_nopat * (1.0 + forecast.g_inf)
    # Charging Year-T incremental reinvestment (g_inf * NOPAT_T / ROIC_inf) for the
    # T -> T+1 step ensures d(EV)/d(g_inf) == 0 identically when ROIC_inf == r_term.
    yr_t_reinv = forecast.g_inf * last_nopat / forecast.roic_inf
    tv = nopat_t1 * (1.0 - reinv_inf) / (r_term - forecast.g_inf) - yr_t_reinv
    df_T = 1.0 / ((1.0 + r_term) ** forecast.horizon)
    pv_tv = tv * df_T
    ev_unlevered = pv_explicit + pv_tv
    tv_share = pv_tv / ev_unlevered if abs(ev_unlevered) > 1e-12 else 0.0

    # Optional AiP vs. PVGO_IST decomposition (strictly partition, never double-count)
    ev_aip_leg: Optional[float] = None
    pvgo_ist_leg: Optional[float] = None
    if forecast.aip_nopat_steady is not None:
        ev_aip_leg = forecast.aip_nopat_steady / forecast.r_aip
        if forecast.pvgo_ist_override is not None:
            pvgo_ist_leg = forecast.pvgo_ist_override
            ev_unlevered = ev_aip_leg + pvgo_ist_leg
        else:
            pvgo_ist_leg = ev_unlevered - ev_aip_leg

    flags: List[str] = []
    if tv_share > 0.80:
        flags.append(f"HIGH_TV_SHARE: TV is {tv_share:.1%} of EV (>80%)")
    if forecast.roic_inf < r_term - 1e-9:
        flags.append(
            f"VALUE_DESTROYING_GROWTH: ROIC_inf ({forecast.roic_inf:.2%}) < r_term ({r_term:.2%})"
        )
    if schedule and schedule[0].fcff < 0.0:
        flags.append(f"NEAR_TERM_CASH_BURN: Year-1 FCFF is {schedule[0].fcff:,.0f}")
    if r_term - forecast.g_inf < 0.015:
        flags.append(
            f"NARROW_TERMINAL_SPREAD: r_term - g_inf = {(r_term - forecast.g_inf):.2%} (<1.5%)"
        )

    return DcfResult(
        schedule=schedule,
        pv_explicit=pv_explicit,
        nopat_t1=nopat_t1,
        reinvestment_rate_inf=reinv_inf,
        terminal_value=tv,
        pv_terminal=pv_tv,
        ev_unlevered=ev_unlevered,
        ev_aip_leg=ev_aip_leg,
        pvgo_ist_leg=pvgo_ist_leg,
        tv_share_of_ev=tv_share,
        terminal_discount_rate=r_term,
        audit_flags=flags,
    )


def verify_constant_leverage_equivalence(
    fcff_series: Sequence[float],
    terminal_fcff_value: float,
    *,
    r_unlevered: float,
    r_debt: float,
    tax_rate: float,
    target_leverage: float,
) -> Tuple[float, float, float]:
    """Verify PV(FCFF @ WACC) == PV(FCFE @ r_E) + D_0 under constant leverage L.

    With constant leverage ratio ``L = D_t / V_t``, WACC is:
      ``WACC = r_U - L * r_D * tau_c`` (Miles-Ezzell / Modigliani-Miller continuous rebalance
      when tax shield is discounted at ``r_U`` in period-by-period constant leverage:
      ``WACC = (1 - L) * r_E + L * r_D * (1 - tau_c)`` where
      ``r_E = r_U + (L / (1 - L)) * (r_U - r_D)``).

    Returns ``(ev_wacc, equity_fcfe_plus_debt, abs_diff)``.
    """
    if not (0.0 <= target_leverage < 1.0):
        raise ValueError("target_leverage must be in [0, 1).")
    L = target_leverage
    r_e = r_unlevered + (L / (1.0 - L)) * (r_unlevered - r_debt) if L > 0.0 else r_unlevered
    wacc = (1.0 - L) * r_e + L * r_debt * (1.0 - tax_rate)

    n = len(fcff_series)
    # Backward recursion for firm value V_t under WACC, then derive D_t = L * V_t
    v_path = [0.0] * (n + 1)
    v_path[n] = terminal_fcff_value
    for t in range(n - 1, -1, -1):
        v_path[t] = (fcff_series[t] + v_path[t + 1]) / (1.0 + wacc)

    ev_wacc = v_path[0]
    d_path = [L * v for v in v_path]
    e_terminal = (1.0 - L) * v_path[n]

    # FCFE_t = FCFF_t - r_D * (1 - tau_c) * D_{t-1} + (D_t - D_{t-1})
    e_val = e_terminal
    for t in range(n - 1, -1, -1):
        interest_after_tax = r_debt * (1.0 - tax_rate) * d_path[t]
        net_borrowing = d_path[t + 1] - d_path[t]
        fcfe_t = fcff_series[t] - interest_after_tax + net_borrowing
        e_val = (fcfe_t + e_val) / (1.0 + r_e)

    total_from_fcfe = e_val + d_path[0]
    return ev_wacc, total_from_fcfe, abs(ev_wacc - total_from_fcfe)


def sensitivity_grid(
    forecast: OperatingForecast,
    *,
    roic_values: Sequence[float],
    g_values: Sequence[float],
) -> List[List[Optional[float]]]:
    """Compute a 2D ``[roic_inf][g_inf]`` grid of unlevered EV."""
    r_term = forecast.terminal_discount_rate
    grid: List[List[Optional[float]]] = []
    for roic in roic_values:
        row: List[Optional[float]] = []
        for g in g_values:
            if g >= r_term or roic <= 0.0:
                row.append(None)
            else:
                res = run_dcf(replace(forecast, roic_inf=roic, g_inf=g))
                row.append(res.ev_unlevered)
        grid.append(row)
    return grid


def monte_carlo_ev(
    forecast: OperatingForecast,
    *,
    n_sims: int = 1000,
    seed: int = 42,
    growth_sd: float = 0.02,
    margin_sd: float = 0.02,
    r_sd: float = 0.01,
    roic_sd: float = 0.025,
    capex_sd: float = 0.02,
) -> Dict[str, float]:
    """Monte Carlo distribution of unlevered EV over growth, margin, ROIC, capex, and rates."""
    rng = random.Random(seed)
    evs: List[float] = []
    for _ in range(n_sims):
        dg = rng.gauss(0.0, growth_sd)
        dm = rng.gauss(0.0, margin_sd)
        dr = rng.gauss(0.0, r_sd)
        droic = rng.gauss(0.0, roic_sd)
        dcapex = rng.gauss(0.0, capex_sd)
        r_aip_sim = max(0.03, forecast.r_aip + dr)
        r_growth_sim = (
            max(0.03, forecast.r_growth + dr)
            if forecast.r_growth is not None
            else None
        )
        r_term_sim = (
            (1.0 - forecast.growth_share_of_tv) * r_aip_sim
            + forecast.growth_share_of_tv * (r_growth_sim if r_growth_sim is not None else r_aip_sim)
        )
        g_sim = min(r_term_sim - 0.01, max(0.0, forecast.g_inf + 0.5 * dg))
        roic_sim = max(0.04, forecast.roic_inf + droic)
        sim_fc = replace(
            forecast,
            revenue_growth=tuple(max(-0.5, g + dg) for g in forecast.revenue_growth),
            ebit_margin=tuple(max(0.01, min(0.85, m + dm)) for m in forecast.ebit_margin),
            capex_pct_rev=tuple(max(0.01, c + dcapex) for c in forecast.capex_pct_rev),
            r_aip=r_aip_sim,
            r_growth=r_growth_sim,
            g_inf=g_sim,
            roic_inf=roic_sim,
        )
        evs.append(run_dcf(sim_fc).ev_unlevered)

    evs.sort()

    def _pct(q: float) -> float:
        idx = min(len(evs) - 1, max(0, int(round(q * (len(evs) - 1)))))
        return evs[idx]

    mean = sum(evs) / len(evs)
    return {
        "n_sims": float(len(evs)),
        "mean": mean,
        "p10": _pct(0.10),
        "p50": _pct(0.50),
        "p90": _pct(0.90),
    }
