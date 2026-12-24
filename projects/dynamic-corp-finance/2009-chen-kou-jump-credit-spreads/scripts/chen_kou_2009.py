"""
Replication and numerical verification suite for:
Nan Chen and S. G. Kou (2009),
"Credit Spreads, Optimal Capital Structure, and Implied Volatility with
Endogenous Default and Jump Risk",
Mathematical Finance, Vol. 19, No. 3 (July 2009), pp. 343-378.

Zero external dependencies (Python standard library only).

Covers:
1. Double-exponential jump-diffusion characteristic roots (real & complex).
2. Closed-form total debt, firm value, equity, and bond Laplace transform
   (Lemma 2.1, pp. 351-352).
3. Two-stage optimal capital structure, smooth pasting, and local convexity
   (Theorem 3.1, Remark 3.1, Remark B.1; full 72-cell Table 3.2, p. 355).
4. Zero-maturity credit spread limit (Theorem 3.2, p. 356) and finite-maturity
   credit spreads via Abate-Whitt (1992) Euler Laplace inversion
   (Figures 3.1-3.6).
5. Credit default swap (CDS) and equity default swap (EDS) spreads
   (Propositions 3.1-3.2, pp. 364-367).
6. Equity call option pricing & Black-Scholes implied volatility smiles via
   Monte Carlo simulation (Section 3.3, eq. 3.5, fn. 12).
"""

from __future__ import annotations

import cmath
from dataclasses import dataclass, replace
import math
import random
from typing import Callable, List, Sequence, Tuple


@dataclass(frozen=True)
class CKParams:
    """Parameters for Chen & Kou (2009) double-exponential jump-diffusion model."""

    sigma: float = 0.20
    kappa: float = 0.35
    r: float = 0.08
    alpha: float = 0.50
    rho: float = 0.08162
    delta: float = 0.06
    V0: float = 100.0
    m: float = 0.20  # average maturity 1/m = 5 years
    eta_u: float = 3.0
    eta_d: float = 2.0
    p_u: float = 0.50
    lam: float = 0.20

    @property
    def p_d(self) -> float:
        return 1.0 - self.p_u

    @staticmethod
    def case_a(**overrides: float) -> "CKParams":
        """Table 3.1 Case A: pure Brownian motion (lambda = 0)."""
        return replace(CKParams(lam=0.0), **overrides)

    @staticmethod
    def case_b(**overrides: float) -> "CKParams":
        """Table 3.1 Case B: small number of large jumps."""
        return replace(
            CKParams(eta_u=3.0, eta_d=2.0, p_u=0.50, lam=0.20), **overrides
        )

    @staticmethod
    def case_c(**overrides: float) -> "CKParams":
        """Table 3.1 Case C: moderate number of small jumps."""
        return replace(
            CKParams(eta_u=8.0, eta_d=6.0, p_u=0.25, lam=1.00), **overrides
        )


def bisect_root(
    func: Callable[[float], float],
    lo: float,
    hi: float,
    tol: float = 1e-13,
    max_iter: int = 200,
) -> float:
    """Find a root of func in [lo, hi] by bisection."""
    f_lo = func(lo)
    f_hi = func(hi)
    if f_lo == 0.0:
        return lo
    if f_hi == 0.0:
        return hi
    if f_lo * f_hi > 0.0:
        raise ValueError(
            f"Root not bracketed on [{lo}, {hi}]: f(lo)={f_lo}, f(hi)={f_hi}"
        )
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        if hi - lo <= tol * max(1.0, abs(mid)):
            return mid
        f_mid = func(mid)
        if f_mid == 0.0:
            return mid
        if f_lo * f_mid < 0.0:
            hi = mid
            f_hi = f_mid
        else:
            lo = mid
            f_lo = f_mid
    return 0.5 * (lo + hi)


def _eval_poly(coeffs: Sequence[complex], z: complex) -> Tuple[complex, complex]:
    """Evaluate monic/general polynomial and derivative via Horner's method."""
    p = coeffs[0]
    dp = 0j
    for c in coeffs[1:]:
        dp = dp * z + p
        p = p * z + c
    return p, dp


def durand_kerner(
    coeffs: Sequence[complex], max_iter: int = 120, tol: float = 1e-13
) -> List[complex]:
    """Find all complex roots of a monic polynomial via Durand-Kerner + Newton polish."""
    deg = len(coeffs) - 1
    if deg == 1:
        return [-coeffs[1] / coeffs[0]]
    # Normalize to monic
    a0 = coeffs[0]
    mc = [c / a0 for c in coeffs]
    # Cauchy radius estimate for initial circle
    radius = 1.0 + max(abs(c) for c in mc[1:])
    roots = [
        radius * cmath.exp(1j * (2.0 * math.pi * k / deg + 0.137))
        for k in range(deg)
    ]
    for _ in range(max_iter):
        max_step = 0.0
        for i in range(deg):
            zi = roots[i]
            val, _ = _eval_poly(mc, zi)
            denom = 1.0 + 0j
            for j in range(deg):
                if j != i:
                    denom *= zi - roots[j]
            step = val / denom
            roots[i] = zi - step
            s_abs = abs(step)
            if s_abs > max_step:
                max_step = s_abs
        if max_step < tol:
            break
    # Two Newton polish steps
    for i in range(deg):
        z = roots[i]
        for _ in range(3):
            p, dp = _eval_poly(mc, z)
            if abs(dp) > 1e-30:
                z -= p / dp
        roots[i] = z
    return roots


