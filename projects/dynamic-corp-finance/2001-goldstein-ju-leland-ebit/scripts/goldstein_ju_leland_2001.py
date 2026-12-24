"""Replication of Robert Goldstein, Nengjiu Ju, and Hayne Leland (2001),
"An EBIT-Based Model of Dynamic Capital Structure",
The Journal of Business, Vol. 74, No. 4, pp. 483-512.

Zero external dependencies (Python standard library only).

Reproduces:
- Section II & Appendix A: Static EBIT-based model with personal/corporate taxes,
  coupon-dependent payout delta/V = 0.035 + 0.65*(C/V_0), issuance costs q, and
  partial tax-shield loss below V_* = 17*C (eqs. A5-A13) -> all 11 rows of Table 1.
- Section III & Appendix A-B: Dynamic upward-restructuring model with scaling
  gamma = V_U / V_0 (eqs. 50-74, A14-A22, B3-B4) -> all 11 rows of Table 2.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


@dataclass(frozen=True)
class GJLParams:
    """Parameters for Goldstein, Ju, and Leland (2001)."""

    v0: float = 100.0
    tau_c: float = 0.35
    tau_i: float = 0.35
    tau_d: float = 0.20
    r: float = 0.045  # after-tax risk-free rate
    sigma: float = 0.25
    alpha: float = 0.05
    eps: float = 0.50  # fraction of tax shield kept when V < V_*
    q: float = 0.01  # proportional debt issuance cost
    pe_ratio: float = 17.0  # V_* = pe_ratio * C
    payout_base: float = 0.035  # eq. (42): delta/V = 0.035 + 0.65 * (C/V_0)
    payout_coupon_coef: float = 0.65

    def __post_init__(self) -> None:
        if self.v0 <= 0.0 or self.r <= 0.0 or self.sigma <= 0.0:
            raise ValueError("v0, r, and sigma must be positive.")
        if not (0.0 <= self.tau_c < 1.0 and 0.0 <= self.tau_i < 1.0 and 0.0 <= self.tau_d < 1.0):
            raise ValueError("Tax rates must lie in [0, 1).")
        if not (0.0 <= self.alpha <= 1.0 and 0.0 <= self.eps <= 1.0 and 0.0 <= self.q < 1.0):
            raise ValueError("alpha, eps in [0, 1] and q in [0, 1) required.")

    @property
    def tau_eff(self) -> float:
        return 1.0 - (1.0 - self.tau_c) * (1.0 - self.tau_d)

    @property
    def K(self) -> float:
        return 1.0 - self.tau_eff

    @property
    def H(self) -> float:
        return 1.0 - self.eps * self.tau_eff

    def mu(self, coupon: float) -> float:
        """Risk-neutral drift mu = r - delta/V_0 (eq. 42 & p. 497)."""
        payout_ratio = self.payout_base + self.payout_coupon_coef * (coupon / self.v0)
        return self.r - payout_ratio

    def roots(self, coupon: float) -> tuple[float, float]:
        """Return (x > 0, y < 0) from eq. (10)."""
        s2 = self.sigma**2
        m_adj = self.mu(coupon) - 0.5 * s2
        disc = math.sqrt(m_adj * m_adj + 2.0 * self.r * s2)
        return (m_adj + disc) / s2, (m_adj - disc) / s2


# ---------------------------------------------------------------------------
# Generic Root-Finding and 2D Optimization Helpers
# ---------------------------------------------------------------------------


def _bisect(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-12) -> float:
    f_lo, f_hi = fn(lo), fn(hi)
    if f_lo * f_hi > 0.0:
        raise ValueError(f"Root not bracketed on [{lo}, {hi}]: f(lo)={f_lo}, f(hi)={f_hi}")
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


def _maximize_1d(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-8) -> float:
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc, fd = fn(c), fn(d)
    for _ in range(160):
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


def _nelder_mead_max(
    fn: Callable[[float, float], float],
    x0: tuple[float, float],
    step: tuple[float, float] = (0.15, 5.0),
    tol: float = 1e-9,
    max_iter: int = 400,
) -> tuple[float, float]:
    """2D Nelder-Mead maximizer on (C, gamma)."""
    simplex = [
        [x0[0], x0[1]],
        [x0[0] + step[0], x0[1]],
        [x0[0], x0[1] + step[1]],
    ]
    vals = [-fn(pt[0], pt[1]) for pt in simplex]

    for _ in range(max_iter):
        order = sorted(range(3), key=lambda i: vals[i])
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]

        if max(abs(simplex[1][0] - simplex[0][0]), abs(simplex[2][0] - simplex[0][0])) < tol and max(
            abs(simplex[1][1] - simplex[0][1]), abs(simplex[2][1] - simplex[0][1])
        ) < tol * 10.0:
            break

        centroid = [0.5 * (simplex[0][0] + simplex[1][0]), 0.5 * (simplex[0][1] + simplex[1][1])]
        worst = simplex[2]

        # Reflection
        xr = [centroid[0] + (centroid[0] - worst[0]), centroid[1] + (centroid[1] - worst[1])]
        fr = -fn(xr[0], xr[1])
        if vals[0] <= fr < vals[1]:
            simplex[2], vals[2] = xr, fr
            continue
        if fr < vals[0]:
            # Expansion
            xe = [centroid[0] + 2.0 * (xr[0] - centroid[0]), centroid[1] + 2.0 * (xr[1] - centroid[1])]
            fe = -fn(xe[0], xe[1])
            if fe < fr:
                simplex[2], vals[2] = xe, fe
            else:
                simplex[2], vals[2] = xr, fr
            continue

        # Contraction
        if fr < vals[2]:
            xc = [centroid[0] + 0.5 * (xr[0] - centroid[0]), centroid[1] + 0.5 * (xr[1] - centroid[1])]
        else:
            xc = [centroid[0] - 0.5 * (centroid[0] - worst[0]), centroid[1] - 0.5 * (centroid[1] - worst[1])]
        fc = -fn(xc[0], xc[1])
        if fc < min(fr, vals[2]):
            simplex[2], vals[2] = xc, fc
            continue

        # Shrink
        for i in (1, 2):
            simplex[i] = [
                simplex[0][0] + 0.5 * (simplex[i][0] - simplex[0][0]),
                simplex[0][1] + 0.5 * (simplex[i][1] - simplex[0][1]),
            ]
            vals[i] = -fn(simplex[i][0], simplex[i][1])

    return simplex[0][0], simplex[0][1]


# ---------------------------------------------------------------------------
# Section II & Appendix A: Static EBIT-Based Model
# ---------------------------------------------------------------------------


def static_full_offset_closed_form(p: GJLParams) -> tuple[float, float, float]:
    """Closed-form static solution for constant payout (eqs. 32-38): returns (C*, V_B*, %tax_adv)."""
    x, _ = p.roots(0.0)
    lam = x / (1.0 + x)
    A = (1.0 - p.q) * (1.0 - p.tau_i) - (1.0 - p.tau_eff)
    B = lam * (1.0 - p.tau_eff) * (1.0 - (1.0 - p.q) * (1.0 - p.alpha))
    if A <= 0.0:
        return 0.0, 0.0, 0.0
    Q = ((A / (A + B)) * (1.0 / (1.0 + x))) ** (1.0 / x)
    c_star = p.v0 * (p.r / lam) * ((1.0 / (1.0 + x)) * (A / (A + B))) ** (1.0 / x)
    vb_star = lam * c_star / p.r
    tax_adv_pct = 100.0 * A * Q / (1.0 - p.tau_eff)
    return c_star, vb_star, tax_adv_pct


def static_vb_and_equity(v: float, coupon: float, p: GJLParams) -> tuple[float, float]:
    """Appendix A static solver (eqs. A5-A13): returns (V_B, E(V))."""
    if coupon <= 0.0:
        return 0.0, p.K * v
    x, y = p.roots(coupon)
    v_star = p.pe_ratio * coupon
    K, H = p.K, p.H

    # Full-offset trigger if V_* <= V_B
    vb_full = (x / (1.0 + x)) * (coupon / p.r)
    if v_star <= vb_full or p.eps == 1.0:
        vb = (x / (1.0 + x)) * (H / K if v_star > vb_full else 1.0) * (coupon / p.r)
        if v <= vb:
            return vb, 0.0
        e_val = K * (v - coupon / p.r) - K * (vb - coupon / p.r) * ((v / vb) ** (-x))
        return vb, e_val

    b1 = x * (H - K) * coupon * (v_star**y) / (p.r * (x - y))

    def smooth_pasting_gap(vb: float) -> float:
        # From (A10) and (A13): (1+x)*K*V_B + (x-y)*B_1*V_B^(-y) - x*H*C/r = 0
        return (1.0 + x) * K * vb + (x - y) * b1 * (vb ** (-y)) - x * H * coupon / p.r

    vb_hi = min(v_star, (x / (1.0 + x)) * (H / K) * (coupon / p.r))
    vb = _bisect(smooth_pasting_gap, 1e-8, vb_hi, tol=1e-12)

    if v <= vb:
        return vb, 0.0

    b2 = (H * coupon / p.r - K * vb) * (vb**x) - b1 * (vb ** (x - y))
    if v <= v_star:
        e_val = b1 * (v ** (-y)) + b2 * (v ** (-x)) + (K * v - H * coupon / p.r)
    else:
        a2 = b2 + y * b1 * (v_star**x) / (x * (v_star**y))
        e_val = a2 * (v ** (-x)) + K * (v - coupon / p.r)
    return vb, e_val


def static_debt_value(v: float, coupon: float, vb: float, p: GJLParams) -> float:
    """Static debt value D(V) = (1 - tau_i)*V_int + (1 - alpha)*(1 - tau_eff)*V_def (eqs. 18, 21, 27)."""
    if coupon <= 0.0:
        return 0.0
    rec_total = (1.0 - p.alpha) * p.K * vb
    if v <= vb:
        return rec_total
    x, _ = p.roots(coupon)
    pb = (v / vb) ** (-x)
    return (1.0 - p.tau_i) * (coupon / p.r) * (1.0 - pb) + rec_total * pb


@dataclass(frozen=True)
class StaticSummary:
    coupon: float
    vb: float
    debt: float
    equity: float
    e_pre: float
    leverage_pct: float
    spread_bps: float
    recovery_pct: float
    tax_adv_pct: float


def solve_static_optimal(p: GJLParams) -> StaticSummary:
    """Find optimal coupon maximizing pre-issuance equity E(V_0-) = (1-q)*D_0 + E_0."""

    def pre_eq(c: float) -> float:
        vb, e0 = static_vb_and_equity(p.v0, c, p)
        if vb >= p.v0:
            return -1e9
        d0 = static_debt_value(p.v0, c, vb, p)
        return (1.0 - p.q) * d0 + e0

    c_star = _maximize_1d(pre_eq, lo=0.05, hi=6.0, tol=1e-7)
    vb, e0 = static_vb_and_equity(p.v0, c_star, p)
    d0 = static_debt_value(p.v0, c_star, vb, p)
    e_pre = (1.0 - p.q) * d0 + e0
    rf_pretax = p.r / (1.0 - p.tau_i)
    rec_payoff = (1.0 - p.alpha) * p.K * vb
    unlev_eq = p.K * p.v0

    return StaticSummary(
        coupon=c_star,
        vb=vb,
        debt=d0,
        equity=e0,
        e_pre=e_pre,
        leverage_pct=100.0 * d0 / e_pre,
        spread_bps=((c_star / d0) - rf_pretax) * 1e4,
        recovery_pct=100.0 * rec_payoff / d0,
        tax_adv_pct=100.0 * (e_pre - unlev_eq) / unlev_eq,
    )


# ---------------------------------------------------------------------------
# Section III & Appendix A-B: Dynamic Upward Restructuring Model
# ---------------------------------------------------------------------------


def _two_barrier_probs(v: float, vb: float, vu: float, x: float, y: float) -> tuple[float, float]:
    """Return (p_U(V), p_B(V)) from eqs. (52)-(54) stably using log ratios."""
    if v <= vb:
        return 0.0, 1.0
    if v >= vu:
        return 1.0, 0.0
    # Normalize by V_B so ratios are >= 1, avoiding extreme V^(-y) overflow.
    # Let r_u = V_U / V_B > 1, r_v = V / V_B in (1, r_u).
    # Multiply numerator & denominator by V_B^(x+y):
    #   Sigma_s = r_u^(-x) - r_u^(-y) < 0  (since -y > 0 > -x)
    #   p_U = (-r_v^(-y) + r_v^(-x)) / Sigma_s
    #   p_B = (r_u^(-x) * r_v^(-y) - r_u^(-y) * r_v^(-x)) / Sigma_s
    ru = vu / vb
    rv = v / vb
    sigma_s = (ru ** (-x)) - (ru ** (-y))
    pu = (-(rv ** (-y)) + (rv ** (-x))) / sigma_s
    pb = ((ru ** (-x)) * (rv ** (-y)) - (ru ** (-y)) * (rv ** (-x))) / sigma_s
    return pu, pb


def _period0_equity_and_deriv(
    v: float,
    coupon: float,
    vb: float,
    vu: float,
    p: GJLParams,
    interior_limit: bool = False,
) -> tuple[float, float]:
    """Compute (e^0(V), de^0/dV) using eqs. (A14)-(A22) or eq. (62)."""
    if not interior_limit and (v <= vb or v >= vu):
        return 0.0, 0.0
    x, y = p.roots(coupon)
    K, H = p.K, p.H
    v_star = p.pe_ratio * coupon

    # Full-offset or no tax-cutoff regime inside (V_B, V_U)
    if v_star <= vb or p.eps == 1.0:
        pu, pb = _two_barrier_probs(v, vb, vu, x, y)
        ru = vu / vb
        sigma_s = (ru ** (-x)) - (ru ** (-y))
        rv = v / vb
        dpu = (-(-y) * (rv ** (-y - 1.0)) + (-x) * (rv ** (-x - 1.0))) / (vb * sigma_s)
        dpb = (
            (ru ** (-x)) * (-y) * (rv ** (-y - 1.0))
            - (ru ** (-y)) * (-x) * (rv ** (-x - 1.0))
        ) / (vb * sigma_s)
        v_solv = v - pu * vu - pb * vb
        dv_solv = 1.0 - dpu * vu - dpb * vb
        v_int = (coupon / p.r) * (1.0 - pu - pb)
        dv_int = -(coupon / p.r) * (dpu + dpb)
        return K * (v_solv - v_int), K * (dv_solv - dv_int)

    # Scale powers relative to V_B to stay numerically well-conditioned
    # Solve (A15)-(A18) directly in scaled basis u = V / V_B in [1, ru].
    ru = vu / vb
    r_star = v_star / vb
    if r_star >= ru:
        # Entire continuation region (V_B, V_U) is below V_*
        c1, c2 = 1.0, 1.0
        c3, c4 = ru ** (-y), ru ** (-x)
        sig = c1 * c4 - c2 * c3
        b1 = ((H * coupon / p.r - K * vb) * c4 + (H * coupon / p.r - K * vu) * c2) / sig
        b2 = (H * coupon / p.r - K * vb) - b1
        rv = v / vb
        e0 = b1 * (rv ** (-y)) + b2 * (rv ** (-x)) + (K * v - H * coupon / p.r)
        de0 = (-y * b1 * (rv ** (-y - 1.0)) - x * b2 * (rv ** (-x - 1.0))) / vb + K
        return e0, de0

    # Standard case: V_B < V_* < V_U (eqs. A19-A22 in scaled coordinates u = V / V_B)
    c1, c2 = 1.0, 1.0
    c3, c4 = ru ** (-y), ru ** (-x)
    c5, c6 = r_star ** (-y), r_star ** (-x)
    sig = c1 * c4 - c2 * c3

    b1 = (
        (H * coupon / p.r - K * vb) * c4 / sig
        + K * (vu - coupon / p.r) * c2 / sig
        + ((K - H) * coupon / p.r) * c2 * (x * c3 / c5 - y * c4 / c6) / ((x - y) * sig)
    )
    b2 = (H * coupon / p.r - K * vb) / c2 - b1 * c1 / c2
    a1 = b1 - x * ((K - H) * coupon / p.r) / ((y - x) * c5)
    a2 = b2 - y * ((K - H) * coupon / p.r) / ((x - y) * c6)

    rv = v / vb
    if v <= v_star:
        e0 = b1 * (rv ** (-y)) + b2 * (rv ** (-x)) + (K * v - H * coupon / p.r)
        de0 = (-y * b1 * (rv ** (-y - 1.0)) - x * b2 * (rv ** (-x - 1.0))) / vb + K
    else:
        e0 = a1 * (rv ** (-y)) + a2 * (rv ** (-x)) + K * (v - coupon / p.r)
        de0 = (-y * a1 * (rv ** (-y - 1.0)) - x * a2 * (rv ** (-x - 1.0))) / vb + K
    return e0, de0


def dynamic_claims_for_boundaries(
    coupon: float, vb: float, gamma: float, p: GJLParams
) -> tuple[float, float, float, float]:
    """Given (C, V_B, gamma), return (D^0(V_0), E(V_0-), E(V_0+), dE/dV|_{V_B+})."""
    vu = gamma * p.v0
    x, y = p.roots(coupon)
    pu0, pb0 = _two_barrier_probs(p.v0, vb, vu, x, y)

    v_int0 = (coupon / p.r) * (1.0 - pu0 - pb0)
    v_def0 = pb0 * vb
    d0_period = (1.0 - p.tau_i) * v_int0 + (1.0 - p.alpha) * p.K * v_def0
    D0 = d0_period / (1.0 - pu0)

    e0_v0, _ = _period0_equity_and_deriv(p.v0, coupon, vb, vu, p)
    denom = 1.0 - gamma * pu0
    if denom <= 1e-9:
        return D0, -1e9, -1e9, 0.0

    e_pre = (e0_v0 + d0_period - p.q * D0) / denom
    e_post = e_pre - (1.0 - p.q) * D0

    # Derivative of E(V) at V = V_B+ from eq. (72)
    ru = vu / vb
    sigma_s = (ru ** (-x)) - (ru ** (-y))
    dpu_vb = -(x - y) / (vb * sigma_s)
    _, de0_vb = _period0_equity_and_deriv(vb, coupon, vb, vu, p, interior_limit=True)
    de_vb = (gamma * e_pre - D0) * dpu_vb + de0_vb
    return D0, e_pre, e_post, de_vb


def dynamic_vb_given_c_gamma(coupon: float, gamma: float, p: GJLParams) -> float:
    """Solve smooth pasting dE/dV|_{V=V_B} = 0 (eq. B4) for V_B."""

    def sp_gap(vb: float) -> float:
        _, _, _, de_vb = dynamic_claims_for_boundaries(coupon, vb, gamma, p)
        return de_vb

    lo = 0.05 * coupon / p.r
    hi = min(p.v0 * 0.95, 1.5 * coupon / p.r)
    # Scan upward to bracket zero-crossing cleanly
    f_lo = sp_gap(lo)
    grid_n = 40
    step = (hi - lo) / grid_n
    prev_x = lo
    prev_f = f_lo
    for i in range(1, grid_n + 1):
        cur_x = lo + i * step
        cur_f = sp_gap(cur_x)
        if prev_f * cur_f <= 0.0:
            return _bisect(sp_gap, prev_x, cur_x, tol=1e-11)
        prev_x, prev_f = cur_x, cur_f
    raise ValueError(f"Could not bracket dynamic V_B for C={coupon}, gamma={gamma}.")


@dataclass(frozen=True)
class DynamicSummary:
    coupon: float
    vb: float
    vu: float
    gamma: float
    debt: float
    equity: float
    e_pre: float
    leverage_pct: float
    spread_bps: float
    recovery_pct: float
    tax_adv_pct: float


def solve_dynamic_optimal(p: GJLParams) -> DynamicSummary:
    """Maximize pre-issuance equity E(V_0-) over (C, gamma) subject to smooth pasting at V_B."""

    def obj(c: float, vu: float) -> float:
        gamma = vu / p.v0
        if c <= 0.1 or c >= 5.0 or gamma <= 1.10 or gamma >= 3.0:
            return -1e9
        try:
            vb = dynamic_vb_given_c_gamma(c, gamma, p)
        except ValueError:
            return -1e9
        if vb <= 0.0 or vb >= p.v0:
            return -1e9
        _, e_pre, _, _ = dynamic_claims_for_boundaries(c, vb, gamma, p)
        return e_pre

    # Coarse grid seed + 2D Nelder-Mead refinement
    best_pt = (1.85, 170.0)
    best_val = -1e9
    for c_g in (1.6, 1.85, 2.1):
        for vu_g in (160.0, 170.0, 180.0):
            val = obj(c_g, vu_g)
            if val > best_val:
                best_val = val
                best_pt = (c_g, vu_g)

    c_star, vu_star = _nelder_mead_max(obj, best_pt, step=(0.08, 4.0), tol=1e-7)
    gamma_star = vu_star / p.v0
    vb_star = dynamic_vb_given_c_gamma(c_star, gamma_star, p)
    D0, e_pre, e_post, de_vb = dynamic_claims_for_boundaries(c_star, vb_star, gamma_star, p)
    assert abs(de_vb) < 1e-7, f"Dynamic smooth-pasting residual too large: {de_vb}"

    rf_pretax = p.r / (1.0 - p.tau_i)
    rec_payoff = (1.0 - p.alpha) * p.K * vb_star
    unlev_eq = p.K * p.v0

    return DynamicSummary(
        coupon=c_star,
        vb=vb_star,
        vu=vu_star,
        gamma=gamma_star,
        debt=D0,
        equity=e_post,
        e_pre=e_pre,
        leverage_pct=100.0 * D0 / e_pre,
        spread_bps=((c_star / D0) - rf_pretax) * 1e4,
        recovery_pct=100.0 * rec_payoff / D0,
        tax_adv_pct=100.0 * (e_pre - unlev_eq) / unlev_eq,
    )


# ---------------------------------------------------------------------------
# Verification Suite: Table 1 (Static) and Table 2 (Dynamic)
# ---------------------------------------------------------------------------


def run_verification() -> None:
    # Sanity check on closed-form static full-offset (eqs. 35-40) vs numerical static solver with eps=1
    p_full = GJLParams(eps=1.0, payout_coupon_coef=0.0)
    c_cf, vb_cf, adv_cf = static_full_offset_closed_form(p_full)
    num_cf = solve_static_optimal(p_full)
    assert abs(c_cf - num_cf.coupon) < 1e-5
    assert abs(vb_cf - num_cf.vb) < 1e-5
    assert abs(adv_cf - num_cf.tax_adv_pct) < 1e-4

    # Table 1 (p. 498): Static Model
    t1_cases = [
        ("Base", GJLParams(), (2.52, 29.4, 49.8, 221, 52.9, 6.3)),
        ("alpha=.03", GJLParams(alpha=0.03), (2.62, 30.6, 51.3, 228, 54.2, 6.5)),
        ("alpha=.10", GJLParams(alpha=0.10), (2.29, 26.9, 46.3, 207, 49.6, 5.7)),
        ("tau_c=.33", GJLParams(tau_c=0.33), (2.42, 28.1, 47.8, 205, 53.2, 5.1)),
        ("tau_c=.37", GJLParams(tau_c=0.37), (2.60, 30.6, 51.6, 237, 52.5, 7.5)),
        ("sigma=.23", GJLParams(sigma=0.23), (2.55, 31.3, 51.5, 199, 54.1, 6.8)),
        ("sigma=.27", GJLParams(sigma=0.27), (2.48, 27.7, 48.1, 245, 51.6, 5.9)),
        ("r=.040", GJLParams(r=0.040, payout_base=0.030), (2.46, 30.2, 52.2, 235, 51.6, 6.6)),
        ("r=.050", GJLParams(r=0.050, payout_base=0.040), (2.56, 28.65, 47.6, 207, 54.0, 6.0)),
        ("eps=.3", GJLParams(eps=0.30), (2.36, 29.1, 47.7, 206, 54.8, 5.9)),
        ("eps=.7", GJLParams(eps=0.70), (2.80, 30.4, 53.5, 250, 50.6, 6.9)),
    ]

    print("Table 1 Replication (GJL 2001 Static Model, p. 498):")
    for label, p_case, (c_e, vb_e, lev_e, spr_e, rec_e, adv_e) in t1_cases:
        res = solve_static_optimal(p_case)
        assert abs(res.coupon - c_e) < 0.02, f"T1 coupon {label}: {res.coupon:.3f} vs {c_e}"
        assert abs(res.vb - vb_e) < 0.15, f"T1 VB {label}: {res.vb:.2f} vs {vb_e}"
        assert abs(res.leverage_pct - lev_e) < 0.25, f"T1 lev {label}: {res.leverage_pct:.2f} vs {lev_e}"
        assert abs(res.spread_bps - spr_e) < 2.0, f"T1 spread {label}: {res.spread_bps:.2f} vs {spr_e}"
        assert abs(res.recovery_pct - rec_e) < 0.25, f"T1 rec {label}: {res.recovery_pct:.2f} vs {rec_e}"
        assert abs(res.tax_adv_pct - adv_e) < 0.15, f"T1 adv {label}: {res.tax_adv_pct:.2f} vs {adv_e}"
        print(
            f"  {label:10s} | C={res.coupon:4.2f} ({c_e:4.2f}) | VB={res.vb:5.2f} ({vb_e:5.2f}) | "
            f"L={res.leverage_pct:4.1f}% ({lev_e:4.1f}%) | YS={res.spread_bps:5.1f} ({spr_e:3d}) | "
            f"Rec={res.recovery_pct:4.1f}% ({rec_e:4.1f}%) | Adv={res.tax_adv_pct:4.2f}% ({adv_e:3.1f}%)"
        )

    # Table 2 (p. 506): Dynamic Upward-Restructuring Model
    t2_cases = [
        ("Base", GJLParams(), (1.85, 21.78, 169.74, 37.14, 193.55, 51.43, 8.31)),
        ("alpha=.03", GJLParams(alpha=0.03), (1.92, 22.55, 169.08, 38.24, 198.43, 52.67, 8.59)),
        ("alpha=.10", GJLParams(alpha=0.10), (1.70, 20.05, 171.30, 34.63, 182.72, 48.39, 7.69)),
        ("tau_c=.33", GJLParams(tau_c=0.33), (1.80, 21.07, 176.30, 36.07, 180.38, 51.97, 6.76)),
        ("tau_c=.37", GJLParams(tau_c=0.37), (1.89, 22.38, 164.48, 38.04, 205.87, 50.81, 9.97)),
        ("sigma=.23", GJLParams(sigma=0.23), (1.93, 23.80, 165.35, 39.40, 173.86, 52.82, 8.65)),
        ("sigma=.27", GJLParams(sigma=0.27), (1.78, 19.95, 174.08, 35.04, 214.13, 50.07, 8.00)),
        ("r=.040", GJLParams(r=0.040, payout_base=0.030), (1.75, 21.59, 170.61, 37.84, 202.11, 49.75, 8.98)),
        ("r=.050", GJLParams(r=0.050, payout_base=0.040), (1.94, 21.78, 168.91, 36.28, 183.69, 52.92, 7.74)),
        ("eps=.3", GJLParams(eps=0.30), (1.74, 21.55, 170.82, 35.55, 180.98, 53.36, 7.90)),
        ("eps=.7", GJLParams(eps=0.70), (2.06, 22.50, 168.19, 39.93, 216.01, 49.10, 9.01)),
    ]

    print("\nTable 2 Replication (GJL 2001 Dynamic Model, p. 506):")
    for label, p_case, (c_e, vb_e, vu_e, lev_e, spr_e, rec_e, adv_e) in t2_cases:
        res = solve_dynamic_optimal(p_case)
        assert abs(res.coupon - c_e) < 0.02, f"T2 coupon {label}: {res.coupon:.3f} vs {c_e}"
        assert abs(res.vb - vb_e) < 0.15, f"T2 VB {label}: {res.vb:.2f} vs {vb_e}"
        assert abs(res.vu - vu_e) < 0.50, f"T2 VU {label}: {res.vu:.2f} vs {vu_e}"
        assert abs(res.leverage_pct - lev_e) < 0.25, f"T2 lev {label}: {res.leverage_pct:.2f} vs {lev_e}"
        assert abs(res.spread_bps - spr_e) < 1.5, f"T2 spread {label}: {res.spread_bps:.2f} vs {spr_e}"
        assert abs(res.recovery_pct - rec_e) < 0.25, f"T2 rec {label}: {res.recovery_pct:.2f} vs {rec_e}"
        assert abs(res.tax_adv_pct - adv_e) < 0.10, f"T2 adv {label}: {res.tax_adv_pct:.2f} vs {adv_e}"
        print(
            f"  {label:10s} | C={res.coupon:4.2f} ({c_e:4.2f}) | VB={res.vb:5.2f} ({vb_e:5.2f}) | "
            f"VU={res.vu:6.2f} ({vu_e:6.2f}) | L={res.leverage_pct:5.2f}% ({lev_e:5.2f}%) | "
            f"YS={res.spread_bps:6.2f} ({spr_e:6.2f}) | Rec={res.recovery_pct:5.2f}% ({rec_e:5.2f}%) | "
            f"Adv={res.tax_adv_pct:4.2f}% ({adv_e:4.2f}%)"
        )

    print("\nAll Goldstein, Ju, and Leland (2001) Table 1 and Table 2 replications passed.")


if __name__ == "__main__":
    run_verification()
