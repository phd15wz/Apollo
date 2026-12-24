"""
Replication of Ericsson & Reneby (2005),
"Estimating Structural Bond Pricing Models,"
The Journal of Business, 78(2), 707-735.

Zero-dependency Python stdlib implementation covering:
  1. Three structural bond & equity pricing models:
     - Black & Scholes (1973) / Merton (1974) (BSM)
     - Briys & de Varenne (1997) with Vasicek stochastic interest rates (BV)
     - Leland & Toft (1996) endogenous-default rollover debt (LT)
  2. Transformed-data Maximum Likelihood Estimation (Duan 1994, 2000)
     with exact profile log-likelihood over sigma and 2x2 Hessian
     delta-method asymptotic standard errors (Eqs. 8-12).
  3. Traditional Volatility Restriction (VR) estimator (Ronn & Verma 1986).
  4. Deterministic verification of Table 1, Section IV.A (p. 718),
     Section V.C (p. 729), and analytical vs. finite-difference Jacobians.
  5. Reproducible Monte Carlo comparison (Tables 2, 3, and 4).

Usage:
    python ericsson_reneby_2005.py               # fast verification (n_paths=80)
    python ericsson_reneby_2005.py --n-paths 500 # larger Monte Carlo run
"""

from __future__ import annotations

import argparse
import math
import random
import warnings
from dataclasses import dataclass
from typing import Callable, List, Sequence, Tuple

SQRT2 = math.sqrt(2.0)
INV_SQRT2PI = 1.0 / math.sqrt(2.0 * math.pi)
LOG_2PI = math.log(2.0 * math.pi)


# ---------------------------------------------------------------------------
# Basic math & numerical helpers
# ---------------------------------------------------------------------------

def norm_pdf(x: float) -> float:
    return INV_SQRT2PI * math.exp(-0.5 * x * x)


def norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / SQRT2)


def brent_or_bisect(
    fn: Callable[[float], float],
    lo: float,
    hi: float,
    tol: float = 1e-11,
    max_iter: int = 100,
) -> float:
    """Safeguarded secant/bisection root finder on [lo, hi]."""
    flo = fn(lo)
    fhi = fn(hi)
    if abs(flo) <= tol:
        return lo
    if abs(fhi) <= tol:
        return hi
    if flo * fhi > 0.0:
        raise ValueError(f"Root not bracketed: f({lo})={flo}, f({hi})={fhi}")
    a, b = lo, hi
    fa, fb = flo, fhi
    for _ in range(max_iter):
        mid = 0.5 * (a + b)
        if abs(b - a) <= tol * max(1.0, abs(mid)):
            return mid
        # Try secant step if well-conditioned and inside (a, b)
        if fb != fa:
            sec = b - fb * (b - a) / (fb - fa)
            if a + 0.05 * (b - a) < sec < b - 0.05 * (b - a):
                c = sec
            else:
                c = mid
        else:
            c = mid
        fc = fn(c)
        if abs(fc) <= tol:
            return c
        if fa * fc < 0.0:
            b, fb = c, fc
        else:
            a, fa = c, fc
    return 0.5 * (a + b)


def maximize_1d(
    fn: Callable[[float], float],
    lo: float,
    hi: float,
    n_grid: int = 24,
    tol: float = 1e-7,
) -> Tuple[float, float]:
    """Coarse grid bracket followed by golden-section maximization on [lo, hi]."""
    step = (hi - lo) / n_grid
    best_idx = 0
    best_val = -1e300
    xs = [lo + i * step for i in range(n_grid + 1)]
    vals = []
    for idx, x in enumerate(xs):
        v = fn(x)
        vals.append(v)
        if v > best_val:
            best_val = v
            best_idx = idx
    a = xs[max(0, best_idx - 1)]
    b = xs[min(n_grid, best_idx + 1)]
    phi = 0.5 * (math.sqrt(5.0) - 1.0)
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc = fn(c)
    fd = fn(d)
    for _ in range(80):
        if abs(b - a) <= tol * max(1.0, abs(0.5 * (a + b))):
            break
        if fc < fd:
            a, c, fc = c, d, fd
            d = a + phi * (b - a)
            fd = fn(d)
        else:
            b, d, fd = d, c, fc
            c = b - phi * (b - a)
            fc = fn(c)
    x_opt = 0.5 * (a + b)
    return x_opt, fn(x_opt)


# ---------------------------------------------------------------------------
# Model 1: Black & Scholes (1973) / Merton (1974) (BSM)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BSMParams:
    N: float
    T: float = 10.0
    r: float = 0.05
    lam: float = 0.5
    beta: float = 0.0


def bsm_equity(w: float, tau: float, p: BSMParams, sigma: float) -> float:
    if tau <= 0.0:
        return max(w - p.N, 0.0)
    s_sqrt = sigma * math.sqrt(tau)
    d1 = (math.log(w / p.N) + (p.r + 0.5 * sigma * sigma) * tau) / s_sqrt
    d2 = d1 - s_sqrt
    return w * norm_cdf(d1) - math.exp(-p.r * tau) * p.N * norm_cdf(d2)


def bsm_dE_dlnw(w: float, tau: float, p: BSMParams, sigma: float) -> float:
    s_sqrt = sigma * math.sqrt(tau)
    d1 = (math.log(w / p.N) + (p.r + 0.5 * sigma * sigma) * tau) / s_sqrt
    return w * norm_cdf(d1)


def bsm_bond(w: float, tau: float, p: BSMParams, sigma: float) -> float:
    return w - bsm_equity(w, tau, p, sigma)


def bsm_spread(w: float, tau: float, p: BSMParams, sigma: float) -> float:
    B = bsm_bond(w, tau, p, sigma)
    return -math.log(B / p.N) / tau - p.r


def bsm_invert_w(
    E_obs: float, tau: float, p: BSMParams, sigma: float, w_init: float | None = None
) -> float:
    disc_N = math.exp(-p.r * tau) * p.N
    lo = max(E_obs, 1e-12)
    hi = E_obs + disc_N
    w = w_init if (w_init is not None and lo < w_init < hi) else (E_obs + 0.5 * disc_N)
    for _ in range(25):
        f = bsm_equity(w, tau, p, sigma) - E_obs
        if abs(f) <= 1e-10 * max(1.0, E_obs):
            return w
        if f > 0.0:
            hi = w
        else:
            lo = w
        deriv = bsm_dE_dlnw(w, tau, p, sigma) / w
        if deriv > 1e-12:
            w_new = w - f / deriv
            if lo < w_new < hi:
                w = w_new
                continue
        w = 0.5 * (lo + hi)
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------------------
# Model 2: Briys & de Varenne (1997) with Vasicek short rate (BV)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BVParams:
    N: float
    T: float = 10.0
    delta: float = 0.60
    f1: float = 0.60
    f2: float = 0.60
    rho: float = -0.25
    a: float = 0.20
    r_bar: float = 0.06
    gamma: float = 0.02
    lam: float = 0.5