def abate_whitt_euler_invert(
    laplace_fn: Callable[[complex], complex],
    t: float,
    A: float = 18.4,
    n_init: int = 15,
    m_euler: int = 11,
) -> float:
    """
    Abate & Whitt (1992) Euler numerical Laplace transform inversion for
    bounded real-valued functions f(t) on t > 0.
    """
    if t <= 0.0:
        raise ValueError("Laplace inversion requires t > 0.")
    half_A = 0.5 * A
    scale = math.exp(half_A) / t
    s0 = 0.5 * laplace_fn(complex(half_A / t, 0.0)).real

    total_terms = n_init + m_euler
    partial_sums: List[float] = [0.0] * (total_terms + 1)
    acc = s0
    partial_sums[0] = acc
    sign = -1.0
    for k in range(1, total_terms + 1):
        beta = complex(half_A / t, math.pi * k / t)
        acc += sign * laplace_fn(beta).real
        partial_sums[k] = acc
        sign = -sign

    # Binomial Euler summation over partial_sums[n_init .. n_init + m_euler]
    weighted = 0.0
    for j in range(m_euler + 1):
        weighted += math.comb(m_euler, j) * partial_sums[n_init + j]
    return scale * weighted * (2.0 ** (-m_euler))


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_call_price(
    S: float, K: float, T: float, r: float, d: float, vol: float
) -> float:
    """Black-Scholes European call price with continuous dividend yield d."""
    if T <= 0.0:
        return max(S - K, 0.0)
    if vol <= 0.0:
        return max(S * math.exp(-d * T) - K * math.exp(-r * T), 0.0)
    sqrt_t = math.sqrt(T)
    d1 = (math.log(S / K) + (r - d + 0.5 * vol * vol) * T) / (vol * sqrt_t)
    d2 = d1 - vol * sqrt_t
    return S * math.exp(-d * T) * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)


def bs_implied_vol(
    price: float, S: float, K: float, T: float, r: float, d: float
) -> float:
    """Invert Black-Scholes call price for implied volatility."""
    intrinsic = max(S * math.exp(-d * T) - K * math.exp(-r * T), 0.0)
    if price <= intrinsic + 1e-12:
        return 0.0
    lo, hi = 1e-6, 3.0
    while bs_call_price(S, K, T, r, d, hi) < price and hi < 20.0:
        hi *= 2.0
    return bisect_root(
        lambda v: bs_call_price(S, K, T, r, d, v) - price, lo, hi, tol=1e-10
    )


