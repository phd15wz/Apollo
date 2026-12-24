"""Replication of Peters & Taylor (2017), "Intangible Capital and the Investment-q Relation".

Source audited: February 21, 2016 Wharton working paper (SSRN 2405231),
later published in Journal of Financial Economics 123(2), 251-272 (2017).

Zero-dependency Python stdlib implementation covering:
  1. Appendix B.1 SG&A isolation screen (xsga - xrd - rdip with COGS check).
  2. Appendix B.2 pre-IPO initial stock G_{i0} and Eq. (11) perpetual-inventory
     method (plus Table 9 zero-initial and FKS perpetuity variants).
  3. Eqs. (9)-(10), (12)-(15) empirical proxies: q^{tot}, q*, investment rates,
     and tax-adjusted cash-flow rates.
  4. Theoretical Predictions 1-2, 4-5 (Eqs. 5-8, 21-23), including steady-state
     intangible intensity convergence.
  5. Closed-form Erickson, Jiang & Whited (2014) 3rd-order cumulant estimator
     (Eqs. 16-17) verifying unbiased slopes, rho^2, tau^2, and Prediction 4
     omitted-capital downward bias on a synthetic two-capital panel.
  6. Footnote 14 macro-series conversion identity.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

# Default parameters from Section 3.2 & Appendix B.2
DEFAULT_LAMBDA_SGA = 0.30
DEFAULT_DELTA_RD = 0.15
DEFAULT_DELTA_SGA = 0.20
DEFAULT_MARGINAL_TAX = 0.30
PRE_IPO_LOG_GROWTH_RD = 0.348
PRE_IPO_LOG_GROWTH_SGA = 0.333
MEDIAN_FOUNDING_TO_IPO_YEARS = 8


# ---------------------------------------------------------------------------
# 1. Appendix B.1 & B.2: SG&A Isolation & Perpetual-Inventory Intangible Capital
# ---------------------------------------------------------------------------

def isolate_sga(
    xsga: Optional[float],
    xrd: Optional[float],
    rdip: Optional[float] = None,
    cogs: Optional[float] = None,
) -> float:
    """Isolate non-R&D SG&A per Appendix B.1 (p. 37).

    Formula: SG&A = xsga - xrd - rdip (rdip is coded negative in Compustat).
    Screen: if xsga is missing, return 0.0; if xrd > xsga and xrd < cogs,
    return xsga without adjustment.
    """
    if xsga is None:
        return 0.0
    xrd_val = 0.0 if xrd is None else float(xrd)
    rdip_val = 0.0 if rdip is None else float(rdip)
    xsga_val = float(xsga)
    cogs_val = float(cogs) if cogs is not None else float("inf")

    if xrd_val > xsga_val and xrd_val < cogs_val:
        return xsga_val
    return xsga_val - xrd_val - rdip_val


def estimate_initial_stock(
    first_spend: float,
    first_year: int,
    *,
    ipo_year: Optional[int] = None,
    founding_year: Optional[int] = None,
    delta: float = DEFAULT_DELTA_RD,
    pre_ipo_log_growth: float = PRE_IPO_LOG_GROWTH_RD,
    method: str = "appendix_b",
) -> float:
    """Estimate initial intangible capital stock G_{i0} before first observed year.

    Methods:
      - ``appendix_b``: backcast spending from founding year to ``first_year - 1``
        at ``exp(pre_ipo_log_growth) - 1`` and accumulate via Eq. (11).
      - ``fks``: Falato-Kadyrzhanova-Sim perpetuity ``first_spend / delta``.
      - ``zero``: G_{i0} = 0 (Table 9 row 6).
    """
    if first_spend <= 0.0:
        return 0.0
    if not (0.0 < delta <= 1.0):
        raise ValueError(f"delta must be in (0, 1], got {delta}")
    if method == "zero":
        return 0.0
    if method == "fks":
        return first_spend / delta
    if method != "appendix_b":
        raise ValueError(f"Unknown initial stock method: {method!r}")

    if founding_year is not None:
        f_year = int(founding_year)
    elif ipo_year is not None:
        f_year = min(int(first_year), int(ipo_year) - MEDIAN_FOUNDING_TO_IPO_YEARS)
    else:
        f_year = int(first_year) - MEDIAN_FOUNDING_TO_IPO_YEARS

    n_years = int(first_year) - f_year
    if n_years <= 0:
        return 0.0

    growth_factor = math.exp(pre_ipo_log_growth)
    stock = 0.0
    for k in range(n_years, 0, -1):
        spend_est = first_spend / (growth_factor ** k)
        stock = (1.0 - delta) * stock + spend_est
    return stock


def accumulate_pim(
    spends: Sequence[float],
    *,
    delta: float,
    initial_stock: float = 0.0,
) -> List[float]:
    """Perpetual-inventory recursion Eq. (11): G_t = (1 - delta) G_{t-1} + I_t."""
    if not (0.0 <= delta <= 1.0):
        raise ValueError(f"delta must be in [0, 1], got {delta}")
    out: List[float] = []
    g = float(initial_stock)
    for spend in spends:
        g = (1.0 - delta) * g + max(0.0, float(spend))
        out.append(g)
    return out


# ---------------------------------------------------------------------------
# 2. Eqs. (9)-(10), (12)-(15): Empirical Firm-Level Proxies
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FirmYearInputs:
    market_equity: float          # prcc_f * csho
    long_term_debt: float         # dltt
    short_term_debt: float        # dlc
    current_assets: float         # act
    ppe_gross: float              # ppegt (K^{phy})
    intan_bs: float               # intan (0 if missing; incl. goodwill in main spec)
    capex: float                  # capx
    rd_spend: float               # xrd (0 if missing from 1977)
    sga_isolated: float           # Appendix B.1 non-R&D SG&A
    income_before_extra: float    # ib
    depreciation: float           # dp
    marginal_tax_rate: float = DEFAULT_MARGINAL_TAX
    goodwill: float = 0.0
    include_goodwill: bool = True
    lambda_sga: float = DEFAULT_LAMBDA_SGA


@dataclass(frozen=True)
class FirmYearProxies:
    market_value_v: float
    k_phy: float
    k_int: float
    k_tot: float
    intangible_intensity: float
    q_tot: float
    q_star: float
    i_phy: float
    i_int: float
    iota_phy: float
    iota_int: float
    iota_tot: float
    iota_star: float
    c_star: float
    c_tot: float


def compute_firm_proxies(
    x: FirmYearInputs,
    *,
    k_rd_end: float,
    k_org_end: float,
    k_phy_lag: float,
    k_int_lag: float,
) -> FirmYearProxies:
    """Compute Peters & Taylor (2017) Eqs. (9)-(10) and (12)-(15) for one firm-year."""
    v = x.market_equity + x.long_term_debt + x.short_term_debt - x.current_assets
    ext_intan = x.intan_bs if x.include_goodwill else max(0.0, x.intan_bs - x.goodwill)
    k_phy = x.ppe_gross
    k_int = ext_intan + k_rd_end + k_org_end
    k_tot = k_phy + k_int
    k_tot_lag = k_phy_lag + k_int_lag

    i_phy = x.capex
    i_int = x.rd_spend + x.lambda_sga * x.sga_isolated
    iota_phy = i_phy / k_tot_lag
    iota_int = i_int / k_tot_lag
    iota_tot = iota_phy + iota_int
    iota_star = i_phy / k_phy_lag

    base_cf = x.income_before_extra + x.depreciation
    c_star = base_cf / k_phy_lag
    c_tot = (base_cf + i_int * (1.0 - x.marginal_tax_rate)) / k_tot_lag

    return FirmYearProxies(
        market_value_v=v,
        k_phy=k_phy,
        k_int=k_int,
        k_tot=k_tot,
        intangible_intensity=k_int / k_tot if k_tot > 0.0 else 0.0,
        q_tot=v / k_tot,
        q_star=v / k_phy,
        i_phy=i_phy,
        i_int=i_int,
        iota_phy=iota_phy,
        iota_int=iota_int,
        iota_tot=iota_tot,
        iota_star=iota_star,
        c_star=c_star,
        c_tot=c_tot,
    )


# ---------------------------------------------------------------------------
# 3. Footnote 14 Macro Identity Conversion
# ---------------------------------------------------------------------------

def macro_total_from_standard(
    q_star: float,
    iota_star: float,
    share_k_phy: float,
    share_i_phy: float,
) -> Dict[str, float]:
    """Convert Hall (2001) standard macro q* and iota* using Corrado-Hulten shares."""
    q_tot = q_star * share_k_phy
    iota_phy = iota_star * share_k_phy
    iota_tot = iota_phy / share_i_phy
    iota_int = iota_tot - iota_phy
    return {
        "q_tot": q_tot,
        "iota_phy": iota_phy,
        "iota_int": iota_int,
        "iota_tot": iota_tot,
    }


# ---------------------------------------------------------------------------
# 4. Panel Fixed Effects, OLS, and EJW (2014) 3rd-Order Cumulant Estimator
# ---------------------------------------------------------------------------

def demean_by_group(values: Sequence[float], groups: Sequence[int]) -> List[float]:
    """Within-group demeaning (one-way fixed effects)."""
    sums: Dict[int, float] = {}
    counts: Dict[int, int] = {}
    for v, g in zip(values, groups):
        sums[g] = sums.get(g, 0.0) + v
        counts[g] = counts.get(g, 0) + 1
    return [v - sums[g] / counts[g] for v, g in zip(values, groups)]


def demean_two_way(
    values: Sequence[float],
    firms: Sequence[int],
    years: Sequence[int],
    *,
    max_iter: int = 50,
    tol: float = 1e-12,
) -> List[float]:
    """Alternating-projections two-way demeaning (firm + year fixed effects)."""
    x = [float(v) for v in values]
    for _ in range(max_iter):
        x_firm = demean_by_group(x, firms)
        x_new = demean_by_group(x_firm, years)
        diff = max(abs(a - b) for a, b in zip(x_new, x))
        x = x_new
        if diff < tol:
            break
    return x


def residualize_ols(y: Sequence[float], controls: Sequence[Sequence[float]]) -> List[float]:
    """Frisch-Waugh-Lovell residualization of ``y`` on zero-mean control vectors."""
    n = len(y)
    k = len(controls)
    if k == 0:
        return list(y)
    # Build normal equations (Z'Z) alpha = Z'y and solve via Gaussian elimination
    ztz = [[sum(controls[i][t] * controls[j][t] for t in range(n)) for j in range(k)] for i in range(k)]
    zty = [sum(controls[i][t] * y[t] for t in range(n)) for i in range(k)]
    aug = [ztz[i] + [zty[i]] for i in range(k)]
    for col in range(k):
        piv = max(range(col, k), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        diag = aug[col][col]
        for j in range(col, k + 1):
            aug[col][j] /= diag
        for r in range(k):
            if r == col:
                continue
            factor = aug[r][col]
            for j in range(col, k + 1):
                aug[r][j] -= factor * aug[col][j]
    alpha = [aug[i][k] for i in range(k)]
    return [y[t] - sum(alpha[i] * controls[i][t] for i in range(k)) for t in range(n)]


def ols_1d(y: Sequence[float], x: Sequence[float]) -> Tuple[float, float]:
    """Zero-intercept OLS slope and R^2 on demeaned variables."""
    sxx = sum(xi * xi for xi in x)
    sxy = sum(xi * yi for xi, yi in zip(x, y))
    syy = sum(yi * yi for yi in y)
    beta = sxy / sxx
    r2 = (sxy * sxy) / (sxx * syy) if (sxx > 0.0 and syy > 0.0) else 0.0
    return beta, r2


def ejw_cumulant3(
    y: Sequence[float],
    p: Sequence[float],
    *,
    controls: Optional[Sequence[Sequence[float]]] = None,
) -> Tuple[float, float, float]:
    """Closed-form Erickson, Jiang & Whited (2014) 3rd-order cumulant estimator.

    For zero-mean demeaned model (Eqs. 16-17):
        y = q * beta + z' * alpha + u,    p = q + eps,
    with optional Frisch-Waugh-Lovell residualization on perfectly measured ``controls``.
    """
    n = len(y)
    my = sum(y) / n
    mp = sum(p) / n
    yd = [yi - my for yi in y]
    pd = [pi - mp for pi in p]
    if controls:
        cd = [[ci - sum(c) / n for ci in c] for c in controls]
        yd = residualize_ols(yd, cd)
        pd = residualize_ols(pd, cd)

    c11 = sum(pi * yi for pi, yi in zip(pd, yd)) / n
    c20 = sum(pi * pi for pi in pd) / n
    c02 = sum(yi * yi for yi in yd) / n
    c21 = sum(pi * pi * yi for pi, yi in zip(pd, yd)) / n
    c12 = sum(pi * yi * yi for pi, yi in zip(pd, yd)) / n

    if abs(c21) < 1e-15:
        raise ValueError("Third-order cumulant c_{2,1} too close to zero for identification.")

    beta_hat = c12 / c21
    var_q = c11 / beta_hat
    tau2 = var_q / c20
    rho2 = (beta_hat * beta_hat * var_q) / c02
    return beta_hat, rho2, tau2


def run_verification() -> None:
    print("=== 1. Appendix B.1 SG&A Isolation Screen ===")
    assert isolate_sga(100.0, 30.0, -5.0, 200.0) == 75.0    # 100 - 30 - (-5)
    assert isolate_sga(20.0, 50.0, 0.0, 200.0) == 20.0     # xrd > xsga and < cogs -> unadjusted
    assert isolate_sga(None, 30.0, -2.0, 100.0) == 0.0     # missing xsga -> 0
    assert isolate_sga(80.0, None, None, 150.0) == 80.0    # missing xrd/rdip -> 0
    print("  [PASS] All SG&A isolation edge cases verified.")

    print("\n=== 2. Appendix B.2 Initial Stock & Eq. (11) PIM ===")
    g0_rd = estimate_initial_stock(
        first_spend=10.0, first_year=1998, ipo_year=1998,
        delta=DEFAULT_DELTA_RD, pre_ipo_log_growth=PRE_IPO_LOG_GROWTH_RD,
    )
    g0_sga = estimate_initial_stock(
        first_spend=10.0, first_year=1998, ipo_year=1998,
        delta=DEFAULT_DELTA_SGA, pre_ipo_log_growth=PRE_IPO_LOG_GROWTH_SGA,
    )
    g0_fks = estimate_initial_stock(
        first_spend=10.0, first_year=1998, delta=DEFAULT_DELTA_RD, method="fks",
    )
    g0_zero = estimate_initial_stock(first_spend=10.0, first_year=1998, method="zero")
    assert 0.0 < g0_rd < g0_fks
    assert 0.0 < g0_sga < 10.0 / DEFAULT_DELTA_SGA
    assert abs(g0_fks - 10.0 / 0.15) < 1e-12
    assert g0_zero == 0.0
    stocks = accumulate_pim([10.0, 12.0, 15.0], delta=0.15, initial_stock=g0_rd)
    assert abs(stocks[0] - (0.85 * g0_rd + 10.0)) < 1e-12
    print(f"  [PASS] G0_RD={g0_rd:.3f}, G0_SGA={g0_sga:.3f}, G0_FKS={g0_fks:.3f}, G0_zero={g0_zero:.1f}, G1={stocks[0]:.3f}.")

    print("\n=== 3. Eqs. (9)-(15) Proxies & Footnote 14 Macro Conversion ===")
    inp = FirmYearInputs(
        market_equity=1000.0, long_term_debt=200.0, short_term_debt=50.0,
        current_assets=150.0, ppe_gross=400.0, intan_bs=100.0, capex=60.0,
        rd_spend=40.0, sga_isolated=100.0, income_before_extra=120.0,
        depreciation=30.0, goodwill=60.0, include_goodwill=True,
    )
    px = compute_firm_proxies(inp, k_rd_end=200.0, k_org_end=150.0, k_phy_lag=380.0, k_int_lag=420.0)
    inp_nogw = FirmYearInputs(
        market_equity=1000.0, long_term_debt=200.0, short_term_debt=50.0,
        current_assets=150.0, ppe_gross=400.0, intan_bs=100.0, capex=60.0,
        rd_spend=40.0, sga_isolated=100.0, income_before_extra=120.0,
        depreciation=30.0, goodwill=60.0, include_goodwill=False,
    )
    px_nogw = compute_firm_proxies(inp_nogw, k_rd_end=200.0, k_org_end=150.0, k_phy_lag=380.0, k_int_lag=420.0)
    assert abs(px.k_int - 450.0) < 1e-12
    assert abs(px_nogw.k_int - 390.0) < 1e-12
    assert abs(px.market_value_v - 1100.0) < 1e-12
    assert abs(px.q_tot - 1100.0 / 850.0) < 1e-12
    assert abs(px.q_star - 1100.0 / 400.0) < 1e-12
    assert abs(px.iota_tot - (px.iota_phy + px.iota_int)) < 1e-12
    assert abs(px.c_tot - (150.0 + 70.0 * 0.70) / 800.0) < 1e-12
    mac = macro_total_from_standard(q_star=2.0, iota_star=0.12, share_k_phy=0.66, share_i_phy=0.50)
    assert abs(mac["q_tot"] - 1.32) < 1e-12 and abs(mac["iota_int"] - mac["iota_phy"]) < 1e-12
    print(f"  [PASS] q_tot={px.q_tot:.3f} vs q*={px.q_star:.3f} | k_int(excl GW)={px_nogw.k_int:.1f} | c_tot={px.c_tot:.3f}.")

    print("\n=== 4. Theoretical Prediction 5: Steady-State Intangible Mix (Eq. 8 & Eq. 23) ===")
    # Use Table 3 Panel A slopes: beta_phy=0.070 (gamma_phy=14.29), beta_int=0.037 (gamma_int=27.03)
    gamma_phy = 1.0 / 0.070
    gamma_int = 1.0 / 0.037
    target_share = gamma_phy / (gamma_phy + gamma_int)
    beta_share = 0.037 / (0.037 + 0.070)
    assert abs(target_share - beta_share) < 1e-12
    k_phy, k_int = 100.0, 10.0
    dt = 0.01
    for _ in range(15000):
        k_tot = k_phy + k_int
        gap = 1.0  # (q_tot - zeta - p)
        i_phy = (gap / gamma_phy) * k_tot
        i_int = (gap / gamma_int) * k_tot
        k_phy += (i_phy - 0.05 * k_phy) * dt
        k_int += (i_int - 0.05 * k_int) * dt
    sim_share = k_int / (k_phy + k_int)
    assert abs(sim_share - target_share) < 1e-4
    print(f"  [PASS] Analytical={target_share:.5f} | Simulated={sim_share:.5f} (diff={abs(sim_share - target_share):.2e}).")

    print("\n=== 5. Synthetic Panel: Predictions 3 & 4 (Two-Way FE + EJW 2014 Cumulants) ===")
    rng = random.Random(2017)
    true_b_phy = 0.070
    true_b_int = 0.037
    true_b_tot = true_b_phy + true_b_int

    n_firms, n_years = 150, 20
    # Common time-varying capital-price component p^m_t absorbed by year FEs
    p_phy_t = [0.85 + 0.18 * math.sin(2.0 * math.pi * t / 10.0) for t in range(n_years)]
    p_int_t = [0.90 + 0.14 * math.cos(2.0 * math.pi * t / 10.0) for t in range(n_years)]

    firms: List[int] = []
    years: List[int] = []
    q_true_all: List[float] = []
    q_tot_all: List[float] = []
    q_star_true_all: List[float] = []
    q_star_all: List[float] = []
    i_phy_all: List[float] = []
    i_int_all: List[float] = []
    i_tot_all: List[float] = []
    i_star_all: List[float] = []

    for f in range(n_firms):
        fe_q = rng.gauss(0.0, 0.3)
        # Strictly positive (zeta^m_i + p^m_i) so Prediction 4 omitted term -omega*(zeta+p) is active
        zeta_p_phy_i = 1.10 + rng.uniform(0.0, 0.60)
        zeta_p_int_i = 1.10 + rng.uniform(0.0, 0.50)
        k_phy_f, k_int_f = 100.0, 40.0 + rng.uniform(0.0, 140.0)
        for t in range(n_years):
            # Skewed true q (shifted exponential) to satisfy cumulant identification
            q_true = 2.6 + fe_q + (rng.expovariate(1.2) - 1.0 / 1.2)
            # Classical measurement error in total q proxy
            q_tot_obs = q_true + rng.gauss(0.0, 0.50)
            # Optimal investment flows per Eqs. (6)-(7) with positive (zeta_i + p_i + p_t)
            i_phy = true_b_phy * (q_true - zeta_p_phy_i - p_phy_t[t]) + rng.gauss(0.0, 0.03)
            i_int = true_b_int * (q_true - zeta_p_int_i - p_int_t[t]) + rng.gauss(0.0, 0.02)
            # Capital ratio omega = K_tot / K_phy evolves dynamically (Eq. 22)
            k_tot_f = k_phy_f + k_int_f
            omega = k_tot_f / k_phy_f
            q_star_true = q_true * omega
            q_star = q_tot_obs * omega
            i_star = i_phy * omega

            firms.append(f)
            years.append(t)
            q_true_all.append(q_true)
            q_tot_all.append(q_tot_obs)
            q_star_true_all.append(q_star_true)
            q_star_all.append(q_star)
            i_phy_all.append(i_phy)
            i_int_all.append(i_int)
            i_tot_all.append(i_phy + i_int)
            i_star_all.append(i_star)

            # Evolve capital stocks slowly
            k_phy_f = max(10.0, 0.90 * k_phy_f + max(0.0, i_phy) * k_tot_f)
            k_int_f = max(10.0, 0.90 * k_int_f + max(0.0, i_int) * k_tot_f)

    dm_q_true = demean_two_way(q_true_all, firms, years)
    dm_q_star_true = demean_two_way(q_star_true_all, firms, years)
    dm_qt = demean_two_way(q_tot_all, firms, years)
    dm_qs = demean_two_way(q_star_all, firms, years)
    dm_ip = demean_two_way(i_phy_all, firms, years)
    dm_ii = demean_two_way(i_int_all, firms, years)
    dm_it = demean_two_way(i_tot_all, firms, years)
    dm_is = demean_two_way(i_star_all, firms, years)

    # Apples-to-apples Prediction 4 checks (noiseless OLS, noisy OLS, and EJW cumulants)
    b_ols_phy_true, r2_ols_phy_true = ols_1d(dm_ip, dm_q_true)
    b_ols_std_true, r2_ols_std_true = ols_1d(dm_is, dm_q_star_true)
    b_ols_phy, r2_ols_phy = ols_1d(dm_ip, dm_qt)
    b_ols_std, r2_ols_std = ols_1d(dm_is, dm_qs)
    b_ols_tot, r2_ols_tot = ols_1d(dm_it, dm_qt)

    b_ejw_phy, rho2_phy, tau2_phy = ejw_cumulant3(dm_ip, dm_qt)
    b_ejw_int, rho2_int, tau2_int = ejw_cumulant3(dm_ii, dm_qt)
    b_ejw_tot, rho2_tot, tau2_tot = ejw_cumulant3(dm_it, dm_qt)
    b_ejw_std, rho2_std, tau2_std = ejw_cumulant3(dm_is, dm_qs)

    # Verify OLS attenuation vs. unbiased EJW recovery & Prediction 3 additivity
    assert b_ols_tot < true_b_tot * 0.80
    assert abs(b_ejw_phy - true_b_phy) < 0.012
    assert abs(b_ejw_int - true_b_int) < 0.010
    assert abs(b_ejw_tot - true_b_tot) < 0.018
    assert 0.0 < tau2_tot < 1.0 and 0.0 < rho2_tot < 1.0

    # Strict apples-to-apples Prediction 4 downward bias (and lower R^2 on noiseless proxies;
    # noisy-proxy R^2 is dominated by measurement-error variance across seeds).
    assert b_ols_std_true < b_ols_phy_true and r2_ols_std_true < r2_ols_phy_true
    assert b_ols_std < b_ols_phy
    assert b_ejw_std < b_ejw_phy

    # Comovement drop after controlling for total q
    def _corr(a: Sequence[float], b: Sequence[float]) -> float:
        sa = math.sqrt(sum(x * x for x in a))
        sb = math.sqrt(sum(x * x for x in b))
        return sum(x * y for x, y in zip(a, b)) / (sa * sb)

    res_p = [y - b_ols_phy * x for y, x in zip(dm_ip, dm_qt)]
    b_ols_i, _ = ols_1d(dm_ii, dm_qt)
    res_i = [y - b_ols_i * x for y, x in zip(dm_ii, dm_qt)]
    corr_raw = _corr(dm_ip, dm_ii)
    corr_res = _corr(res_p, res_i)
    assert corr_res < corr_raw

    print(f"  Noiseless OLS -> phy b={b_ols_phy_true:.4f} (R2={r2_ols_phy_true:.3f}) vs std b={b_ols_std_true:.4f} (R2={r2_ols_std_true:.3f})")
    print(f"  Noisy OLS     -> phy b={b_ols_phy:.4f} (R2={r2_ols_phy:.3f}) vs std b={b_ols_std:.4f} (R2={r2_ols_std:.3f})")
    print(f"  OLS total q   -> b={b_ols_tot:.4f} (attenuated vs true {true_b_tot:.4f}), R2={r2_ols_tot:.3f}")
    print(f"  EJW phy       -> b={b_ejw_phy:.4f} (true {true_b_phy:.4f}), rho2={rho2_phy:.3f}, tau2={tau2_phy:.3f}")
    print(f"  EJW std       -> b={b_ejw_std:.4f} (Pred 4 < {b_ejw_phy:.4f}), rho2={rho2_std:.3f}, tau2={tau2_std:.3f}")
    print(f"  EJW int       -> b={b_ejw_int:.4f} (true {true_b_int:.4f}), rho2={rho2_int:.3f}, tau2={tau2_int:.3f}")
    print(f"  EJW tot       -> b={b_ejw_tot:.4f} (true {true_b_tot:.4f}), rho2={rho2_tot:.3f}, tau2={tau2_tot:.3f}")
    print(f"  Comovement    -> raw corr={corr_raw:.3f} -> residual corr={corr_res:.3f}")
    print("\nALL PETERS & TAYLOR (2017) VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    run_verification()
