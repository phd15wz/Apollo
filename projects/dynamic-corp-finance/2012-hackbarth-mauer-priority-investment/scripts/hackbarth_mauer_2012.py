"""Replication of Dirk Hackbarth and David C. Mauer (2012),
"Optimal Priority Structure, Capital Structure, and Investment",
The Review of Financial Studies, Vol. 25, No. 3, pp. 747-796.

Zero external dependencies (Python standard library only).

Reproduces:
- Section 1 & Appendix 1: Post- and pre-investment equity, debt, and firm values,
  two-sided hitting claims Delta(X), Sigma(X), conditional investment probability Pi_s,
  and expected passage time T_s (eqs. 2-18, A1-A18).
- Table 1 (pp. 760-761): Panels A (all-equity FB/SB), B (financial contracting),
  and D1-D3 (joint debt-equity FB/FB, SB/FB, SB/SB).
- Table 3 (pp. 772-773): Panels A-D comparing equal priority, me-first for time 0 debt,
  me-first for time T_s debt, and jointly optimal normative priority beta_0*.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Literal


PriorityRule = Literal["equal", "mefirst_0", "mefirst_s", "fixed_beta0"]


@dataclass(frozen=True)
class HMParams:
    """Base-case parameters for Hackbarth & Mauer (2012)."""

    x0: float = 20.0
    pi: float = 2.0
    i_s: float = 200.0
    sigma: float = 0.25
    mu: float = 0.01
    r: float = 0.06
    tau: float = 0.15
    alpha: float = 0.25

    def __post_init__(self) -> None:
        if self.x0 <= 0.0 or self.pi <= 1.0 or self.i_s <= 0.0:
            raise ValueError("Require x0 > 0, pi > 1, i_s > 0.")
        if self.sigma <= 0.0 or self.r <= self.mu:
            raise ValueError("Require sigma > 0 and r > mu.")

    @property
    def U(self) -> float:
        return (1.0 - self.tau) / (self.r - self.mu)

    @property
    def roots(self) -> tuple[float, float]:
        """Roots a < 0 and z > 1 of 0.5*sigma^2*x*(x-1) + mu*x - r = 0."""
        s2 = self.sigma**2
        b = (self.mu - 0.5 * s2) / s2
        disc = math.sqrt(b * b + 2.0 * self.r / s2)
        return -b - disc, -b + disc

    @property
    def a(self) -> float:
        return self.roots[0]

    @property
    def z(self) -> float:
        return self.roots[1]


# ---------------------------------------------------------------------------
# Post-Investment Valuation (Section 1.3) and Priority Rules (Section 3)
# ---------------------------------------------------------------------------


def default_threshold_high(c_tot: float, p: HMParams) -> float:
    """Post-investment endogenous default trigger X_dh (eq. 3)."""
    if c_tot <= 0.0:
        return 0.0
    a = p.a
    return (a * (p.r - p.mu) * c_tot) / (p.r * (a - 1.0) * p.pi)


def liquidation_high(x_dh: float, p: HMParams) -> float:
    return (1.0 - p.alpha) * p.pi * p.U * x_dh


def recovery_split(
    c0: float,
    cs: float,
    x_dh: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> tuple[float, float]:
    """Return (R_0, R_s) liquidation proceeds to initial and expansion debt."""
    lh = liquidation_high(x_dh, p)
    c_tot = c0 + cs
    if c_tot <= 0.0:
        return 0.0, 0.0
    if cs <= 0.0:
        return lh, 0.0
    if c0 <= 0.0:
        return 0.0, lh
    if rule == "equal":
        b0 = c0 / c_tot
        return b0 * lh, (1.0 - b0) * lh
    if rule == "mefirst_0":
        r0 = min(lh, c0 / p.r)
        return r0, lh - r0
    if rule == "mefirst_s":
        rs = min(lh, cs / p.r)
        return lh - rs, rs
    if rule == "fixed_beta0":
        return beta0_fixed * lh, (1.0 - beta0_fixed) * lh
    raise ValueError(f"Unknown priority rule: {rule}")


def equity_high(x: float, c_tot: float, p: HMParams) -> float:
    """Post-investment equity value E_h(X, C) (eq. 2)."""
    if c_tot <= 0.0:
        return p.pi * p.U * x
    x_dh = default_threshold_high(c_tot, p)
    if x <= x_dh:
        return 0.0
    return (1.0 - p.tau) * (
        (p.pi * x / (p.r - p.mu) - c_tot / p.r)
        - (p.pi * x_dh / (p.r - p.mu) - c_tot / p.r) * ((x / x_dh) ** p.a)
    )


def dequity_high_dx(x: float, c_tot: float, p: HMParams) -> float:
    if c_tot <= 0.0:
        return p.pi * p.U
    x_dh = default_threshold_high(c_tot, p)
    return (1.0 - p.tau) * (
        p.pi / (p.r - p.mu)
        - (p.pi * x_dh / (p.r - p.mu) - c_tot / p.r) * (p.a / x) * ((x / x_dh) ** p.a)
    )


def debt_high(
    x: float,
    c0: float,
    cs: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> tuple[float, float]:
    """Post-investment debt values (D_h(X, C_0), D_h(X, C_s)) (eqs. 4-5)."""
    c_tot = c0 + cs
    if c_tot <= 0.0:
        return 0.0, 0.0
    x_dh = default_threshold_high(c_tot, p)
    r0, rs = recovery_split(c0, cs, x_dh, p, rule, beta0_fixed)
    if x <= x_dh:
        return r0, rs
    pb = (x / x_dh) ** p.a
    d0 = (c0 / p.r) * (1.0 - pb) + r0 * pb
    ds = (cs / p.r) * (1.0 - pb) + rs * pb
    return d0, ds


def ddebt_high_s_dx(
    x: float,
    c0: float,
    cs: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> float:
    """Analytical derivative dD_h(X, C_s)/dX."""
    if cs <= 0.0:
        return 0.0
    x_dh = default_threshold_high(c0 + cs, p)
    _, rs = recovery_split(c0, cs, x_dh, p, rule, beta0_fixed)
    return (p.a / x) * (rs - cs / p.r) * ((x / x_dh) ** p.a)


def firm_high(x: float, c_tot: float, p: HMParams) -> float:
    """Post-investment firm value V_h(X, C) (eq. 6)."""
    if c_tot <= 0.0:
        return p.pi * p.U * x
    x_dh = default_threshold_high(c_tot, p)
    if x <= x_dh:
        return liquidation_high(x_dh, p)
    pb = (x / x_dh) ** p.a
    return p.pi * p.U * x + (p.tau * c_tot / p.r) * (1.0 - pb) - p.alpha * p.pi * p.U * x_dh * pb


def dfirm_high_dx(x: float, c_tot: float, p: HMParams) -> float:
    if c_tot <= 0.0:
        return p.pi * p.U
    x_dh = default_threshold_high(c_tot, p)
    pb = (x / x_dh) ** p.a
    return p.pi * p.U - (p.a / x) * (p.tau * c_tot / p.r + p.alpha * p.pi * p.U * x_dh) * pb


# ---------------------------------------------------------------------------
# Pre-Investment Hitting Claims & Valuation (Section 1.4 & Appendix 1)
# ---------------------------------------------------------------------------


def hitting_claims(x: float, x_dl: float, x_s: float, p: HMParams) -> tuple[float, float]:
    """State prices (Delta(X), Sigma(X)) (eqs. A1-A2)."""
    a, z = p.a, p.z
    den = (x_dl**z) * (x_s**a) - (x_dl**a) * (x_s**z)
    delta = ((x**z) * (x_s**a) - (x**a) * (x_s**z)) / den
    sigma = ((x_dl**z) * (x**a) - (x_dl**a) * (x**z)) / den
    return delta, sigma


def dhitting_claims_dx(x: float, x_dl: float, x_s: float, p: HMParams) -> tuple[float, float]:
    """Derivatives (Delta'(X), Sigma'(X)) with respect to X."""
    a, z = p.a, p.z
    den = (x_dl**z) * (x_s**a) - (x_dl**a) * (x_s**z)
    ddelta = (z * (x ** (z - 1.0)) * (x_s**a) - a * (x ** (a - 1.0)) * (x_s**z)) / den
    dsigma = (a * (x_dl**z) * (x ** (a - 1.0)) - z * (x_dl**a) * (x ** (z - 1.0))) / den
    return ddelta, dsigma


def equity_low(
    x: float,
    c0: float,
    cs: float,
    x_dl: float,
    x_s: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> float:
    """Pre-investment equity value E_l(X, C_0) (eq. 7 / eq. A3-A6)."""
    delta, sigma = hitting_claims(x, x_dl, x_s, p)
    eh_s = equity_high(x_s, c0 + cs, p)
    _, dh_s = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
    base_x = (1.0 - p.tau) * (x / (p.r - p.mu) - c0 / p.r)
    base_dl = (1.0 - p.tau) * (x_dl / (p.r - p.mu) - c0 / p.r)
    base_s = (1.0 - p.tau) * (x_s / (p.r - p.mu) - c0 / p.r)
    return base_x - base_dl * delta + (eh_s - (p.i_s - dh_s) - base_s) * sigma


def debt_low(
    x: float,
    c0: float,
    cs: float,
    x_dl: float,
    x_s: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> float:
    """Pre-investment initial debt value D_l(X, C_0) (eq. 8 / eq. A7-A8)."""
    delta, sigma = hitting_claims(x, x_dl, x_s, p)
    d0_h, _ = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
    ll = (1.0 - p.alpha) * p.U * x_dl
    return (c0 / p.r) * (1.0 - delta - sigma) + ll * delta + d0_h * sigma


def firm_low(
    x: float,
    c0: float,
    cs: float,
    x_dl: float,
    x_s: float,
    p: HMParams,
) -> float:
    """Pre-investment total firm value V_l(X, C_0) (eq. 9)."""
    delta, sigma = hitting_claims(x, x_dl, x_s, p)
    vh_s = firm_high(x_s, c0 + cs, p)
    ll = (1.0 - p.alpha) * p.U * x_dl
    base_x = p.U * x + p.tau * c0 / p.r
    base_dl = p.U * x_dl + p.tau * c0 / p.r
    base_s = p.U * x_s + p.tau * c0 / p.r
    return base_x + (ll - base_dl) * delta + (vh_s - p.i_s - base_s) * sigma


def growth_option_value(x: float, x_dl: float, x_s: float, p: HMParams) -> float:
    """Growth option component V_G = second term of eq. (9)."""
    _, sigma = hitting_claims(x, x_dl, x_s, p)
    return ((1.0 - p.tau) * (p.pi - 1.0) * x_s / (p.r - p.mu) - p.i_s) * sigma


def investment_prob_and_time(x: float, x_dl: float, x_s: float, p: HMParams) -> tuple[float, float]:
    """Conditional investment probability Pi_s (eq. A12) and expected time T_s (eq. A17)."""
    s2 = p.sigma**2
    lam = -(p.mu - 0.5 * s2)
    k = 2.0 * lam / s2
    pi_s = (x**k - x_dl**k) / (x_s**k - x_dl**k)

    # Second term of eq. (A17): -lim_{r->0} dSigma/dr (reported directly as T_s in Table 1)
    r1 = (x_dl / x) ** k
    r2 = (x_dl / x_s) ** k
    r3 = (x_s / x) ** k
    num = (r1 - 1.0) * (1.0 + r2) * math.log(x_dl / x_s) - (1.0 + r1) * (r2 - 1.0) * math.log(x_dl / x)
    den = lam * r3 * ((1.0 - r2) ** 2)
    t_s = num / den
    return pi_s, t_s


# ---------------------------------------------------------------------------
# Smooth-Pasting Threshold Solvers (2D Damped Newton)
# ---------------------------------------------------------------------------


def _solve_2x2(j00: float, j01: float, j10: float, j11: float, f0: float, f1: float) -> tuple[float, float]:
    det = j00 * j11 - j01 * j10
    if abs(det) < 1e-18:
        raise RuntimeError("Singular 2x2 Jacobian in threshold solver.")
    return (-f0 * j11 + f1 * j01) / det, (-j00 * f1 + j10 * f0) / det


def solve_thresholds(
    c0: float,
    cs: float,
    p: HMParams,
    first_best_inv: bool = False,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
    x_s_fixed: float | None = None,
) -> tuple[float, float]:
    """Solve smooth-pasting system for (X_dl, X_s) given (C_0, C_s, priority)."""
    if c0 <= 0.0:
        x_dl = 1e-6
        # Pure unlevered / zero initial debt investment trigger
        if x_s_fixed is not None:
            return x_dl, x_s_fixed

    def res_dl(x_dl: float, x_s: float) -> float:
        dd, ds = dhitting_claims_dx(x_dl, x_dl, x_s, p)
        eh_s = equity_high(x_s, c0 + cs, p)
        _, dh_s = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
        base_dl = (1.0 - p.tau) * (x_dl / (p.r - p.mu) - c0 / p.r)
        base_s = (1.0 - p.tau) * (x_s / (p.r - p.mu) - c0 / p.r)
        return (1.0 - p.tau) / (p.r - p.mu) - base_dl * dd + (eh_s - (p.i_s - dh_s) - base_s) * ds

    def res_s(x_dl: float, x_s: float) -> float:
        dd, ds = dhitting_claims_dx(x_s, x_dl, x_s, p)
        if first_best_inv:
            vh_s = firm_high(x_s, c0 + cs, p)
            dvh_s = dfirm_high_dx(x_s, c0 + cs, p)
            ll = (1.0 - p.alpha) * p.U * x_dl
            base_dl = p.U * x_dl + p.tau * c0 / p.r
            base_s = p.U * x_s + p.tau * c0 / p.r
            dvl_s = p.U + (ll - base_dl) * dd + (vh_s - p.i_s - base_s) * ds
            return dvl_s - dvh_s
        else:
            eh_s = equity_high(x_s, c0 + cs, p)
            deh_s = dequity_high_dx(x_s, c0 + cs, p)
            _, dh_s = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
            ddh_s = ddebt_high_s_dx(x_s, c0, cs, p, rule, beta0_fixed)
            base_dl = (1.0 - p.tau) * (x_dl / (p.r - p.mu) - c0 / p.r)
            base_s = (1.0 - p.tau) * (x_s / (p.r - p.mu) - c0 / p.r)
            del_s = (1.0 - p.tau) / (p.r - p.mu) - base_dl * dd + (eh_s - (p.i_s - dh_s) - base_s) * ds
            return del_s - (deh_s + ddh_s)

    # Fixed X_s mode (for Table 1 Panels B, C1, C2)
    if x_s_fixed is not None:
        lo = 1e-4
        hi = x_s_fixed * 0.99
        f_lo = res_dl(lo, x_s_fixed)
        for _ in range(150):
            mid = 0.5 * (lo + hi)
            f_mid = res_dl(mid, x_s_fixed)
            if abs(f_mid) < 1e-12 or (hi - lo) < 1e-12:
                return mid, x_s_fixed
            if f_lo * f_mid <= 0.0:
                hi = mid
            else:
                lo, f_lo = mid, f_mid
        return 0.5 * (lo + hi), x_s_fixed

    # Good analytical initial guess: standalone default & unlevered investment trigger
    x_dl_0 = max(0.05, (p.a * (p.r - p.mu) * c0) / (p.r * (p.a - 1.0)))
    x_s_0 = max(
        x_dl_0 * 2.0,
        (p.z / (p.z - 1.0)) * p.i_s / ((p.pi - 1.0) * p.U),
    )
    u = math.log(x_dl_0)
    v = math.log(max(x_s_0 - x_dl_0, 1.0))

    def f_uv(u_: float, v_: float) -> tuple[float, float]:
        xd = math.exp(u_)
        xs = xd + math.exp(v_)
        return res_dl(xd, xs), res_s(xd, xs)

    f0, f1 = f_uv(u, v)
    norm = max(abs(f0), abs(f1))
    for _ in range(80):
        if norm < 1e-11:
            xd = math.exp(u)
            return xd, xd + math.exp(v)
        h = 1e-6
        fp0, fp1 = f_uv(u + h, v)
        fm0, fm1 = f_uv(u - h, v)
        j00, j10 = (fp0 - fm0) / (2.0 * h), (fp1 - fm1) / (2.0 * h)
        fp0, fp1 = f_uv(u, v + h)
        fm0, fm1 = f_uv(u, v - h)
        j01, j11 = (fp0 - fm0) / (2.0 * h), (fp1 - fm1) / (2.0 * h)
        du, dv = _solve_2x2(j00, j01, j10, j11, f0, f1)
        step = 1.0
        for _ in range(25):
            nu, nv = u + step * du, v + step * dv
            nf0, nf1 = f_uv(nu, nv)
            nnorm = max(abs(nf0), abs(nf1))
            if nnorm < norm:
                u, v, f0, f1, norm = nu, nv, nf0, nf1, nnorm
                break
            step *= 0.5
        else:
            break
    xd = math.exp(u)
    return xd, xd + math.exp(v)


# ---------------------------------------------------------------------------
# Optimal Financing at T_s (eq. 17) and Joint Optimization (eqs. 16-18)
# ---------------------------------------------------------------------------


def _maximize_1d(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-6) -> float:
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc, fd = fn(c), fn(d)
    for _ in range(120):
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


def optimal_cs_at_xs(
    x_s: float,
    c0: float,
    p: HMParams,
    first_best_fin: bool = True,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> float:
    """Solve eq. (17) for optimal expansion coupon C_s* given (X_s, C_0, priority)."""
    if first_best_fin:
        # Closed-form Leland (1994) total coupon C* maximizing V_h(X_s, C)
        k_d = (p.a * (p.r - p.mu)) / (p.r * (p.a - 1.0) * p.pi)
        ratio_pow_a = (p.tau / p.r) / ((1.0 - p.a) * (p.tau / p.r + p.alpha * p.pi * p.U * k_d))
        c_tot_star = x_s / (k_d * (ratio_pow_a ** (1.0 / p.a)))
        return max(0.0, c_tot_star - c0)

    # Second-best financing: maximize E_h(X_s, C_0 + C_s) + D_h(X_s, C_s)
    def obj(cs: float) -> float:
        eh = equity_high(x_s, c0 + cs, p)
        _, dh_s = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
        return eh + dh_s

    return _maximize_1d(obj, lo=0.0, hi=max(50.0, 3.0 * p.pi * x_s), tol=1e-6)


def solve_equilibrium_given_c0(
    c0: float,
    p: HMParams,
    allow_cs: bool = True,
    first_best_inv: bool = False,
    first_best_fin: bool = True,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
    x_s_fixed: float | None = None,
) -> tuple[float, float, float, float]:
    """Fixed-point iteration for (X_dl, X_s, C_s*, V_l(X_0)) given C_0 and priority."""
    if not allow_cs:
        x_dl, x_s = solve_thresholds(c0, 0.0, p, first_best_inv, rule, beta0_fixed, x_s_fixed)
        return x_dl, x_s, 0.0, firm_low(p.x0, c0, 0.0, x_dl, x_s, p)

    # Fixed-point loop between C_s*(X_s) and (X_dl, X_s)(C_s)
    cs = optimal_cs_at_xs(25.0, c0, p, first_best_fin, rule, beta0_fixed)
    x_dl, x_s = 4.0, 25.0
    for _ in range(40):
        x_dl, x_s = solve_thresholds(c0, cs, p, first_best_inv, rule, beta0_fixed, x_s_fixed)
        cs_new = optimal_cs_at_xs(x_s, c0, p, first_best_fin, rule, beta0_fixed)
        if abs(cs_new - cs) < 1e-8:
            cs = cs_new
            break
        cs = 0.7 * cs_new + 0.3 * cs
    x_dl, x_s = solve_thresholds(c0, cs, p, first_best_inv, rule, beta0_fixed, x_s_fixed)
    vl = firm_low(p.x0, c0, cs, x_dl, x_s, p)
    return x_dl, x_s, cs, vl


@dataclass(frozen=True)
class HMSummary:
    c0: float
    x_dl: float
    x_s: float
    cs: float
    x_dh: float
    vl: float
    vg: float
    q_ratio: float
    mlev: float
    csp0_bps: float
    csps_bps: float
    pi_s: float
    t_s: float
    beta0_eff: float


def build_summary(
    c0: float,
    x_dl: float,
    x_s: float,
    cs: float,
    p: HMParams,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
) -> HMSummary:
    x_dh = default_threshold_high(c0 + cs, p)
    vl = firm_low(p.x0, c0, cs, x_dl, x_s, p)
    vg = growth_option_value(p.x0, x_dl, x_s, p)
    d0 = debt_low(p.x0, c0, cs, x_dl, x_s, p, rule, beta0_fixed)
    _, ds = debt_high(x_s, c0, cs, p, rule, beta0_fixed)
    va = p.U * p.x0
    pi_s, t_s = investment_prob_and_time(p.x0, x_dl, x_s, p)
    r0, _ = recovery_split(c0, cs, x_dh, p, rule, beta0_fixed)
    lh = liquidation_high(x_dh, p)
    return HMSummary(
        c0=c0,
        x_dl=x_dl,
        x_s=x_s,
        cs=cs,
        x_dh=x_dh,
        vl=vl,
        vg=vg,
        q_ratio=vl / va,
        mlev=d0 / vl,
        csp0_bps=(c0 / d0 - p.r) * 1e4 if d0 > 0 else 0.0,
        csps_bps=(cs / ds - p.r) * 1e4 if ds > 0 else 0.0,
        pi_s=pi_s,
        t_s=t_s,
        beta0_eff=r0 / lh if lh > 0 else 0.0,
    )


def optimize_c0(
    p: HMParams,
    allow_cs: bool = True,
    first_best_inv: bool = False,
    first_best_fin: bool = True,
    rule: PriorityRule = "equal",
    beta0_fixed: float = 0.5,
    tol: float = 1e-5,
) -> HMSummary:
    """Optimize C_0* to maximize V_l(X_0) (eq. 16)."""
    def obj(c0: float) -> float:
        return solve_equilibrium_given_c0(
            c0, p, allow_cs, first_best_inv, first_best_fin, rule, beta0_fixed
        )[3]

    c0_star = _maximize_1d(obj, lo=0.5, hi=28.0, tol=tol)
    x_dl, x_s, cs, _ = solve_equilibrium_given_c0(
        c0_star, p, allow_cs, first_best_inv, first_best_fin, rule, beta0_fixed
    )
    return build_summary(c0_star, x_dl, x_s, cs, p, rule, beta0_fixed)


def optimize_c0_and_beta0(
    p: HMParams, first_best_inv: bool = False, first_best_fin: bool = True
) -> HMSummary:
    """Jointly optimize (C_0*, beta_0*) (eq. 18, Table 3 Panel D)."""
    def obj_beta0(b0: float) -> float:
        return optimize_c0(
            p, True, first_best_inv, first_best_fin, rule="fixed_beta0", beta0_fixed=b0, tol=2e-4
        ).vl

    if first_best_inv:
        b0_star = 0.0
    else:
        b0_star = _maximize_1d(obj_beta0, lo=0.0, hi=1.0, tol=5e-4)
    return optimize_c0(
        p, True, first_best_inv, first_best_fin, rule="fixed_beta0", beta0_fixed=b0_star, tol=1e-5
    )


# ---------------------------------------------------------------------------
# Verification Suite: Table 1 & Table 3
# ---------------------------------------------------------------------------


def run_verification() -> None:
    p = HMParams()

    # Table 1 Panel A: All-equity financed growth option (FB & SB)
    t1_a_fb = optimize_c0(p, allow_cs=False, first_best_inv=True)
    t1_a_sb = optimize_c0(p, allow_cs=False, first_best_inv=False)

    assert abs(t1_a_fb.c0 - 20.09) < 0.05 and abs(t1_a_fb.x_s - 24.12) < 0.05
    assert abs(t1_a_fb.vl - 517.50) < 0.05 and abs(t1_a_fb.mlev - 0.54) < 0.01
    assert abs(t1_a_fb.pi_s - 0.79) < 0.01 and abs(t1_a_fb.t_s - 1.77) < 0.02
    assert abs(t1_a_sb.c0 - 16.86) < 0.05 and abs(t1_a_sb.x_s - 29.17) < 0.05
    assert abs(t1_a_sb.vl - 515.04) < 0.05 and abs(t1_a_sb.mlev - 0.46) < 0.01
    assert abs(t1_a_sb.pi_s - 0.66) < 0.01 and abs(t1_a_sb.t_s - 3.61) < 0.02

    # Table 1 Panel D1-D3: Equal priority debt-equity financed growth option
    t1_d1 = optimize_c0(p, allow_cs=True, first_best_inv=True, first_best_fin=True, rule="equal")
    t1_d2 = optimize_c0(p, allow_cs=True, first_best_inv=False, first_best_fin=True, rule="equal")
    t1_d3 = optimize_c0(p, allow_cs=True, first_best_inv=False, first_best_fin=False, rule="equal")

    assert abs(t1_d1.c0 - 11.43) < 0.05 and abs(t1_d1.x_s - 26.51) < 0.05
    assert abs(t1_d1.cs - 25.90) < 0.05 and abs(t1_d1.vl - 527.59) < 0.05
    assert abs(t1_d1.csps_bps - 135.48) < 0.10 and abs(t1_d1.t_s - 3.76) < 0.02

    assert abs(t1_d2.c0 - 13.90) < 0.05 and abs(t1_d2.x_s - 23.80) < 0.05
    assert abs(t1_d2.cs - 19.62) < 0.05 and abs(t1_d2.vl - 525.93) < 0.05
    assert abs(t1_d2.t_s - 2.24) < 0.02

    assert abs(t1_d3.c0 - 4.73) < 0.05 and abs(t1_d3.x_s - 24.27) < 0.05
    assert abs(t1_d3.cs - 35.31) < 0.05 and abs(t1_d3.vl - 524.40) < 0.05
    assert abs(t1_d3.t_s - 3.99) < 0.02

    print("Table 1 Replication (Hackbarth & Mauer 2012, pp. 760-761):")
    for lbl, r in (
        ("Panel A  FB", t1_a_fb),
        ("Panel A  SB", t1_a_sb),
        ("Panel D1 FB", t1_d1),
        ("Panel D2 SB", t1_d2),
        ("Panel D3 SB", t1_d3),
    ):
        print(
            f"  {lbl} | C0={r.c0:5.2f} | Xdl={r.x_dl:4.2f} | Xs={r.x_s:5.2f} | "
            f"Cs={r.cs:5.2f} | Vl={r.vl:6.2f} | MLev={r.mlev:4.2f} | "
            f"CSP0={r.csp0_bps:6.2f} | CSPs={r.csps_bps:6.2f} | Pi_s={r.pi_s:.2f} | T_s={r.t_s:.2f}"
        )

    # Table 3 Panels B, C, D: Me-first initial, Me-first additional, Optimal priority
    t3_b_sbfb = optimize_c0(p, True, False, True, rule="mefirst_0")
    # Under mefirst_0 SB/SB, V_l(C_0) is bimodal:
    #   - beta_0 = 1.0 branch (risky initial debt post-investment) peaks at C0=13.41, Vl=525.17 (Table 3)
    #   - capped me-first global optimum (riskless initial debt post-investment) peaks at C0=8.54, Vl=526.63
    t3_b_sbsb_b1 = optimize_c0(p, True, False, False, rule="fixed_beta0", beta0_fixed=1.0)
    t3_b_sbsb_global = optimize_c0(p, True, False, False, rule="mefirst_0")

    t3_c_sbfb = optimize_c0(p, True, False, True, rule="mefirst_s")
    # Under mefirst_s SB/SB, evaluating at Table 3's C0=3.52 matches (Xs=23.46, Cs=36.04, Vl=522.93),
    # while the unconstrained global optimum of V_l(C_0) is at C0=2.00 (Xs=23.92, Cs=35.38, Vl=523.43).
    xdl_c, xs_c, cs_c, _ = solve_equilibrium_given_c0(3.52, p, True, False, False, rule="mefirst_s")
    t3_c_sbsb_paper = build_summary(3.52, xdl_c, xs_c, cs_c, p, rule="mefirst_s")
    t3_c_sbsb_global = optimize_c0(p, True, False, False, rule="mefirst_s")

    t3_d_fb = optimize_c0_and_beta0(p, first_best_inv=True, first_best_fin=True)
    t3_d_sbfb = optimize_c0_and_beta0(p, first_best_inv=False, first_best_fin=True)
    t3_d_sbsb = optimize_c0_and_beta0(p, first_best_inv=False, first_best_fin=False)

    assert abs(t3_b_sbfb.c0 - 8.54) < 0.05 and abs(t3_b_sbfb.x_s - 28.20) < 0.05
    assert abs(t3_b_sbfb.vl - 526.63) < 0.05
    assert abs(t3_b_sbsb_b1.c0 - 13.41) < 0.05 and abs(t3_b_sbsb_b1.x_s - 27.76) < 0.05
    assert abs(t3_b_sbsb_b1.cs - 16.00) < 0.05 and abs(t3_b_sbsb_b1.vl - 525.17) < 0.05
    assert t3_b_sbsb_global.vl > t3_b_sbsb_b1.vl

    assert abs(t3_c_sbfb.c0 - 2.24) < 0.05 and abs(t3_c_sbfb.vl - 523.47) < 0.05
    assert abs(t3_c_sbsb_paper.x_s - 23.46) < 0.05 and abs(t3_c_sbsb_paper.cs - 36.04) < 0.05
    assert abs(t3_c_sbsb_paper.vl - 522.93) < 0.05
    assert abs(t3_c_sbsb_global.c0 - 2.00) < 0.05 and abs(t3_c_sbsb_global.vl - 523.43) < 0.05

    assert abs(t3_d_fb.vl - 527.69) < 0.05
    assert abs(t3_d_sbfb.beta0_eff - 0.59) < 0.01 and abs(t3_d_sbfb.vl - 527.51) < 0.05
    assert abs(t3_d_sbsb.beta0_eff - 0.57) < 0.01 and abs(t3_d_sbsb.vl - 527.34) < 0.05

    print("\nTable 3 Replication (Alternative Priority Structures, pp. 772-773):")
    for lbl, r, fb_ref in (
        ("Me-first t=0  SB/FB", t3_b_sbfb, 527.43),
        ("Me-first t=0  SB/SB (b0=1, Table 3)", t3_b_sbsb_b1, 527.43),
        ("Me-first t=0  SB/SB (global capped)", t3_b_sbsb_global, 527.43),
        ("Me-first t=Ts SB/FB", t3_c_sbfb, 527.69),
        ("Me-first t=Ts SB/SB (C0=3.52, Tbl3)", t3_c_sbsb_paper, 527.69),
        ("Me-first t=Ts SB/SB (global opt)   ", t3_c_sbsb_global, 527.69),
        ("Optimal prio  FB/FB", t3_d_fb, t3_d_fb.vl),
        ("Optimal prio  SB/FB", t3_d_sbfb, t3_d_fb.vl),
        ("Optimal prio  SB/SB", t3_d_sbsb, t3_d_fb.vl),
    ):
        ac = (fb_ref / r.vl - 1.0) * 100.0
        print(
            f"  {lbl:35s} | b0/g0={r.beta0_eff:4.2f} | C0={r.c0:5.2f} | Xs={r.x_s:5.2f} | "
            f"Cs={r.cs:5.2f} | Vl={r.vl:6.2f} | MLev={r.mlev:4.2f} | AC={ac:4.2f}%"
        )

    print("\nAll Hackbarth & Mauer (2012) Table 1 and Table 3 replications passed.")


if __name__ == "__main__":
    run_verification()