class ChenKou2009Model:
    """Two-sided double-exponential jump-diffusion endogenous-default model."""

    def __init__(self, params: CKParams) -> None:
        if params.sigma <= 0.0:
            raise ValueError("Diffusion volatility sigma must be positive.")
        if params.eta_u <= 1.0:
            raise ValueError("Requires eta_u > 1 for finite E[Z].")
        if params.eta_d <= 0.0:
            raise ValueError("Requires eta_d > 0.")
        if not (0.0 <= params.p_u <= 1.0):
            raise ValueError("Requires 0 <= p_u <= 1.")
        self.p = params
        self.xi = (
            (params.p_u * params.eta_u) / (params.eta_u - 1.0)
            + (params.p_d * params.eta_d) / (params.eta_d + 1.0)
            - 1.0
        )
        self.mu_x = (
            params.r - params.delta - 0.5 * params.sigma * params.sigma
            - params.lam * self.xi
        )

    def jump_variance(self) -> float:
        """Jump variance sigma_jump^2 (fn. 10, p. 357; requires eta_u > 2)."""
        p = self.p
        if p.lam == 0.0:
            return 0.0
        if p.eta_u <= 2.0 and p.p_u > 0.0:
            raise ValueError("Finite jump variance requires eta_u > 2.")
        e_z2 = (
            (p.p_u * p.eta_u) / (p.eta_u - 2.0)
            + (p.p_d * p.eta_d) / (p.eta_d + 2.0)
        )
        e_z = (
            (p.p_u * p.eta_u) / (p.eta_u - 1.0)
            + (p.p_d * p.eta_d) / (p.eta_d + 1.0)
        )
        return p.lam * (e_z2 - e_z * e_z)

    def total_volatility(self) -> float:
        """Total asset volatility sqrt(sigma^2 + sigma_jump^2) (fn. 10)."""
        return math.sqrt(self.p.sigma * self.p.sigma + self.jump_variance())

    def G_real(self, x: float) -> float:
        """Levy exponent G(x) (Section 2.5, p. 351)."""
        p = self.p
        val = -self.mu_x * x + 0.5 * p.sigma * p.sigma * x * x
        if p.lam > 0.0:
            jump_part = -1.0
            if p.p_d > 0.0:
                jump_part += (p.p_d * p.eta_d) / (p.eta_d - x)
            if p.p_u > 0.0:
                jump_part += (p.p_u * p.eta_u) / (p.eta_u + x)
            val += p.lam * jump_part
        return val

    def roots_and_weights_real(
        self, beta: float
    ) -> Tuple[float, float, float, float, float, float]:
        """
        Return (gamma_1, gamma_2, c_1, c_2, d_1, d_2) for real beta >= 0.
        Handles pure Brownian (lambda=0), one-sided, and two-sided jumps.
        """
        p = self.p
        target = p.r + beta

        # Pure Brownian or zero downside jump risk
        if p.lam == 0.0 or p.p_d == 0.0:
            if p.lam == 0.0:
                s2 = p.sigma * p.sigma
                g1 = (self.mu_x + math.sqrt(self.mu_x * self.mu_x + 2.0 * s2 * target)) / s2
            else:
                # Upward jumps only: G(0) = 0 < target, G(+inf) = +inf
                hi = 1.0
                while self.G_real(hi) <= target:
                    hi *= 2.0
                g1 = bisect_root(lambda x: self.G_real(x) - target, 0.0, hi)
            return g1, p.eta_d, 1.0, 0.0, 1.0, 0.0

        # General case with downside jumps (lambda * p_d > 0):
        # 0 < gamma_1 < eta_d < gamma_2 < inf
        eps_pole = 1e-12
        hi_1 = p.eta_d * (1.0 - eps_pole)
        while self.G_real(hi_1) <= target:
            eps_pole *= 0.1
            hi_1 = p.eta_d * (1.0 - eps_pole)
        g1 = bisect_root(lambda x: self.G_real(x) - target, 0.0, hi_1)

        eps_pole = 1e-12
        lo_2 = p.eta_d * (1.0 + eps_pole)
        while self.G_real(lo_2) >= target:
            eps_pole *= 0.1
            lo_2 = p.eta_d * (1.0 + eps_pole)
        hi_2 = max(p.eta_d * 2.0, p.eta_d + 1.0)
        while self.G_real(hi_2) <= target:
            hi_2 *= 2.0
        g2 = bisect_root(lambda x: self.G_real(x) - target, lo_2, hi_2)

        eta_d = p.eta_d
        denom = g2 - g1
        c1 = ((eta_d - g1) / denom) * ((g2 + 1.0) / (eta_d + 1.0))
        c2 = ((g2 - eta_d) / denom) * ((g1 + 1.0) / (eta_d + 1.0))
        d1 = ((eta_d - g1) / denom) * (g2 / eta_d)
        d2 = ((g2 - eta_d) / denom) * (g1 / eta_d)
        return g1, g2, c1, c2, d1, d2

    def roots_and_weights_complex(
        self, beta: complex
    ) -> Tuple[complex, complex, complex, complex, complex, complex]:
        """
        Return complex (gamma_1, gamma_2, c_1, c_2, d_1, d_2) for Re(beta) > 0,
        used in Abate-Whitt Laplace inversion.
        """
        p = self.p
        target = p.r + beta
        A = 0.5 * p.sigma * p.sigma
        B = -self.mu_x
        C = -(target + p.lam)

        if p.lam == 0.0:
            # A x^2 + B x - target = 0
            disc = cmath.sqrt(B * B + 4.0 * A * target)
            r1 = (-B + disc) / (2.0 * A)
            r2 = (-B - disc) / (2.0 * A)
            g1 = r1 if r1.real > 0.0 else r2
            return g1, complex(p.eta_d, 0.0), 1.0 + 0j, 0j, 1.0 + 0j, 0j

        if p.p_d == 0.0:
            # Upward jumps only: (A x^2 + B x + C)(eta_u + x) + lam * p_u * eta_u = 0
            eu = p.eta_u
            coeffs = [
                complex(A),
                complex(A * eu + B),
                B * eu + C,
                C * eu + p.lam * p.p_u * eu,
            ]
            roots = durand_kerner(coeffs)
            pos = [z for z in roots if z.real > 0.0]
            g1 = pos[0]
            return g1, complex(p.eta_d, 0.0), 1.0 + 0j, 0j, 1.0 + 0j, 0j

        if p.p_u == 0.0:
            # One-sided downside jumps: (A x^2 + B x + C)(eta_d - x) + lam * p_d * eta_d = 0
            ed = p.eta_d
            coeffs = [
                complex(-A),
                complex(A * ed - B),
                B * ed - C,
                C * ed + p.lam * p.p_d * ed,
            ]
            roots = durand_kerner(coeffs)
            pos = sorted([z for z in roots if z.real > 0.0], key=lambda z: z.real)
            g1, g2 = pos[0], pos[1]
        else:
            # Full two-sided quartic:
            # (A x^2 + B x + C)(-x^2 + (ed - eu) x + ed*eu)
            # + lam*pd*ed*(eu + x) + lam*pu*eu*(ed - x) = 0
            ed, eu = p.eta_d, p.eta_u
            d_u = ed - eu
            e_prod = ed * eu
            c4 = -A
            c3 = A * d_u - B
            c2 = A * e_prod + B * d_u - C
            c1 = B * e_prod + C * d_u + p.lam * (p.p_d * ed - p.p_u * eu)
            c0 = C * e_prod + p.lam * e_prod * (p.p_d + p.p_u)
            roots = durand_kerner([complex(c4), complex(c3), c2, c1, c0])
            pos = sorted([z for z in roots if z.real > 0.0], key=lambda z: z.real)
            g1, g2 = pos[0], pos[1]

        ed = p.eta_d
        denom = g2 - g1
        c1 = ((ed - g1) / denom) * ((g2 + 1.0) / (ed + 1.0))
        c2 = ((g2 - ed) / denom) * ((g1 + 1.0) / (ed + 1.0))
        d1 = ((ed - g1) / denom) * (g2 / ed)
        d2 = ((g2 - ed) / denom) * (g1 / ed)
        return g1, g2, c1, c2, d1, d2

    def total_debt(self, V: float, V_B: float, P: float) -> float:
        """Total debt value D(V; V_B) (Lemma 2.1, p. 351)."""
        if V <= V_B:
            return self.p.alpha * V
        p = self.p
        g1, g2, c1, c2, d1, d2 = self.roots_and_weights_real(p.m)
        x = V_B / V
        x1 = x ** g1
        x2 = x ** g2 if (c2 != 0.0 or d2 != 0.0) else 0.0
        term1 = (P * (p.rho + p.m) / (p.r + p.m)) * (1.0 - d1 * x1 - d2 * x2)
        term2 = p.alpha * V_B * (c1 * x1 + c2 * x2)
        return term1 + term2

    def firm_value(self, V: float, V_B: float, P: float) -> float:
        """Total market value of the firm v(V; V_B) (Lemma 2.1, p. 352)."""
        if V <= V_B:
            return self.p.alpha * V
        p = self.p
        g1, g2, c1, c2, d1, d2 = self.roots_and_weights_real(0.0)
        x = V_B / V
        x1 = x ** g1
        x2 = x ** g2 if (c2 != 0.0 or d2 != 0.0) else 0.0
        tax = (P * p.kappa * p.rho / p.r) * (1.0 - d1 * x1 - d2 * x2)
        bc = (1.0 - p.alpha) * V_B * (c1 * x1 + c2 * x2)
        return V + tax - bc

    def equity_value(self, V: float, V_B: float, P: float) -> float:
        """Total equity value S(V; V_B) = v(V; V_B) - D(V; V_B)."""
        if V <= V_B:
            return 0.0
        return self.firm_value(V, V_B, P) - self.total_debt(V, V_B, P)

    def epsilon(self) -> float:
        """Optimal endogenous barrier ratio epsilon = V_B^* / P (Theorem 3.1(a), p. 354)."""
        p = self.p
        g1m, g2m, c1m, c2m, d1m, d2m = self.roots_and_weights_real(p.m)
        g10, g20, c10, c20, d10, d20 = self.roots_and_weights_real(0.0)
        num = (
            ((p.rho + p.m) / (p.r + p.m)) * (d1m * g1m + d2m * g2m)
            - (p.kappa * p.rho / p.r) * (d10 * g10 + d20 * g20)
        )
        den = (
            (1.0 - p.alpha) * (c10 * g10 + c20 * g20)
            + p.alpha * (c1m * g1m + c2m * g2m)
            + 1.0
        )
        return num / den

    def optimal_vb(self, P: float) -> float:
        """Endogenous optimal default barrier V_B^*(P) = epsilon * P."""
        return self.epsilon() * P

    def optimal_capital_structure(
        self, V: float | None = None
    ) -> Tuple[float, float, float, float, float]:
        """
        Solve Stage 2 (Theorem 3.1(b), p. 354 & Appendix B, p. 372).
        Returns (P_star, V_B_star, D_star, S_star, v_star).
        """
        V_val = self.p.V0 if V is None else V
        p = self.p
        eps = self.epsilon()
        g10, g20, c10, c20, d10, d20 = self.roots_and_weights_real(0.0)

        b3 = (1.0 - p.alpha) * c10 * (eps ** (g10 + 1.0)) + (
            p.kappa * p.rho / p.r
        ) * d10 * (eps ** g10)
        c3 = (
            (1.0 - p.alpha) * c20 * (eps ** (g20 + 1.0))
            + (p.kappa * p.rho / p.r) * d20 * (eps ** g20)
            if (c20 != 0.0 or d20 != 0.0)
            else 0.0
        )

        # FOC for w = P / V in (0, 1 / eps):
        # kappa*rho/r - b3*(g10+1)*w^g10 - c3*(g20+1)*w^g20 = 0
        def foc(w: float) -> float:
            val = (p.kappa * p.rho / p.r) - b3 * (g10 + 1.0) * (w ** g10)
            if c3 != 0.0:
                val -= c3 * (g20 + 1.0) * (w ** g20)
            return val

        w_max = (1.0 / eps) * (1.0 - 1e-12)
        if foc(w_max) >= 0.0:
            w_star = w_max
        else:
            w_star = bisect_root(foc, 1e-15, w_max)

        P_star = w_star * V_val
        V_B_star = eps * P_star
        v_star = self.firm_value(V_val, V_B_star, P_star)
        D_star = self.total_debt(V_val, V_B_star, P_star)
        S_star = v_star - D_star
        return P_star, V_B_star, D_star, S_star, v_star

    def bond_laplace(
        self, beta: complex, V: float, V_B: float, P: float
    ) -> complex:
        """Laplace transform of unit-par bond price B(V; V_B, T) (Lemma 2.1, p. 351)."""
        p = self.p
        g1, g2, c1, c2, d1, d2 = self.roots_and_weights_complex(beta)
        x = V_B / V
        x1 = x ** g1
        x2 = (x ** g2) if (abs(c2) > 0.0 or abs(d2) > 0.0) else 0j
        pref = (p.rho + beta) / (beta * (p.r + beta))
        t1 = pref * (1.0 - d1 * x1 - d2 * x2)
        t2 = (
            (p.alpha * (p.m + p.r) / (P * (p.m + p.rho)))
            * pref
            * V_B
            * (c1 * x1 + c2 * x2)
        )
        return t1 + t2

    def bond_price(self, V: float, V_B: float, P: float, T: float) -> float:
        """Price of unit-par bond B(V; V_B, T) via Euler Laplace inversion."""
        if V <= V_B:
            c_rec = ((self.p.m + self.p.r) / (self.p.m + self.p.rho)) * (
                self.p.alpha * V / P
            )
            return c_rec * (
                (1.0 - self.p.rho / self.p.r) * math.exp(-self.p.r * T)
                + self.p.rho / self.p.r
            )
        return abate_whitt_euler_invert(
            lambda b: self.bond_laplace(b, V, V_B, P), T
        )

    def credit_spread(self, V: float, V_B: float, P: float, T: float) -> float:
        """Yield spread nu(T) - r for maturity T (Section 3.2, p. 356)."""
        price = self.bond_price(V, V_B, P, T)
        rho = self.p.rho

        def bond_from_yield(nu: float) -> float:
            if abs(nu) < 1e-12:
                return 1.0 + rho * T
            e_nt = math.exp(-nu * T)
            return e_nt + (rho / nu) * (1.0 - e_nt)

        lo, hi = 1e-8, max(0.5, self.p.r + 0.5)
        while bond_from_yield(hi) > price and hi < 50.0:
            hi *= 2.0
        nu_T = bisect_root(lambda nu: bond_from_yield(nu) - price, lo, hi, tol=1e-12)
        return nu_T - self.p.r

    def short_maturity_spread_limit(self, V: float, V_B: float, P: float) -> float:
        """Analytical limit lim_{T->0} (nu(T) - r) (Theorem 3.2, p. 356)."""
        p = self.p
        if p.lam == 0.0 or p.p_d == 0.0:
            return 0.0
        loss_factor = 1.0 - (
            (p.alpha * V_B / P)
            * ((p.m + p.r) / (p.m + p.rho))
            * (p.eta_d / (p.eta_d + 1.0))
        )
        return p.lam * p.p_d * ((V_B / V) ** p.eta_d) * loss_factor

    def cds_spread(
        self, V: float, V_B: float, P: float, t_cds: float, T_bond: float
    ) -> float:
        """CDS spread s for maturity t_cds <= T_bond (Proposition 3.1, pp. 364-365)."""
        if t_cds > T_bond:
            raise ValueError("Proposition 3.1 requires CDS maturity t <= T_bond.")
        p = self.p
        x = V_B / V

        def L_A1(b: complex) -> complex:
            g1, g2, _, _, d1, d2 = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(d2) > 0.0 else 0j
            return (1.0 - (d1 * x1 + d2 * x2)) / (p.r + b)

        def L_A2(b: complex) -> complex:
            g1, g2, c1, c2, _, _ = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(c2) > 0.0 else 0j
            return V_B * (c1 * x1 + c2 * x2) / (p.r + b)

        def L_A3(b: complex) -> complex:
            g1, g2, _, _, d1, d2 = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(d2) > 0.0 else 0j
            return (d1 * x1 + d2 * x2) / b

        def L_A4(b: complex) -> complex:
            g1, g2, c1, c2, _, _ = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(c2) > 0.0 else 0j
            return V_B * (c1 * x1 + c2 * x2) / b

        def L_A5(b: complex) -> complex:
            g1, g2, _, _, d1, d2 = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(d2) > 0.0 else 0j
            return (d1 * x1 + d2 * x2) / (p.r + b)

        A1 = abate_whitt_euler_invert(L_A1, t_cds)
        A2 = abate_whitt_euler_invert(L_A2, t_cds)
        A3 = abate_whitt_euler_invert(L_A3, t_cds)
        A4 = abate_whitt_euler_invert(L_A4, t_cds)
        A5 = abate_whitt_euler_invert(L_A5, t_cds)

        disc = math.exp(-p.r * (T_bond - t_cds))
        one_minus_rr = 1.0 - p.rho / p.r
        rec_mult = ((p.m + p.r) / (p.m + p.rho)) * (p.alpha / P)
        num = (
            one_minus_rr * disc * A5
            + (p.rho / p.r) * A3
            - rec_mult * (one_minus_rr * disc * A2 + (p.rho / p.r) * A4)
        )
        den = 1.0 - A3 - A1
        return p.r * num / den

    def eds_spread(
        self,
        V: float,
        V_B: float,
        P: float,
        S_star: float,
        t_eds: float,
        w: float = 0.5,
        notional: float = 1.0,
    ) -> Tuple[float, float]:
        """
        EDS spread s_tilde for equity trigger S* (Proposition 3.2, p. 367).
        Returns (V_star, s_tilde).
        """
        if S_star <= 0.0:
            V_star = V_B
        else:
            hi = max(V, V_B * 2.0)
            while self.equity_value(hi, V_B, P) < S_star:
                hi *= 2.0
            V_star = bisect_root(
                lambda v_arg: self.equity_value(v_arg, V_B, P) - S_star,
                V_B,
                hi,
            )

        p = self.p
        x = V_star / V

        def L_surv(b: complex) -> complex:
            g1, g2, _, _, d1, d2 = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(d2) > 0.0 else 0j
            return (1.0 - (d1 * x1 + d2 * x2)) / (p.r + b)

        def L_hit(b: complex) -> complex:
            g1, g2, _, _, d1, d2 = self.roots_and_weights_complex(b)
            x1 = x ** g1
            x2 = (x ** g2) if abs(d2) > 0.0 else 0j
            return (d1 * x1 + d2 * x2) / b

        e_surv = abate_whitt_euler_invert(L_surv, t_eds)
        e_hit = abate_whitt_euler_invert(L_hit, t_eds)
        s_tilde = p.r * w * notional * e_hit / (1.0 - e_hit - e_surv)
        return V_star, s_tilde

    def equity_call_iv_mc(
        self,
        V0: float,
        V_B: float,
        P: float,
        T: float,
        strikes: Sequence[float],
        n_paths: int = 5000,
        steps_per_year: int = 252,
        seed: int = 42,
    ) -> Tuple[List[float], List[float], float]:
        """
        Monte Carlo equity call prices (eq. 3.5) and BS implied vols (fn. 12).
        Returns (call_prices, implied_vols, avg_div_yield).
        """
        p = self.p
        rng = random.Random(seed)
        n_steps = max(1, int(round(T * steps_per_year)))
        dt = T / n_steps
        drift_dt = self.mu_x * dt
        sig_sqrt_dt = p.sigma * math.sqrt(dt)
        lam_dt = p.lam * dt
        exp_neg_lam_dt = math.exp(-lam_dt)
        log_V0 = math.log(V0)
        log_VB = math.log(V_B)

        S0 = self.equity_value(V0, V_B, P)
        disc = math.exp(-p.r * T)
        payoff_sums = [0.0] * len(strikes)
        sum_ST = 0.0

        for _ in range(n_paths):
            log_V = log_V0
            defaulted = False
            for _ in range(n_steps):
                log_V += drift_dt + sig_sqrt_dt * rng.gauss(0.0, 1.0)
                if lam_dt > 0.0:
                    # Knuth Poisson draw for small lam*dt
                    L = exp_neg_lam_dt
                    prod = 1.0
                    k_j = 0
                    while True:
                        prod *= rng.random()
                        if prod <= L:
                            break
                        k_j += 1
                    for _ in range(k_j):
                        if rng.random() < p.p_u:
                            log_V += -math.log(rng.random()) / p.eta_u
                        else:
                            log_V -= -math.log(rng.random()) / p.eta_d
                if log_V <= log_VB:
                    defaulted = True
                    break
            if not defaulted:
                S_T = self.equity_value(math.exp(log_V), V_B, P)
                sum_ST += S_T
                for idx, K in enumerate(strikes):
                    if S_T > K:
                        payoff_sums[idx] += S_T - K

        E_ST = sum_ST / n_paths
        d_avg = p.r + math.log(S0 / E_ST) / T if E_ST > 0.0 else p.r
        call_prices = [disc * (ps / n_paths) for ps in payoff_sums]
        ivs = [
            bs_implied_vol(cp, S0, K, T, p.r, d_avg)
            for cp, K in zip(call_prices, strikes)
        ]
        return call_prices, ivs, d_avg