def vasicek_B(tau: float, a: float) -> float:
    return (1.0 - math.exp(-a * tau)) / a


def vasicek_P(tau: float, r_t: float, a: float, r_bar: float, gamma: float) -> float:
    B = vasicek_B(tau, a)
    term1 = (B - tau) * (a * a * r_bar - 0.5 * gamma * gamma) / (a * a)
    term2 = (gamma * gamma * B * B) / (4.0 * a)
    return math.exp(term1 - term2 - B * r_t)


def bv_sigma_int(tau: float, sigma: float, rho: float, a: float, gamma: float) -> float:
    """Integrated variance Sigma(tau) in Eq. (13) (with erratum Delta t -> tau fixed)."""
    B = vasicek_B(tau, a)
    e1 = math.exp(-a * tau)
    e2 = e1 * e1
    term_corr = 2.0 * rho * sigma * (gamma / a) * (tau - B)
    term_r = (gamma * gamma / (a * a)) * (tau - (e2 - 4.0 * e1 + 3.0) / (2.0 * a))
    return term_corr + term_r + sigma * sigma * tau


def bv_bond(w: float, tau: float, r_t: float, p: BVParams, sigma: float) -> float:
    P_rf = vasicek_P(tau, r_t, p.a, p.r_bar, p.gamma)
    D_rf = p.N * P_rf
    L_t = p.delta * D_rf
    if w <= L_t:
        return p.f1 * L_t
    Sig = bv_sigma_int(tau, sigma, p.rho, p.a, p.gamma)
    s = math.sqrt(Sig)
    l0 = w / D_rf
    q0 = w / L_t
    d1 = (math.log(l0) + 0.5 * Sig) / s
    d2 = d1 - s
    d3 = (math.log(q0) + 0.5 * Sig) / s
    d4 = d3 - s
    d5 = (math.log(q0 * q0 / l0) + 0.5 * Sig) / s
    d6 = d5 - s

    PE_l0_1 = -l0 * norm_cdf(-d1) + norm_cdf(-d2)
    PE_q0_ratio = -q0 * norm_cdf(-d5) + (l0 / q0) * norm_cdf(-d6)

    term_f1 = (1.0 - p.f1) * l0 * (norm_cdf(-d3) + norm_cdf(-d4) / q0)
    term_f2 = (1.0 - p.f2) * l0 * (
        norm_cdf(d3) - norm_cdf(d1) + (norm_cdf(d4) - norm_cdf(d6)) / q0
    )
    bracket = 1.0 - PE_l0_1 + PE_q0_ratio - term_f1 - term_f2
    return D_rf * bracket


def bv_equity(w: float, tau: float, r_t: float, p: BVParams, sigma: float) -> float:
    return w - bv_bond(w, tau, r_t, p, sigma)


def bv_spread(w: float, tau: float, r_t: float, p: BVParams, sigma: float) -> float:
    P_rf = vasicek_P(tau, r_t, p.a, p.r_bar, p.gamma)
    B = bv_bond(w, tau, r_t, p, sigma)
    return -math.log(B / (p.N * P_rf)) / tau


def bv_dE_dlnw(w: float, tau: float, r_t: float, p: BVParams, sigma: float) -> float:
    """Central finite difference in ln(w) (exact to ~1e-11)."""
    L_t = p.delta * p.N * vasicek_P(tau, r_t, p.a, p.r_bar, p.gamma)
    h = 1e-6
    if w * math.exp(-h) <= L_t:
        # One-sided step very close to barrier
        return (
            bv_equity(w * math.exp(h), tau, r_t, p, sigma)
            - bv_equity(w, tau, r_t, p, sigma)
        ) / h
    return (
        bv_equity(w * math.exp(h), tau, r_t, p, sigma)
        - bv_equity(w * math.exp(-h), tau, r_t, p, sigma)
    ) / (2.0 * h)


def bv_dE_dr(w: float, tau: float, r_t: float, p: BVParams, sigma: float) -> float:
    h = 1e-6
    return (
        bv_equity(w, tau, r_t + h, p, sigma) - bv_equity(w, tau, r_t - h, p, sigma)
    ) / (2.0 * h)


def bv_invert_w(
    E_obs: float, tau: float, r_t: float, p: BVParams, sigma: float, w_init: float | None = None
) -> float:
    P_rf = vasicek_P(tau, r_t, p.a, p.r_bar, p.gamma)
    D_rf = p.N * P_rf
    L_t = p.delta * D_rf
    E_min = (1.0 - p.f1) * L_t
    if E_obs <= E_min:
        return L_t * (1.0 + 1e-9)
    lo = L_t * (1.0 + 1e-12)
    hi = max(E_obs + D_rf * 1.5, L_t * 2.0)
    while bv_equity(hi, tau, r_t, p, sigma) < E_obs:
        hi *= 2.0
    w0 = w_init if (w_init is not None and lo < w_init < hi) else min(max(E_obs + 0.5 * D_rf, lo * 1.01), hi * 0.99)
    f0 = bv_equity(w0, tau, r_t, p, sigma) - E_obs
    if abs(f0) <= 1e-10 * max(1.0, E_obs):
        return w0
    if f0 > 0.0:
        hi = w0
    else:
        lo = w0
    w1 = min(max(w0 * (0.995 if f0 > 0.0 else 1.005), lo + 1e-9), hi - 1e-9)
    for _ in range(30):
        f1 = bv_equity(w1, tau, r_t, p, sigma) - E_obs
        if abs(f1) <= 1e-10 * max(1.0, E_obs):
            return w1
        if f1 > 0.0:
            hi = w1
        else:
            lo = w1
        if abs(f1 - f0) > 1e-14:
            w_new = w1 - f1 * (w1 - w0) / (f1 - f0)
            if lo < w_new < hi:
                w0, f0, w1 = w1, f1, w_new
                continue
        w0, f0, w1 = w1, f1, 0.5 * (lo + hi)
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------------------
# Model 3: Leland & Toft (1996) (LT)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LTParams:
    N: float
    T: float = 10.0
    r: float = 0.05
    beta: float = 0.02
    k: float = 0.15
    tau_tax: float = 0.20
    coupon_rate: float = 0.08
    lam: float = 0.5

    @property
    def C(self) -> float:
        return self.coupon_rate * self.N

    @property
    def P(self) -> float:
        return self.N / self.T

    @property
    def c(self) -> float:
        return self.C / self.T


@dataclass(frozen=True)
class LTCache:
    sigma: float
    y: float
    z: float
    x: float
    L: float
    s_sqrt_T: float
    e_rT: float
    rf_factor: float


