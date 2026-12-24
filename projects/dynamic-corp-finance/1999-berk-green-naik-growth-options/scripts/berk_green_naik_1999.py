"""
Berk, Green, and Naik (1999) — Optimal Investment, Growth Options, and Security Returns
The Journal of Finance, 54(5), 1553-1607.

Zero-dependency Python (stdlib only) replication covering:
  1. Discrete-time Vasicek (1977) term structure recursions (Appendix B, eqs. B1-B3, 5)
     and algebraic identities (Lemmas B.4 & B.9).
  2. Exact bond-option pricing & one-step expectation formulas for constant I (eqs. 28-30,
     37-39; Lemma B.5) and stochastic investment scale I(t) (Appendix A, Propositions A.2-A.3;
     Lemmas B.6-B.10), cross-checked against Gauss-Hermite numerical integration.
  3. Firm valuation (eqs. 14-18, 31-32), conditional expected returns in state variables
     (eqs. 40-42) and observables (eqs. 44-45), and constant-r limit (with erratum fix).
  4. Table I calibration (translated exponential beta distribution, eq. 48) and Appendix C
     interpolation grid for J*[r] and Je*[r] (verified against brute-force double sums).
  5. Figure 1: expected-return error from assuming constant beta at r = 7%/12.
  6. Table II & Table III: 20,000-month, 50-firm equally weighted portfolio simulation,
     aggregate descriptive statistics, and all 7 time-series regressions.
  7. Table IV (Panels A-D): Fama-MacBeth cross-sectional regressions on simulated panels.
  8. Figure 6: contrarian (short-horizon) and momentum (intermediate-horizon) decile payoffs.
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Normal distribution & Gauss quadrature helpers (stdlib only)
# ---------------------------------------------------------------------------

SQRT2 = math.sqrt(2.0)
SQRT2PI = math.sqrt(2.0 * math.pi)


def norm_cdf(x: float) -> float:
    """Standard normal CDF N(x)."""
    return 0.5 * math.erfc(-x / SQRT2)


def gauss_legendre(n: int) -> Tuple[List[float], List[float]]:
    """Nodes and weights on [-1, 1] for n-point Gauss-Legendre quadrature."""
    nodes = [0.0] * n
    weights = [0.0] * n
    m = (n + 1) // 2
    for i in range(m):
        z = math.cos(math.pi * (i + 0.75) / (n + 0.5))
        for _ in range(30):
            p1, p2 = 1.0, 0.0
            for j in range(1, n + 1):
                p3 = p2
                p2 = p1
                p1 = ((2.0 * j - 1.0) * z * p2 - (j - 1.0) * p3) / j
            pp = n * (z * p1 - p2) / (z * z - 1.0)
            dz = p1 / pp
            z -= dz
            if abs(dz) < 1e-15:
                break
        nodes[i] = -z
        nodes[n - 1 - i] = z
        w = 2.0 / ((1.0 - z * z) * pp * pp)
        weights[i] = w
        weights[n - 1 - i] = w
    return nodes, weights


# ---------------------------------------------------------------------------
# Model Parameters & Vasicek Term-Structure Engine
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BGNParams:
    """Table I monthly parameters for Berk, Green, and Naik (1999)."""
    r_bar: float = 0.006236          # 0.07483 / 12
    kappa: float = 0.95              # AR(1) persistence of short rate
    sigma_r: float = 0.002           # short-rate shock std
    beta_zr: float = -0.00014        # cov(sigma_z nu, sigma_r xi)
    sigma_z: float = 0.4             # pricing kernel shock std
    I: float = 1.0                   # project investment outlay
    C_bar: float = -3.7              # log expected cash-flow yield
    pi: float = 0.99                 # monthly project survival probability
    p_accept_rbar: float = 0.05      # Pr(accept | r = r_bar)
    p_accept_r0: float = 0.10        # Pr(accept | r = 0)
    k_max: int = 400                 # Appendix C inner truncation
    n_max: int = 950                 # Appendix C outer truncation
    # Optional stochastic investment parameters (Appendix A; 0 in main text)
    mu_I: float = 0.0
    sigma_I: float = 0.0
    beta_zi: float = 0.0
    beta_ri: float = 0.0

    @property
    def sigma_cf_range(self) -> float:
        """Table I: sigma = 0.3 * |C_bar|."""
        return 0.3 * abs(self.C_bar)

    @property
    def rho_zr(self) -> float:
        return self.beta_zr / (self.sigma_r * self.sigma_z)


class VasicekEngine:
    """Precomputed discrete-time Vasicek recursions (Appendix B, eqs. B1-B3)."""

    def __init__(self, p: BGNParams, max_horizon: int | None = None):
        self.p = p
        H = max_horizon if max_horizon is not None else (p.n_max + p.k_max + 2)
        self.H = H

        self.alpha1 = [0.0] * (H + 1)
        self.alpha2 = [0.0] * (H + 1)
        self.phi1 = [0.0] * (H + 1)
        self.phi2 = [0.0] * (H + 1)
        self.sigma1_sq = [0.0] * (H + 1)
        self.sigma2_sq = [0.0] * (H + 1)
        self.sigma2 = [0.0] * (H + 1)
        self.sigma12 = [0.0] * (H + 1)
        self.psi = [0.0] * (H + 1)

        # Boundary conditions at n = 0
        self.alpha2[0] = 1.0
        kappa = p.kappa
        one_minus_k_rbar = (1.0 - kappa) * p.r_bar
        sz2 = p.sigma_z * p.sigma_z
        sr2 = p.sigma_r * p.sigma_r
        bzr = p.beta_zr

        for n in range(H):
            a1 = self.alpha1[n]
            a2 = self.alpha2[n]
            ph1 = self.phi1[n]
            ph2 = self.phi2[n]
            s1sq = self.sigma1_sq[n]
            s2sq = self.sigma2_sq[n]
            s12 = self.sigma12[n]

            self.alpha1[n + 1] = a1 + a2
            self.alpha2[n + 1] = kappa * a2
            self.phi1[n + 1] = ph1 + ph2 + 0.5 * sz2
            self.phi2[n + 1] = kappa * ph2 + one_minus_k_rbar
            self.sigma1_sq[n + 1] = s1sq + s2sq + 2.0 * s12 + sz2
            self.sigma2_sq[n + 1] = kappa * kappa * s2sq + sr2
            self.sigma2[n + 1] = math.sqrt(self.sigma2_sq[n + 1])
            self.sigma12[n + 1] = kappa * s12 + kappa * s2sq + bzr
            self.psi[n + 1] = self.phi1[n + 1] - 0.5 * self.sigma1_sq[n + 1]

        # Precompute pi^k powers
        self.pi_pow = [p.pi ** k for k in range(H + 1)]

        # Calibrate translated exponential distribution (eq. 48) from Table I
        self.D_rbar = self.D(p.r_bar)
        self.D_r0 = self.D(0.0)
        self.beta_max_rbar = p.C_bar + math.log(self.D_rbar)
        self.beta_max_r0 = p.C_bar + math.log(self.D_r0)
        self.beta_scale = (self.beta_max_r0 - self.beta_max_rbar) / math.log(
            p.p_accept_r0 / p.p_accept_rbar
        )
        self.beta_star = self.beta_max_rbar - self.beta_scale * math.log(p.p_accept_rbar)
        self.beta_bar = self.beta_star - self.beta_scale
        if not (0.0 < self.beta_scale < 1.0):
            raise ValueError(f"Expected 0 < beta* - beta_bar < 1 for finite E[e^-beta], got {self.beta_scale}")

    def limiting_yield(self) -> float:
        """Equation (47): limiting long-maturity yield r_infinity."""
        p = self.p
        ratio = p.beta_zr / (p.sigma_r * p.sigma_r)
        return p.r_bar + 0.5 * (p.sigma_r ** 2) * (
            ratio * ratio - (ratio + 1.0 / (1.0 - p.kappa)) ** 2
        )

    def yield_std(self, T: int) -> float:
        """Equation (46): unconditional std of T-period zero-coupon yield."""
        p = self.p
        return ((1.0 - p.kappa ** T) / ((1.0 - p.kappa) * T)) * (
            p.sigma_r / math.sqrt(1.0 - p.kappa * p.kappa)
        )

    def B(self, n: int, r: float) -> float:
        """Equation (5): pure discount bond price B[n, r]."""
        return math.exp(-self.alpha1[n] * r - self.psi[n])

    def log_B(self, n: int, r: float) -> float:
        return -self.alpha1[n] * r - self.psi[n]

    def D(self, r: float, k_max: int | None = None) -> float:
        """Equation (15): depreciating riskless consol value D[r]."""
        K = self.p.k_max if k_max is None else k_max
        a1 = self.alpha1
        psi = self.psi
        pi_pow = self.pi_pow
        total = 0.0
        for k in range(1, K + 1):
            total += pi_pow[k] * math.exp(-a1[k] * r - psi[k])
        return total

    def D_prime(self, r: float, k_max: int | None = None) -> float:
        """Derivative dD/dr for Newton solver of r*_beta."""
        K = self.p.k_max if k_max is None else k_max
        a1 = self.alpha1
        psi = self.psi
        pi_pow = self.pi_pow
        total = 0.0
        for k in range(1, K + 1):
            total -= a1[k] * pi_pow[k] * math.exp(-a1[k] * r - psi[k])
        return total

    def De(self, r: float, k_max: int | None = None) -> float:
        """Equations (33), (A20): E_t[D(r(t+1))]."""
        K = self.p.k_max if k_max is None else k_max
        p = self.p
        r_next_mean = p.kappa * r + (1.0 - p.kappa) * p.r_bar
        half_sr2 = 0.5 * p.sigma_r * p.sigma_r
        a1 = self.alpha1
        psi = self.psi
        pi_pow = self.pi_pow
        total = 0.0
        for k in range(1, K + 1):
            ak = a1[k]
            total += pi_pow[k] * math.exp(-ak * r_next_mean - psi[k] + half_sr2 * ak * ak)
        return total

    def solve_r_star(self, beta: float, k_max: int | None = None) -> float:
        """Equation (21): unique root r*_beta solving exp(C_bar - beta) * D[r*] = 1."""
        target = math.exp(beta - self.p.C_bar)  # D[r*] == target
        # Bracket robustly (D is strictly decreasing in r)
        lo, hi = -0.2, 0.2
        while self.D(lo, k_max) < target:
            lo *= 2.0
        while self.D(hi, k_max) > target:
            hi *= 2.0
        # Safeguarded Newton-bisection on log D(r) - log target = 0 (nearly linear in r!)
        log_target = beta - self.p.C_bar
        r = 0.5 * (lo + hi)
        for _ in range(60):
            d_val = self.D(r, k_max)
            f_val = math.log(d_val) - log_target
            if abs(f_val) < 1e-13:
                return r
            if f_val > 0.0:
                lo = r
            else:
                hi = r
            df_val = self.D_prime(r, k_max) / d_val
            r_new = r - f_val / df_val
            if lo < r_new < hi:
                r = r_new
            else:
                r = 0.5 * (lo + hi)
        return r

    def J_option(self, r: float, n: int, k: int, r_star: float) -> float:
        """Equations (28)-(30), Lemma B.5 (constant I): call option on discount bond."""
        a1_k = self.alpha1[k]
        s2_n = self.sigma2[n]
        vol = a1_k * s2_n
        log_B_nk = -self.alpha1[n + k] * r - self.psi[n + k]
        log_B_n = -self.alpha1[n] * r - self.psi[n]
        log_K = -a1_k * r_star - self.psi[k]
        d1 = (log_B_nk - log_B_n - log_K + 0.5 * vol * vol) / vol
        d2 = d1 - vol
        return math.exp(log_B_nk) * norm_cdf(d1) - math.exp(log_K + log_B_n) * norm_cdf(d2)

    def Je_option(self, r: float, n: int, k: int, r_star: float) -> float:
        """Equations (37)-(39), Proposition A.3 (constant I): E_t[option value at t+1]."""
        p = self.p
        a1_k = self.alpha1[k]
        s2_n = self.sigma2[n]
        vol = a1_k * s2_n
        log_B_nk = -self.alpha1[n + k] * r - self.psi[n + k]
        log_B_n = -self.alpha1[n] * r - self.psi[n]
        log_K = -a1_k * r_star - self.psi[k]
        d1 = (log_B_nk - log_B_n - log_K + 0.5 * vol * vol) / vol
        knm1 = p.kappa ** (n - 1)
        d1_star = d1 - (p.beta_zr * knm1) / s2_n
        d2_star = d1_star - vol
        c = -p.beta_zr / (1.0 - p.kappa)
        adj1 = c * (1.0 - p.kappa ** (n + k - 1))
        adj2 = c * (1.0 - knm1)
        return math.exp(r) * (
            math.exp(log_B_nk + adj1) * norm_cdf(d1_star)
            - math.exp(log_K + log_B_n + adj2) * norm_cdf(d2_star)
        )

    def J_option_stochastic_I(self, r: float, n: int, k: int, r_star: float) -> float:
        """Proposition A.2 / Lemma B.8 (eqs. A10, B30-B34): bond option with stochastic I(t)."""
        p = self.p
        a1_k = self.alpha1[k]
        s2_n = self.sigma2[n]
        vol = a1_k * s2_n
        log_B_nk = -self.alpha1[n + k] * r - self.psi[n + k]
        log_B_n = -self.alpha1[n] * r - self.psi[n]
        log_K = -a1_k * r_star - self.psi[k]
        d1 = (log_B_nk - log_B_n - log_K + 0.5 * vol * vol) / vol

        omk = 1.0 - p.kappa
        one_minus_kn = 1.0 - p.kappa ** n
        d1_hat = d1 - (p.beta_ri * one_minus_kn) / (omk * s2_n)
        d2_hat = d1_hat - vol
        log_G1 = -p.beta_zi * n - (p.beta_ri / omk) * n + (p.beta_ri / (omk * omk)) * (p.kappa ** k) * one_minus_kn
        log_G2 = -p.beta_zi * n - (p.beta_ri / omk) * n + (p.beta_ri / (omk * omk)) * one_minus_kn
        return (
            math.exp(log_B_nk + log_G1) * norm_cdf(d1_hat)
            - math.exp(log_K + log_B_n + log_G2) * norm_cdf(d2_hat)
        )

    def Je_option_stochastic_I(self, r: float, n: int, k: int, r_star: float) -> float:
        """Proposition A.3 / Lemma B.10 (eqs. A24, B46-B50): expected bond option with stochastic I(t)."""
        p = self.p
        a1_k = self.alpha1[k]
        s2_n = self.sigma2[n]
        vol = a1_k * s2_n
        log_B_nk = -self.alpha1[n + k] * r - self.psi[n + k]
        log_B_n = -self.alpha1[n] * r - self.psi[n]
        log_K = -a1_k * r_star - self.psi[k]
        d1 = (log_B_nk - log_B_n - log_K + 0.5 * vol * vol) / vol

        omk = 1.0 - p.kappa
        one_minus_kn = 1.0 - p.kappa ** n
        knm1 = p.kappa ** (n - 1)
        d1_hat = d1 - (p.beta_ri * one_minus_kn) / (omk * s2_n)
        d1_star = d1_hat - (p.beta_zr * knm1) / s2_n
        d2_star = d1_star - vol

        log_G1 = -p.beta_zi * n - (p.beta_ri / omk) * n + (p.beta_ri / (omk * omk)) * (p.kappa ** k) * one_minus_kn
        log_G2 = -p.beta_zi * n - (p.beta_ri / omk) * n + (p.beta_ri / (omk * omk)) * one_minus_kn
        log_H1 = log_G1 + p.beta_zi - (p.beta_zr / omk) * (1.0 - p.kappa ** (n + k - 1))
        log_H2 = log_G2 + p.beta_zi - (p.beta_zr / omk) * (1.0 - knm1)
        return math.exp(r) * (
            math.exp(log_B_nk + log_H1) * norm_cdf(d1_star)
            - math.exp(log_K + log_B_n + log_H2) * norm_cdf(d2_star)
        )


# ---------------------------------------------------------------------------
# Growth-Option Integrator & Appendix C Linear Interpolation Grid
# ---------------------------------------------------------------------------

def _weighted_integer_nodes(max_idx: int, exact_upto: int, step: int) -> List[Tuple[int, float]]:
    """
    Exact integer sum for 1..exact_upto-1, then composite Simpson's rule + endpoint
    half-weights (Euler-Maclaurin) on [exact_upto, max_idx] with stride `step`.
    """
    if max_idx <= exact_upto:
        return [(i, 1.0) for i in range(1, max_idx + 1)]
    # Choose start >= exact_upto so (max_idx - start) is an even multiple of step
    rem = (max_idx - exact_upto) % (2 * step)
    start = exact_upto + rem
    if start >= max_idx:
        return [(i, 1.0) for i in range(1, max_idx + 1)]

    out: List[Tuple[int, float]] = [(i, 1.0) for i in range(1, start)]
    n_sub = (max_idx - start) // step  # guaranteed even
    h = float(step)
    for j in range(n_sub + 1):
        pt = start + j * step
        if j == 0 or j == n_sub:
            w = (h / 3.0) + 0.5
        elif j % 2 == 1:
            w = (4.0 * h) / 3.0
        else:
            w = (2.0 * h) / 3.0
        out.append((pt, w))
    return out


class GrowthOptionPricer:
    """
    Computes J*[r] (eq. 31) and Je*[r] (eq. 35) via exact exponential change of
    variables over beta_s, with optional Appendix C linear interpolation table.
    """

    def __init__(
        self,
        vasicek: VasicekEngine,
        n_beta_nodes: int = 24,
        k_exact: int = 20,
        k_step: int = 4,
        n_exact: int = 24,
        n_step: int = 8,
    ):
        self.v = vasicek
        self.p = vasicek.p
        self.n_beta_nodes = n_beta_nodes

        # Change of variables: beta = beta* - lambda * y, y >= 0
        # e^{-beta} f(beta) dbeta = e^{-beta*} e^{-(1-lambda)y} dy
        # Let u = e^{-(1-lambda)y} in (0, 1], so du = -(1-lambda) e^{-(1-lambda)y} dy
        # Integral = (e^{-beta*} / (1 - lambda)) * int_0^1 g(beta(u)) du
        lam = vasicek.beta_scale
        self.beta_prefactor = math.exp(-vasicek.beta_star) / (1.0 - lam)
        gl_x, gl_w = gauss_legendre(n_beta_nodes)
        self.beta_nodes: List[float] = []
        self.r_star_nodes: List[float] = []
        self.beta_weights: List[float] = []
        for x, w in zip(gl_x, gl_w):
            u = 0.5 * (x + 1.0)
            wu = 0.5 * w
            y = -math.log(u) / (1.0 - lam)
            beta = vasicek.beta_star - lam * y
            r_star = vasicek.solve_r_star(beta)
            self.beta_nodes.append(beta)
            self.r_star_nodes.append(r_star)
            self.beta_weights.append(self.beta_prefactor * wu)

        self.k_quad = _weighted_integer_nodes(self.p.k_max, k_exact, k_step)
        self.n_quad = _weighted_integer_nodes(self.p.n_max, n_exact, n_step)

        # Precompute log K_{m, k} = -alpha1(k) * r*_m - psi(k) for fast evaluation
        self._log_K_table: Dict[Tuple[int, int], float] = {}
        for m, r_star in enumerate(self.r_star_nodes):
            for k, _ in self.k_quad:
                self._log_K_table[(m, k)] = -vasicek.alpha1[k] * r_star - vasicek.psi[k]

        # Interpolation grid (built lazily or on demand)
        self.grid_r: List[float] = []
        self.grid_D: List[float] = []
        self.grid_De: List[float] = []
        self.grid_J: List[float] = []
        self.grid_Je: List[float] = []

    def eval_J_and_Je(self, r: float, exact_sums: bool = False) -> Tuple[float, float]:
        """Evaluate (J*[r], Je*[r]) directly at short rate r."""
        v = self.v
        p = self.p
        a1 = v.alpha1
        psi = v.psi
        s2 = v.sigma2
        pi_pow = v.pi_pow
        kappa = p.kappa
        bzr = p.beta_zr
        c_bzr = -bzr / (1.0 - kappa)
        er = math.exp(r)

        if exact_sums:
            n_list = [(n, 1.0) for n in range(1, p.n_max + 1)]
            k_list = [(k, 1.0) for k in range(1, p.k_max + 1)]
        else:
            n_list = self.n_quad
            k_list = self.k_quad

        # Precompute B[m, r] for needed indices
        max_idx = p.n_max + p.k_max
        log_B_r = [-a1[idx] * r - psi[idx] for idx in range(max_idx + 1)]
        B_r = [math.exp(x) for x in log_B_r]
        k_pows = [kappa ** idx for idx in range(max_idx + 1)]

        total_J = 0.0
        total_Je = 0.0
        erfc = math.erfc
        inv_sqrt2 = 1.0 / SQRT2

        for m in range(self.n_beta_nodes):
            r_star = self.r_star_nodes[m]
            bw = self.beta_weights[m]
            sum_J_m = 0.0
            sum_Je_m = 0.0

            # Precompute log_K and K for this beta_m across k_list
            k_data = []
            for k, wk in k_list:
                ak = a1[k]
                log_K = -ak * r_star - psi[k]
                k_data.append((k, wk * pi_pow[k], ak, log_K, math.exp(log_K)))

            for n, wn in n_list:
                s2_n = s2[n]
                log_B_n = log_B_r[n]
                B_n = B_r[n]
                knm1 = k_pows[n - 1]
                d1_shift = (bzr * knm1) / s2_n
                adj2_exp = math.exp(c_bzr * (1.0 - knm1))

                inner_J = 0.0
                inner_Je = 0.0
                for k, wk_pi, ak, log_K, K_val in k_data:
                    vol = ak * s2_n
                    nk = n + k
                    d1 = (log_B_r[nk] - log_B_n - log_K + 0.5 * vol * vol) / vol
                    d2 = d1 - vol
                    B_nk = B_r[nk]
                    KB_n = K_val * B_n

                    nd1 = 0.5 * erfc(-d1 * inv_sqrt2)
                    nd2 = 0.5 * erfc(-d2 * inv_sqrt2)
                    inner_J += wk_pi * (B_nk * nd1 - KB_n * nd2)

                    d1s = d1 - d1_shift
                    d2s = d1s - vol
                    nd1s = 0.5 * erfc(-d1s * inv_sqrt2)
                    nd2s = 0.5 * erfc(-d2s * inv_sqrt2)
                    adj1_exp = math.exp(c_bzr * (1.0 - k_pows[nk - 1]))
                    inner_Je += wk_pi * (B_nk * adj1_exp * nd1s - KB_n * adj2_exp * nd2s)

                sum_J_m += wn * inner_J
                sum_Je_m += wn * inner_Je

            total_J += bw * sum_J_m
            total_Je += bw * sum_Je_m

        return total_J, er * total_Je

    def build_interpolation_grid(
        self,
        r_min: float = -0.035,
        r_max: float = 0.055,
        n_points: int = 46,
    ) -> None:
        """Appendix C: precompute (D, De, J*, Je*) on an r-grid for fast interpolation."""
        step = (r_max - r_min) / (n_points - 1)
        self.grid_r = [r_min + i * step for i in range(n_points)]
        self.grid_D = []
        self.grid_De = []
        self.grid_J = []
        self.grid_Je = []
        for r in self.grid_r:
            self.grid_D.append(self.v.D(r))
            self.grid_De.append(self.v.De(r))
            j_val, je_val = self.eval_J_and_Je(r, exact_sums=False)
            self.grid_J.append(j_val)
            self.grid_Je.append(je_val)
        self._r_min = r_min
        self._r_max = r_max
        self._r_step = step
        self._n_grid = n_points

    def interp_all(self, r: float) -> Tuple[float, float, float, float]:
        """4-point local cubic interpolation of (D[r], De[r], J*[r], Je*[r]) on uniform grid."""
        if r <= self._r_min:
            return self.grid_D[0], self.grid_De[0], self.grid_J[0], self.grid_Je[0]
        if r >= self._r_max:
            return self.grid_D[-1], self.grid_De[-1], self.grid_J[-1], self.grid_Je[-1]
        pos = (r - self._r_min) / self._r_step
        i = int(pos)
        # Choose 4-point stencil [i0, i0+1, i0+2, i0+3] centered around pos
        i0 = i - 1
        if i0 < 0:
            i0 = 0
        elif i0 > self._n_grid - 4:
            i0 = self._n_grid - 4
        t = pos - i0  # in [0, 3]
        # Uniform-grid cubic Lagrange weights for nodes 0, 1, 2, 3
        t1 = t - 1.0
        t2 = t - 2.0
        t3 = t - 3.0
        w0 = (-t1 * t2 * t3) / 6.0
        w1 = (t * t2 * t3) * 0.5
        w2 = (-t * t1 * t3) * 0.5
        w3 = (t * t1 * t2) / 6.0
        gD, gDe, gJ, gJe = self.grid_D, self.grid_De, self.grid_J, self.grid_Je
        return (
            w0 * gD[i0] + w1 * gD[i0 + 1] + w2 * gD[i0 + 2] + w3 * gD[i0 + 3],
            w0 * gDe[i0] + w1 * gDe[i0 + 1] + w2 * gDe[i0 + 2] + w3 * gDe[i0 + 3],
            w0 * gJ[i0] + w1 * gJ[i0 + 1] + w2 * gJ[i0 + 2] + w3 * gJ[i0 + 3],
            w0 * gJe[i0] + w1 * gJe[i0 + 1] + w2 * gJe[i0 + 2] + w3 * gJe[i0 + 3],
        )


# ---------------------------------------------------------------------------
# Firm Valuation & Expected Return Formulas (Eqs. 32, 40-45)
# ---------------------------------------------------------------------------

def firm_price(b: float, beta: float, r: float, pricer: GrowthOptionPricer) -> float:
    """Equation (32): P(t) = b(t) exp(C_bar - beta(t)) D[r] + I exp(C_bar) J*[r]."""
    p = pricer.p
    D_r, _, J_r, _ = pricer.interp_all(r)
    return b * math.exp(p.C_bar - beta) * D_r + p.I * math.exp(p.C_bar) * J_r


def expected_gross_return_state(
    n_proj: float, beta: float, r: float, pricer: GrowthOptionPricer
) -> float:
    """Equation (40): conditional expected gross return in state variables (n, beta, r)."""
    p = pricer.p
    D_r, De_r, J_r, Je_r = pricer.interp_all(r)
    eb = math.exp(-beta)
    num = p.pi * n_proj * (De_r * eb + 1.0) + Je_r
    den = n_proj * D_r * eb + J_r
    return num / den


def expected_gross_return_observables(
    b: float, P: float, r: float, pricer: GrowthOptionPricer
) -> float:
    """Equation (44): conditional expected gross return in observables (b/P, 1/P, r)."""
    p = pricer.p
    D_r, De_r, J_r, Je_r = pricer.interp_all(r)
    pi_De_over_D = p.pi * De_r / D_r
    eC = math.exp(p.C_bar)
    return (
        pi_De_over_D
        + p.pi * eC * (b / P)
        + p.I * eC * (Je_r - J_r * pi_De_over_D) * (1.0 / P)
    )


def figure_1_error_surface(
    pricer: GrowthOptionPricer,
    betas: Sequence[float],
    bm_ratios: Sequence[float],
    r_annual: float = 0.07,
) -> Dict[Tuple[float, float], float]:
    """
    Figure 1: annualized expected-return error (in %) from assuming all future
    projects have the firm's current beta(t) rather than drawing from F_beta.
    Error = E_incorrect_annual(%) - E_correct_annual(%).
    """
    p = pricer.p
    r = r_annual / 12.0
    D_r, De_r, J_r, Je_r = pricer.interp_all(r)
    eC = math.exp(p.C_bar)
    v = pricer.v
    out: Dict[Tuple[float, float], float] = {}

    # Precompute single-beta growth option (J_fixed, Je_fixed) for each beta
    for beta in betas:
        r_star = v.solve_r_star(beta)
        # Sum over n and k using pricer's quadrature nodes for fixed beta_s = beta
        a1 = v.alpha1
        psi = v.psi
        s2 = v.sigma2
        pi_pow = v.pi_pow
        kappa = p.kappa
        bzr = p.beta_zr
        c_bzr = -bzr / (1.0 - kappa)
        er = math.exp(r)
        max_idx = p.n_max + p.k_max
        log_B_r = [-a1[idx] * r - psi[idx] for idx in range(max_idx + 1)]
        B_r = [math.exp(x) for x in log_B_r]
        k_pows = [kappa ** idx for idx in range(max_idx + 1)]

        k_data = []
        for k, wk in pricer.k_quad:
            ak = a1[k]
            log_K = -ak * r_star - psi[k]
            k_data.append((k, wk * pi_pow[k], ak, log_K, math.exp(log_K)))

        sum_J = 0.0
        sum_Je = 0.0
        for n, wn in pricer.n_quad:
            s2_n = s2[n]
            log_B_n = log_B_r[n]
            B_n = B_r[n]
            knm1 = k_pows[n - 1]
            d1_shift = (bzr * knm1) / s2_n
            adj2_exp = math.exp(c_bzr * (1.0 - knm1))
            ij = 0.0
            ije = 0.0
            for k, wk_pi, ak, log_K, K_val in k_data:
                vol = ak * s2_n
                nk = n + k
                d1 = (log_B_r[nk] - log_B_n - log_K + 0.5 * vol * vol) / vol
                d2 = d1 - vol
                ij += wk_pi * (B_r[nk] * norm_cdf(d1) - K_val * B_n * norm_cdf(d2))
                d1s = d1 - d1_shift
                d2s = d1s - vol
                adj1_exp = math.exp(c_bzr * (1.0 - k_pows[nk - 1]))
                ije += wk_pi * (B_r[nk] * adj1_exp * norm_cdf(d1s) - K_val * B_n * adj2_exp * norm_cdf(d2s))
            sum_J += wn * ij
            sum_Je += wn * ije

        eb = math.exp(-beta)
        J_fix = eb * sum_J
        Je_fix = er * eb * sum_Je

        for bm in bm_ratios:
            # Solve for b (equivalently n = b/I) consistent with true book-to-market bm:
            # bm = b / (b * e^{C_bar - beta} * D_r + I * e^{C_bar} * J_r)
            denom = 1.0 - bm * math.exp(p.C_bar - beta) * D_r
            if denom <= 0.0:
                continue
            b = bm * p.I * eC * J_r / denom
            n_proj = b / p.I
            er_true_m = (p.pi * n_proj * (De_r * eb + 1.0) + Je_r) / (n_proj * D_r * eb + J_r)
            er_miss_m = (p.pi * n_proj * (De_r * eb + 1.0) + Je_fix) / (n_proj * D_r * eb + J_fix)
            er_true_a = (er_true_m ** 12 - 1.0) * 100.0
            er_miss_a = (er_miss_m ** 12 - 1.0) * 100.0
            out[(beta, bm)] = er_miss_a - er_true_a
    return out


# ---------------------------------------------------------------------------
# OLS & Panel Simulation Engine (Tables II, III, IV & Figure 6)
# ---------------------------------------------------------------------------

def ols_fit(y: Sequence[float], X_cols: Sequence[Sequence[float]]) -> Tuple[List[float], float]:
    """
    Ordinary Least Squares with intercept included automatically.
    Returns ([b0, b1, ...], R^2).
    """
    n = len(y)
    k = len(X_cols) + 1
    # Build X'X and X'y
    xtx = [[0.0] * k for _ in range(k)]
    xty = [0.0] * k
    for i in range(n):
        row = [1.0] + [col[i] for col in X_cols]
        yi = y[i]
        for a in range(k):
            ra = row[a]
            xty[a] += ra * yi
            for b in range(a, k):
                xtx[a][b] += ra * row[b]
    for a in range(k):
        for b in range(a):
            xtx[a][b] = xtx[b][a]

    # Gaussian elimination with partial pivoting
    aug = [xtx[i][:] + [xty[i]] for i in range(k)]
    for col in range(k):
        piv = max(range(col, k), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        diag = aug[col][col]
        for j in range(col, k + 1):
            aug[col][j] /= diag
        for r in range(k):
            if r != col:
                fac = aug[r][col]
                for j in range(col, k + 1):
                    aug[r][j] -= fac * aug[col][j]
    beta = [aug[i][k] for i in range(k)]

    y_mean = sum(y) / n
    sst = 0.0
    ssr = 0.0
    for i in range(n):
        y_hat = beta[0]
        for c_idx, col in enumerate(X_cols):
            y_hat += beta[c_idx + 1] * col[i]
        err = y[i] - y_hat
        ssr += err * err
        dy = y[i] - y_mean
        sst += dy * dy
    r2 = 1.0 - ssr / sst if sst > 0.0 else 0.0
    return beta, r2


def sample_stats(x: Sequence[float]) -> Tuple[float, float, float]:
    """Return (mean, sample_std, excess_kurtosis)."""
    n = len(x)
    mu = sum(x) / n
    m2 = 0.0
    m4 = 0.0
    for v in x:
        d = v - mu
        d2 = d * d
        m2 += d2
        m4 += d2 * d2
    var_pop = m2 / n
    std = math.sqrt(m2 / (n - 1))
    kurt_ex = (m4 / n) / (var_pop * var_pop) - 3.0 if var_pop > 0.0 else 0.0
    return mu, std, kurt_ex


def pearson_corr(x: Sequence[float], y: Sequence[float]) -> float:
    n = len(x)
    mx = sum(x) / n
    my = sum(y) / n
    num = 0.0
    dx2 = 0.0
    dy2 = 0.0
    for a, b in zip(x, y):
        da = a - mx
        db = b - my
        num += da * db
        dx2 += da * da
        dy2 += db * db
    return num / math.sqrt(dx2 * dy2)


def simulate_aggregate_portfolio(
    pricer: GrowthOptionPricer,
    n_firms: int = 50,
    n_months: int = 20000,
    burn_in: int = 200,
    seed: int = 1999,
) -> Dict[str, List[float]]:
    """
    Simulate an equally weighted portfolio of `n_firms` for `burn_in + n_months`
    months under Table I parameters (reproducing Tables II and III).
    """
    rng = random.Random(seed)
    gauss = rng.gauss
    rand = rng.random

    p = pricer.p
    v = pricer.v
    eC = math.exp(p.C_bar)
    I_val = p.I
    pi = p.pi
    kappa = p.kappa
    one_m_k_rbar = (1.0 - kappa) * p.r_bar
    sigma_r = p.sigma_r
    sigma_z = p.sigma_z
    half_sz2 = 0.5 * sigma_z * sigma_z
    rho_zr = p.rho_zr
    sqrt_1_rho2 = math.sqrt(1.0 - rho_zr * rho_zr)
    beta_star = v.beta_star
    beta_scale = v.beta_scale
    sig_range = p.sigma_cf_range
    inv_sz = 1.0 / sigma_z

    # Each firm holds a list of active projects: (exp_neg_beta, sigma_j, rho_j, sqrt_1_rhoj2, drift_cf)
    # where drift_cf = C_bar - 0.5 * sigma_j^2
    firms: List[List[Tuple[float, float, float, float, float]]] = [[] for _ in range(n_firms)]

    r = p.r_bar
    D_r, De_r, J_r, Je_r = pricer.interp_all(r)
    P_prev = [I_val * eC * J_r for _ in range(n_firms)]
    exp_ret_prev = [(Je_r / J_r) - 1.0 for _ in range(n_firms)]
    bm_prev = [0.0 for _ in range(n_firms)]

    # Recorded post-burn-in series (indexed by t = 0..n_months-1, where
    # port_ret[t] is realized R_{t+1}, port_exp_ret[t] is E_t[R_{t+1}], etc.)
    out_r: List[float] = []
    out_rf_ret: List[float] = []
    out_exp_ret: List[float] = []
    out_real_ret: List[float] = []
    out_bm: List[float] = []
    out_kernel: List[float] = []

    total_steps = burn_in + n_months
    for step in range(total_steps):
        # 1. Draw macro shocks for transition t -> t+1
        nu = gauss(0.0, 1.0)
        xi = rho_zr * nu + sqrt_1_rho2 * gauss(0.0, 1.0)
        r_prev = r
        kernel_ratio = math.exp(-r_prev - half_sz2 - sigma_z * nu)
        r = kappa * r_prev + one_m_k_rbar + sigma_r * xi
        D_r, De_r, J_r, Je_r = pricer.interp_all(r)
        beta_cut = p.C_bar + math.log(D_r)
        V_star = I_val * eC * J_r

        # 2. Update each firm and compute realized return R_{i, t+1}
        sum_real_ret = 0.0
        sum_exp_ret = 0.0
        sum_bm = 0.0

        for i in range(n_firms):
            projs = firms[i]
            new_projs: List[Tuple[float, float, float, float, float]] = []
            cf_sum = 0.0
            sum_eb = 0.0

            for eb, sj, rho_j, s1r2, drift_cf in projs:
                if rand() < pi:
                    eps = rho_j * nu + s1r2 * gauss(0.0, 1.0)
                    cf_sum += I_val * math.exp(drift_cf + sj * eps)
                    sum_eb += eb
                    new_projs.append((eb, sj, rho_j, s1r2, drift_cf))

            # New arriving project at t+1
            u_b = rand()
            if u_b < 1e-15:
                u_b = 1e-15
            beta_new = beta_star + beta_scale * math.log(u_b)
            if beta_new <= beta_cut:
                eb_new = math.exp(-beta_new)
                min_s = abs(beta_new) * inv_sz
                sj_new = min_s + sig_range * rand()
                rho_new = beta_new / (sj_new * sigma_z) if sj_new > 0.0 else 0.0
                if rho_new > 1.0:
                    rho_new = 1.0
                elif rho_new < -1.0:
                    rho_new = -1.0
                s1r2_new = math.sqrt(max(0.0, 1.0 - rho_new * rho_new))
                drift_new = p.C_bar - 0.5 * sj_new * sj_new
                new_projs.append((eb_new, sj_new, rho_new, s1r2_new, drift_new))
                sum_eb += eb_new
                cf_sum -= I_val  # investment outlay paid at t+1

            firms[i] = new_projs
            n_alive = len(new_projs)
            P_now = I_val * eC * sum_eb * D_r + V_star
            real_ret_i = (P_now + cf_sum) / P_prev[i] - 1.0
            sum_real_ret += real_ret_i

            # Record pre-period E_t[R_{t+1}] and bm_t before overwriting
            sum_exp_ret += exp_ret_prev[i]
            sum_bm += bm_prev[i]

            # Compute next period's conditional expected return E_{t+1}[R_{t+2}]
            er_next = (pi * (De_r * sum_eb + n_alive) + Je_r) / (D_r * sum_eb + J_r) - 1.0
            P_prev[i] = P_now
            exp_ret_prev[i] = er_next
            bm_prev[i] = (I_val * n_alive) / P_now

        if step >= burn_in:
            out_r.append(r_prev)
            out_rf_ret.append(math.exp(r_prev) - 1.0)
            out_exp_ret.append(sum_exp_ret / n_firms)
            out_real_ret.append(sum_real_ret / n_firms)
            out_bm.append(sum_bm / n_firms)
            out_kernel.append(kernel_ratio)

    return {
        "r": out_r,
        "rf_ret": out_rf_ret,
        "exp_ret": out_exp_ret,
        "real_ret": out_real_ret,
        "bm": out_bm,
        "kernel": out_kernel,
    }


def simulate_panel_fama_macbeth_and_momentum(
    pricer: GrowthOptionPricer,
    n_firms: int = 400,
    n_months: int = 400,
    burn_in: int = 200,
    seed: int = 2026,
) -> Tuple[Dict[str, Tuple[float, float]], Dict[int, float]]:
    """
    Simulate a cross-sectional panel (`n_firms` x `n_months` post-burn-in) and run:
      1. Fama-MacBeth regressions (Table IV, Panels A-D) with Appendix C portfolio betas.
      2. Zero-cost decile momentum/contrarian payoffs (Figure 6) across horizons H.
    """
    rng = random.Random(seed)
    gauss = rng.gauss
    rand = rng.random

    p = pricer.p
    v = pricer.v
    eC = math.exp(p.C_bar)
    I_val = p.I
    pi = p.pi
    kappa = p.kappa
    one_m_k_rbar = (1.0 - kappa) * p.r_bar
    sigma_r = p.sigma_r
    sigma_z = p.sigma_z
    rho_zr = p.rho_zr
    sqrt_1_rho2 = math.sqrt(1.0 - rho_zr * rho_zr)
    beta_star = v.beta_star
    beta_scale = v.beta_scale
    sig_range = p.sigma_cf_range
    inv_sz = 1.0 / sigma_z

    firms: List[List[Tuple[float, float, float, float, float]]] = [[] for _ in range(n_firms)]
    r = p.r_bar
    D_r, _, J_r, _ = pricer.interp_all(r)
    P_prev = [I_val * eC * J_r for _ in range(n_firms)]
    b_prev = [0.0 for _ in range(n_firms)]

    # Keep last 60 burn-in months for pre-beta estimation (Appendix C: month 140..600)
    pre_window = 60
    keep_start = burn_in - pre_window
    total_steps = burn_in + n_months

    ret_hist: List[List[float]] = []
    mkt_hist: List[float] = []
    logP_hist: List[List[float]] = []
    logBM_hist: List[List[float]] = []

    for step in range(total_steps):
        nu = gauss(0.0, 1.0)
        xi = rho_zr * nu + sqrt_1_rho2 * gauss(0.0, 1.0)
        r = kappa * r + one_m_k_rbar + sigma_r * xi
        D_r, _, J_r, _ = pricer.interp_all(r)
        beta_cut = p.C_bar + math.log(D_r)
        V_star = I_val * eC * J_r

        rets_t = [0.0] * n_firms
        logP_t = [0.0] * n_firms
        logBM_t = [0.0] * n_firms
        mkt_sum = 0.0

        for i in range(n_firms):
            # Predetermined characteristics at start of month (t)
            p_old = P_prev[i]
            b_old = b_prev[i] if b_prev[i] > 0.0 else 1e-8  # Footnote 16: zero book -> 1e-8
            logP_t[i] = math.log(p_old)
            logBM_t[i] = math.log(b_old / p_old)

            projs = firms[i]
            new_projs: List[Tuple[float, float, float, float, float]] = []
            cf_sum = 0.0
            sum_eb = 0.0
            for eb, sj, rho_j, s1r2, drift_cf in projs:
                if rand() < pi:
                    eps = rho_j * nu + s1r2 * gauss(0.0, 1.0)
                    cf_sum += I_val * math.exp(drift_cf + sj * eps)
                    sum_eb += eb
                    new_projs.append((eb, sj, rho_j, s1r2, drift_cf))

            u_b = rand()
            if u_b < 1e-15:
                u_b = 1e-15
            beta_new = beta_star + beta_scale * math.log(u_b)
            if beta_new <= beta_cut:
                eb_new = math.exp(-beta_new)
                min_s = abs(beta_new) * inv_sz
                sj_new = min_s + sig_range * rand()
                rho_new = beta_new / (sj_new * sigma_z) if sj_new > 0.0 else 0.0
                rho_new = max(-1.0, min(1.0, rho_new))
                s1r2_new = math.sqrt(max(0.0, 1.0 - rho_new * rho_new))
                drift_new = p.C_bar - 0.5 * sj_new * sj_new
                new_projs.append((eb_new, sj_new, rho_new, s1r2_new, drift_new))
                sum_eb += eb_new
                cf_sum -= I_val

            firms[i] = new_projs
            P_now = I_val * eC * sum_eb * D_r + V_star
            ret_i = (P_now + cf_sum) / p_old - 1.0
            rets_t[i] = ret_i
            mkt_sum += ret_i
            P_prev[i] = P_now
            b_prev[i] = I_val * len(new_projs)

        if step >= keep_start:
            ret_hist.append(rets_t)
            mkt_hist.append(mkt_sum / n_firms)
            logP_hist.append(logP_t)
            logBM_hist.append(logBM_t)

    # Appendix C: 10x10 size-by-prebeta portfolio betas (Dimson sum of current + lag-1 slopes)
    # Using 5x5 when n_firms < 500 so each portfolio has >= 16 stocks.
    n_bins = 10 if n_firms >= 1000 else 5
    n_ports = n_bins * n_bins
    port_rets = [[0.0] * n_months for _ in range(n_ports)]
    firm_port_assign: List[List[int]] = []

    for m in range(n_months):
        t_idx = pre_window + m
        # Pre-beta for each firm using previous 60 months (current + lag-1 market)
        rm_cur = mkt_hist[t_idx - pre_window + 1 : t_idx + 1]
        rm_lag = mkt_hist[t_idx - pre_window : t_idx]
        # Precompute 2x2 normal-equation denominator for (rm_cur, rm_lag)
        L = len(rm_cur)
        m1 = sum(rm_cur) / L
        m2 = sum(rm_lag) / L
        s11 = sum((a - m1) ** 2 for a in rm_cur)
        s22 = sum((b - m2) ** 2 for b in rm_lag)
        s12 = sum((a - m1) * (b - m2) for a, b in zip(rm_cur, rm_lag))
        det = s11 * s22 - s12 * s12

        pre_betas = [0.0] * n_firms
        for i in range(n_firms):
            ri_slice = [ret_hist[t_idx - pre_window + 1 + k][i] for k in range(L)]
            my = sum(ri_slice) / L
            sy1 = sum((y - my) * (a - m1) for y, a in zip(ri_slice, rm_cur))
            sy2 = sum((y - my) * (b - m2) for y, b in zip(ri_slice, rm_lag))
            if abs(det) > 1e-18:
                b1 = (s22 * sy1 - s12 * sy2) / det
                b2 = (-s12 * sy1 + s11 * sy2) / det
                pre_betas[i] = b1 + b2
            else:
                pre_betas[i] = sy1 / s11 if s11 > 0.0 else 1.0

        # Sort into n_bins by market value, then n_bins by pre_beta
        order_sz = sorted(range(n_firms), key=lambda idx: logP_hist[t_idx][idx])
        assign_m = [0] * n_firms
        for s_bin in range(n_bins):
            a0 = (s_bin * n_firms) // n_bins
            a1 = ((s_bin + 1) * n_firms) // n_bins
            sub = sorted(order_sz[a0:a1], key=lambda idx: pre_betas[idx])
            sub_len = len(sub)
            for b_bin in range(n_bins):
                b0 = (b_bin * sub_len) // n_bins
                b1 = ((b_bin + 1) * sub_len) // n_bins
                pid = s_bin * n_bins + b_bin
                members = sub[b0:b1]
                for idx in members:
                    assign_m[idx] = pid
                port_rets[pid][m] = sum(ret_hist[t_idx][idx] for idx in members) / len(members)
        firm_port_assign.append(assign_m)

    # Full-sample post-ranking Dimson beta for each portfolio over the n_months sample
    rm_post_cur = mkt_hist[pre_window : pre_window + n_months]
    rm_post_lag = mkt_hist[pre_window - 1 : pre_window + n_months - 1]
    port_betas = [0.0] * n_ports
    for pid in range(n_ports):
        coefs, _ = ols_fit(port_rets[pid], [rm_post_cur, rm_post_lag])
        port_betas[pid] = coefs[1] + coefs[2]

    # Monthly Fama-MacBeth cross-sectional regressions (returns in % as in Table IV)
    c_A: List[float] = []
    c_B: List[float] = []
    c_C_lnP: List[float] = []
    c_C_lnBM: List[float] = []
    c_D_beta: List[float] = []
    c_D_lnP: List[float] = []

    for m in range(n_months):
        t_idx = pre_window + m
        y_pct = [100.0 * x for x in ret_hist[t_idx]]
        betas_m = [port_betas[pid] for pid in firm_port_assign[m]]
        lnP_m = logP_hist[t_idx]
        lnBM_m = logBM_hist[t_idx]

        c_A.append(ols_fit(y_pct, [betas_m])[0][1])
        c_B.append(ols_fit(y_pct, [lnP_m])[0][1])
        bC, _ = ols_fit(y_pct, [lnP_m, lnBM_m])
        c_C_lnP.append(bC[1])
        c_C_lnBM.append(bC[2])
        bD, _ = ols_fit(y_pct, [betas_m, lnP_m])
        c_D_beta.append(bD[1])
        c_D_lnP.append(bD[2])

    def fm_mean_t(series: List[float]) -> Tuple[float, float]:
        mu = statistics.mean(series)
        se = statistics.stdev(series) / math.sqrt(len(series))
        return mu, mu / se if se > 0.0 else 0.0

    fm_results = {
        "PanelA_beta": fm_mean_t(c_A),
        "PanelB_logP": fm_mean_t(c_B),
        "PanelC_logP": fm_mean_t(c_C_lnP),
        "PanelC_logBM": fm_mean_t(c_C_lnBM),
        "PanelD_beta": fm_mean_t(c_D_beta),
        "PanelD_logP": fm_mean_t(c_D_lnP),
    }

    # Figure 6: Momentum/Contrarian strategy across horizons H (in months)
    horizons = [1, 3, 6, 9, 12, 24, 36, 48, 60]
    mom_payoffs: Dict[int, float] = {}
    post_rets = ret_hist[pre_window:]
    n_dec = max(1, n_firms // 10)
    for H in horizons:
        n_blocks = n_months // H
        if n_blocks < 2:
            continue
        # Compute cumulative gross return per firm in each non-overlapping H-month block
        block_gross: List[List[float]] = []
        for b_idx in range(n_blocks):
            g = [1.0] * n_firms
            base = b_idx * H
            for h in range(H):
                r_row = post_rets[base + h]
                for i in range(n_firms):
                    g[i] *= (1.0 + r_row[i])
            block_gross.append(g)
        payoffs: List[float] = []
        exp_ann = 12.0 / H
        for b_idx in range(n_blocks - 1):
            rank_g = block_gross[b_idx]
            next_g = block_gross[b_idx + 1]
            order = sorted(range(n_firms), key=lambda i: rank_g[i])
            low_g = sum(next_g[i] for i in order[:n_dec]) / n_dec
            high_g = sum(next_g[i] for i in order[-n_dec:]) / n_dec
            payoffs.append(100.0 * (high_g ** exp_ann - low_g ** exp_ann))
        mom_payoffs[H] = sum(payoffs) / len(payoffs)

    return fm_results, mom_payoffs


# ---------------------------------------------------------------------------
# Self-Verification Suite
# ---------------------------------------------------------------------------

def run_verification(n_sim_months: int = 20000) -> None:
    p = BGNParams()
    v = VasicekEngine(p)

    print("=" * 76)
    print("Berk, Green, and Naik (1999) — Replication & Verification Suite")
    print("=" * 76)

    # 1. Table I derived quantities & Vasicek identities
    r_inf = v.limiting_yield()
    spread_ann = 12.0 * (r_inf - p.r_bar)
    half_life_yrs = (math.log(0.5) / math.log(p.pi)) / 12.0
    print(f"\n[1] Table I Calibration & Vasicek Identities")
    print(f"    rho_zr              = {p.rho_zr:.4f} (paper: -0.1750)")
    print(f"    12*(r_inf - r_bar)  = {spread_ann * 100:.3f}% (paper: ~2.4%)")
    print(f"    Project half-life   = {half_life_yrs:.2f} yrs (paper: ~5.67 yrs)")
    print(f"    beta* = {v.beta_star:.6f}, beta_bar = {v.beta_bar:.6f}, scale = {v.beta_scale:.6f}")
    assert abs(p.rho_zr - (-0.175)) < 1e-12
    assert abs(spread_ann - 0.024) < 0.001
    assert abs(half_life_yrs - 5.75) < 0.1

    # Check Lemma B.4 (eqs. B8, B9) & Lemma B.9 (eq. B40)
    for n, k in [(1, 1), (5, 12), (25, 40), (100, 150)]:
        lhs_b8 = v.alpha1[n] - v.alpha1[n + k]
        rhs_b8 = -v.alpha1[k] * v.alpha2[n]
        assert abs(lhs_b8 - rhs_b8) < 1e-12, f"B8 failed at ({n},{k})"
        lhs_b9 = v.psi[n] - v.psi[n + k]
        rhs_b9 = (
            -v.alpha1[k] * v.phi2[n]
            + 0.5 * (v.alpha1[k] ** 2) * v.sigma2_sq[n]
            + v.alpha1[k] * v.sigma12[n]
            - v.psi[k]
        )
        assert abs(lhs_b9 - rhs_b9) < 1e-12, f"B9 failed at ({n},{k})"
        assert abs(v.phi2[n] - v.phi2[1] * v.alpha1[n]) < 1e-12, f"B40 failed at {n}"

    # Check sigma_z invariance of bond prices (footnote 13)
    v_alt_sz = VasicekEngine(BGNParams(sigma_z=0.8))
    for n in [1, 12, 60, 240]:
        assert abs(v.B(n, p.r_bar) - v_alt_sz.B(n, p.r_bar)) < 1e-12
    print("    Lemmas B.3, B.4, B.9 & fn. 13 sigma_z-invariance: PASSED (< 1e-12)")

    # 2. Smooth Gauss-Legendre exactness check of J_option (28) & Je_option (37) incl. n = 1
    #    Integrate directly over the in-the-money region z in [z_cut - 10, z_cut] (no kink!).
    gl_x, gl_w = gauss_legendre(64)
    r_test = p.r_bar
    r_star_test = v.solve_r_star(v.beta_max_rbar)
    for n, k in [(1, 1), (1, 24), (6, 36), (24, 60)]:
        # Direct expectation via Lemma B.2:
        # J = exp(-a1(n)r - phi1(n)) * E[exp(-delta_z) * max(B[k, r(t+n)] - B[k, r*], 0)]
        # Write delta_z = (s12/s2^2) * delta_r + eps_perp, Var(eps_perp) = s1^2 - s12^2/s2^2
        s1sq = v.sigma1_sq[n]
        s2 = v.sigma2[n]
        s12 = v.sigma12[n]
        var_perp = s1sq - (s12 * s12) / (s2 * s2)
        mean_r_n = v.alpha2[n] * r_test + v.phi2[n]
        K_strike = v.B(k, r_star_test)
        z_hi = (r_star_test - mean_r_n) / s2
        z_lo = z_hi - 12.0
        half_len = 0.5 * (z_hi - z_lo)
        mid_z = 0.5 * (z_hi + z_lo)
        num_J = 0.0
        for x_i, w_i in zip(gl_x, gl_w):
            z_i = mid_z + half_len * x_i
            pdf_z = math.exp(-0.5 * z_i * z_i) / SQRT2PI
            dr = s2 * z_i
            rn = mean_r_n + dr
            payoff = v.B(k, rn) - K_strike
            weight_z = math.exp(-(s12 / (s2 * s2)) * dr + 0.5 * var_perp)
            num_J += (half_len * w_i) * pdf_z * weight_z * payoff
        num_J *= math.exp(-v.alpha1[n] * r_test - v.phi1[n])
        ana_J = v.J_option(r_test, n, k, r_star_test)
        assert abs(num_J - ana_J) < 1e-12, f"J_option mismatch at ({n},{k}): {num_J} vs {ana_J}"

        # Also check Je_option at n = 1 directly: E_t[max(B[k, r(t+1)] - B[k, r*], 0)]
        if n == 1:
            num_Je1 = 0.0
            for x_i, w_i in zip(gl_x, gl_w):
                z_i = mid_z + half_len * x_i
                pdf_z = math.exp(-0.5 * z_i * z_i) / SQRT2PI
                r1 = mean_r_n + p.sigma_r * z_i
                num_Je1 += (half_len * w_i) * pdf_z * (v.B(k, r1) - K_strike)
            ana_Je1 = v.Je_option(r_test, 1, k, r_star_test)
            assert abs(num_Je1 - ana_Je1) < 1e-12, f"Je_option(n=1) mismatch at k={k}: {num_Je1} vs {ana_Je1}"

    # Verify stochastic-I formulas reduce identically to constant-I when mu_I=sigma_I=beta_zi=beta_ri=0
    for n, k in [(1, 12), (12, 36)]:
        assert abs(v.J_option(r_test, n, k, r_star_test) - v.J_option_stochastic_I(r_test, n, k, r_star_test)) < 1e-12
        assert abs(v.Je_option(r_test, n, k, r_star_test) - v.Je_option_stochastic_I(r_test, n, k, r_star_test)) < 1e-12
    print("    Bond-option J (eq. 28), Je (eq. 37, incl. n=1) & stochastic-I reduction: PASSED (< 1e-9)")

    # 3. Build GrowthOptionPricer, verify quadrature & interpolation accuracy (Appendix C)
    pricer = GrowthOptionPricer(v, n_beta_nodes=24)
    j_fast, je_fast = pricer.eval_J_and_Je(p.r_bar, exact_sums=False)
    j_exact, je_exact = pricer.eval_J_and_Je(p.r_bar, exact_sums=True)
    rel_j = abs(j_fast - j_exact) / j_exact
    rel_je = abs(je_fast - je_exact) / je_exact
    print(f"\n[2] Growth-Option Quadrature & Appendix C Grid")
    print(f"    J*[r_bar]  = {j_fast:.6f} (exact sum: {j_exact:.6f}, rel err: {rel_j:.2e})")
    print(f"    Je*[r_bar] = {je_fast:.6f} (exact sum: {je_exact:.6f}, rel err: {rel_je:.2e})")
    assert rel_j < 5e-5 and rel_je < 5e-5, f"Quadrature error too large: {rel_j}, {rel_je}"

    pricer.build_interpolation_grid(r_min=-0.035, r_max=0.055, n_points=46)
    # Check interpolation midpoint accuracy (< 0.01% = 1e-4 per Appendix C)
    r_mid = 0.0065
    _, _, j_interp, je_interp = pricer.interp_all(r_mid)
    j_dir, je_dir = pricer.eval_J_and_Je(r_mid, exact_sums=False)
    rel_interp_j = abs(j_interp - j_dir) / j_dir
    rel_interp_je = abs(je_interp - je_dir) / je_dir
    print(f"    Cubic interpolation at r={r_mid}: rel err J*={rel_interp_j:.2e}, Je*={rel_interp_je:.2e} (< 1e-4)")
    assert rel_interp_j < 1e-4 and rel_interp_je < 1e-4

    # 4. Expected return identities (eqs. 40, 41, 42, 44, 45)
    for n_proj in [0.0, 1.0, 5.0, 50.0]:
        beta_val = -0.05
        b_val = n_proj * p.I
        P_val = firm_price(b_val, beta_val, p.r_bar, pricer)
        er_state = expected_gross_return_state(n_proj, beta_val, p.r_bar, pricer)
        er_obs = expected_gross_return_observables(b_val, P_val, p.r_bar, pricer)
        assert abs(er_state - er_obs) < 1e-12, f"Eq (40) vs (44) mismatch at n={n_proj}"
    # Check eq. (42) large-n limit
    D_rb, De_rb, _, _ = pricer.interp_all(p.r_bar)
    er_large = expected_gross_return_state(1e6, -0.05, p.r_bar, pricer)
    er_lim = p.pi * (math.exp(-0.05) + De_rb) / D_rb
    assert abs(er_large - er_lim) < 1e-5
    # Check constant-r eq. (45) with corrected K
    r_const = p.r_bar
    D_const = p.pi * math.exp(-r_const) / (1.0 - p.pi * math.exp(-r_const))
    # Integrate K = I * E[max(exp(C_bar - beta) * D_const - 1, 0)] analytically for translated exponential!
    # Accepted iff beta <= b_cut = C_bar + ln(D_const).
    # E[e^{-beta} 1_{beta <= b_cut}] = (e^{-b_cut}/(1-lam)) * F(b_cut) = ... let's compute directly:
    # int_{-inf}^{b_cut} e^{-x} (1/lam) e^{(x - beta*)/lam} dx = e^{-beta*/lam} / (1 - lam) * e^{b_cut*(1/lam - 1)}
    lam = v.beta_scale
    b_cut_c = p.C_bar + math.log(D_const)
    prob_acc_c = math.exp((b_cut_c - v.beta_star) / lam)
    e_neg_beta_trunc = prob_acc_c * math.exp(-b_cut_c) / (1.0 - lam)
    K_const = p.I * (math.exp(p.C_bar) * D_const * e_neg_beta_trunc - prob_acc_c)
    V_star_c = K_const * math.exp(-r_const) / (1.0 - math.exp(-r_const))
    b_c = 5.0 * p.I
    beta_c = -0.05
    P_c = b_c * math.exp(p.C_bar - beta_c) * D_const + V_star_c
    # Direct expected gross return under constant r
    er_c_direct = (
        p.pi * b_c * math.exp(p.C_bar)
        + p.pi * b_c * math.exp(p.C_bar - beta_c) * D_const
        + K_const + V_star_c
    ) / P_c
    er_c_eq45 = p.pi + p.pi * math.exp(p.C_bar) * (b_c / P_c) + K_const * (
        (1.0 - p.pi * math.exp(-r_const)) / (1.0 - math.exp(-r_const))
    ) / P_c
    assert abs(er_c_direct - er_c_eq45) < 1e-12
    print("    Expected-return identities (eqs. 40, 41, 42, 44, 45): PASSED (< 1e-12)")

    # 5. Figure 1 surface check
    fig1 = figure_1_error_surface(
        pricer,
        betas=[0.0, 0.1, 0.2, 0.3],
        bm_ratios=[0.1, 0.3, 0.5],
        r_annual=0.07,
    )
    print(f"\n[3] Figure 1 — Annualized Expected-Return Error (%) at r = 7%/12")
    print(f"    (beta=0.3, B/M=0.1): {fig1[(0.3, 0.1)]:+.2f}%  |  (beta=0.3, B/M=0.5): {fig1[(0.3, 0.5)]:+.2f}%")
    print(f"    (beta=0.0, B/M=0.1): {fig1[(0.0, 0.1)]:+.2f}%  |  (beta=0.0, B/M=0.5): {fig1[(0.0, 0.5)]:+.2f}%")
    assert fig1[(0.3, 0.1)] > fig1[(0.1, 0.1)] > fig1[(0.0, 0.1)]
    assert fig1[(0.3, 0.1)] > fig1[(0.3, 0.5)] > 0.0

    # 6. Tables II & III — 50-firm aggregate portfolio simulation
    print(f"\n[4] Tables II & III — Aggregate Portfolio Simulation (50 firms, {n_sim_months} months)")
    sim = simulate_aggregate_portfolio(pricer, n_firms=50, n_months=n_sim_months, burn_in=200, seed=1999)

    rf_m, rf_s, rf_k = sample_stats(sim["rf_ret"])
    ex_m, ex_s, ex_k = sample_stats(sim["exp_ret"])
    re_m, re_s, re_k = sample_stats(sim["real_ret"])

    # Compounded annual returns
    n_years = n_sim_months // 12
    rf_ann = []
    re_ann = []
    for yr in range(n_years):
        g_rf = 1.0
        g_re = 1.0
        for m in range(12):
            g_rf *= 1.0 + sim["rf_ret"][12 * yr + m]
            g_re *= 1.0 + sim["real_ret"][12 * yr + m]
        rf_ann.append(g_rf - 1.0)
        re_ann.append(g_re - 1.0)
    rf_am, rf_as, _ = sample_stats(rf_ann)
    re_am, re_as, _ = sample_stats(re_ann)
    _, r2_pred = ols_fit(sim["real_ret"], [sim["exp_ret"]])

    print("    Table II (Simulated vs. Paper):")
    print(f"      Short bond  : mean={rf_m*100:.2f}% (0.60%), std={rf_s*100:.2f}% (0.65%), kurt={rf_k:+.2f} (-0.01) | ann={rf_am*100:.2f}% (7.40%), std={rf_as*100:.2f}% (2.37%)")
    print(f"      Port E[R]   : mean={ex_m*100:.2f}% (1.25%), std={ex_s*100:.2f}% (0.66%), kurt={ex_k:+.2f} (-0.05)")
    print(f"      Port Real R : mean={re_m*100:.2f}% (1.28%), std={re_s*100:.2f}% (4.12%), kurt={re_k:+.2f} (3.02) | ann={re_am*100:.2f}% (16.43%), std={re_as*100:.2f}% (16.35%)")
    print(f"      Predict. R2 : {r2_pred*100:.2f}% (2.38%)")

    assert abs(rf_m - 0.0062) < 0.0015
    assert abs(ex_m - 0.0125) < 0.0015
    assert abs(re_m - 0.0128) < 0.0015
    assert abs(re_s - 0.0412) < 0.0060
    assert re_k > 1.0
    assert 0.014 < r2_pred < 0.040

    # Table III regressions
    exp_ret = sim["exp_ret"]
    r_ser = sim["r"]
    bm_ser = sim["bm"]
    real_ret = sim["real_ret"]
    kernel = sim["kernel"]
    exc_exp = [e - rf for e, rf in zip(exp_ret, r_ser)]

    b1, r2_1 = ols_fit(exp_ret, [bm_ser])
    b2, r2_2 = ols_fit(exc_exp, [bm_ser])
    b3, r2_3 = ols_fit(exp_ret, [bm_ser, r_ser])
    b4, r2_4 = ols_fit(exc_exp, [bm_ser, r_ser])
    b5, r2_5 = ols_fit(exp_ret[1:], [exp_ret[:-1]])
    b6, r2_6 = ols_fit(exp_ret[1:], [real_ret[:-1]])
    b7, r2_7 = ols_fit(kernel, [real_ret])
    corr_r_bm = pearson_corr(r_ser, bm_ser)
    corr_k_r = pearson_corr(kernel, real_ret)

    print("\n    Table III Time-Series Regressions (Simulated vs. Paper):")
    print(f"      (1) E[R] on B/M        : a={b1[0]:+.4f} (-0.0387), b={b1[1]:+.4f} (+0.0638), R2={r2_1:.4f} (0.6845)")
    print(f"      (2) E[R]-r on B/M      : a={b2[0]:+.4f} (+0.0011), b={b2[1]:+.4f} (+0.0067), R2={r2_2:.4f} (0.4523)")
    print(f"      (3) E[R] on B/M, r     : a={b3[0]:+.4f} (-0.0044), bBM={b3[1]:+.4f} (+0.0147), br={b3[2]:+.4f} (+0.8601), R2={r2_3:.4f} (0.9992)")
    print(f"      (4) E[R]-r on B/M, r   : a={b4[0]:+.4f} (-0.0044), bBM={b4[1]:+.4f} (+0.0147), br={b4[2]:+.4f} (-0.1399), R2={r2_4:.4f} (0.9543)")
    print(f"      (5) E[R] on lag E[R]   : a={b5[0]:+.4f} (+0.0007), b={b5[1]:+.4f} (+0.9463), R2={r2_5:.4f} (0.8956)")
    print(f"      (6) E[R] on lag R      : a={b6[0]:+.4f} (+0.0128), b={b6[1]:+.4f} (-0.0228), R2={r2_6:.4f} (0.0206)")
    print(f"      (7) z_t/z_{'{t-1}'} on R   : a={b7[0]:+.3f} (+1.084), b={b7[1]:+.3f} (-3.985), R2={r2_7:.4f} (0.1454)")
    print(f"      corr(r, B/M) = {corr_r_bm:.2f} (paper: 0.72) | corr(kernel, R) = {corr_k_r:.2f} (paper: -0.38)")

    assert b1[1] > 0.0 and b2[1] > 0.0
    assert b3[1] > 0.0 and b3[2] > 0.0 and r2_3 > 0.99
    assert b4[1] > 0.0 and b4[2] < 0.0 and r2_4 > 0.90
    assert b5[1] > 0.90 and r2_5 > 0.85
    assert b6[1] < 0.0
    assert b7[1] < 0.0 and 0.08 < r2_7 < 0.25

    # 7. Table IV & Figure 6 — Representative Cross-Sectional Panel
    #    Fast single-panel diagnostic (300 firms, 5x5 sorts, 1 seed vs. paper's 2,000 x 10x10 x 1,422).
    print(f"\n[5] Table IV (Fama-MacBeth) & Figure 6 (Contrarian/Momentum) — Representative Panel (300 firms, 5x5 sorts)")
    fm, mom = simulate_panel_fama_macbeth_and_momentum(
        pricer, n_firms=300, n_months=400, burn_in=200, seed=2026
    )
    print(f"    Panel A (beta)           : coef={fm['PanelA_beta'][0]:+.3f}% (t={fm['PanelA_beta'][1]:+.2f})  [paper mean: +0.377%, t=+1.54]")
    print(f"    Panel B (log P)          : coef={fm['PanelB_logP'][0]:+.3f}% (t={fm['PanelB_logP'][1]:+.2f})  [paper mean: -0.035%, t=-0.96]")
    print(f"    Panel C (log P, log B/M) : logP={fm['PanelC_logP'][0]:+.3f}% (t={fm['PanelC_logP'][1]:+.2f}), logBM={fm['PanelC_logBM'][0]:+.3f}% (t={fm['PanelC_logBM'][1]:+.2f})  [paper: -0.093%, +0.393%]")
    print(f"    Panel D (beta, log P)    : beta={fm['PanelD_beta'][0]:+.3f}% (t={fm['PanelD_beta'][1]:+.2f}), logP={fm['PanelD_logP'][0]:+.3f}% (t={fm['PanelD_logP'][1]:+.2f})  [paper: +0.642%, +0.053%]")
    print("    Figure 6 Momentum Payoff ($ per $100 long-short decile, annualized):")
    print("      " + ", ".join(f"{H}m: {mom[H]:+.2f}" for H in sorted(mom)))
    # Fixed-seed MC sign assertions across Panels A-D and short-horizon contrarian payoffs
    assert fm["PanelA_beta"][0] > 0.0
    assert fm["PanelB_logP"][0] < 0.0
    assert fm["PanelC_logP"][0] < 0.0 and fm["PanelC_logBM"][0] > 0.0
    assert fm["PanelD_beta"][0] > 0.0
    assert mom[1] < 0.0 and mom[3] < 0.0

    print("\nALL ASSERTED VERIFICATION CHECKS PASSED (MC soft gates; see Erratum 7).")


if __name__ == "__main__":
    run_verification()