# Exact printed benchmark values from Table 3.2 (p. 355):
# (case_name, alpha, lam) -> 8 columns for (1/m, sigma):
# (0.5,0.2), (0.5,0.4), (1,0.2), (1,0.4), (2,0.2), (2,0.4), (5,0.2), (5,0.4)
TABLE_3_2_BENCHMARKS = {
    ("B", 0.05, 0.0): [7.15, 1.12, 11.21, 2.38, 17.58, 5.07, 30.69, 12.94],
    ("B", 0.05, 0.5): [0.68, 0.20, 1.64, 0.61, 3.96, 1.87, 11.75, 7.36],
    ("B", 0.05, 1.0): [0.12, 0.04, 0.42, 0.20, 1.46, 0.84, 6.58, 4.82],
    ("B", 0.05, 2.0): [0.01, 0.001, 0.05, 0.03, 0.35, 0.24, 3.16, 2.64],
    ("B", 0.25, 0.0): [13.81, 3.22, 18.35, 5.31, 25.12, 9.17, 38.44, 19.11],
    ("B", 0.25, 0.5): [2.50, 0.88, 4.37, 1.89, 8.11, 4.31, 18.71, 12.69],
    ("B", 0.25, 1.0): [0.66, 0.28, 1.50, 0.78, 3.69, 2.31, 11.94, 9.27],
    ("B", 0.25, 2.0): [0.07, 0.04, 0.29, 0.18, 1.19, 0.87, 6.91, 6.01],
    ("B", 0.50, 0.0): [25.48, 9.26, 30.34, 12.67, 37.33, 18.33, 50.54, 31.24],
    ("B", 0.50, 0.5): [8.93, 4.16, 12.44, 6.69, 18.57, 11.62, 33.40, 25.27],
    ("B", 0.50, 1.0): [3.74, 1.99, 6.13, 3.77, 11.01, 7.84, 25.33, 21.33],
    ("B", 0.50, 2.0): [0.88, 0.54, 2.04, 1.43, 5.26, 4.22, 18.55, 16.99],
    ("C", 0.05, 0.0): [7.15, 1.12, 11.21, 2.38, 17.58, 5.07, 30.69, 12.94],
    ("C", 0.05, 0.5): [4.77, 0.88, 7.94, 1.96, 13.22, 4.36, 24.93, 11.79],
    ("C", 0.05, 1.0): [3.39, 0.70, 5.94, 1.62, 10.44, 3.79, 21.08, 10.80],
    ("C", 0.05, 2.0): [1.88, 0.45, 3.64, 1.14, 7.05, 2.91, 16.13, 9.21],
    ("C", 0.25, 0.0): [13.81, 3.22, 18.35, 5.31, 25.12, 9.17, 38.44, 19.11],
    ("C", 0.25, 0.5): [10.13, 2.67, 13.99, 4.55, 20.01, 8.15, 32.53, 17.78],
    ("C", 0.25, 1.0): [7.76, 2.23, 11.11, 3.93, 16.54, 7.28, 28.42, 16.62],
    ("C", 0.25, 2.0): [4.90, 1.58, 7.52, 2.97, 12.07, 5.91, 22.94, 14.71],
    ("C", 0.50, 0.0): [25.48, 9.26, 30.34, 12.67, 37.33, 18.33, 50.54, 31.24],
    ("C", 0.50, 0.5): [20.66, 8.17, 25.19, 11.44, 31.90, 16.96, 45.13, 29.90],
    ("C", 0.50, 1.0): [17.21, 7.24, 21.46, 10.36, 27.93, 15.75, 41.15, 28.70],
    ("C", 0.50, 2.0): [12.56, 5.76, 16.38, 8.60, 22.45, 13.72, 35.66, 26.67],
}