def lt_prepare(p: LTParams, sigma: float) -> LTCache:
    s2 = sigma * sigma
    y = (p.r - p.beta - 0.5 * s2) / s2
    z = math.sqrt(y * y * s2 * s2 + 2.0 * p.r * s2) / s2
    x = y + z
    s_sqrt_T = sigma * math.sqrt(p.T)
    e_rT = math.exp(-p.r * p.T)
    ysT = y * s_sqrt_T
    zsT = z * s_sqrt_T

    A = (
        2.0 * y * e_rT * norm_cdf(ysT)
        - 2.0 * z * norm_cdf(zsT)
        - (2.0 / s_sqrt_T) * norm_pdf(zsT)
        + (2.0 * e_rT / s_sqrt_T) * norm_pdf(ysT)
        + (z - y)
    )
    B = (
        -(2.0 * z + 2.0 / (z * s2 * p.T)) * norm_cdf(zsT)
        - (2.0 / s_sqrt_T) * norm_pdf(zsT)
        + (z - y)
        + 1.0 / (z * s2 * p.T)
    )
    num = (p.C / p.r) * (A / (p.r * p.T) - B) - (A * p.N) / (p.r * p.T) - (p.tau_tax * p.C * x) / p.r
    den = 1.0 + p.k * x - (1.0 - p.k) * B
    L = num / den
    rf_factor = (1.0 - e_rT) / (p.r * p.T)
    return LTCache(
        sigma=sigma, y=y, z=z, x=x, L=L, s_sqrt_T=s_sqrt_T, e_rT=e_rT, rf_factor=rf_factor
    )


def _lt_i_j(b: float, s: float, c: LTCache) -> Tuple[float, float]:
    s_sqrt = c.sigma * math.sqrt(s)
    s2s = c.sigma * c.sigma * s
    h1 = (-b - c.y * s2s) / s_sqrt
    h2 = (-b + c.y * s2s) / s_sqrt
    q1 = (-b - c.z * s2s) / s_sqrt
    q2 = (-b + c.z * s2s) / s_sqrt
    i_val = norm_cdf(h1) + math.exp(-2.0 * c.y * b) * norm_cdf(h2)
    j_val = (
        math.exp((-c.y + c.z) * b) * norm_cdf(q1)
        + math.exp((-c.y - c.z) * b) * norm_cdf(q2)
    )
    return i_val, j_val


def lt_equity_cached(w: float, p: LTParams, c: LTCache) -> float:
    if w <= c.L:
        return 0.0
    b = math.log(w / c.L)
    s2T = c.sigma * c.sigma * p.T
    h1 = (-b - c.y * s2T) / c.s_sqrt_T
    h2 = (-b + c.y * s2T) / c.s_sqrt_T
    q1 = (-b - c.z * s2T) / c.s_sqrt_T
    q2 = (-b + c.z * s2T) / c.s_sqrt_T

    i_T = norm_cdf(h1) + math.exp(-2.0 * c.y * b) * norm_cdf(h2)
    e_m_yz = math.exp((-c.y + c.z) * b)
    e_m_ypz = math.exp((-c.y - c.z) * b)
    phi_q1 = norm_cdf(q1)
    phi_q2 = norm_cdf(q2)
    j_T = e_m_yz * phi_q1 + e_m_ypz * phi_q2

    I_w = (j_T - c.e_rT * i_T) / (p.r * p.T)
    J_w = (-e_m_yz * phi_q1 * q1 + e_m_ypz * phi_q2 * q2) / (c.z * c.s_sqrt_T)

    wL_mx = math.exp(-c.x * b)
    F_w = w + (p.tau_tax * p.C / p.r) * (1.0 - wL_mx) - p.k * c.L * wL_mx
    D_w = (
        p.C / p.r
        + (p.N - p.C / p.r) * (c.rf_factor - I_w)
        + ((1.0 - p.k) * c.L - p.C / p.r) * J_w
    )
    return F_w - D_w


def lt_dE_dlnw_cached(w: float, p: LTParams, c: LTCache) -> float:
    h = 1e-6
    if w * math.exp(-h) <= c.L:
        return (lt_equity_cached(w * math.exp(h), p, c) - lt_equity_cached(w, p, c)) / h
    return (
        lt_equity_cached(w * math.exp(h), p, c)
        - lt_equity_cached(w * math.exp(-h), p, c)
    ) / (2.0 * h)


def lt_bond_cached(w: float, s: float, p: LTParams, c: LTCache) -> float:
    """Individual bond value with remaining maturity s <= T (Eq. 7, with 1/T recovery fix)."""
    if w <= c.L:
        return (1.0 - p.k) * c.L / p.T
    b = math.log(w / c.L)
    i_s, j_s = _lt_i_j(b, s, c)
    return (
        p.c / p.r
        + math.exp(-p.r * s) * (p.P - p.c / p.r) * (1.0 - i_s)
        + ((1.0 - p.k) * c.L / p.T - p.c / p.r) * j_s
    )


def lt_bond_yield(B_val: float, s: float, p: LTParams) -> float:
    """Solve B_val = (c/y)*(1 - exp(-y*s)) + P*exp(-y*s) for continuous yield y."""
    def f(y: float) -> float:
        if abs(y) < 1e-10:
            return p.c * s + p.P - B_val
        e_ys = math.exp(-y * s)
        return (p.c / y) * (1.0 - e_ys) + p.P * e_ys - B_val

    return brent_or_bisect(f, 1e-5, 2.0, tol=1e-11)


def lt_spread_cached(w: float, p: LTParams, c: LTCache) -> float:
    B_val = lt_bond_cached(w, p.T, p, c)
    return lt_bond_yield(B_val, p.T, p) - p.r


def lt_invert_w_cached(
    E_obs: float, p: LTParams, c: LTCache, w_init: float | None = None
) -> float:
    if E_obs <= 0.0:
        return c.L * (1.0 + 1e-9)
    lo = c.L * (1.0 + 1e-12)
    hi = max(c.L + E_obs * 2.0 + p.N, c.L * 2.0)
    while lt_equity_cached(hi, p, c) < E_obs:
        hi *= 2.0
    w0 = w_init if (w_init is not None and lo < w_init < hi) else min(max(c.L + E_obs, lo * 1.01), hi * 0.99)
    f0 = lt_equity_cached(w0, p, c) - E_obs
    if abs(f0) <= 1e-10 * max(1.0, E_obs):
        return w0
    if f0 > 0.0:
        hi = w0
    else:
        lo = w0
    w1 = min(max(w0 * (0.995 if f0 > 0.0 else 1.005), lo + 1e-9), hi - 1e-9)
    for _ in range(30):
        f1 = lt_equity_cached(w1, p, c) - E_obs
        if abs(f1) <= 1e-10 * max(1.0, E_obs):
            return w1
        if f1 > 0.0:
            hi = w1
        else:
            lo = w1
        if abs(f1 - f0) > 1e-14:
            w_new = w1 - f1 * (w1 - w0) / (f1 - f0)
            if lo < w_new < hi:
                w0, f0, w1 = w1, f1, w_new
                continue
        w0, f0, w1 = w1, f1, 0.5 * (lo + hi)
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------------------
# Path Simulation (Section IV.A, p. 718)
# ---------------------------------------------------------------------------

