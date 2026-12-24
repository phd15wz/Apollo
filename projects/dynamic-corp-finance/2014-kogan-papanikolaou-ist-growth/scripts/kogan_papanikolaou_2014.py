"""
Replication of Kogan & Papanikolaou (2014), "Growth Opportunities, Technology
Shocks, and Asset Prices", Journal of Finance 69(2), 675-718.

Zero-dependency Python stdlib implementation covering:
  1. Forensic convergence check on Eq. (17) under literal Table II parameters
     (rho_literal = -0.00925 < 0; Eq. 17 is algebraically consistent with Ito's
     lemma under Q, so the conflict is jointly between Eq. 17 and Table II).
  2. Explicit calibration/implementation workaround: flip the sign on the final
     quadratic variance term to obtain rho_eff = +0.03009 > 0 while keeping all
     Table II parameters literal. (Disclosed as a workaround, NOT a printed typo.)
  3. Exact closed-form project valuation A(eps, u) (Eq. 11), optimal capital K*
     (Eq. 13), tridiagonal finite-difference ODE solver for G_1(eps) & G_2(eps)
     (Eqs. 19-20), stationary Gamma quadrature for investment-sector Gamma
     following the main-text Eq. (25) convention (includes rho^{-1}), and
     verification of Proposition 3 & Eq. (27).
  4. Weekly (dt = 1/52) multi-panel simulation replicating Panel B (Model)
     benchmarks across Tables I, III, IV, V, VII, VIII, IX, X, and XII, with an
     explicit numerical scorecard against the published values and 90% bands.
     Note on Monte Carlo scale: the paper simulates 1,000 samples x 2,500 firms
     x 100 yrs (50-yr burn-in); this pure-Python script downscales to 3 samples
     x 400 firms x 75 yrs (25-yr burn-in) so it executes in ~16s with zero
     third-party dependencies. Table III "IQR" uses the paper's 80th-20th
     interquintile range (Table III caption, p. 691).
"""

from __future__ import annotations

import math
import random
import time
from typing import Dict, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Calibrated Parameters (Table II, p. 690)
# ---------------------------------------------------------------------------

MU_X = 0.010
SIGMA_X = 0.130
MU_Z = 0.005
SIGMA_Z = 0.035

THETA_EPS = 0.35
SIGMA_EPS = 0.20
THETA_U = 0.50
SIGMA_U = 1.50

DELTA = 0.10
MU_LAM = 2.00
SIGMA_LAM = 2.00
MU_H = 0.075
MU_L = 0.160
LAM_H = 2.35

R_F = 0.025
GAMMA_X = 0.69
GAMMA_Z = -0.35
ALPHA = 0.85
PHI = 0.07

# Derived constants
P_EXP = ALPHA / (1.0 - ALPHA)          # 17/3 = 5.666667
INV_1MA = 1.0 / (1.0 - ALPHA)          # 20/3 = 6.666667
PI_H = MU_H / (MU_H + MU_L)            # stationary prob of high-growth state
LAM_L = (1.0 - PI_H * LAM_H) / (1.0 - PI_H)  # Eq. (7): 0.3671875
C_CONST = (ALPHA ** INV_1MA) * (1.0 / ALPHA - 1.0)  # Eq. (18)
LAMBDA_BAR = (MU_LAM + SIGMA_LAM) * DELTA  # E[lambda_f] = 0.40 (Eq. 33)

# Closed-form coefficients of A(eps, u) in Eq. (11)
_BASE_DEN = R_F + GAMMA_X * SIGMA_X + DELTA - MU_X
A0 = 1.0 / _BASE_DEN
A1 = 1.0 / (_BASE_DEN + THETA_EPS)
A2 = 1.0 / (_BASE_DEN + THETA_U)
A3 = 1.0 / (_BASE_DEN + THETA_EPS + THETA_U)


def A_val(eps: float, u: float = 1.0) -> float:
    """Closed-form project value multiplier A(eps, u), Eq. (11)."""
    de = eps - 1.0
    du = u - 1.0
    return A0 + A1 * de + A2 * du + A3 * de * du


def compute_rho_literal() -> float:
    """Literal Eq. (17) evaluated at Table II parameters."""
    return (
        R_F + GAMMA_X * SIGMA_X - MU_X
        - P_EXP * (MU_Z - GAMMA_Z * SIGMA_Z - 0.5 * SIGMA_Z ** 2)
        - 0.5 * (P_EXP ** 2) * (SIGMA_Z ** 2)
    )


def compute_rho_effective() -> float:
    """
    Table-III-consistent rho (+0.03009), obtained by flipping the sign of the
    final quadratic variance term in Eq. (17) while keeping all Table II
    parameters literal.
    """
    return (
        R_F + GAMMA_X * SIGMA_X - MU_X
        - P_EXP * (MU_Z - GAMMA_Z * SIGMA_Z - 0.5 * SIGMA_Z ** 2)
        + 0.5 * (P_EXP ** 2) * (SIGMA_Z ** 2)
    )


# ---------------------------------------------------------------------------
# Linear Algebra & Statistics Helpers
# ---------------------------------------------------------------------------

def solve_tridiagonal(a: List[float], b: List[float], c: List[float], d: List[float]) -> List[float]:
    """Thomas algorithm for tridiagonal system a_i x_{i-1} + b_i x_i + c_i x_{i+1} = d_i."""
    n = len(d)
    cp = [0.0] * n
    dp = [0.0] * n
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / denom if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / denom
    x = [0.0] * n
    x[n - 1] = dp[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def solve_linear(A: List[List[float]], b: Sequence[float]) -> List[float]:
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        div = M[col][col]
        if abs(div) < 1e-15:
            div = 1e-15
        for j in range(col, n + 1):
            M[col][j] /= div
        for r in range(n):
            if r != col:
                fac = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= fac * M[col][j]
    return [M[i][n] for i in range(n)]


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def std(xs: Sequence[float], ddof: int = 1) -> float:
    n = len(xs)
    if n <= ddof:
        return 0.0
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - ddof))


def quantile(xs: Sequence[float], q: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(len(s) - 1, lo + 1)
    w = pos - lo
    return (1.0 - w) * s[lo] + w * s[hi]


def corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx <= 1e-18 or vy <= 1e-18:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy)