def run_verification() -> None:
    """Verify all theorems, Table 3.2 (144 distinct / 192 total entries), spreads, CDS/EDS, and IV."""
    print("=" * 74)
    print("Chen & Kou (2009) - Replication & Verification Suite")
    print("=" * 74)

    # 1. Verify Table 3.2 (144 distinct entries; 192 total table entries including
    #    the 48 repeated lam=0 entries shared by the Case B and Case C blocks).
    col_specs = [
        (0.5, 0.2),
        (0.5, 0.4),
        (1.0, 0.2),
        (1.0, 0.4),
        (2.0, 0.2),
        (2.0, 0.4),
        (5.0, 0.2),
        (5.0, 0.4),
    ]
    max_err_b = 0.0
    max_err_c_pu25 = 0.0
    max_err_c_pu50 = 0.0
    n_cells = 0
    for (case_name, alpha, lam), expected_row in TABLE_3_2_BENCHMARKS.items():
        for (inv_m, sigma), expected_pct in zip(col_specs, expected_row):
            if case_name == "B":
                params = CKParams.case_b(
                    alpha=alpha, lam=lam, m=1.0 / inv_m, sigma=sigma
                )
            else:
                params = CKParams.case_c(
                    alpha=alpha, lam=lam, m=1.0 / inv_m, sigma=sigma
                )
            model = ChenKou2009Model(params)
            P_s, VB_s, D_s, S_s, v_s = model.optimal_capital_structure()
            # Table 3.2 is titled "Optimal Debt/Equity Ratio" but numerically
            # tabulates the optimal par-debt-to-asset ratio P* / V_0 (in %).
            lev_pv_pct = 100.0 * P_s / model.p.V0
            err = abs(lev_pv_pct - expected_pct)
            if case_name == "B":
                max_err_b = max(max_err_b, err)
                assert err < 0.03, (
                    f"Table 3.2 Case B mismatch (a={alpha}, lam={lam}, "
                    f"1/m={inv_m}, sig={sigma}): got {lev_pv_pct:.3f}% vs {expected_pct:.3f}%"
                )
            else:
                max_err_c_pu25 = max(max_err_c_pu25, err)
                assert err < 0.22, (
                    f"Table 3.2 Case C (p_u=0.25) mismatch (a={alpha}, lam={lam}, "
                    f"1/m={inv_m}, sig={sigma}): got {lev_pv_pct:.3f}% vs {expected_pct:.3f}%"
                )
                # Paper erratum check: Table 3.2 Case C rows match p_u=0.50 within 0.005 pp.
                model_pu50 = ChenKou2009Model(
                    CKParams.case_c(
                        alpha=alpha, lam=lam, m=1.0 / inv_m, sigma=sigma, p_u=0.50
                    )
                )
                P_s50, *_ = model_pu50.optimal_capital_structure()
                err50 = abs(100.0 * P_s50 / model_pu50.p.V0 - expected_pct)
                max_err_c_pu50 = max(max_err_c_pu50, err50)
                assert err50 < 0.006, (
                    f"Table 3.2 Case C (p_u=0.50) mismatch (a={alpha}, lam={lam}, "
                    f"1/m={inv_m}, sig={sigma}): err={err50:.4f} pp"
                )
            n_cells += 1
    print(
        f"[OK] Table 3.2 verified across all {n_cells} entries "
        f"(max |diff|: Case B = {max_err_b:.4f} pp; "
        f"Case C p_u=0.25 = {max_err_c_pu25:.4f} pp, p_u=0.50 = {max_err_c_pu50:.4f} pp)."
    )

    # 2. Verify Theorem 3.1 smooth pasting, local convexity (Remark B.1),
    #    Remark 3.1 bound (3.4), and printed endogenous barriers (pp. 358, 361).
    #    Note: the printed values (21.6947, 19.5422, 17.3502) match Case C to 4 decimals;
    #    Case B gives (22.1531, 19.6269, 17.3002) with the same monotonicity.
    printed_vb_case_c = {0.2: 21.6947, 0.3: 19.5422, 0.4: 17.3502}
    print("\n[Theorem 3.1 & Fig. 3.6] Endogenous Default Barriers (P=30):")
    for sig, exp_vb in printed_vb_case_c.items():
        mc = ChenKou2009Model(CKParams.case_c(sigma=sig))
        vb_c = mc.optimal_vb(30.0)
        assert abs(vb_c - exp_vb) < 1e-3, f"Case C V_B* mismatch: {vb_c} vs {exp_vb}"
        mb = ChenKou2009Model(CKParams.case_b(sigma=sig))
        vb_b = mb.optimal_vb(30.0)
        # Remark 3.1 bound (2.4) / (3.4)
        c_bound = ((mb.p.m + mb.p.r) / (mb.p.m + mb.p.rho)) * (mb.p.alpha * vb_b / 30.0)
        assert 0.0 < c_bound < 1.0
        # Smooth pasting & local convexity at V = V_B^*
        h = 1e-5
        s0 = mb.equity_value(vb_b, vb_b, 30.0)
        s1 = mb.equity_value(vb_b + h, vb_b, 30.0)
        s2 = mb.equity_value(vb_b + 2.0 * h, vb_b, 30.0)
        dS = (s1 - s0) / h
        d2S = (s2 - 2.0 * s1 + s0) / (h * h)
        assert abs(s0) < 1e-12
        assert abs(dS) < 1e-3, f"Smooth pasting failed: dS={dS}"
        assert d2S > 0.0, f"Local convexity failed: d2S={d2S}"
        print(
            f"  sigma={sig:.1f}: Case C V_B*={vb_c:.4f} (paper {exp_vb:.4f}), "
            f"Case B V_B*={vb_b:.4f}, dS/dV|_{{V_B}}={dS:.2e}, d2S/dV2={d2S:.4f} > 0"
        )

    # 3. Verify Theorem 3.2 short-maturity spread limit vs Euler Laplace inversion
    #    AND short-maturity non-monotonicity in sigma (Fig. 3.4 & 3.6)
    print("\n[Theorem 3.2 & Fig. 3.6] Credit Spreads & Short-Maturity Inversion:")
    cs_short = {}
    for sig in (0.2, 0.3, 0.4):
        m = ChenKou2009Model(CKParams.case_b(sigma=sig))
        vb = m.optimal_vb(30.0)
        lim0 = m.short_maturity_spread_limit(100.0, vb, 30.0)
        cs_tiny = m.credit_spread(100.0, vb, 30.0, 0.01)
        cs_025 = m.credit_spread(100.0, vb, 30.0, 0.25)
        cs_2y = m.credit_spread(100.0, vb, 30.0, 2.0)
        assert abs(cs_tiny - lim0) < 5e-4, f"T->0 limit mismatch: {cs_tiny} vs {lim0}"
        cs_short[sig] = cs_025
        print(
            f"  sigma={sig:.1f}: lim(T->0)={lim0*1e4:5.2f} bp, "
            f"T=0.01y={cs_tiny*1e4:5.2f} bp, T=0.25y={cs_025*1e4:5.2f} bp, "
            f"T=2y={cs_2y*1e4:5.2f} bp"
        )
    # Non-monotonicity: at short maturity T=0.25y, higher sigma -> LOWER spread!
    assert cs_short[0.2] > cs_short[0.3] > cs_short[0.4], (
        "Expected decreasing short-maturity spreads in sigma under endogenous default"
    )
    print("  [OK] Confirmed short-maturity credit spread decreases in sigma (Fig. 3.6).")

    # 4. Verify Figure 3.1 (upward, humped, downward shapes) & Figure 3.2 (upward speculative)
    #    Note: Fig. 3.1 caption prints p_u=0.75, while the plotted curves use p_d=0.75 (p_u=0.25).
    print("\n[Figure 3.1] Flexible Credit Spread Shapes (Row 1, p_d=0.75, bps):")
    fig31_base = CKParams(
        sigma=0.10,
        kappa=0.35,
        r=0.08,
        alpha=0.50,
        rho=0.01,
        delta=0.01,
        V0=100.0,
        m=3.0,
        eta_u=3.0,
        eta_d=2.0,
        p_u=0.25,
        lam=0.50,
    )
    m31 = ChenKou2009Model(fig31_base)
    for P_val, label in ((10.0, "upward"), (30.0, "humped"), (60.0, "downward")):
        vb = m31.optimal_vb(P_val)
        s0 = m31.short_maturity_spread_limit(100.0, vb, P_val) * 1e4
        s1 = m31.credit_spread(100.0, vb, P_val, 1.0) * 1e4
        s10 = m31.credit_spread(100.0, vb, P_val, 10.0) * 1e4
        print(f"  P={P_val:4.1f} ({label:8s}): T->0={s0:6.1f}, 1y={s1:6.1f}, 10y={s10:6.1f} bp")
        if label == "upward":
            assert s0 < s1 < s10
        elif label == "humped":
            assert s1 > s0 and s1 > s10
        else:
            assert s0 > s1 > s10

    # Verify fn. 10 total volatility = 40% (Fig. 3.5 & 3.8 exact pairs) and Fig. 3.2 upward speculative curve
    m35_b = ChenKou2009Model(CKParams.case_b(sigma=0.10, lam=0.26))
    m35_c = ChenKou2009Model(CKParams.case_c(sigma=0.20, lam=3.57))
    assert abs(m35_b.total_volatility() - 0.40) < 2e-3
    assert abs(m35_c.total_volatility() - 0.40) < 2e-3
    m32 = ChenKou2009Model(CKParams.case_b(sigma=0.10, lam=0.2062, rho=0.02))
    vb32 = m32.optimal_vb(50.0)
    s32_1 = m32.credit_spread(100.0, vb32, 50.0, 1.0) * 1e4
    s32_14 = m32.credit_spread(100.0, vb32, 50.0, 14.0) * 1e4
    assert s32_1 > 100.0 and s32_14 > s32_1
    # Paper erratum check: Fig. 3.2 plotted curve (~120 -> ~180 bp, sigma_tot=40%) uses lam=0.26.
    m32_26 = ChenKou2009Model(CKParams.case_b(sigma=0.10, lam=0.26, rho=0.02))
    vb32_26 = m32_26.optimal_vb(50.0)
    s32_26_1 = m32_26.credit_spread(100.0, vb32_26, 50.0, 1.0) * 1e4
    s32_26_14 = m32_26.credit_spread(100.0, vb32_26, 50.0, 14.0) * 1e4
    assert 125.0 < s32_26_1 < 145.0 and 175.0 < s32_26_14 < 190.0
    print(
        f"[OK] Figure 3.2 speculative upward curve (P/V=50%): "
        f"lam=0.2062: {s32_1:.1f}->{s32_14:.1f} bp; "
        f"lam=0.26 (plotted, sigma_tot=40%): {s32_26_1:.1f}->{s32_26_14:.1f} bp; "
        f"Fig. 3.5 sigma_tot: Case B={m35_b.total_volatility():.4f}, Case C={m35_c.total_volatility():.4f}"
    )

    # 5. Verify Laplace inversion consistency against exact integral D(V; V_B)/P
    #    Note: B_hat(m) = integral_0^inf e^{-mT} B(T) dT = D(V; V_B) / (m * P)
    m_b = ChenKou2009Model(CKParams.case_b())
    vb_b = m_b.optimal_vb(30.0)
    d_exact = m_b.total_debt(100.0, vb_b, 30.0)
    d_from_laplace = 30.0 * m_b.p.m * m_b.bond_laplace(complex(m_b.p.m, 0.0), 100.0, vb_b, 30.0).real
    assert abs(d_exact - d_from_laplace) < 1e-10

    # 6. Verify Propositions 3.1 & 3.2 (CDS and EDS spreads)
    cds_5y = m_b.cds_spread(100.0, vb_b, 30.0, t_cds=5.0, T_bond=5.0)
    cs_5y = m_b.credit_spread(100.0, vb_b, 30.0, T=5.0)
    assert cds_5y > 0.0 and abs(cds_5y - cs_5y) / cs_5y < 0.25
    S0_b = m_b.equity_value(100.0, vb_b, 30.0)
    V_star_eds, eds_5y = m_b.eds_spread(
        100.0, vb_b, 30.0, S_star=0.30 * S0_b, t_eds=5.0, w=0.5, notional=1.0
    )
    assert vb_b < V_star_eds < 100.0 and eds_5y > 0.0
    print(
        f"\n[Propositions 3.1-3.2] Case B (P=30, 5y): "
        f"bond spread={cs_5y*1e4:.2f} bp, CDS={cds_5y*1e4:.2f} bp, "
        f"EDS(S*=30% S0, w=0.5)={eds_5y*1e4:.2f} bp (V*={V_star_eds:.2f})"
    )

    # 7. Fast Monte Carlo smoke check for Section 3.3 equity call implied volatility smile
    strikes = [S0_b * math.exp(lm) for lm in (-0.30, 0.0, 0.25)]
    _, ivs, d_avg = m_b.equity_call_iv_mc(
        100.0, vb_b, 30.0, T=0.25, strikes=strikes, n_paths=4000, seed=42
    )
    assert ivs[0] > ivs[1] and ivs[2] > ivs[1], f"Expected smile in two-sided Case B, got {ivs}"
    print(
        f"[OK] Section 3.3 MC implied vol smile (Case B, T=0.25y, 4000 paths, d={d_avg:.4f}): "
        f"IV(-0.30)={ivs[0]:.3f} > IV(0)={ivs[1]:.3f} < IV(+0.25)={ivs[2]:.3f}"
    )

    print("\nAll verification checks passed.")


if __name__ == "__main__":
    run_verification()