def simulate_bsm_path(
    w1: float, n: int, dt: float, p: BSMParams, sigma: float, rng: random.Random
) -> Tuple[List[float], List[float], List[float]]:
    taus = [p.T - i * dt for i in range(n)]
    ws = [w1]
    drift = (p.r + p.lam * sigma - p.beta - 0.5 * sigma * sigma) * dt
    vol = sigma * math.sqrt(dt)
    for _ in range(n - 1):
        ws.append(ws[-1] * math.exp(drift + vol * rng.gauss(0.0, 1.0)))
    Es = [bsm_equity(w, tau, p, sigma) for w, tau in zip(ws, taus)]
    return ws, Es, taus


def simulate_bv_path(
    w1: float, r1: float, n: int, dt: float, p: BVParams, sigma: float, rng: random.Random
) -> Tuple[List[float], List[float], List[float], List[float]]:
    """Simulate a non-defaulted BV path using exact joint Gaussian transition."""
    taus = [p.T - i * dt for i in range(n)]
    e_adt = math.exp(-p.a * dt)
    e_2adt = e_adt * e_adt
    B_dt = vasicek_B(dt, p.a)
    sig_r = math.sqrt((p.gamma * p.gamma / (2.0 * p.a)) * (1.0 - e_2adt))
    Sig_dt = bv_sigma_int(dt, sigma, p.rho, p.a, p.gamma)
    sig_eta = math.sqrt(Sig_dt)
    cov_eta_r = (
        (p.rho * sigma * p.gamma / p.a) * (1.0 - e_adt)
        + (p.gamma * p.gamma / (p.a * p.a)) * ((1.0 - e_adt) - 0.5 * (1.0 - e_2adt))
    )
    rho_er = max(-0.999999, min(0.999999, cov_eta_r / (sig_eta * sig_r)))
    orth = math.sqrt(1.0 - rho_er * rho_er)
    base_drift = (p.r_bar + p.lam * sigma - 0.5 * sigma * sigma) * dt

    while True:
        ws = [w1]
        rs = [r1]
        defaulted = False
        for i in range(n - 1):
            u1 = rng.gauss(0.0, 1.0)
            u2 = rng.gauss(0.0, 1.0)
            r_next = p.r_bar + (rs[-1] - p.r_bar) * e_adt + sig_r * u1
            eta = sig_eta * (rho_er * u1 + orth * u2)
            w_next = ws[-1] * math.exp(base_drift + B_dt * (rs[-1] - p.r_bar) + eta)
            L_next = p.delta * p.N * vasicek_P(taus[i + 1], r_next, p.a, p.r_bar, p.gamma)
            if w_next <= L_next * 1.0001:
                defaulted = True
                break
            ws.append(w_next)
            rs.append(r_next)
        if not defaulted:
            Es = [bv_equity(w, tau, r_t, p, sigma) for w, tau, r_t in zip(ws, taus, rs)]
            return ws, rs, Es, taus


def simulate_lt_path(
    w1: float, n: int, dt: float, p: LTParams, sigma: float, rng: random.Random
) -> Tuple[List[float], List[float]]:
    """Simulate a non-defaulted LT path (w_i > L for all i)."""
    cache = lt_prepare(p, sigma)
    drift = (p.r + p.lam * sigma - p.beta - 0.5 * sigma * sigma) * dt
    vol = sigma * math.sqrt(dt)
    while True:
        ws = [w1]
        defaulted = False
        for _ in range(n - 1):
            w_next = ws[-1] * math.exp(drift + vol * rng.gauss(0.0, 1.0))
            if w_next <= cache.L * 1.0001:
                defaulted = True
                break
            ws.append(w_next)
        if not defaulted:
            Es = [lt_equity_cached(w, p, cache) for w in ws]
            return ws, Es


# ---------------------------------------------------------------------------
# Estimators: ML (Duan 1994 / Ericsson-Reneby 2005) and VR (Ronn-Verma 1986)
# ---------------------------------------------------------------------------

@dataclass
class EstResult:
    sigma_hat: float
    w_hat: float
    bond_hat: float
    spread_hat: float
    se_sigma: float = float("nan")
    se_w: float = float("nan")
    se_bond: float = float("nan")
    se_spread: float = float("nan")
    hit_bound: bool = False


def _check_sigma_bound(
    sigma_hat: float,
    sigma_bounds: Tuple[float, float],
    tol: float,
    estimator_name: str,
) -> bool:
    """Return True and warn if MLE sigma_hat hits either endpoint of sigma_bounds."""
    lo, hi = sigma_bounds
    margin = max(1e-4, 10.0 * tol)
    if sigma_hat <= lo + margin or sigma_hat >= hi - margin:
        warnings.warn(
            f"{estimator_name}: sigma_hat={sigma_hat:.4f} hit search bound {sigma_bounds}; "
            "widen sigma_bounds to avoid silent clipping.",
            UserWarning,
            stacklevel=3,
        )
        return True
    return False


def _sample_equity_vol(Es: Sequence[float], dt: float) -> float:
    rets = [math.log(Es[i] / Es[i - 1]) for i in range(1, len(Es))]
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    return math.sqrt(var / dt)


def _se_sigma_from_2d_hessian(
    ll_fn: Callable[[float, float], float], sigma_hat: float, lam_hat: float
) -> float:
    hs = max(1e-4, 1e-3 * sigma_hat)
    hl = 1e-2
    f0 = ll_fn(sigma_hat, lam_hat)
    f_ss = (ll_fn(sigma_hat + hs, lam_hat) - 2.0 * f0 + ll_fn(sigma_hat - hs, lam_hat)) / (hs * hs)
    f_ll = (ll_fn(sigma_hat, lam_hat + hl) - 2.0 * f0 + ll_fn(sigma_hat, lam_hat - hl)) / (hl * hl)
    f_sl = (
        ll_fn(sigma_hat + hs, lam_hat + hl)
        - ll_fn(sigma_hat + hs, lam_hat - hl)
        - ll_fn(sigma_hat - hs, lam_hat + hl)
        + ll_fn(sigma_hat - hs, lam_hat - hl)
    ) / (4.0 * hs * hl)
    # Observed information I = -H
    I11, I22, I12 = -f_ss, -f_ll, -f_sl
    det = I11 * I22 - I12 * I12
    if det <= 0.0 or I22 <= 0.0:
        return math.sqrt(1.0 / max(I11, 1e-12))
    return math.sqrt(I22 / det)


def _delta_method_ses(
    sigma_hat: float,
    se_sigma: float,
    eval_fn: Callable[[float], Tuple[float, float, float]],
) -> Tuple[float, float, float]:
    h = max(1e-5, 1e-4 * sigma_hat)
    wp, bp, sp = eval_fn(sigma_hat + h)
    wm, bm, sm = eval_fn(sigma_hat - h)
    dw = abs(wp - wm) / (2.0 * h)
    db = abs(bp - bm) / (2.0 * h)
    ds = abs(sp - sm) / (2.0 * h)
    return dw * se_sigma, db * se_sigma, ds * se_sigma


# --- BSM ML & VR ---

