"""Replication of Hayne E. Leland and Klaus Bjerre Toft (1996),
"Optimal Capital Structure, Endogenous Bankruptcy, and the Term Structure of Credit Spreads",
The Journal of Finance, Vol. 51, No. 3, pp. 987-1019.

Zero external dependencies (Python standard library only).

Reproduces:
- Section I-II: Single-bond pricing d(V; V_B, t) (eqs. 3-5), stationary rollover debt
  D(V; V_B, T) (eq. 7 + Appendix A), endogenous default trigger V_B under full deductibility
  (eq. 11) and tax cutoff V_T = C/delta (eq. 13 + Appendix B eq. B1).
- Table I (p. 998): Optimal leverage, coupon, firm value, V_B, total & new-issue credit
  spreads, and equity/debt volatilities for T in {0.5, 1, 2, 5, 10, 20, inf}.
- Table II (p. 1004): Panels A (endogenous V_B), B (fixed V_B), and C (re-optimized P, C, V_B)
  across sigma, r, and alpha shifts.
- Section III.D-E: Effective vs. Macaulay duration and physical default probabilities (eq. 15).
- Section IV: Asset-substitution conflict windows (dE/dsigma > 0 and dD/dsigma < 0).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


SQRT2 = math.sqrt(2.0)
INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / SQRT2))


def norm_pdf(x: float) -> float:
    return INV_SQRT_2PI * math.exp(-0.5 * x * x)


@dataclass(frozen=True)
class LTParams:
    """Parameters for Leland & Toft (1996)."""

    v0: float = 100.0
    r: float = 0.075
    delta: float = 0.07
    sigma: float = 0.20
    alpha: float = 0.50
    tau: float = 0.35
    tax_cutoff: bool = True  # V_T = C / delta (Section III & Appendix B)

    def __post_init__(self) -> None:
        if self.v0 <= 0.0 or self.r <= 0.0 or self.sigma <= 0.0:
            raise ValueError("v0, r, and sigma must be positive.")
        if self.delta < 0.0:
            raise ValueError("delta must be nonnegative.")
        if not (0.0 <= self.alpha <= 1.0) or not (0.0 <= self.tau < 1.0):
            raise ValueError("alpha in [0, 1] and tau in [0, 1) required.")

    @property
    def a(self) -> float:
        s2 = self.sigma**2
        return (self.r - self.delta - 0.5 * s2) / s2

    @property
    def z(self) -> float:
        s2 = self.sigma**2
        a_s2 = self.a * s2
        return math.sqrt(a_s2 * a_s2 + 2.0 * self.r * s2) / s2

    @property
    def x(self) -> float:
        return self.a + self.z


# ---------------------------------------------------------------------------
# Section I-II: Barrier Functions F(t), G(t), I(T), J(T) and Pricing
# ---------------------------------------------------------------------------


def _safe_pow(base: float, exp: float) -> float:
    """Compute base**exp safely without overflow when base >= 1 and exp is large."""
    log_val = exp * math.log(base)
    if log_val < -700.0:
        return 0.0
    if log_val > 700.0:
        return float("inf")
    return math.exp(log_val)


def _scaled_pow_norm_cdf(ratio: float, exp: float, arg: float) -> float:
    """Compute ratio**exp * N(arg) stably even when exp > 0 is large and arg << 0."""
    log_p = exp * math.log(ratio)
    if log_p < 500.0 and arg > -30.0:
        return math.exp(log_p) * norm_cdf(arg)
    if arg < -35.0:
        # Asymptotic Mill's ratio: N(arg) ~ -n(arg) / arg
        log_cdf = -0.5 * arg * arg - math.log(-arg) - 0.5 * math.log(2.0 * math.pi)
        total = log_p + log_cdf
        return 0.0 if total < -700.0 else math.exp(total)
    return _safe_pow(ratio, exp) * norm_cdf(arg)


def first_passage_F_G(v: float, vb: float, t: float, p: LTParams) -> tuple[float, float]:
    """Compute F(t) (eq. 4) and G(t) (eq. 5) for v >= vb and t > 0."""
    if v <= vb:
        return 1.0, 1.0
    if t <= 0.0:
        return 0.0, 0.0
    a, z, s = p.a, p.z, p.sigma
    s2 = s * s
    s_sqrt_t = s * math.sqrt(t)
    ratio = v / vb
    b = math.log(ratio)

    h1 = (-b - a * s2 * t) / s_sqrt_t
    h2 = (-b + a * s2 * t) / s_sqrt_t
    q1 = (-b - z * s2 * t) / s_sqrt_t
    q2 = (-b + z * s2 * t) / s_sqrt_t

    f_val = norm_cdf(h1) + _scaled_pow_norm_cdf(ratio, -2.0 * a, h2)
    g_val = _scaled_pow_norm_cdf(ratio, -a + z, q1) + _scaled_pow_norm_cdf(ratio, -a - z, q2)
    return f_val, g_val


def single_bond_value(
    v: float,
    vb: float,
    t: float,
    coupon_rate: float,
    principal_rate: float,
    recovery_rate: float,
    p: LTParams,
) -> float:
    """Single-maturity bond value d(V; V_B, t) (eq. 3)."""
    if v <= vb:
        return recovery_rate * vb
    if math.isinf(t):
        pb = (v / vb) ** (-p.x)
        return (coupon_rate / p.r) * (1.0 - pb) + recovery_rate * vb * pb
    f_t, g_t = first_passage_F_G(v, vb, t, p)
    return (
        coupon_rate / p.r
        + math.exp(-p.r * t) * (principal_rate - coupon_rate / p.r) * (1.0 - f_t)
        + (recovery_rate * vb - coupon_rate / p.r) * g_t
    )


def total_debt_value(v: float, vb: float, C: float, P: float, T: float, p: LTParams) -> float:
    """Total outstanding debt value D(V; V_B, T) (eq. 7 + Appendix A)."""
    if v <= vb:
        return (1.0 - p.alpha) * vb
    if math.isinf(T):
        pb = (v / vb) ** (-p.x)
        return (C / p.r) * (1.0 - pb) + (1.0 - p.alpha) * vb * pb

    a, z, s = p.a, p.z, p.sigma
    s2 = s * s
    s_sqrt_t = s * math.sqrt(T)
    ratio = v / vb
    b = math.log(ratio)

    f_T, g_T = first_passage_F_G(v, vb, T, p)
    I_T = (g_T - math.exp(-p.r * T) * f_T) / (p.r * T)

    q1 = (-b - z * s2 * T) / s_sqrt_t
    q2 = (-b + z * s2 * T) / s_sqrt_t
    term1 = -_scaled_pow_norm_cdf(ratio, -a + z, q1) * q1
    term2 = _scaled_pow_norm_cdf(ratio, -a - z, q2) * q2
    J_T = (term1 + term2) / (z * s_sqrt_t)

    return (
        C / p.r
        + (P - C / p.r) * ((1.0 - math.exp(-p.r * T)) / (p.r * T) - I_T)
        + ((1.0 - p.alpha) * vb - C / p.r) * J_T
    )


def _A_B_constants(T: float, p: LTParams) -> tuple[float, float]:
    """Constants A and B from eq. (11) on p. 993."""
    if math.isinf(T):
        return 0.0, -p.x
    a, z, s = p.a, p.z, p.sigma
    s2 = s * s
    s_sqrt_t = s * math.sqrt(T)
    ert = math.exp(-p.r * T)

    A = (
        2.0 * a * ert * norm_cdf(a * s_sqrt_t)
        - 2.0 * z * norm_cdf(z * s_sqrt_t)
        - (2.0 / s_sqrt_t) * norm_pdf(z * s_sqrt_t)
        + (2.0 * ert / s_sqrt_t) * norm_pdf(a * s_sqrt_t)
        + (z - a)
    )
    B = (
        -(2.0 * z + 2.0 / (z * s2 * T)) * norm_cdf(z * s_sqrt_t)
        - (2.0 / s_sqrt_t) * norm_pdf(z * s_sqrt_t)
        + (z - a)
        + 1.0 / (z * s2 * T)
    )
    return A, B


def endogenous_vb(C: float, P: float, T: float, p: LTParams) -> float:
    """Endogenous bankruptcy trigger V_B from eq. (11) or eq. (13) when V_T = C/delta > V_B."""
    if C <= 0.0 and P <= 0.0:
        return 0.0
    A, B = _A_B_constants(T, p)
    a_over_rt = 0.0 if math.isinf(T) else A / (p.r * T)

    # Full-deductibility trigger (eq. 11)
    num_full = (C / p.r) * (a_over_rt - B) - a_over_rt * P - p.tau * C * p.x / p.r
    den_full = 1.0 + p.alpha * p.x - (1.0 - p.alpha) * B
    vb_full = num_full / den_full

    if not p.tax_cutoff or p.delta <= 0.0:
        return vb_full

    vt = C / p.delta
    if vt <= vb_full:
        return vb_full

    # Tax-cutoff trigger (eq. 13 / Appendix B)
    num_cut = (C / p.r) * (a_over_rt - B) - a_over_rt * P
    den_cut = 1.0 + p.x * (p.tau * C / (p.r * vt) + p.alpha) - (1.0 - p.alpha) * B
    return num_cut / den_cut


def firm_value(v: float, vb: float, C: float, p: LTParams) -> float:
    """Total levered firm value v(V; V_B) from eq. (8) or Appendix B eq. (B1)."""
    if v <= vb:
        return (1.0 - p.alpha) * vb
    x = p.x
    bc = p.alpha * vb * ((v / vb) ** (-x))

    if not p.tax_cutoff or p.delta <= 0.0:
        tb = (p.tau * C / p.r) * (1.0 - (v / vb) ** (-x))
        return v + tb - bc

    vt = C / p.delta
    if vt <= vb:
        tb = (p.tau * C / p.r) * (1.0 - (v / vb) ** (-x))
        return v + tb - bc

    # Appendix B eq. (B1)
    a1 = (p.tau * C / p.r) * (x / (x + 1.0)) / vt
    a2 = -a1 * (vb ** (x + 1.0))
    b2 = -a1 * (vb ** (x + 1.0) + (1.0 / x) * (vt ** (x + 1.0)))
    if v <= vt:
        tb = a1 * v + a2 * (v ** (-x))
    else:
        tb = (p.tau * C / p.r) + b2 * (v ** (-x))
    return v + tb - bc


def equity_value(v: float, vb: float, C: float, P: float, T: float, p: LTParams) -> float:
    return firm_value(v, vb, C, p) - total_debt_value(v, vb, C, P, T, p)


# ---------------------------------------------------------------------------
# Par Issuance (eq. 14), Yields, Volatilities, and Optimal Leverage
# ---------------------------------------------------------------------------


def _bisect(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-12) -> float:
    f_lo, f_hi = fn(lo), fn(hi)
    if f_lo * f_hi > 0.0:
        raise ValueError("Root not bracketed.")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        f_mid = fn(mid)
        if abs(f_mid) < tol or (hi - lo) < tol:
            return mid
        if f_lo * f_mid <= 0.0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def _maximize_1d(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-7) -> float:
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc, fd = fn(c), fn(d)
    for _ in range(150):
        if abs(hi - lo) < tol:
            break
        if fc < fd:
            lo, c, fc = c, d, fd
            d = lo + gr * (hi - lo)
            fd = fn(d)
        else:
            hi, d, fd = d, c, fc
            c = hi - gr * (hi - lo)
            fc = fn(c)
    return 0.5 * (lo + hi)


def par_coupon_for_principal(P: float, T: float, p: LTParams) -> float:
    """Solve eq. (14) for the smallest coupon C such that newly issued T-year debt sells at par."""
    if P <= 0.0:
        return 0.0

    def par_gap(C: float) -> float:
        vb = endogenous_vb(C, P, T, p)
        if vb >= p.v0:
            return (1.0 - p.alpha) * p.v0 - P
        # T * d(V_0; V_B, T) - P = 0
        d_new = single_bond_value(p.v0, vb, T, C, P, 1.0 - p.alpha, p)
        return d_new - P

    # Scan upward from riskless coupon r*P to find the smallest root.
    lo = p.r * P * 0.9999
    f_lo = par_gap(lo)
    if abs(f_lo) < 1e-11:
        return p.r * P
    step = max(0.002 * P, 1e-4)
    c_cur = lo
    for _ in range(2000):
        c_next = c_cur + step
        f_next = par_gap(c_next)
        if f_lo * f_next <= 0.0:
            return _bisect(par_gap, c_cur, c_next, tol=1e-11)
        if f_next < f_lo and c_cur > 1.5 * p.r * P:
            raise ValueError(f"Principal P={P:.2f} exceeds par debt capacity for T={T}.")
        c_cur, f_lo = c_next, f_next
        step *= 1.03
    raise ValueError(f"Could not bracket par coupon for P={P:.2f}, T={T}.")


def single_bond_yield(price: float, C: float, P: float, T: float, r_guess: float) -> float:
    """Continuous yield R satisfying price = C/R + (P - C/R)*exp(-R*T) for a single T-year bond."""
    if math.isinf(T):
        return C / price

    def gap(R: float) -> float:
        return C / R + (P - C / R) * math.exp(-R * T) - price

    lo = max(1e-5, r_guess * 0.25)
    hi = max(r_guess * 3.0, 0.50)
    while gap(lo) < 0.0:
        lo *= 0.5
    while gap(hi) > 0.0:
        hi *= 1.5
    return _bisect(gap, lo, hi, tol=1e-12)


def total_debt_yield(D_val: float, C: float, P: float, T: float, r_guess: float) -> float:
    """Continuous yield R of the stationary bond portfolio (setting F=G=0 in eq. 7)."""
    if math.isinf(T):
        return C / D_val

    def gap(R: float) -> float:
        return C / R + (P - C / R) * (1.0 - math.exp(-R * T)) / (R * T) - D_val

    lo = max(1e-5, r_guess * 0.25)
    hi = max(r_guess * 3.0, 0.50)
    while gap(lo) < 0.0:
        lo *= 0.5
    while gap(hi) > 0.0:
        hi *= 1.5
    return _bisect(gap, lo, hi, tol=1e-12)


def _rel_vol(v: float, fn: Callable[[float], float], sigma: float, rel_h: float = 1e-5) -> float:
    val = fn(v)
    if val <= 0.0:
        return float("nan")
    h = rel_h * v
    df_dv = (fn(v + h) - fn(v - h)) / (2.0 * h)
    return sigma * (v / val) * df_dv


@dataclass(frozen=True)
class OptimalLTSummary:
    T: float
    P: float
    C: float
    firm_val: float
    vb: float
    debt_val: float
    equity_val: float
    leverage: float
    spread_total_bps: float
    spread_new_bps: float
    equity_vol: float
    debt_vol_total: float
    debt_vol_new: float


def par_principal_for_coupon(C: float, T: float, p: LTParams) -> float:
    """Given coupon C, solve eq. (14) for principal P so newly issued T-year debt sells at par."""
    if C <= 0.0:
        return 0.0
    if math.isinf(T):
        vb = endogenous_vb(C, 0.0, math.inf, p)
        return total_debt_value(p.v0, vb, C, 0.0, math.inf, p)

    def par_gap(P: float) -> float:
        vb = endogenous_vb(C, P, T, p)
        if vb >= p.v0:
            return (1.0 - p.alpha) * p.v0 - P
        return single_bond_value(p.v0, vb, T, C, P, 1.0 - p.alpha, p) - P

    # For fixed C, d(V_0; C, P) - P is positive at small P and negative at P = C/r (or larger).
    lo = 1e-6
    hi = min(C / p.r * 1.0001, p.v0 * 0.999)
    if par_gap(hi) > 0.0:
        hi = p.v0 * 0.999
    return _bisect(par_gap, lo, hi, tol=1e-11)


def solve_optimal_lt(
    T: float, p: LTParams, coupon_step: float | None = None
) -> OptimalLTSummary:
    """Find optimal par-issued debt structure for issuance maturity T (Table I).

    Pass coupon_step=0.05 to match Leland & Toft's 5-cent coupon grid in Tables I-II.
    """
    if math.isinf(T):
        c_star = _maximize_1d(
            lambda C: firm_value(p.v0, endogenous_vb(C, 0.0, math.inf, p), C, p),
            lo=0.1,
            hi=0.15 * p.v0,
            tol=1e-7,
        )
        if coupon_step is not None:
            c_star = round(c_star / coupon_step) * coupon_step
        vb = endogenous_vb(c_star, 0.0, math.inf, p)
        d_val = total_debt_value(p.v0, vb, c_star, 0.0, math.inf, p)
        p_star = d_val
        v_val = firm_value(p.v0, vb, c_star, p)
        e_val = v_val - d_val
        y_tot = c_star / d_val
        y_new = y_tot
    else:
        def obj_p(P: float) -> float:
            try:
                C = par_coupon_for_principal(P, T, p)
            except ValueError:
                return -1e9
            vb = endogenous_vb(C, P, T, p)
            return firm_value(p.v0, vb, C, p)

        hi_p = 0.80 * p.v0
        while obj_p(hi_p) < 0.0 and hi_p > 5.0:
            hi_p *= 0.85
        p_star = _maximize_1d(obj_p, lo=2.0, hi=hi_p, tol=1e-5)
        c_star = par_coupon_for_principal(p_star, T, p)
        if coupon_step is not None:
            # Evaluate nearest grid neighbors to pick the 5-cent grid optimum.
            c_base = round(c_star / coupon_step) * coupon_step
            best = None
            for k in (-1, 0, 1):
                c_cand = max(coupon_step, c_base + k * coupon_step)
                p_cand = par_principal_for_coupon(c_cand, T, p)
                vb_cand = endogenous_vb(c_cand, p_cand, T, p)
                v_cand = firm_value(p.v0, vb_cand, c_cand, p)
                if best is None or v_cand > best[0]:
                    best = (v_cand, c_cand, p_cand)
            assert best is not None
            _, c_star, p_star = best
        vb = endogenous_vb(c_star, p_star, T, p)
        d_val = total_debt_value(p.v0, vb, c_star, p_star, T, p)
        v_val = firm_value(p.v0, vb, c_star, p)
        e_val = v_val - d_val
        y_new = c_star / p_star
        y_tot = total_debt_yield(d_val, c_star, p_star, T, p.r)

    eq_vol = _rel_vol(p.v0, lambda v: equity_value(v, vb, c_star, p_star, T, p), p.sigma)
    dt_vol = _rel_vol(p.v0, lambda v: total_debt_value(v, vb, c_star, p_star, T, p), p.sigma)
    dn_vol = _rel_vol(
        p.v0,
        lambda v: single_bond_value(v, vb, T, c_star, p_star, 1.0 - p.alpha, p),
        p.sigma,
    )

    return OptimalLTSummary(
        T=T,
        P=p_star,
        C=c_star,
        firm_val=v_val,
        vb=vb,
        debt_val=d_val,
        equity_val=e_val,
        leverage=d_val / v_val,
        spread_total_bps=(y_tot - p.r) * 1e4,
        spread_new_bps=(y_new - p.r) * 1e4,
        equity_vol=eq_vol,
        debt_vol_total=dt_vol,
        debt_vol_new=dn_vol,
    )


def cumulative_default_prob(v: float, vb: float, s: float, mu: float, p: LTParams) -> float:
    """Cumulative physical default probability over (0, s] (eq. 15)."""
    if v <= vb:
        return 1.0
    if s <= 0.0:
        return 0.0
    lam = mu - p.delta - 0.5 * p.sigma**2
    b = math.log(v / vb)
    s_sqrt = p.sigma * math.sqrt(s)
    term1 = norm_cdf((-b - lam * s) / s_sqrt)
    term2 = math.exp(-2.0 * lam * b / (p.sigma**2)) * norm_cdf((-b + lam * s) / s_sqrt)
    return term1 + term2


# ---------------------------------------------------------------------------
# Verification Suite: Table I, Table II, Default Probs, and Asset Substitution
# ---------------------------------------------------------------------------


def run_verification() -> None:
    base = LTParams()

    # 1. Table I replication (p. 998)
    expected_t1 = [
        # (T, C, v, V_B, lev%, spr_tot, spr_new, eq_vol%, dt_vol%, dn_vol%)
        (0.5, 1.45, 104.10, 27.70, 19, 0, 0, 24.6, 0.0, 0.0),
        (1.0, 1.70, 104.85, 28.80, 22, 0, 0, 25.5, 0.0, 0.0),
        (2.0, 2.10, 106.00, 30.55, 26, 0, 0, 27.2, 0.0, 0.0),
        (5.0, 3.15, 108.25, 35.75, 37, 13, 31, 32.3, 0.4, 1.5),
        (10.0, 3.95, 110.45, 36.60, 43, 55, 89, 34.6, 1.8, 3.9),
        (20.0, 4.35, 111.95, 35.30, 46, 86, 110, 34.9, 3.0, 4.7),
        (math.inf, 4.80, 113.80, 32.80, 49, 107, 107, 34.9, 4.6, 4.6),
    ]

    print("Table I Replication (Leland & Toft 1996, p. 998):")
    base_opt: dict[float, OptimalLTSummary] = {}
    for row in expected_t1:
        T, c_e, v_e, vb_e, lev_e, st_e, sn_e, ev_e, dtv_e, dnv_e = row
        res = solve_optimal_lt(T, base, coupon_step=0.05)
        base_opt[T] = res

        # Smooth-pasting check: dE/dV at V_B+ ~ 0
        eps = 1e-4
        de_dv_vb = (
            equity_value(res.vb + eps, res.vb, res.C, res.P, T, base)
            - equity_value(res.vb, res.vb, res.C, res.P, T, base)
        ) / eps
        assert abs(de_dv_vb) < 1e-2, f"Smooth pasting failed for T={T}: dE/dV={de_dv_vb}"

        assert abs(res.C - c_e) < 0.06, f"C mismatch T={T}: {res.C:.2f} vs {c_e}"
        assert abs(res.firm_val - v_e) < 0.08, f"v mismatch T={T}: {res.firm_val:.2f} vs {v_e}"
        assert abs(res.vb - vb_e) < 0.08, f"VB mismatch T={T}: {res.vb:.2f} vs {vb_e}"
        assert abs(res.leverage * 100.0 - lev_e) < 0.8
        assert abs(res.spread_total_bps - st_e) < 1.5
        assert abs(res.spread_new_bps - sn_e) < 1.5
        assert abs(res.equity_vol * 100.0 - ev_e) < 0.25
        assert abs(res.debt_vol_total * 100.0 - dtv_e) < 0.25
        assert abs(res.debt_vol_new * 100.0 - dnv_e) < 0.25

        t_lbl = "Inf" if math.isinf(T) else f"{T:4.1f}"
        print(
            f"  T={t_lbl} | C={res.C:4.2f} ({c_e:4.2f}) | v={res.firm_val:6.2f} ({v_e:6.2f}) | "
            f"VB={res.vb:5.2f} ({vb_e:5.2f}) | L={res.leverage*100:4.1f}% ({lev_e:2d}%) | "
            f"YS_tot={res.spread_total_bps:5.1f} ({st_e:3d}) | YS_new={res.spread_new_bps:5.1f} ({sn_e:3d}) | "
            f"sigE={res.equity_vol*100:4.1f}% ({ev_e:4.1f}%)"
        )

    # 2. Table II replication (p. 1004): Panels A, B, C for T in {0.5, 5, 20}
    scenarios = [
        ("Higher vol (25%)", LTParams(sigma=0.25), {
            0.5: ((0.00, 26.98), (0.00, 27.70), (0.00, 20.47)),
            5.0: ((86.74, 33.72), (103.94, 35.75), (52.63, 29.88)),
            20.0: ((178.09, 32.48), (196.41, 35.32), (149.36, 29.32)),
        }),
        ("Higher r (10%)", LTParams(r=0.10), {
            0.5: ((0.00, 26.15), (0.00, 27.70), (0.00, 39.64)),
            5.0: ((10.23, 33.03), (16.03, 35.75), (42.54, 42.10)),
            20.0: ((39.56, 32.14), (48.93, 35.32), (66.22, 38.67)),
        }),
        ("Lower alpha (25%)", LTParams(alpha=0.25), {
            0.5: ((0.00, 20.94), (0.00, 27.70), (0.00, 38.27)),
            5.0: ((11.52, 31.83), (18.83, 35.75), (66.86, 43.92)),
            20.0: ((77.54, 33.80), (81.90, 35.32), (109.94, 39.63)),
        }),
    ]
    print("\nTable II Replication (Panels A, B, C — Credit Spread bps & V_B):")
    for label, p_new, exp_map in scenarios:
        for T in (0.5, 5.0, 20.0):
            b0 = base_opt[T]
            # Panel A: fixed (P, C), endogenous V_B
            vb_a = endogenous_vb(b0.C, b0.P, T, p_new)
            d_a = single_bond_value(p_new.v0, vb_a, T, b0.C, b0.P, 1.0 - p_new.alpha, p_new)
            spr_a = (single_bond_yield(d_a, b0.C, b0.P, T, p_new.r) - p_new.r) * 1e4
            # Panel B: fixed (P, C, V_B)
            vb_b = b0.vb
            d_b = single_bond_value(p_new.v0, vb_b, T, b0.C, b0.P, 1.0 - p_new.alpha, p_new)
            spr_b = (single_bond_yield(d_b, b0.C, b0.P, T, p_new.r) - p_new.r) * 1e4
            # Panel C: re-optimized (P, C, V_B)
            opt_c = solve_optimal_lt(T, p_new, coupon_step=0.05)
            spr_c, vb_c = opt_c.spread_new_bps, opt_c.vb

            (sa_e, vba_e), (sb_e, vbb_e), (sc_e, vbc_e) = exp_map[T]
            assert abs(spr_a - sa_e) < 0.25 and abs(vb_a - vba_e) < 0.05
            assert abs(spr_b - sb_e) < 0.25 and abs(vb_b - vbb_e) < 0.05
            assert abs(spr_c - sc_e) < 0.8 and abs(vb_c - vbc_e) < 0.15
        print(f"  {label:18s}: Panels A, B, C matched for T = 0.5, 5, 20.")

    # 3. Section III.E: Physical cumulative default probabilities (p. 1007, eq. 15)
    vb_20 = base_opt[20.0].vb
    pdef_10y = cumulative_default_prob(base.v0, vb_20, 10.0, mu=0.15, p=base)
    pdef_20y = cumulative_default_prob(base.v0, vb_20, 20.0, mu=0.15, p=base)
    pdef_20y_lowmu = cumulative_default_prob(base.v0, vb_20, 20.0, mu=0.125, p=base)
    assert abs(pdef_10y * 100.0 - 1.5) < 0.15
    assert abs(pdef_20y * 100.0 - 3.1) < 0.15
    assert abs(pdef_20y_lowmu * 100.0 - 8.3) < 0.25
    print(
        f"\nDefault Probabilities (T=20 opt): 10y={pdef_10y*100:.2f}% (paper ~1.5%), "
        f"20y={pdef_20y*100:.2f}% (paper ~3.1%), mu=12.5% 20y={pdef_20y_lowmu*100:.2f}% (paper ~8.3%)"
    )

    # 4. Section IV: Asset-substitution conflict windows (p. 1010)
    print("\nSection IV Asset-Substitution Conflict Windows (dE/dsigma > 0 and dD/dsigma < 0):")
    for T, paper_rng in ((5.0, "42 < V < 51"), (20.0, "44 < V < 69"), (math.inf, "V > 43")):
        opt = base_opt[T]
        h_s = 1e-4
        p_hi = LTParams(sigma=base.sigma + h_s)
        p_lo = LTParams(sigma=base.sigma - h_s)
        vb_hi = endogenous_vb(opt.C, opt.P, T, p_hi)
        vb_lo = endogenous_vb(opt.C, opt.P, T, p_lo)
        conflict_vs = []
        for v_int in range(int(math.ceil(opt.vb)) + 1, 201):
            v_f = float(v_int)
            de = (
                equity_value(v_f, vb_hi, opt.C, opt.P, T, p_hi)
                - equity_value(v_f, vb_lo, opt.C, opt.P, T, p_lo)
            ) / (2.0 * h_s)
            dd = (
                total_debt_value(v_f, vb_hi, opt.C, opt.P, T, p_hi)
                - total_debt_value(v_f, vb_lo, opt.C, opt.P, T, p_lo)
            ) / (2.0 * h_s)
            if de > 0.0 and dd < 0.0:
                conflict_vs.append(v_int)
        t_lbl = "Inf" if math.isinf(T) else f"{T:4.1f}"
        print(f"  T={t_lbl}: [{min(conflict_vs)}, {max(conflict_vs)}] (paper: {paper_rng})")

    print("\nAll Leland & Toft (1996) replications passed.")


if __name__ == "__main__":
    run_verification()