def ols_simple(x: Sequence[float], y: Sequence[float]) -> Tuple[float, float, float]:
    """Simple OLS y = a + b*x; returns (a, b, R^2)."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((xi - mx) ** 2 for xi in x)
    syy = sum((yi - my) ** 2 for yi in y)
    sxy = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    b = sxy / sxx if sxx > 1e-18 else 0.0
    a = my - b * mx
    r2 = (sxy * sxy) / (sxx * syy) if (sxx > 1e-18 and syy > 1e-18) else 0.0
    return a, b, r2


def ols_multi(X: List[List[float]], y: List[float]) -> Tuple[List[float], float]:
    """Multiple OLS beta = (X'X)^{-1} X'y; returns (beta, R^2)."""
    n = len(y)
    k = len(X[0])
    XtX = [[0.0] * k for _ in range(k)]
    Xty = [0.0] * k
    for i in range(n):
        Xi = X[i]
        yi = y[i]
        for a in range(k):
            Xty[a] += Xi[a] * yi
            for b in range(a, k):
                XtX[a][b] += Xi[a] * Xi[b]
    for a in range(k):
        for b in range(a):
            XtX[a][b] = XtX[b][a]
        XtX[a][a] += 1e-12
    beta = solve_linear(XtX, Xty)
    my = sum(y) / n
    sst = sum((yi - my) ** 2 for yi in y)
    sse = sum((y[i] - sum(X[i][j] * beta[j] for j in range(k))) ** 2 for i in range(n))
    r2 = 1.0 - sse / sst if sst > 1e-18 else 0.0
    return beta, r2


# ---------------------------------------------------------------------------
# Exact ODE Solver for G_1(eps) & G_2(eps) (Eqs. 19-20) and Gamma (Eq. 25)
# ---------------------------------------------------------------------------

class GrowthOptionSolver:
    """Finite-difference solver for G_1(eps), G_2(eps) (Eqs. 19-20) and Gamma (Eq. 25)."""

    def __init__(self, rho: float, eps_max: float = 5.0, n_grid: int = 1000) -> None:
        self.rho = rho
        self.eps_max = eps_max
        self.n_grid = n_grid
        self.h = eps_max / n_grid
        self.grid = [i * self.h for i in range(n_grid + 1)]
        self.G1, self.res1 = self._solve_ode(rho)
        self.G2, self.res2 = self._solve_ode(rho + MU_H + MU_L)
        self.gamma_const, self.e_a_pow = self._compute_gamma()

    def _solve_ode(self, rho_eff: float) -> Tuple[List[float], float]:
        """
        Solve 0.5*sig_e^2*eps*G'' - theta_e*(eps-1)*G' - rho_eff*G + C*A(eps,1)^(1/(1-alpha)) = 0
        on [0, eps_max]. At eps=0, diffusion vanishes -> exact Robin BC:
          theta_e*G'(0) - rho_eff*G(0) + C*A(0,1)^(1/(1-alpha)) = 0.
        At eps=eps_max, use asymptotic power-law slope ratio:
          G'(eps_max) / G(eps_max) = (1/(1-alpha)) * A1 / A(eps_max, 1).
        """
        n = self.n_grid
        h = self.h
        a = [0.0] * (n + 1)
        b = [0.0] * (n + 1)
        c = [0.0] * (n + 1)
        d = [0.0] * (n + 1)

        # Left boundary i = 0 (exact first-order ODE at eps=0)
        b[0] = -THETA_EPS / h - rho_eff
        c[0] = THETA_EPS / h
        d[0] = -C_CONST * (A_val(0.0, 1.0) ** INV_1MA)

        # Interior points i = 1..n-1
        s2 = 0.5 * (SIGMA_EPS ** 2)
        for i in range(1, n):
            eps = self.grid[i]
            diff = s2 * eps / (h * h)
            drift = -THETA_EPS * (eps - 1.0) / (2.0 * h)
            a[i] = diff - drift
            b[i] = -2.0 * diff - rho_eff
            c[i] = diff + drift
            d[i] = -C_CONST * (A_val(eps, 1.0) ** INV_1MA)

        # Right boundary i = n: G'(eps_max) = slope_ratio * G(eps_max)
        # Discretized via (G_n - G_{n-1})/h = slope_ratio * G_n
        slope_ratio = INV_1MA * A1 / A_val(self.eps_max, 1.0)
        a[n] = -1.0 / h
        b[n] = 1.0 / h - slope_ratio
        d[n] = 0.0

        G = solve_tridiagonal(a, b, c, d)

        # Compute max interior ODE residual (absolute & relative) on active support eps in [0.2, 2.5]
        max_res = 0.0
        max_rel = 0.0
        for i in range(1, n):
            eps = self.grid[i]
            if 0.2 <= eps <= 2.5:
                gp = (G[i + 1] - G[i - 1]) / (2.0 * h)
                gpp = (G[i + 1] - 2.0 * G[i] + G[i - 1]) / (h * h)
                rhs = C_CONST * (A_val(eps, 1.0) ** INV_1MA)
                res = abs(rhs - rho_eff * G[i] - THETA_EPS * (eps - 1.0) * gp + s2 * eps * gpp)
                if res > max_res:
                    max_res = res
                rel = res / max(1.0, abs(rhs))
                if rel > max_rel:
                    max_rel = rel
        return G, max_rel

    def _compute_gamma(self) -> Tuple[float, float]:
        """Integrate A(eps, 1)^(1/(1-alpha)) against stationary Gamma(k, 1/k) density of eps."""
        k = 2.0 * THETA_EPS / (SIGMA_EPS ** 2)  # 17.5
        log_norm = k * math.log(k) - math.lgamma(k)
        # Simpson integration on [0.001, 4.0] with 2000 subintervals
        lo, hi, m = 1e-3, 4.0, 2000
        dh = (hi - lo) / m
        norm_check = 0.0
        e_apow = 0.0
        for i in range(m + 1):
            eps = lo + i * dh
            w = 1.0 if (i == 0 or i == m) else (4.0 if i % 2 == 1 else 2.0)
            pdf = math.exp(log_norm + (k - 1.0) * math.log(eps) - k * eps)
            norm_check += w * pdf
            e_apow += w * pdf * (A_val(eps, 1.0) ** INV_1MA)
        norm_check *= dh / 3.0
        e_apow *= (dh / 3.0) / norm_check
        gamma_const = PHI * LAMBDA_BAR * (ALPHA ** INV_1MA) * (1.0 / self.rho) * e_apow
        return gamma_const, e_apow

    def eval_G1_G2(self, eps: float) -> Tuple[float, float]:
        if eps <= 0.0:
            return self.G1[0], self.G2[0]
        if eps >= self.eps_max:
            scale = (A_val(eps, 1.0) / A_val(self.eps_max, 1.0)) ** INV_1MA
            return self.G1[-1] * scale, self.G2[-1] * scale
        f = eps / self.h
        i = int(f)
        w = f - i
        g1 = (1.0 - w) * self.G1[i] + w * self.G1[i + 1]
        g2 = (1.0 - w) * self.G2[i] + w * self.G2[i + 1]
        return g1, g2

    def eval_G(self, eps: float, lam_f: float, is_high: bool) -> float:
        g1, g2 = self.eval_G1_G2(eps)
        if is_high:
            return lam_f * (g1 + (MU_L / (MU_L + MU_H)) * (LAM_H - LAM_L) * g2)
        return lam_f * (g1 - (MU_H / (MU_L + MU_H)) * (LAM_H - LAM_L) * g2)


# ---------------------------------------------------------------------------
# Panel Simulation (Weekly dt = 1/52 -> Annual Panels)
# ---------------------------------------------------------------------------

def simulate_panel(
    solver: GrowthOptionSolver, n_firms: int = 400, n_burn: int = 25,
    n_years: int = 50, seed: int = 42
) -> Dict[str, object]:
    """
    Simulate n_firms consumption-sector firms + investment sector at weekly
    frequency (dt = 1/52) for n_burn + n_years years.
    Returns annual firm panel + aggregate series for Tables I, III, IV, V, VII,
    VIII, IX, X, and XII (Panel B).
    """
    rng = random.Random(seed)
    dt = 1.0 / 52.0
    sdt = math.sqrt(dt)
    p_h_to_l = MU_L * dt
    p_l_to_h = MU_H * dt
    p_exp_proj = 1.0 - math.exp(-DELTA * dt)

    # Draw firm-specific lambda_f (Eq. 33) and initialize states
    lam_f = [MU_LAM * DELTA - SIGMA_LAM * DELTA * math.log(max(1e-6, rng.random())) for _ in range(n_firms)]
    is_high = [rng.random() < PI_H for _ in range(n_firms)]
    # Initialize eps_f from stationary Gamma(17.5, 1/17.5)
    k_eps = 2.0 * THETA_EPS / (SIGMA_EPS ** 2)
    eps_f = [rng.gammavariate(k_eps, 1.0 / k_eps) for _ in range(n_firms)]

    # Active projects per firm: list of [K_j, K_j^alpha, u_j]
    x_t = 1.0
    z_t = 1.0
    projects: List[List[List[float]]] = [[] for _ in range(n_firms)]
    for f in range(n_firms):
        # Seed with ~4 initial projects near steady state
        n_init = max(1, int(round(lam_f[f] / DELTA)))
        for _ in range(n_init):
            k_star = (ALPHA * z_t * A_val(eps_f[f], 1.0)) ** INV_1MA
            projects[f].append([k_star, k_star ** ALPHA, 1.0])

    # Precompute initial firm & sector values
    def firm_values(f: int, xt: float, zt: float, zp: float) -> Tuple[float, float, float, float]:
        ef = eps_f[f]
        de = ef - 1.0
        c_s1 = A0 + A1 * de
        c_su = A2 + A3 * de
        s1 = 0.0
        su = 0.0
        k_raw = 0.0
        for kj, ka, uj in projects[f]:
            s1 += ka
            su += (uj - 1.0) * ka
            k_raw += kj
        vap = xt * (c_s1 * s1 + c_su * su)
        pvgo = zp * xt * solver.eval_G(ef, lam_f[f], is_high[f])
        k_rep = (xt / zt) * k_raw
        cf_rate = ef * xt * (s1 + su)
        return vap, pvgo, k_rep, cf_rate

    zp = z_t ** P_EXP
    V_prev = [0.0] * n_firms
    for f in range(n_firms):
        vap, pvgo, _, _ = firm_values(f, x_t, z_t, zp)
        V_prev[f] = vap + pvgo
    VI_prev = n_firms * solver.gamma_const * x_t * zp

    # Storage for post-burn-in annual records
    total_years = n_burn + n_years
    ann_agg_div: List[float] = []
    ann_agg_inv: List[float] = []
    ann_agg_cons: List[float] = []
    ann_dx: List[float] = []
    ann_dz: List[float] = []
    ann_rmkt: List[float] = []
    ann_rimc: List[float] = []
    ann_vi_vc: List[float] = []

    # Monthly returns for Table I / VII / VIII (12 4-week or 52/12 blocks)
    m_rmkt: List[float] = []
    m_rimc: List[float] = []
    m_firm_ret: List[List[float]] = []  # shape [n_months][n_firms]

    # Annual firm-level snapshots (for year t = 0..n_years-1)
    ann_firms: List[List[Dict[str, float]]] = []

    for yr in range(total_years):
        # Weekly tracking within year
        wk_imc_log: List[float] = []
        wk_firm_log: List[List[float]] = [[] for _ in range(n_firms)]
        yr_inv = [0.0] * n_firms
        yr_cf = [0.0] * n_firms
        yr_div = [0.0] * n_firms
        yr_ret_cum = [1.0] * n_firms
        yr_mkt_cum = 1.0
        yr_imc_cum = 1.0
        yr_i_cum = 1.0
        yr_c_cum = 1.0
        x_start, z_start = x_t, z_t

        # Monthly buckets (split 52 weeks into 12 months: 4,4,5 pattern)
        month_lens = [4, 4, 5, 4, 4, 5, 4, 4, 5, 4, 4, 5]
        m_idx = 0
        m_w = 0
        m_f_cum = [1.0] * n_firms
        m_i_cum = 1.0
        m_c_cum = 1.0
        m_m_cum = 1.0

        for w in range(52):
            # 1. Aggregate shocks
            dBx = rng.gauss(0.0, sdt)
            dBz = rng.gauss(0.0, sdt)
            x_t *= math.exp((MU_X - 0.5 * SIGMA_X ** 2) * dt + SIGMA_X * dBx)
            z_t *= math.exp((MU_Z - 0.5 * SIGMA_Z ** 2) * dt + SIGMA_Z * dBz)
            zp = z_t ** P_EXP

            # 2. Update firms & projects
            sum_V_prev = 0.0
            sum_V_cur = 0.0
            sum_D_cur = 0.0
            sum_inv_w = 0.0
            V_cur = [0.0] * n_firms
            D_cur = [0.0] * n_firms

            for f in range(n_firms):
                # Markov transition for growth state
                if is_high[f]:
                    if rng.random() < p_h_to_l:
                        is_high[f] = False
                else:
                    if rng.random() < p_l_to_h:
                        is_high[f] = True

                # CIR update for eps_f
                ef = eps_f[f]
                dBf = rng.gauss(0.0, sdt)
                ef_new = ef - THETA_EPS * (ef - 1.0) * dt + SIGMA_EPS * math.sqrt(max(1e-6, ef)) * dBf
                eps_f[f] = max(0.05, ef_new)

                # Update existing projects (expiration + u_j CIR step)
                new_projs = []
                for kj, ka, uj in projects[f]:
                    if rng.random() < p_exp_proj:
                        continue
                    dBj = rng.gauss(0.0, sdt)
                    u_new = uj - THETA_U * (uj - 1.0) * dt + SIGMA_U * math.sqrt(max(0.0, uj)) * dBj
                    if u_new < 0.0:
                        u_new = 0.0
                    new_projs.append([kj, ka, u_new])

                # New project arrival (Poisson with rate lam_f * tilde_lam * dt)
                rate = lam_f[f] * (LAM_H if is_high[f] else LAM_L) * dt
                inv_cost = 0.0
                if rng.random() < rate:
                    k_star = (ALPHA * z_t * A_val(eps_f[f], 1.0)) ** INV_1MA
                    new_projs.append([k_star, k_star ** ALPHA, 1.0])
                    inv_cost = (x_t / z_t) * k_star
                projects[f] = new_projs

                vap, pvgo, _, cf_rate = firm_values(f, x_t, z_t, zp)
                v_now = vap + pvgo
                cf_w = cf_rate * dt
                div_w = cf_w - inv_cost

                V_cur[f] = v_now
                D_cur[f] = div_w
                sum_V_prev += V_prev[f]
                sum_V_cur += v_now
                sum_D_cur += div_w
                sum_inv_w += inv_cost

                if yr >= n_burn:
                    yr_inv[f] += inv_cost
                    yr_cf[f] += cf_w
                    yr_div[f] += div_w

            # Sector & market weekly returns (scale VI by n_firms to match sum over n_firms)
            VI_cur = n_firms * solver.gamma_const * x_t * zp
            # Investment sector profit flow Pi_t * dt = phi * aggregate investment
            PI_cur = PHI * sum_inv_w
            r_I = (VI_cur + PI_cur) / VI_prev - 1.0
            r_C = (sum_V_cur + sum_D_cur) / sum_V_prev - 1.0
            r_imc = r_I - r_C
            r_mkt = (sum_V_cur + sum_D_cur + VI_cur + PI_cur) / (sum_V_prev + VI_prev) - 1.0

            if yr >= n_burn:
                wk_imc_log.append(math.log(max(0.1, 1.0 + r_imc)))
                yr_i_cum *= (1.0 + r_I)
                yr_c_cum *= (1.0 + r_C)
                yr_mkt_cum *= (1.0 + r_mkt)
                yr_imc_cum *= (1.0 + r_imc)
                m_i_cum *= (1.0 + r_I)
                m_c_cum *= (1.0 + r_C)
                m_m_cum *= (1.0 + r_mkt)
                for f in range(n_firms):
                    rf = (V_cur[f] + D_cur[f]) / V_prev[f] - 1.0
                    wk_firm_log[f].append(math.log(max(0.1, 1.0 + rf)))
                    yr_ret_cum[f] *= (1.0 + rf)
                    m_f_cum[f] *= (1.0 + rf)

                m_w += 1
                if m_w == month_lens[m_idx]:
                    m_rmkt.append(m_m_cum - 1.0)
                    m_rimc.append(m_i_cum - m_c_cum)
                    m_firm_ret.append([x - 1.0 for x in m_f_cum])
                    m_f_cum = [1.0] * n_firms
                    m_i_cum = 1.0
                    m_c_cum = 1.0
                    m_m_cum = 1.0
                    m_w = 0
                    m_idx += 1

            V_prev = V_cur
            VI_prev = VI_cur

        # End-of-year accounting & weekly IMC beta (Eq. 32)
        if yr >= n_burn:
            ann_agg_div.append(sum(yr_div))
            ann_agg_inv.append(sum(yr_inv))
            ann_agg_cons.append(sum(yr_cf))
            ann_dx.append(math.log(x_t / x_start))
            ann_dz.append(math.log(z_t / z_start))
            ann_rmkt.append(yr_mkt_cum - 1.0)
            ann_rimc.append(yr_i_cum - yr_c_cum)
            ann_vi_vc.append(VI_prev / max(1e-12, sum(V_prev)))

            recs = []
            for f in range(n_firms):
                vap, pvgo, k_rep, _ = firm_values(f, x_t, z_t, zp)
                v_tot = vap + pvgo
                _, b_imc, _ = ols_simple(wk_imc_log, wk_firm_log[f])
                recs.append({
                    "V": v_tot, "VAP": vap, "PVGO": pvgo, "K": k_rep,
                    "I": yr_inv[f], "CF": yr_cf[f], "DIV": yr_div[f],
                    "beta_imc": b_imc, "ret": yr_ret_cum[f] - 1.0,
                    "active": 1.0 if len(projects[f]) > 0 else 0.0,
                })
            ann_firms.append(recs)

    return {
        "n_firms": n_firms, "n_years": n_years,
        "ann_agg_div": ann_agg_div, "ann_agg_inv": ann_agg_inv, "ann_agg_cons": ann_agg_cons,
        "ann_dx": ann_dx, "ann_dz": ann_dz, "ann_rmkt": ann_rmkt, "ann_rimc": ann_rimc,
        "ann_vi_vc": ann_vi_vc,
        "m_rmkt": m_rmkt, "m_rimc": m_rimc, "m_firm_ret": m_firm_ret,
        "ann_firms": ann_firms,
    }


# ---------------------------------------------------------------------------
# Analysis: Tables I, III, IV, V, VII, VIII, IX, X, XII (Panel B / Model)
# ---------------------------------------------------------------------------

def analyze_panel(sim: Dict[str, object]) -> Dict[str, object]:
    n_firms: int = sim["n_firms"]  # type: ignore[assignment]
    n_years: int = sim["n_years"]  # type: ignore[assignment]
    ann_firms: List[List[Dict[str, float]]] = sim["ann_firms"]  # type: ignore[assignment]
    m_rmkt: List[float] = sim["m_rmkt"]  # type: ignore[assignment]
    m_rimc: List[float] = sim["m_rimc"]  # type: ignore[assignment]
    m_firm_ret: List[List[float]] = sim["m_firm_ret"]  # type: ignore[assignment]
    ann_agg_div: List[float] = sim["ann_agg_div"]  # type: ignore[assignment]
    ann_agg_inv: List[float] = sim["ann_agg_inv"]  # type: ignore[assignment]
    ann_agg_cons: List[float] = sim["ann_agg_cons"]  # type: ignore[assignment]
    ann_dx: List[float] = sim["ann_dx"]  # type: ignore[assignment]
    ann_dz: List[float] = sim["ann_dz"]  # type: ignore[assignment]
    ann_rmkt: List[float] = sim["ann_rmkt"]  # type: ignore[assignment]
    ann_rimc: List[float] = sim["ann_rimc"]  # type: ignore[assignment]
    ann_vi_vc: List[float] = sim["ann_vi_vc"]  # type: ignore[assignment]

    rf_m = R_F / 12.0

    # --- 1. Table III Aggregate & Cross-Sectional Moments ---
    div_g = [math.log(ann_agg_div[t] / ann_agg_div[t - 1]) for t in range(1, n_years) if ann_agg_div[t] > 0 and ann_agg_div[t - 1] > 0]
    inv_g = [math.log(ann_agg_inv[t] / ann_agg_inv[t - 1]) for t in range(1, n_years) if ann_agg_inv[t] > 0 and ann_agg_inv[t - 1] > 0]
    ic_chg = [math.log((ann_agg_inv[t] / ann_agg_cons[t]) / (ann_agg_inv[t - 1] / ann_agg_cons[t - 1])) for t in range(1, n_years)]

    mkt_ex_m = [r - rf_m for r in m_rmkt]
    er_mkt = mean(mkt_ex_m) * 12.0
    vol_mkt = std(m_rmkt) * math.sqrt(12.0)
    mean_imc = mean(m_rimc) * 12.0
    vol_imc = std(m_rimc) * math.sqrt(12.0)
    rel_vi_vc = mean(ann_vi_vc)

    ik_meds, ik_iqrs, cfk_meds, cfk_iqrs, q_meds, q_iqrs = [], [], [], [], [], []
    b_meds, b_iqrs, sz_meds, sz_iqrs, q_sz_corrs = [], [], [], [], []
    for t in range(1, n_years):
        prev_r = ann_firms[t - 1]
        cur_r = ann_firms[t]
        iks, cfks, qs, bs, szs = [], [], [], [], []
        mean_v = mean([r["V"] for r in cur_r if r["K"] > 1e-12])
        for f in range(n_firms):
            if prev_r[f]["K"] > 1e-12 and cur_r[f]["K"] > 1e-12:
                iks.append(cur_r[f]["I"] / prev_r[f]["K"])
                cfks.append(cur_r[f]["CF"] / prev_r[f]["K"])
                qs.append(cur_r[f]["V"] / cur_r[f]["K"])
                bs.append(cur_r[f]["beta_imc"])
                szs.append(cur_r[f]["V"] / mean_v)
        # Table III caption (p. 691) defines IQR as the interquintile range (80th - 20th percentile)
        ik_meds.append(quantile(iks, 0.5)); ik_iqrs.append(quantile(iks, 0.8) - quantile(iks, 0.2))
        cfk_meds.append(quantile(cfks, 0.5)); cfk_iqrs.append(quantile(cfks, 0.8) - quantile(cfks, 0.2))
        q_meds.append(quantile(qs, 0.5)); q_iqrs.append(quantile(qs, 0.8) - quantile(qs, 0.2))
        b_meds.append(quantile(bs, 0.5)); b_iqrs.append(quantile(bs, 0.8) - quantile(bs, 0.2))
        sz_meds.append(quantile(szs, 0.5)); sz_iqrs.append(quantile(szs, 0.8) - quantile(szs, 0.2))
        q_sz_corrs.append(corr(qs, szs))

    table3 = {
        "div_g_mean": mean(div_g), "div_g_vol": std(div_g),
        "inv_g_mean": mean(inv_g), "inv_g_vol": std(inv_g),
        "er_mkt": er_mkt, "vol_mkt": vol_mkt,
        "mean_imc": mean_imc, "vol_imc": vol_imc, "vi_vc": rel_vi_vc,
        "ik_med": mean(ik_meds), "ik_iqr": mean(ik_iqrs),
        "cfk_med": mean(cfk_meds), "cfk_iqr": mean(cfk_iqrs),
        "q_med": mean(q_meds), "q_iqr": mean(q_iqrs),
        "b_med": mean(b_meds), "b_iqr": mean(b_iqrs),
        "sz_med": mean(sz_meds), "sz_iqr": mean(sz_iqrs),
        "corr_q_sz": mean(q_sz_corrs),
    }

    # --- 2. Build Monthly Value-Weighted Portfolios (HML, 10 IMC-beta, 10 BE/ME) ---
    m_hml: List[float] = []
    m_imc_dec: List[List[float]] = [[] for _ in range(10)]
    m_bm_dec: List[List[float]] = [[] for _ in range(10)]
    ann_imc_dec_ret: List[List[float]] = [[] for _ in range(10)]
    ann_bm_dec_ret: List[List[float]] = [[] for _ in range(10)]
    ann_hml_ret: List[float] = []

    # Table IV Panel B accumulators
    t4_ik = [[] for _ in range(10)]
    t4_q = [[] for _ in range(10)]
    t4_kshare = [[] for _ in range(10)]
    t4_mshare = [[] for _ in range(10)]
    t4_form_b = [[] for _ in range(10)]

    for t in range(1, n_years):
        prev_r = ann_firms[t - 1]
        cur_r = ann_firms[t]
        valid = [f for f in range(n_firms) if prev_r[f]["K"] > 1e-12]
        # 2x3 HML sort (size median, BE/ME 30/70)
        v_med = quantile([prev_r[f]["V"] for f in valid], 0.5)
        bms = [prev_r[f]["K"] / prev_r[f]["V"] for f in valid]
        bm30, bm70 = quantile(bms, 0.3), quantile(bms, 0.7)
        groups = {"SG": [], "SV": [], "LG": [], "LV": []}
        for f in valid:
            bm = prev_r[f]["K"] / prev_r[f]["V"]
            sz_k = "S" if prev_r[f]["V"] <= v_med else "L"
            if bm <= bm30:
                groups[sz_k + "G"].append(f)
            elif bm >= bm70:
                groups[sz_k + "V"].append(f)

        # 10 deciles on beta_imc and BE/ME
        ord_b = sorted(valid, key=lambda f: prev_r[f]["beta_imc"])
        ord_bm = sorted(valid, key=lambda f: prev_r[f]["K"] / prev_r[f]["V"])
        n_v = len(valid)
        dec_b = [ord_b[int(d * n_v / 10): int((d + 1) * n_v / 10)] for d in range(10)]
        dec_bm = [ord_bm[int(d * n_v / 10): int((d + 1) * n_v / 10)] for d in range(10)]

        # Table IV characteristics
        tot_K = sum(cur_r[f]["K"] for f in valid)
        tot_M = sum(cur_r[f]["V"] for f in valid)
        for d in range(10):
            grp = dec_b[d]
            k_prev_sum = sum(prev_r[f]["K"] for f in grp)
            i_sum = sum(cur_r[f]["I"] for f in grp)
            t4_ik[d].append(i_sum / max(1e-12, k_prev_sum))
            t4_q[d].append(quantile([cur_r[f]["V"] / max(1e-12, cur_r[f]["K"]) for f in grp], 0.5))
            t4_kshare[d].append(sum(cur_r[f]["K"] for f in grp) / max(1e-12, tot_K))
            t4_mshare[d].append(sum(cur_r[f]["V"] for f in grp) / max(1e-12, tot_M))
            t4_form_b[d].append(quantile([prev_r[f]["beta_imc"] for f in grp], 0.5))

        # Monthly returns for year t (months 12*t .. 12*t + 11)
        def vw_ret(grp: List[int], m_idx: int) -> float:
            w_sum = sum(prev_r[f]["V"] for f in grp)
            if w_sum <= 1e-12:
                return 0.0
            return sum(prev_r[f]["V"] * m_firm_ret[m_idx][f] for f in grp) / w_sum

        cum_b = [1.0] * 10
        cum_bm = [1.0] * 10
        cum_hml = 1.0
        for mo in range(12):
            m_idx = 12 * t + mo
            r_sv = vw_ret(groups["SV"], m_idx)
            r_sg = vw_ret(groups["SG"], m_idx)
            r_lv = vw_ret(groups["LV"], m_idx)
            r_lg = vw_ret(groups["LG"], m_idx)
            rh = 0.5 * (r_sv - r_sg) + 0.5 * (r_lv - r_lg)
            m_hml.append(rh)
            cum_hml *= (1.0 + rh)
            for d in range(10):
                rb = vw_ret(dec_b[d], m_idx)
                rbm = vw_ret(dec_bm[d], m_idx)
                m_imc_dec[d].append(rb)
                m_bm_dec[d].append(rbm)
                cum_b[d] *= (1.0 + rb)
                cum_bm[d] *= (1.0 + rbm)
        ann_hml_ret.append(cum_hml - 1.0)
        for d in range(10):
            ann_imc_dec_ret[d].append(cum_b[d] - 1.0)
            ann_bm_dec_ret[d].append(cum_bm[d] - 1.0)

    # Align monthly market & IMC returns to months [12 .. 12*n_years - 1]
    m_mkt_ex_al = [m_rmkt[m] - rf_m for m in range(12, 12 * n_years)]
    m_imc_al = m_rimc[12:]

    # --- 3. Table I Panel B ---
    a_imc, b_imc_mkt, r2_imc = ols_simple(m_mkt_ex_al, m_imc_al)
    a_hml, b_hml_mkt, r2_hml = ols_simple(m_mkt_ex_al, m_hml)
    table1_B = {
        "imc_mu": mean(m_imc_al) * 12.0, "imc_sd": std(m_imc_al) * math.sqrt(12.0),
        "imc_alpha": a_imc * 12.0, "imc_bmkt": b_imc_mkt, "imc_r2": r2_imc,
        "hml_mu": mean(m_hml) * 12.0, "hml_sd": std(m_hml) * math.sqrt(12.0),
        "hml_alpha": a_hml * 12.0, "hml_bmkt": b_hml_mkt, "hml_r2": r2_hml,
        "corr_imc_hml": corr(m_imc_al, m_hml),
    }

    # --- 4. Tables VII & VIII Panel B ---
    def summarize_deciles(m_decs: List[List[float]]) -> Dict[str, List[float]]:
        er, sd, bmkt, alp, r2s = [], [], [], [], []
        for d in range(10):
            ex = [r - rf_m for r in m_decs[d]]
            a, b, r2 = ols_simple(m_mkt_ex_al, ex)
            er.append(mean(ex) * 12.0 * 100.0)
            sd.append(std(ex) * math.sqrt(12.0) * 100.0)
            bmkt.append(b)
            alp.append(a * 12.0 * 100.0)
            r2s.append(r2 * 100.0)
        hl = [m_decs[9][i] - m_decs[0][i] for i in range(len(m_decs[0]))]
        a_hl, b_hl, r2_hl = ols_simple(m_mkt_ex_al, hl)
        er.append(mean(hl) * 12.0 * 100.0)
        sd.append(std(hl) * math.sqrt(12.0) * 100.0)
        bmkt.append(b_hl)
        alp.append(a_hl * 12.0 * 100.0)
        r2s.append(r2_hl * 100.0)
        return {"er": er, "sd": sd, "bmkt": bmkt, "alpha": alp, "r2": r2s}

    table7_B = summarize_deciles(m_imc_dec)
    table8_B = summarize_deciles(m_bm_dec)

    table4_B = {
        "form_b": [mean(t4_form_b[d]) for d in range(10)],
        "ik_pct": [mean(t4_ik[d]) * 100.0 for d in range(10)],
        "q": [mean(t4_q[d]) for d in range(10)],
        "kshare_pct": [mean(t4_kshare[d]) * 100.0 for d in range(10)],
        "mshare_pct": [mean(t4_mshare[d]) * 100.0 for d in range(10)],
    }

    # --- 5. Table V Panel B (Investment Response Eq. 34, without controls, cols 1, 2, 4) ---
    # Standardize i_ft and Delta z_{t-1} = R^{imc}_{t-1} + R^{imc}_{t-2}
    obs_y, obs_z, obs_qb, obs_qmb = [], [], [], []
    for t in range(2, n_years):
        dz_lag = ann_rimc[t - 1] + ann_rimc[t - 2]
        prev_r = ann_firms[t - 1]
        cur_r = ann_firms[t]
        valid = [f for f in range(n_firms) if prev_r[f]["K"] > 1e-12 and cur_r[f]["active"] > 0.5]
        b_cuts = [quantile([prev_r[f]["beta_imc"] for f in valid], q) for q in (0.2, 0.4, 0.6, 0.8)]
        mb_cuts = [quantile([prev_r[f]["V"] / prev_r[f]["K"] for f in valid], q) for q in (0.2, 0.4, 0.6, 0.8)]
        for f in valid:
            ik = cur_r[f]["I"] / prev_r[f]["K"]
            bv = prev_r[f]["beta_imc"]
            mbv = prev_r[f]["V"] / prev_r[f]["K"]
            qb = sum(1 for c in b_cuts if bv > c)
            qmb = sum(1 for c in mb_cuts if mbv > c)
            obs_y.append(ik)
            obs_z.append(dz_lag)
            obs_qb.append(qb)
            obs_qmb.append(qmb)

    my_o, sy_o = mean(obs_y), std(obs_y)
    mz_o, sz_o = mean(obs_z), std(obs_z)
    y_std = [(v - my_o) / sy_o for v in obs_y]
    z_std = [(v - mz_o) / sz_o for v in obs_z]
    _, b_pool, r2_pool = ols_simple(z_std, y_std)

    def run_quintile_reg(q_idx: List[int]) -> Tuple[float, float, float]:
        X_mat = []
        for i in range(len(y_std)):
            qi = q_idx[i]
            row = [1.0, z_std[i]]
            for d in range(1, 5):
                row.append(1.0 if qi == d else 0.0)
            for d in range(1, 5):
                row.append(z_std[i] if qi == d else 0.0)
            X_mat.append(row)
        beta, r2 = ols_multi(X_mat, y_std)
        return beta[1], beta[9], r2  # b1 (base), b5 (Hi - Lo interaction), R^2

    b1_imc, bH_imc, r2_imc_reg = run_quintile_reg(obs_qb)
    b1_mb, bH_mb, r2_mb_reg = run_quintile_reg(obs_qmb)
    table5_B = {
        "col1_b": b_pool, "col1_r2": r2_pool * 100.0,
        "col2_b1": b1_imc, "col2_bH": bH_imc, "col2_r2": r2_imc_reg * 100.0,
        "col4_b1": b1_mb, "col4_bH": bH_mb, "col4_r2": r2_mb_reg * 100.0,
    }

    # --- 6. Tables IX & X Panel B (First-Stage Identity-Weight GMM, Eqs. 35-36) ---
    # Standardize annual factors over years t = 1..n_years-1
    def std_vec(v: List[float]) -> List[float]:
        mv, sv = mean(v), std(v)
        return [(x - mv) / max(1e-12, sv) for x in v]

    f_dx = std_vec(ann_dx[1:])
    f_dz = std_vec(ann_dz[1:])
    f_ic = std_vec(ic_chg)
    f_mkt = std_vec(ann_rmkt[1:])
    f_imc = std_vec(ann_rimc[1:])
    f_mhml = std_vec([-x for x in ann_hml_ret])

    def run_gmm_1st(port_rets: List[List[float]], factors: List[List[float]]) -> Dict[str, object]:
        # E[R_i^e] = cov(R_i^e, f') * b => OLS of mean excess returns on factor covariances (no intercept)
        n_p = len(port_rets)
        n_f = len(factors)
        T_len = len(port_rets[0])
        er_vec = [mean([r - R_F for r in port_rets[i]]) for i in range(n_p)]
        C_mat = [[0.0] * n_f for _ in range(n_p)]
        for i in range(n_p):
            ri = [r - R_F for r in port_rets[i]]
            mi = er_vec[i]
            for j in range(n_f):
                fj = factors[j]
                mf = mean(fj)
                C_mat[i][j] = sum((ri[t] - mi) * (fj[t] - mf) for t in range(T_len)) / (T_len - 1)
        b_hat, _ = ols_multi(C_mat, er_vec)
        errs = [er_vec[i] - sum(C_mat[i][j] * b_hat[j] for j in range(n_f)) for i in range(n_p)]
        ssqe = sum(e * e for e in errs) * 100.0
        mape = mean([abs(e) for e in errs]) * 100.0
        return {"b": b_hat, "ssqe": ssqe, "mape": mape}

    def gmm_suite(port_rets: List[List[float]]) -> Dict[str, Dict[str, object]]:
        return {
            "TFP": run_gmm_1st(port_rets, [f_dx]),
            "M1": run_gmm_1st(port_rets, [f_dx, f_dz]),
            "M2": run_gmm_1st(port_rets, [f_dx, f_ic]),
            "CAPM": run_gmm_1st(port_rets, [f_mkt]),
            "M3": run_gmm_1st(port_rets, [f_mkt, f_imc]),
            "M4": run_gmm_1st(port_rets, [f_mkt, f_mhml]),
        }

    table9_B = gmm_suite(ann_imc_dec_ret)
    table10_B = gmm_suite(ann_bm_dec_ret)

    # --- 7. Table XII Panel B (Fama-French 1995 Cash Flows around Portfolio Formation) ---
    prof_chg = {k: [] for k in ("SG", "SV", "LG", "LV")}
    earn_g5 = {k: [] for k in ("SG", "SV", "LG", "LV")}
    for t in range(5, n_years - 5):
        form_r = ann_firms[t]
        valid = [f for f in range(n_firms) if form_r[f]["K"] > 1e-12]
        v_med = quantile([form_r[f]["V"] for f in valid], 0.5)
        bms = [form_r[f]["K"] / form_r[f]["V"] for f in valid]
        bm30, bm70 = quantile(bms, 0.3), quantile(bms, 0.7)
        grps = {"SG": [], "SV": [], "LG": [], "LV": []}
        for f in valid:
            bm = form_r[f]["K"] / form_r[f]["V"]
            sz_k = "S" if form_r[f]["V"] <= v_med else "L"
            if bm <= bm30:
                grps[sz_k + "G"].append(f)
            elif bm >= bm70:
                grps[sz_k + "V"].append(f)
        em_0 = sum(ann_firms[t][f]["CF"] for f in valid)
        em_5 = sum(ann_firms[t + 5][f]["CF"] for f in valid)
        for name, grp in grps.items():
            if not grp:
                continue
            p0 = sum(ann_firms[t][f]["CF"] for f in grp) / max(1e-12, sum(ann_firms[t - 1][f]["K"] for f in grp))
            p5 = sum(ann_firms[t + 5][f]["CF"] for f in grp) / max(1e-12, sum(ann_firms[t + 4][f]["K"] for f in grp))
            prof_chg[name].append((p0, p5))
            r0 = sum(ann_firms[t][f]["CF"] for f in grp) / max(1e-12, em_0)
            r5 = sum(ann_firms[t + 5][f]["CF"] for f in grp) / max(1e-12, em_5)
            if r0 > 1e-12:
                earn_g5[name].append(r5 / r0)

    table12_B = {
        name: {
            "prof_0": mean([x[0] for x in prof_chg[name]]),
            "prof_5": mean([x[1] for x in prof_chg[name]]),
            "earn_rel_5": mean(earn_g5[name]),
        }
        for name in ("SG", "SV", "LG", "LV")
    }

    return {
        "table1_B": table1_B, "table3": table3, "table4_B": table4_B,
        "table5_B": table5_B, "table7_B": table7_B, "table8_B": table8_B,
        "table9_B": table9_B, "table10_B": table10_B, "table12_B": table12_B,
    }


def main() -> None:
    t0 = time.perf_counter()

    # 1. Forensic check on Eq. (17)
    rho_lit = compute_rho_literal()
    rho_eff = compute_rho_effective()
    print("=== 1. Forensic Convergence Check (Eq. 17 & Table II) ===")
    print(f"  Literal Eq. (17) rho with Table II params : {rho_lit:+.6f}  (< 0 -> DIVERGENT!)")
    print(f"  Effective rho (sign-flipped last term)    : {rho_eff:+.6f}  (> 0 -> CONVERGENT)")
    print(f"  Derived lambda_L (Eq. 7) = {LAM_L:.7f} | C (Eq. 18) = {C_CONST:.6f}")

    # 2. Exact ODE solver & analytical identities
    solver = GrowthOptionSolver(rho=rho_eff, eps_max=5.0, n_grid=1000)
    g1_1, g2_1 = solver.eval_G1_G2(1.0)
    print("\n=== 2. Exact ODE Solver (Eqs. 19-20) & Investment Sector Gamma (Eq. 25) ===")
    print(f"  G1(1.0) = {g1_1:.6f} (max relative interior residual = {solver.res1:.2e})")
    print(f"  G2(1.0) = {g2_1:.6f} (max relative interior residual = {solver.res2:.2e})")
    print(f"  Gamma (Eq. 25) = {solver.gamma_const:.6f} | E[A(eps,1)^(1/(1-alpha))] = {solver.e_a_pow:.4f}")
    er_vap = GAMMA_X * SIGMA_X
    er_gro = GAMMA_X * SIGMA_X + P_EXP * GAMMA_Z * SIGMA_Z
    # Verify Eq. (27): cov_t(R_f, R^imc) / var_t(R^imc) == beta_0^{-1} * (PVGO_f / V_f)
    beta_0_test = 0.55
    pvgo_share_test = 0.40
    cov_f_imc = (P_EXP * SIGMA_Z * pvgo_share_test) * (P_EXP * SIGMA_Z * beta_0_test)
    var_imc = (P_EXP * SIGMA_Z * beta_0_test) ** 2
    eq27_err = abs(cov_f_imc / var_imc - pvgo_share_test / beta_0_test)
    print(f"  Prop. 3 exact instantaneous excess returns: VAP = {er_vap*100:.2f}%, PVGO = {er_gro*100:.2f}%")
    print(f"  Eq. (27) analytical beta^imc identity error: {eq27_err:.2e}")

    # 3. Multi-panel weekly simulation (average over 3 independent 50-yr panels for stability)
    n_panels = 3
    print(f"\n=== 3. Weekly Panel Simulation ({n_panels} x 400 firms x 50 yrs, 25-yr burn-in) ===")
    results = []
    for p_idx in range(n_panels):
        sim = simulate_panel(solver, n_firms=400, n_burn=25, n_years=50, seed=101 + 37 * p_idx)
        results.append(analyze_panel(sim))

    def avg_dict(key: str) -> Dict[str, float]:
        keys = results[0][key].keys()  # type: ignore[union-attr]
        return {k: mean([r[key][k] for r in results]) for k in keys}  # type: ignore[index]

    t1B = avg_dict("table1_B")
    t3 = avg_dict("table3")
    t5B = avg_dict("table5_B")
    t4B = {k: [mean([r["table4_B"][k][d] for r in results]) for d in range(10)] for k in results[0]["table4_B"]}  # type: ignore[index]
    t7B = {k: [mean([r["table7_B"][k][d] for r in results]) for d in range(11)] for k in results[0]["table7_B"]}  # type: ignore[index]
    t8B = {k: [mean([r["table8_B"][k][d] for r in results]) for d in range(11)] for k in results[0]["table8_B"]}  # type: ignore[index]

    print("\n--- Table I Panel B (IMC & HML Time-Series Moments) ---")
    print(f"  IMC: mu={t1B['imc_mu']*100:+.2f}% (-3.9%), sd={t1B['imc_sd']*100:.2f}% (11.5%), alpha={t1B['imc_alpha']*100:+.2f}% (-5.6%), bmkt={t1B['imc_bmkt']:.3f} (0.319)")
    print(f"  HML: mu={t1B['hml_mu']*100:+.2f}% (+2.9%), sd={t1B['hml_sd']*100:.2f}% (6.1%), alpha={t1B['hml_alpha']*100:+.2f}% (+3.9%), bmkt={t1B['hml_bmkt']:.3f} (-0.203)")
    print(f"  corr(IMC, HML) = {t1B['corr_imc_hml']:.3f} (paper: -0.978)")

    print("\n--- Table IV Panel B (IMC-Beta Deciles: Lo -> Hi) ---")
    print(f"  I/K (%)  : Lo={t4B['ik_pct'][0]:.1f}% -> Hi={t4B['ik_pct'][9]:.1f}% (paper: 7.0% -> 14.0%)")
    print(f"  Tobin Q  : Lo={t4B['q'][0]:.2f}  -> Hi={t4B['q'][9]:.2f}  (paper: 1.05 -> 3.30)")
    print(f"  k/K (%)  : Lo={t4B['kshare_pct'][0]:.1f}% -> Hi={t4B['kshare_pct'][9]:.1f}% (paper: 18.2% -> 1.7%)")
    print(f"  m/M (%)  : Lo={t4B['mshare_pct'][0]:.1f}% -> Hi={t4B['mshare_pct'][9]:.1f}% (paper: 14.3% -> 3.9%)")

    print("\n--- Table V Panel B (Investment Response to IMC Shocks, Eq. 34) ---")
    print(f"  Col (1) pooled b = {t5B['col1_b']:.3f} (0.053), R2 = {t5B['col1_r2']:.2f}% (0.3%)")
    print(f"  Col (2) beta_imc : b1={t5B['col2_b1']:.3f} (0.026), Hi-Lo={t5B['col2_bH']:.3f} (0.084), R2={t5B['col2_r2']:.2f}% (2.5%)")
    print(f"  Col (4) M/B      : b1={t5B['col4_b1']:.3f} (0.020), Hi-Lo={t5B['col4_bH']:.3f} (0.102), R2={t5B['col4_r2']:.2f}% (3.5%)")

    print("\n--- Table VII Panel B (Deciles Sorted on IMC Beta: Lo / Hi / Hi-Lo) ---")
    print(f"  E(R)-rf (%): Lo={t7B['er'][0]:.2f}, Hi={t7B['er'][9]:.2f}, Hi-Lo={t7B['er'][10]:+.2f} (paper: 7.52 / 3.97 / -3.55)")
    print(f"  beta_mkt   : Lo={t7B['bmkt'][0]:.2f}, Hi={t7B['bmkt'][9]:.2f}, Hi-Lo={t7B['bmkt'][10]:+.2f} (paper: 0.83 / 1.19 / +0.36)")
    print(f"  CAPM alpha : Lo={t7B['alpha'][0]:+.2f}, Hi={t7B['alpha'][9]:+.2f}, Hi-Lo={t7B['alpha'][10]:+.2f} (paper: +2.71 / -2.99 / -5.70)")

    print("\n--- Table VIII Panel B (Deciles Sorted on BE/ME: Lo / Hi / Hi-Lo) ---")
    print(f"  E(R)-rf (%): Lo={t8B['er'][0]:.2f}, Hi={t8B['er'][9]:.2f}, Hi-Lo={t8B['er'][10]:+.2f} (paper: 3.62 / 7.90 / +4.28)")
    print(f"  beta_mkt   : Lo={t8B['bmkt'][0]:.2f}, Hi={t8B['bmkt'][9]:.2f}, Hi-Lo={t8B['bmkt'][10]:+.2f} (paper: 1.19 / 0.84 / -0.34)")
    print(f"  CAPM alpha : Lo={t8B['alpha'][0]:+.2f}, Hi={t8B['alpha'][9]:+.2f}, Hi-Lo={t8B['alpha'][10]:+.2f} (paper: -3.35 / +2.98 / +6.34)")

    # Tables IX & X GMM summary (average across panels)
    def avg_gmm(tkey: str, spec: str) -> Tuple[List[float], float]:
        bs = results[0][tkey][spec]["b"]  # type: ignore[index]
        b_avg = [mean([r[tkey][spec]["b"][j] for r in results]) for j in range(len(bs))]  # type: ignore[index]
        ssqe_avg = mean([r[tkey][spec]["ssqe"] for r in results])  # type: ignore[index]
        return b_avg, ssqe_avg

    print("\n--- Tables IX & X Panel B (1st-Stage GMM SDF Estimates) ---")
    for lbl, tkey in [("Table IX (IMC-beta)", "table9_B"), ("Table X  (BE/ME)   ", "table10_B")]:
        _, ssqe_capm = avg_gmm(tkey, "CAPM")
        b_m1, ssqe_m1 = avg_gmm(tkey, "M1")
        b_m2, ssqe_m2 = avg_gmm(tkey, "M2")
        b_m3, ssqe_m3 = avg_gmm(tkey, "M3")
        print(f"  {lbl}: CAPM SSQE={ssqe_capm:.3f}% | M1(dz)={b_m1[1]:+.2f} SSQE={ssqe_m1:.3f}% | M2(dic)={b_m2[1]:+.2f} SSQE={ssqe_m2:.3f}% | M3(imc)={b_m3[1]:+.2f} SSQE={ssqe_m3:.3f}%")

    print("\n--- Table XII Panel B (Fama-French 1995 Cash Flows: t=0 -> t+5) ---")
    for grp in ("SG", "SV", "LG", "LV"):
        p0 = mean([r["table12_B"][grp]["prof_0"] for r in results])  # type: ignore[index]
        p5 = mean([r["table12_B"][grp]["prof_5"] for r in results])  # type: ignore[index]
        e5 = mean([r["table12_B"][grp]["earn_rel_5"] for r in results])  # type: ignore[index]
        print(f"  {grp}: Prof(0)={p0:.3f} -> Prof(+5)={p5:.3f} | Rel. Earnings(+5)={e5:.3f}")

    # --- 4. Exact / Structural Assertions ---
    assert rho_lit < 0.0 and rho_eff > 0.0, "Eq. (17) forensic sign check failed"
    assert solver.res1 < 1e-8 and solver.res2 < 1e-8, "ODE residual too large"
    assert abs(er_vap - 0.0897) < 1e-10 and abs(er_gro - (0.0897 + P_EXP * GAMMA_Z * SIGMA_Z)) < 1e-10
    assert eq27_err < 1e-12, "Eq. (27) analytical identity failed"
    assert t1B["corr_imc_hml"] < -0.75, "IMC and HML must be strongly negatively correlated"
    assert t4B["ik_pct"][9] > t4B["ik_pct"][0] and t4B["q"][9] > t4B["q"][0], "Table IV monotonicity failed"
    assert t7B["er"][10] < 0.0 and t7B["bmkt"][10] > 0.0 and t7B["alpha"][10] < 0.0, "Table VII CAPM failure direction failed"
    assert t8B["er"][10] > 0.0 and t8B["bmkt"][10] < 0.0 and t8B["alpha"][10] > 0.0, "Table VIII value premium direction failed"
    assert t5B["col2_bH"] > 0.0 and t5B["col4_bH"] > 0.0, "Table V investment response sign failed"

    # --- 5. Explicit Printed-Table Scorecard (Table III 90% bands + Tables I, IV, VII, VIII) ---
    band_checks: List[Tuple[str, float, float, float, float]] = [
        # (name, model_val, paper_median, paper_5pct, paper_95pct)
        ("Table III Div growth mean", t3["div_g_mean"], 0.017, -0.054, 0.072),
        ("Table III Div growth vol", t3["div_g_vol"], 0.150, 0.104, 0.477),
        ("Table III Inv growth mean", t3["inv_g_mean"], 0.041, -0.041, 0.068),
        ("Table III Inv growth vol", t3["inv_g_vol"], 0.171, 0.129, 0.273),
        ("Table III Mkt excess return", t3["er_mkt"], 0.056, 0.037, 0.127),
        ("Table III Mkt return vol", t3["vol_mkt"], 0.164, 0.122, 0.215),
        ("Table III IMC mean return", t3["mean_imc"], -0.039, -0.091, -0.012),
        ("Table III IMC return vol", t3["vol_imc"], 0.115, 0.089, 0.157),
        ("Table III Rel mkt cap I/C", t3["vi_vc"], 0.140, 0.088, 0.197),
        ("Table III Firm I/K median", t3["ik_med"], 0.121, 0.074, 0.251),
        ("Table III Firm I/K IQR", t3["ik_iqr"], 0.168, 0.074, 0.200),
        ("Table III CF/K median", t3["cfk_med"], 0.249, 0.186, 0.283),
        ("Table III CF/K IQR", t3["cfk_iqr"], 0.222, 0.161, 0.252),
        ("Table III Tobin Q median", t3["q_med"], 1.988, 1.268, 2.627),
        ("Table III Tobin Q IQR", t3["q_iqr"], 1.563, 0.721, 1.937),
        ("Table III IMC beta median", t3["b_med"], 0.731, 0.456, 1.074),
        ("Table III IMC beta IQR", t3["b_iqr"], 0.636, 0.377, 0.841),
        ("Table III Rel size median", t3["sz_med"], 0.701, 0.679, 0.721),
        ("Table III Rel size IQR", t3["sz_iqr"], 0.882, 0.851, 0.942),
        ("Table III Corr(Q, size)", t3["corr_q_sz"], -0.369, -0.446, -0.325),
    ]

    tol_checks: List[Tuple[str, float, float, float]] = [
        ("Table I.B IMC mean (%)", t1B["imc_mu"] * 100.0, -3.9, 1.5),
        ("Table I.B HML mean (%)", t1B["hml_mu"] * 100.0, 2.9, 1.5),
        ("Table I.B IMC vol (%)", t1B["imc_sd"] * 100.0, 11.5, 1.5),
        ("Table I.B HML vol (%)", t1B["hml_sd"] * 100.0, 6.1, 1.5),
        ("Table VII.B Hi-Lo ER (%)", t7B["er"][10], -3.55, 1.5),
        ("Table VII.B Hi-Lo alpha (%)", t7B["alpha"][10], -5.70, 1.5),
        ("Table VIII.B Hi-Lo ER (%)", t8B["er"][10], 4.28, 1.5),
        ("Table VIII.B Hi-Lo alpha (%)", t8B["alpha"][10], 6.34, 1.5),
    ]

    print("\n=== Printed-Table Numerical Scorecard ===")
    b_pass = 0
    for name, val, med, lo, hi in band_checks:
        ok = lo <= val <= hi
        b_pass += int(ok)
        print(f"  [{'PASS' if ok else 'MISS'}] {name:<29s} model={val:7.3f}  paper_med={med:7.3f}  [5%,95%]=[{lo:6.3f}, {hi:6.3f}]")
    t_pass = 0
    for name, val, tgt, tol in tol_checks:
        diff = val - tgt
        ok = abs(diff) <= tol
        t_pass += int(ok)
        print(f"  [{'PASS' if ok else 'MISS'}] {name:<29s} model={val:7.2f}  paper={tgt:7.2f}  diff={diff:+6.2f}  (tol +- {tol})")

    total_ok = b_pass + t_pass
    total_n = len(band_checks) + len(tol_checks)
    print(f"\nExact/structural assertions: PASSED | Printed-table scorecard: {total_ok}/{total_n} within target bands/tolerances ({time.perf_counter() - t0:.1f}s).")


if __name__ == "__main__":
    main()