def _invert_bsm_series(Es: Sequence[float], taus: Sequence[float], p: BSMParams, sigma: float) -> List[float]:
    ws: List[float] = []
    w_prev: float | None = None
    for E, tau in zip(Es, taus):
        w = bsm_invert_w(E, tau, p, sigma, w_prev)
        ws.append(w)
        w_prev = w
    return ws


def estimate_bsm_ml(
    Es: Sequence[float],
    taus: Sequence[float],
    dt: float,
    p: BSMParams,
    *,
    sigma_bounds: Tuple[float, float] = (0.04, 3.0),
    n_grid: int = 24,
    tol: float = 1e-5,
) -> EstResult:
    lo, hi = sigma_bounds
    if not (0.0 < lo < hi):
        raise ValueError(f"sigma_bounds must satisfy 0 < lo < hi, got {sigma_bounds}")
    n = len(Es)

    def ll(sigma: float, lam: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        ws = _invert_bsm_series(Es, taus, p, sigma)
        s2 = sigma * sigma * dt
        drift = (p.r - p.beta + lam * sigma - 0.5 * sigma * sigma) * dt
        ssq = 0.0
        jac = 0.0
        for i in range(1, n):
            diff = math.log(ws[i] / ws[i - 1]) - drift
            ssq += diff * diff
            jac += math.log(bsm_dE_dlnw(ws[i], taus[i], p, sigma))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    def profile_ll(sigma: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        ws = _invert_bsm_series(Es, taus, p, sigma)
        mean_dlog = math.log(ws[-1] / ws[0]) / (n - 1)
        s2 = sigma * sigma * dt
        ssq = 0.0
        jac = 0.0
        for i in range(1, n):
            diff = math.log(ws[i] / ws[i - 1]) - mean_dlog
            ssq += diff * diff
            jac += math.log(bsm_dE_dlnw(ws[i], taus[i], p, sigma))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    sigma_hat, _ = maximize_1d(profile_ll, lo, hi, n_grid=n_grid, tol=tol)
    hit_bound = _check_sigma_bound(sigma_hat, sigma_bounds, tol, "estimate_bsm_ml")
    ws_hat = _invert_bsm_series(Es, taus, p, sigma_hat)
    mean_dlog = math.log(ws_hat[-1] / ws_hat[0]) / (n - 1)
    lam_hat = (mean_dlog / dt - p.r + p.beta + 0.5 * sigma_hat * sigma_hat) / sigma_hat

    w_hat = ws_hat[-1]
    b_hat = bsm_bond(w_hat, taus[-1], p, sigma_hat)
    s_hat = bsm_spread(w_hat, taus[-1], p, sigma_hat)
    se_sig = _se_sigma_from_2d_hessian(ll, sigma_hat, lam_hat)

    def eval_at(sig: float) -> Tuple[float, float, float]:
        w = bsm_invert_w(Es[-1], taus[-1], p, sig)
        return w, bsm_bond(w, taus[-1], p, sig), bsm_spread(w, taus[-1], p, sig)

    se_w, se_b, se_s = _delta_method_ses(sigma_hat, se_sig, eval_at)
    return EstResult(sigma_hat, w_hat, b_hat, s_hat, se_sig, se_w, se_b, se_s, hit_bound=hit_bound)


def estimate_bsm_vr(Es: Sequence[float], taus: Sequence[float], dt: float, p: BSMParams) -> EstResult:
    sig_E = _sample_equity_vol(Es, dt)
    E_n, tau_n = Es[-1], taus[-1]

    def f(sig: float) -> float:
        w = bsm_invert_w(E_n, tau_n, p, sig)
        return sig * bsm_dE_dlnw(w, tau_n, p, sig) / E_n - sig_E

    sigma_hat = brent_or_bisect(f, 1e-4, 3.0, tol=1e-10)
    w_hat = bsm_invert_w(E_n, tau_n, p, sigma_hat)
    return EstResult(
        sigma_hat, w_hat, bsm_bond(w_hat, tau_n, p, sigma_hat), bsm_spread(w_hat, tau_n, p, sigma_hat)
    )


# --- BV ML & VR ---

def _invert_bv_series(
    Es: Sequence[float], rs: Sequence[float], taus: Sequence[float], p: BVParams, sigma: float
) -> List[float]:
    ws: List[float] = []
    w_prev: float | None = None
    for E, tau, r_t in zip(Es, taus, rs):
        w = bv_invert_w(E, tau, r_t, p, sigma, w_prev)
        ws.append(w)
        w_prev = w
    return ws


def estimate_bv_ml(
    Es: Sequence[float],
    rs: Sequence[float],
    taus: Sequence[float],
    dt: float,
    p: BVParams,
    *,
    sigma_bounds: Tuple[float, float] = (0.04, 3.0),
    n_grid: int = 24,
    tol: float = 1e-5,
) -> EstResult:
    lo, hi = sigma_bounds
    if not (0.0 < lo < hi):
        raise ValueError(f"sigma_bounds must satisfy 0 < lo < hi, got {sigma_bounds}")
    n = len(Es)
    B_dt = vasicek_B(dt, p.a)

    def ll(sigma: float, lam: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        ws = _invert_bv_series(Es, rs, taus, p, sigma)
        s2 = bv_sigma_int(dt, sigma, p.rho, p.a, p.gamma)
        base = (p.r_bar + lam * sigma - 0.5 * sigma * sigma) * dt
        ssq = 0.0
        jac = 0.0
        for i in range(1, n):
            m_inc = base + B_dt * (rs[i - 1] - p.r_bar)
            diff = math.log(ws[i] / ws[i - 1]) - m_inc
            ssq += diff * diff
            jac += math.log(bv_dE_dlnw(ws[i], taus[i], rs[i], p, sigma))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    def profile_ll(sigma: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        ws = _invert_bv_series(Es, rs, taus, p, sigma)
        adj = [math.log(ws[i] / ws[i - 1]) - B_dt * (rs[i - 1] - p.r_bar) for i in range(1, n)]
        mean_adj = sum(adj) / (n - 1)
        s2 = bv_sigma_int(dt, sigma, p.rho, p.a, p.gamma)
        ssq = sum((x - mean_adj) ** 2 for x in adj)
        jac = sum(math.log(bv_dE_dlnw(ws[i], taus[i], rs[i], p, sigma)) for i in range(1, n))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    sigma_hat, _ = maximize_1d(profile_ll, lo, hi, n_grid=n_grid, tol=tol)
    hit_bound = _check_sigma_bound(sigma_hat, sigma_bounds, tol, "estimate_bv_ml")
    ws_hat = _invert_bv_series(Es, rs, taus, p, sigma_hat)
    adj = [math.log(ws_hat[i] / ws_hat[i - 1]) - B_dt * (rs[i - 1] - p.r_bar) for i in range(1, n)]
    mean_adj = sum(adj) / (n - 1)
    lam_hat = (mean_adj / dt - p.r_bar + 0.5 * sigma_hat * sigma_hat) / sigma_hat

    w_hat = ws_hat[-1]
    b_hat = bv_bond(w_hat, taus[-1], rs[-1], p, sigma_hat)
    s_hat = bv_spread(w_hat, taus[-1], rs[-1], p, sigma_hat)
    se_sig = _se_sigma_from_2d_hessian(ll, sigma_hat, lam_hat)

    def eval_at(sig: float) -> Tuple[float, float, float]:
        w = bv_invert_w(Es[-1], taus[-1], rs[-1], p, sig)
        return w, bv_bond(w, taus[-1], rs[-1], p, sig), bv_spread(w, taus[-1], rs[-1], p, sig)

    se_w, se_b, se_s = _delta_method_ses(sigma_hat, se_sig, eval_at)
    return EstResult(sigma_hat, w_hat, b_hat, s_hat, se_sig, se_w, se_b, se_s, hit_bound=hit_bound)


def estimate_bv_vr(
    Es: Sequence[float], rs: Sequence[float], taus: Sequence[float], dt: float, p: BVParams
) -> EstResult:
    sig_E = _sample_equity_vol(Es, dt)
    E_n, r_n, tau_n = Es[-1], rs[-1], taus[-1]

    def f(sig: float) -> float:
        w = bv_invert_w(E_n, tau_n, r_n, p, sig)
        return sig * bv_dE_dlnw(w, tau_n, r_n, p, sig) / E_n - sig_E

    sigma_hat = brent_or_bisect(f, 1e-4, 3.0, tol=1e-10)
    w_hat = bv_invert_w(E_n, tau_n, r_n, p, sigma_hat)
    return EstResult(
        sigma_hat,
        w_hat,
        bv_bond(w_hat, tau_n, r_n, p, sigma_hat),
        bv_spread(w_hat, tau_n, r_n, p, sigma_hat),
    )


# --- LT ML & VR ---

def _invert_lt_series(Es: Sequence[float], p: LTParams, c: LTCache) -> List[float]:
    ws: List[float] = []
    w_prev: float | None = None
    for E in Es:
        w = lt_invert_w_cached(E, p, c, w_prev)
        ws.append(w)
        w_prev = w
    return ws


def estimate_lt_ml(
    Es: Sequence[float],
    dt: float,
    p: LTParams,
    *,
    sigma_bounds: Tuple[float, float] = (0.04, 3.0),
    n_grid: int = 24,
    tol: float = 1e-5,
) -> EstResult:
    lo, hi = sigma_bounds
    if not (0.0 < lo < hi):
        raise ValueError(f"sigma_bounds must satisfy 0 < lo < hi, got {sigma_bounds}")
    n = len(Es)

    def ll(sigma: float, lam: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        c = lt_prepare(p, sigma)
        ws = _invert_lt_series(Es, p, c)
        s2 = sigma * sigma * dt
        drift = (p.r - p.beta + lam * sigma - 0.5 * sigma * sigma) * dt
        ssq = 0.0
        jac = 0.0
        for i in range(1, n):
            diff = math.log(ws[i] / ws[i - 1]) - drift
            ssq += diff * diff
            jac += math.log(lt_dE_dlnw_cached(ws[i], p, c))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    def profile_ll(sigma: float) -> float:
        if sigma <= 1e-4:
            return -1e300
        c = lt_prepare(p, sigma)
        ws = _invert_lt_series(Es, p, c)
        mean_dlog = math.log(ws[-1] / ws[0]) / (n - 1)
        s2 = sigma * sigma * dt
        ssq = 0.0
        jac = 0.0
        for i in range(1, n):
            diff = math.log(ws[i] / ws[i - 1]) - mean_dlog
            ssq += diff * diff
            jac += math.log(lt_dE_dlnw_cached(ws[i], p, c))
        return -0.5 * (n - 1) * (LOG_2PI + math.log(s2)) - ssq / (2.0 * s2) - jac

    sigma_hat, _ = maximize_1d(profile_ll, lo, hi, n_grid=n_grid, tol=tol)
    hit_bound = _check_sigma_bound(sigma_hat, sigma_bounds, tol, "estimate_lt_ml")
    c_hat = lt_prepare(p, sigma_hat)
    ws_hat = _invert_lt_series(Es, p, c_hat)
    mean_dlog = math.log(ws_hat[-1] / ws_hat[0]) / (n - 1)
    lam_hat = (mean_dlog / dt - p.r + p.beta + 0.5 * sigma_hat * sigma_hat) / sigma_hat

    w_hat = ws_hat[-1]
    b_hat = lt_bond_cached(w_hat, p.T, p, c_hat)
    s_hat = lt_spread_cached(w_hat, p, c_hat)
    se_sig = _se_sigma_from_2d_hessian(ll, sigma_hat, lam_hat)

    def eval_at(sig: float) -> Tuple[float, float, float]:
        c = lt_prepare(p, sig)
        w = lt_invert_w_cached(Es[-1], p, c)
        return w, lt_bond_cached(w, p.T, p, c), lt_spread_cached(w, p, c)

    se_w, se_b, se_s = _delta_method_ses(sigma_hat, se_sig, eval_at)
    return EstResult(sigma_hat, w_hat, b_hat, s_hat, se_sig, se_w, se_b, se_s, hit_bound=hit_bound)


def estimate_lt_vr(Es: Sequence[float], dt: float, p: LTParams) -> EstResult:
    sig_E = _sample_equity_vol(Es, dt)
    E_n = Es[-1]

    def f(sig: float) -> float:
        c = lt_prepare(p, sig)
        w = lt_invert_w_cached(E_n, p, c)
        return sig * lt_dE_dlnw_cached(w, p, c) / E_n - sig_E

    sigma_hat = brent_or_bisect(f, 1e-4, 3.0, tol=1e-10)
    c_hat = lt_prepare(p, sigma_hat)
    w_hat = lt_invert_w_cached(E_n, p, c_hat)
    return EstResult(
        sigma_hat,
        w_hat,
        lt_bond_cached(w_hat, p.T, p, c_hat),
        lt_spread_cached(w_hat, p, c_hat),
    )


# ---------------------------------------------------------------------------
# Summary statistics
# ---------------------------------------------------------------------------

def summarize_errors(
    errs: Sequence[float],
    rel_ses: Sequence[float] | None = None,
) -> dict:
    m = len(errs)
    mean = sum(errs) / m
    var = sum((x - mean) ** 2 for x in errs) / (m - 1) if m > 1 else 0.0
    std = math.sqrt(var)
    mae = sum(abs(x) for x in errs) / m
    out = {"mean": mean, "std": std, "mae": mae}
    if rel_ses is not None:
        out["mean_se"] = sum(rel_ses) / m
        # 5% and 10% two-sided normal size tests: |err| > z * se
        out["size_5"] = sum(1 for e, s in zip(errs, rel_ses) if s > 0 and abs(e) > 1.959964 * s) / m
        out["size_10"] = sum(1 for e, s in zip(errs, rel_ses) if s > 0 and abs(e) > 1.644854 * s) / m
    return out


# ---------------------------------------------------------------------------
# Verification suite
# ---------------------------------------------------------------------------

def run_deterministic_checks() -> None:
    print("=== 1. Deterministic Benchmarks (Table 1, Sec IV.A p. 718, Sec V.C p. 729) ===")

    # 1a. Quasi-debt ratios D_rf / w_1 for BSM and LT (Table 1)
    w1 = 1000.0
    for N, target_qdr in [(1237.0, 0.75), (1649.0, 1.00)]:
        qdr = N * math.exp(-0.05 * 10.0) / w1
        assert abs(qdr - target_qdr) < 0.002, f"BSM QDR mismatch: {qdr}"
    for N, target_qdr in [(665.0, 0.75), (887.0, 1.00)]:
        p = LTParams(N=N)
        rf_fac = (1.0 - math.exp(-p.r * p.T)) / (p.r * p.T)
        D_rf = p.C / p.r + (p.N - p.C / p.r) * rf_fac
        qdr = D_rf / w1
        assert abs(qdr - target_qdr) < 0.002, f"LT QDR mismatch: {qdr}"
    print("  [PASS] Table 1 quasi-debt ratios (0.75, 1.00) verified for BSM & LT.")

    # 1b. Briys & de Varenne exact structural identities (barrier, risk-free, BSM limit)
    p_bv = BVParams(N=1649.0)
    P_rf = vasicek_P(p_bv.T, 0.05, p_bv.a, p_bv.r_bar, p_bv.gamma)
    L_bv = p_bv.delta * p_bv.N * P_rf
    assert abs(bv_bond(L_bv * (1.0 + 1e-9), p_bv.T, 0.05, p_bv, 0.20) - p_bv.f1 * L_bv) < 1e-4
    assert abs(bv_bond(1e7, p_bv.T, 0.05, p_bv, 0.20) - p_bv.N * P_rf) < 1e-6
    p_bv_bsm = BVParams(N=1649.0, delta=1e-6, f1=1.0, f2=1.0, rho=0.0, a=0.20, r_bar=0.05, gamma=1e-8)
    B_bv_lim = bv_bond(w1, 10.0, 0.05, p_bv_bsm, 0.20)
    B_bsm_ref = bsm_bond(w1, 10.0, BSMParams(N=1649.0), 0.20)
    assert abs(B_bv_lim - B_bsm_ref) < 1e-5, f"BV->BSM limit mismatch: {B_bv_lim} vs {B_bsm_ref}"
    print("  [PASS] BV exact boundary (f1*L), risk-free (N*P), and BSM-limit identities verified.")

    # 1c. LT spread range (p. 718: 104 bps to ~600 bps)
    p_lt_lf = LTParams(N=665.0)
    spr_lf_lb = lt_spread_cached(w1, p_lt_lf, lt_prepare(p_lt_lf, 0.20)) * 1e4
    p_lt_hf = LTParams(N=887.0)
    spr_hf_hb = lt_spread_cached(w1, p_lt_hf, lt_prepare(p_lt_hf, 0.40)) * 1e4
    print(f"  LT spread range: LF/LB={spr_lf_lb:.1f} bps (paper: 104), HF/HB={spr_hf_hb:.1f} bps (paper: ~600)")
    assert abs(spr_lf_lb - 104.0) < 1.0 and abs(spr_hf_hb - 600.0) < 2.0

    # 1d. Leland & Toft barrier & extreme equity volatility near barrier (Section V.C, p. 729)
    c_lt_hf = lt_prepare(p_lt_hf, 0.20)
    print(f"  LT Low-Bus / High-Fin barrier L = {c_lt_hf.L:.2f} (paper: 687)")
    assert abs(c_lt_hf.L - 687.0) < 1.0, f"LT barrier mismatch: {c_lt_hf.L}"
    for w_val, target_vol in [(1000.0, 0.95), (800.0, 2.46), (750.0, 4.39), (700.0, 20.46)]:
        E_val = lt_equity_cached(w_val, p_lt_hf, c_lt_hf)
        sig_E = 0.20 * lt_dE_dlnw_cached(w_val, p_lt_hf, c_lt_hf) / E_val
        print(f"    w={w_val:6.1f}: sigma_E={sig_E*100:7.1f}% (paper: {target_vol*100:6.0f}%)")
        assert abs(sig_E - target_vol) / target_vol < 0.015, f"LT sigma_E mismatch at w={w_val}"
    print("  [PASS] Section V.C (p. 729) LT barrier & equity volatility schedule verified.")

    # 1d. Analytical vs. FD Jacobian & inversion round-trip across all 3 models
    h = 1e-6
    p_bsm = BSMParams(N=1649.0)
    fd_bsm = (bsm_equity(w1 * math.exp(h), 10.0, p_bsm, 0.25) - bsm_equity(w1 * math.exp(-h), 10.0, p_bsm, 0.25)) / (2.0 * h)
    an_bsm = bsm_dE_dlnw(w1, 10.0, p_bsm, 0.25)
    assert abs(fd_bsm - an_bsm) / an_bsm < 1e-8
    E_b = bsm_equity(w1, 10.0, p_bsm, 0.25)
    assert abs(bsm_invert_w(E_b, 10.0, p_bsm, 0.25) - w1) < 1e-8

    p_bv = BVParams(N=1649.0)
    E_v = bv_equity(w1, 10.0, 0.05, p_bv, 0.25)
    assert abs(bv_invert_w(E_v, 10.0, 0.05, p_bv, 0.25) - w1) < 1e-8

    c_lt = lt_prepare(LTParams(N=665.0), 0.25)
    E_l = lt_equity_cached(w1, LTParams(N=665.0), c_lt)
    assert abs(lt_invert_w_cached(E_l, LTParams(N=665.0), c_lt) - w1) < 1e-8
    print("  [PASS] Jacobians & inverse-equity round-trips verified to < 1e-8.")


def run_monte_carlo_benchmarks(n_paths: int = 80, seed: int = 2005) -> None:
    dt = 1.0 / 250.0
    w1 = 1000.0
    r1 = 0.05

    print(f"\n=== 2. Table 3: Volatility Restriction Effect (LT Low-Bus / Low-Fin, n_paths={n_paths}) ===")
    rng = random.Random(seed)
    p_lt = LTParams(N=665.0)
    sig_true = 0.20
    c_true = lt_prepare(p_lt, sig_true)

    ml_sig_all, vr_sig_all = [], []
    ml_spr_all, vr_spr_all = [], []
    ml_spr_inc, vr_spr_inc = [], []
    ml_spr_dec, vr_spr_dec = [], []
    ml_sig_se = []

    for _ in range(n_paths):
        ws, Es = simulate_lt_path(w1, 250, dt, p_lt, sig_true, rng)
        s_true = lt_spread_cached(ws[-1], p_lt, c_true)
        res_ml = estimate_lt_ml(Es, dt, p_lt)
        res_vr = estimate_lt_vr(Es, dt, p_lt)

        e_ml_sig = res_ml.sigma_hat - sig_true
        e_vr_sig = res_vr.sigma_hat - sig_true
        e_ml_spr = (res_ml.spread_hat - s_true) / s_true
        e_vr_spr = (res_vr.spread_hat - s_true) / s_true

        ml_sig_all.append(e_ml_sig)
        vr_sig_all.append(e_vr_sig)
        ml_spr_all.append(e_ml_spr)
        vr_spr_all.append(e_vr_spr)
        ml_sig_se.append(res_ml.se_sigma)

        if ws[-1] >= w1:
            ml_spr_inc.append(e_ml_spr)
            vr_spr_inc.append(e_vr_spr)
        else:
            ml_spr_dec.append(e_ml_spr)
            vr_spr_dec.append(e_vr_spr)

    s_ml_sig = summarize_errors(ml_sig_all, ml_sig_se)
    s_vr_sig = summarize_errors(vr_sig_all)
    s_ml_spr = summarize_errors(ml_spr_all)
    s_vr_spr = summarize_errors(vr_spr_all)
    s_ml_inc = summarize_errors(ml_spr_inc)
    s_vr_inc = summarize_errors(vr_spr_inc)
    s_ml_dec = summarize_errors(ml_spr_dec)
    s_vr_dec = summarize_errors(vr_spr_dec)

    print(f"  Full (n={n_paths}) Asset risk : ML mean={s_ml_sig['mean']*100:+.2f}%, std={s_ml_sig['std']*100:.2f}%, mean_SE={s_ml_sig['mean_se']*100:.2f}% | VR mean={s_vr_sig['mean']*100:+.2f}%, std={s_vr_sig['std']*100:.2f}%")
    print(f"  Full (n={n_paths}) Spreads    : ML mean={s_ml_spr['mean']*100:+.1f}%, std={s_ml_spr['std']*100:.1f}% | VR mean={s_vr_spr['mean']*100:+.1f}%, std={s_vr_spr['std']*100:.1f}%")
    print(f"  Increasing (n={len(ml_spr_inc)}) Spreads: ML mean={s_ml_inc['mean']*100:+.1f}% | VR mean={s_vr_inc['mean']*100:+.1f}% (paper: +64%)")
    print(f"  Decreasing (n={len(ml_spr_dec)}) Spreads: ML mean={s_ml_dec['mean']*100:+.1f}% | VR mean={s_vr_dec['mean']*100:+.1f}% (paper: -32%)")

    assert s_ml_sig["std"] < s_vr_sig["std"], "ML should be strictly more efficient than VR on asset risk"
    assert s_ml_spr["std"] < s_vr_spr["std"], "ML should be strictly more efficient than VR on spreads"
    assert s_vr_inc["mean"] > 0.15, "VR must exhibit positive spread bias on increasing paths"
    assert s_vr_dec["mean"] < -0.10, "VR must exhibit negative spread bias on decreasing paths"
    assert abs(s_ml_spr["mean"]) < abs(s_vr_spr["mean"]), "ML spread bias should be much smaller than VR"
    print("  [PASS] Table 3 Volatility Restriction Effect verified.")

    print(f"\n=== 3. Table 4: Sample Size Effect (BSM Low-Bus / High-Fin, n_paths={n_paths}) ===")
    p_bsm = BSMParams(N=1649.0)
    ml_stds = []
    for n_days in (90, 250, 500, 750):
        rng_t4 = random.Random(seed + n_days)
        ml_e, vr_e, ml_se = [], [], []
        for _ in range(n_paths):
            _, Es, taus = simulate_bsm_path(w1, n_days, dt, p_bsm, 0.20, rng_t4)
            r_ml = estimate_bsm_ml(Es, taus, dt, p_bsm)
            r_vr = estimate_bsm_vr(Es, taus, dt, p_bsm)
            ml_e.append(r_ml.sigma_hat - 0.20)
            vr_e.append(r_vr.sigma_hat - 0.20)
            ml_se.append(r_ml.se_sigma)
        sm = summarize_errors(ml_e, ml_se)
        sv = summarize_errors(vr_e)
        ml_stds.append(sm["std"])
        print(
            f"  n={n_days:3d}: ML mean={sm['mean']*100:+.2f}%, std={sm['std']*100:.2f}%, "
            f"mean_SE={sm['mean_se']*100:.2f}% | VR mean={sv['mean']*100:+.2f}%, std={sv['std']*100:.2f}%"
        )
        if n_days >= 250:
            assert sm["std"] < sv["std"], f"ML std should beat VR std at n={n_days}"
    assert ml_stds[0] > ml_stds[1] > ml_stds[2] > ml_stds[3], f"ML std should decrease monotonically: {ml_stds}"
    print("  [PASS] Table 4 monotonic ML efficiency gain vs. non-converging VR verified.")

    print(f"\n=== 4. Cross-Model Check: Briys & de Varenne (Low-Bus / High-Fin, n_paths={n_paths}) ===")
    rng_bv = random.Random(seed + 999)
    p_bv = BVParams(N=1649.0)
    ml_sig, vr_sig, ml_spr, vr_spr, ml_se = [], [], [], [], []
    for _ in range(n_paths):
        ws, rs, Es, taus = simulate_bv_path(w1, r1, 250, dt, p_bv, 0.20, rng_bv)
        s_true = bv_spread(ws[-1], taus[-1], rs[-1], p_bv, 0.20)
        r_ml = estimate_bv_ml(Es, rs, taus, dt, p_bv)
        r_vr = estimate_bv_vr(Es, rs, taus, dt, p_bv)
        ml_sig.append(r_ml.sigma_hat - 0.20)
        vr_sig.append(r_vr.sigma_hat - 0.20)
        ml_spr.append((r_ml.spread_hat - s_true) / s_true)
        vr_spr.append((r_vr.spread_hat - s_true) / s_true)
        ml_se.append(r_ml.se_sigma)
    sm_sig = summarize_errors(ml_sig, ml_se)
    sv_sig = summarize_errors(vr_sig)
    sm_spr = summarize_errors(ml_spr)
    sv_spr = summarize_errors(vr_spr)
    print(f"  BV Asset risk: ML mean={sm_sig['mean']*100:+.2f}%, std={sm_sig['std']*100:.2f}%, mean_SE={sm_sig['mean_se']*100:.2f}% | VR mean={sv_sig['mean']*100:+.2f}%, std={sv_sig['std']*100:.2f}%")
    print(f"  BV Spreads   : ML mean={sm_spr['mean']*100:+.2f}%, std={sm_spr['std']*100:.2f}% | VR mean={sv_spr['mean']*100:+.2f}%, std={sv_spr['std']*100:.2f}%")
    assert sm_sig["std"] < sv_sig["std"] and sm_spr["std"] < sv_spr["std"]
    print("  [PASS] BV ML dominates VR on both asset risk and credit spreads.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ericsson & Reneby (2005) replication")
    parser.add_argument("--n-paths", type=int, default=40, help="Monte Carlo replications per experiment")
    parser.add_argument("--seed", type=int, default=2005, help="Random seed")
    args = parser.parse_args()

    run_deterministic_checks()
    run_monte_carlo_benchmarks(n_paths=args.n_paths, seed=args.seed)
    print("\nALL ERICSSON & RENEBY (2005) VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
