"""
Replication of Chen (2010), "Macroeconomic Conditions and the Puzzles of
Credit Spreads and Capital Structure", Journal of Finance 65(6), 2171-2212.

Zero-dependency Python stdlib implementation covering three stages:
  Stage 1: Exact n=1 no-business-cycle benchmark (Table IV & footnote 8).
  Stage 2: 9-state continuous-time Markov chain (Table A.I) & recursive-
           preference SDF (Proposition 1, Appendix A, Table I, Figure 3).
  Stage 3: Full 9-state Jobert-Rogers (2006) dynamic capital structure solver
           (Proposition 2, Appendix B) + 9-state IMEX PDE for 10-year default
           probabilities, restructuring frequencies, debt recovery rates, and
           shadow 10-year credit spreads (Tables V & VI).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Model Parameters (Tables I, II, III, A.I, and Bansal & Yaron 2004)
# ---------------------------------------------------------------------------

# Recursive preferences (Table I)
GAMMA = 7.5
PSI = 1.5
DELTA_PREF = 1.0 / PSI
RHO = 0.015

# Bansal & Yaron (2004) monthly persistence & dividend leverage parameters
KAPPA_X_M = 0.979
KAPPA_V_M = 0.987
PHI_D = 3.0
SIGMA_D = 4.5

# Inflation (Table II)
PI = 0.036
SIGMA_P = 0.014
RHO_PM = -0.12
SIGMA_P1 = RHO_PM * SIGMA_P
SIGMA_P2 = SIGMA_P * math.sqrt(1.0 - RHO_PM * RHO_PM)

# Issuance cost & tax rates (Table II)
Q_ISS = 0.01
TAU_C = 0.35
TAU_D = 0.12
TAU_I = 0.296
AFTER_TAX_EQ = (1.0 - TAU_C) * (1.0 - TAU_D)   # 0.572
AFTER_TAX_DEBT = 1.0 - TAU_I                   # 0.704

# Firm cash-flow parameters (Tables II & III)
THETA_F_BAR = 0.018
SIGMA_FM_BAR = 0.141
A_F = 3.0
B_F = 4.5
SIGMA_F_BENCH = 0.235

# Table A.I: 9 calibrated states (sigma_m(s), theta_m(s)) for s = 1..9
STATES_AI: List[Tuple[float, float]] = [
    (0.021,  0.041), (0.027,  0.048), (0.032,  0.053),
    (0.021,  0.018), (0.027,  0.018), (0.032,  0.019),
    (0.021, -0.004), (0.027, -0.011), (0.032, -0.016),
]


def alpha_recovery(sigma_m: float, theta_m: float) -> float:
    """
    State-dependent firm recovery rate alpha(s_t), Eq. (26) / Table III Panel B.
    Note: Signs on a_1 (+10.12) and a_3 (-5.90) are corrected from the printed
    sign-flip in Table III Panel B so alpha(s_t) is increasing in theta_m and
    decreasing in sigma_m, matching p. 2191-2192 and Figure 3 Panel D.
    """
    return 0.59 + 10.12 * theta_m - 139.05 * (theta_m ** 2) - 5.90 * sigma_m


# ---------------------------------------------------------------------------
# Pure-Python Linear Algebra & Eigenvalue Utilities
# ---------------------------------------------------------------------------

def lu_factor(A: List[List[float]]) -> Tuple[List[List[float]], List[int]]:
    """LU factorization with partial pivoting, skipping zero multipliers."""
    n = len(A)
    LU = [row[:] for row in A]
    piv = list(range(n))
    for k in range(n):
        max_r = k
        max_v = abs(LU[k][k])
        for r in range(k + 1, n):
            v = abs(LU[r][k])
            if v > max_v:
                max_v = v
                max_r = r
        if max_r != k:
            LU[k], LU[max_r] = LU[max_r], LU[k]
            piv[k], piv[max_r] = piv[max_r], piv[k]
        akk = LU[k][k]
        if abs(akk) < 1e-15:
            akk = 1e-15
        LUk = LU[k]
        for i in range(k + 1, n):
            lik = LU[i][k]
            if lik == 0.0:
                continue
            fac = lik / akk
            LU[i][k] = fac
            LUi = LU[i]
            for j in range(k + 1, n):
                ukj = LUk[j]
                if ukj != 0.0:
                    LUi[j] -= fac * ukj
    return LU, piv


def lu_solve(LU: List[List[float]], piv: List[int], b: Sequence[float]) -> List[float]:
    n = len(b)
    x = [b[piv[i]] for i in range(n)]
    for i in range(1, n):
        LUi = LU[i]
        s = x[i]
        for j in range(i):
            lij = LUi[j]
            if lij != 0.0:
                s -= lij * x[j]
        x[i] = s
    for i in range(n - 1, -1, -1):
        LUi = LU[i]
        s = x[i]
        for j in range(i + 1, n):
            uij = LUi[j]
            if uij != 0.0:
                s -= uij * x[j]
        x[i] = s / LUi[i]
    return x


def solve_linear(A: List[List[float]], b: Sequence[float]) -> List[float]:
    LU, piv = lu_factor(A)
    return lu_solve(LU, piv, b)


def mat_inv(A: List[List[float]]) -> List[List[float]]:
    n = len(A)
    LU, piv = lu_factor(A)
    cols = []
    for j in range(n):
        e = [0.0] * n
        e[j] = 1.0
        cols.append(lu_solve(LU, piv, e))
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def hessenberg_reduce(A: List[List[float]]) -> List[List[float]]:
    """Householder reduction to upper Hessenberg form."""
    n = len(A)
    H = [row[:] for row in A]
    for k in range(n - 2):
        norm_sq = sum(H[i][k] * H[i][k] for i in range(k + 1, n))
        if norm_sq < 1e-30:
            continue
        norm = math.sqrt(norm_sq)
        alpha = -math.copysign(norm, H[k + 1][k])
        v = [H[k + 1 + i][k] for i in range(n - k - 1)]
        v[0] -= alpha
        beta = sum(x * x for x in v)
        if beta < 1e-30:
            continue
        for j in range(k, n):
            dot = sum(v[i] * H[k + 1 + i][j] for i in range(n - k - 1))
            fac = 2.0 * dot / beta
            for i in range(n - k - 1):
                H[k + 1 + i][j] -= fac * v[i]
        for i in range(n):
            dot = sum(H[i][k + 1 + j] * v[j] for j in range(n - k - 1))
            fac = 2.0 * dot / beta
            for j in range(n - k - 1):
                H[i][k + 1 + j] -= fac * v[j]
    return H


def qr_eigenvalues_real(A: List[List[float]], max_iter: int = 1200) -> List[float]:
    """Shifted QR algorithm on upper Hessenberg form for real eigenvalues."""
    n = len(A)
    if n == 1:
        return [A[0][0]]
    H = hessenberg_reduce(A)
    eigs: List[float] = []
    m = n
    it = 0
    while m > 0 and it < max_iter:
        it += 1
        if m == 1:
            eigs.append(H[0][0])
            break
        if abs(H[m - 1][m - 2]) <= 1e-13 * (abs(H[m - 2][m - 2]) + abs(H[m - 1][m - 1]) + 1e-15):
            eigs.append(H[m - 1][m - 1])
            m -= 1
            continue
        if m == 2 or abs(H[m - 2][m - 3]) <= 1e-13 * (abs(H[m - 3][m - 3]) + abs(H[m - 2][m - 2]) + 1e-15):
            a, b = H[m - 2][m - 2], H[m - 2][m - 1]
            c, d = H[m - 1][m - 2], H[m - 1][m - 1]
            tr = a + d
            det = a * d - b * c
            disc = max(0.0, tr * tr - 4.0 * det)
            s = math.sqrt(disc)
            eigs.append(0.5 * (tr + s))
            eigs.append(0.5 * (tr - s))
            m -= 2
            continue
        a, b = H[m - 2][m - 2], H[m - 2][m - 1]
        c, d = H[m - 1][m - 2], H[m - 1][m - 1]
        tr = a + d
        det = a * d - b * c
        disc = tr * tr - 4.0 * det
        if disc >= 0.0:
            s = math.sqrt(disc)
            l1, l2 = 0.5 * (tr + s), 0.5 * (tr - s)
            mu = l1 if abs(l1 - d) < abs(l2 - d) else l2
        else:
            mu = d
        for i in range(m):
            H[i][i] -= mu
        cs: List[float] = []
        sn: List[float] = []
        for i in range(m - 1):
            x, y = H[i][i], H[i + 1][i]
            r = math.hypot(x, y)
            c_g, s_g = (1.0, 0.0) if r < 1e-30 else (x / r, y / r)
            cs.append(c_g)
            sn.append(s_g)
            for j in range(i, m):
                t1 = c_g * H[i][j] + s_g * H[i + 1][j]
                t2 = -s_g * H[i][j] + c_g * H[i + 1][j]
                H[i][j] = t1
                H[i + 1][j] = t2
        for i in range(m - 1):
            c_g, s_g = cs[i], sn[i]
            for r_idx in range(min(i + 2, m)):
                t1 = c_g * H[r_idx][i] + s_g * H[r_idx][i + 1]
                t2 = -s_g * H[r_idx][i] + c_g * H[r_idx][i + 1]
                H[r_idx][i] = t1
                H[r_idx][i + 1] = t2
        for i in range(m):
            H[i][i] += mu
    return sorted(eigs)


def eigenvector_real(A: List[List[float]], lam: float) -> List[float]:
    """Inverse iteration to compute unit eigenvector for real eigenvalue lam."""
    n = len(A)
    eps = 1e-11 * (1.0 + abs(lam))
    M = [row[:] for row in A]
    for i in range(n):
        M[i][i] -= (lam + eps)
    LU, piv = lu_factor(M)
    v = [1.0 / math.sqrt(n)] * n
    for _ in range(3):
        v = lu_solve(LU, piv, v)
        norm = math.sqrt(sum(x * x for x in v))
        v = [x / norm for x in v]
    return v


# ---------------------------------------------------------------------------
# Stage 1: Exact n=1 No-Business-Cycle Model (Table IV & Footnote 8)
# ---------------------------------------------------------------------------

def solve_n1_given_cxu(
    C: float, xu: float, alpha: float, sigma_f: float, eta: float,
    r_real: float = 0.015, static_only: bool = False
) -> Dict[str, float]:
    """Closed-form n=1 dynamic (or static) capital structure model."""
    r_n = r_real + PI - SIGMA_P ** 2 - SIGMA_P1 * eta
    theta_x = THETA_F_BAR + PI + SIGMA_FM_BAR * SIGMA_P1
    sigma_xm = SIGMA_FM_BAR + SIGMA_P1
    sigma_x = math.sqrt(sigma_xm ** 2 + SIGMA_P2 ** 2 + sigma_f ** 2)
    theta_x_q = theta_x - sigma_xm * (eta + SIGMA_P1) - SIGMA_P2 ** 2
    v = 1.0 / (r_n - theta_x_q)
    b = 1.0 / r_n

    a_q = 0.5 * sigma_x ** 2
    b_q = theta_x_q - a_q
    disc = math.sqrt(b_q ** 2 + 4.0 * a_q * r_n)
    beta1 = (-b_q - disc) / (2.0 * a_q)
    beta2 = (-b_q + disc) / (2.0 * a_q)

    def eval_xd(xd: float) -> Tuple[float, float, float]:
        pD = AFTER_TAX_DEBT * C * b
        pE1 = AFTER_TAX_EQ * v
        pE0 = -AFTER_TAX_EQ * C * b
        if static_only:
            w1d = (alpha * v * xd - pD) / (xd ** beta1)
            D0 = w1d + pD
            w1e = -(pE1 * xd + pE0) / (xd ** beta1)
            E0 = w1e + pE1 + pE0
            Ep_xd = w1e * beta1 * (xd ** (beta1 - 1.0)) + pE1
            return D0, E0, Ep_xd
        k_ratio = -(xu ** beta1 - 1.0) / (xu ** beta2 - 1.0)
        w1d = (alpha * v * xd - pD) / (xd ** beta1 + k_ratio * xd ** beta2)
        w2d = k_ratio * w1d
        D0 = w1d + w2d + pD
        a11, a12 = xd ** beta1, xd ** beta2
        rhs1 = -(pE1 * xd + pE0)
        a21, a22 = xu ** beta1 - xu, xu ** beta2 - xu
        rhs2 = (xu * (1.0 - Q_ISS) - 1.0) * D0 - pE0 * (1.0 - xu)
        det = a11 * a22 - a12 * a21
        w1e = (rhs1 * a22 - rhs2 * a12) / det
        w2e = (a11 * rhs2 - a21 * rhs1) / det
        E0 = w1e + w2e + pE1 + pE0
        Ep_xd = w1e * beta1 * (xd ** (beta1 - 1.0)) + w2e * beta2 * (xd ** (beta2 - 1.0)) + pE1
        return D0, E0, Ep_xd

    lo, hi = 1e-4, 0.999
    for _ in range(75):
        mid = 0.5 * (lo + hi)
        if eval_xd(mid)[2] < 0.0:
            lo = mid
        else:
            hi = mid
    xd = 0.5 * (lo + hi)
    D0, E0, sp_res = eval_xd(xd)
    EU = (1.0 - Q_ISS) * D0 + E0
    return {
        "C": C, "xu": xu, "xd": xd, "D0": D0, "E0": E0, "EU": EU,
        "sp_res": sp_res, "v": v, "r_n": r_n, "theta_x": theta_x,
        "theta_x_q": theta_x_q, "sigma_x": sigma_x, "sigma_xm": sigma_xm,
        "rec_rate": alpha * v * xd / D0,
        "lev": D0 / (D0 + E0),
        "ic": 1.0 / C,
        "ntb": EU / (AFTER_TAX_EQ * v) - 1.0,
        "eq_sr": (sigma_xm * eta + SIGMA_P2 * SIGMA_P2) / sigma_x,
    }


def optimize_n1(
    alpha: float, sigma_f: float, eta: float, static_only: bool = False
) -> Dict[str, float]:
    def obj(C: float, xu: float) -> float:
        if C <= 0.01 or (not static_only and (xu <= 1.05 or xu > 15.0)):
            return -1e9
        return solve_n1_given_cxu(C, xu, alpha, sigma_f, eta, static_only=static_only)["EU"]

    best_val, best_pt = -1e9, (0.5, 2.0)
    u_grid = [2.0] if static_only else [1.3, 1.6, 2.0, 2.5, 3.2]
    for ci in range(1, 28):
        C = 0.1 * ci
        for xu in u_grid:
            val = obj(C, xu)
            if val > best_val:
                best_val, best_pt = val, (C, xu)
    C, xu = best_pt
    sc, su = 0.1, 0.15
    dirs = [(1, 0), (-1, 0)] if static_only else [
        (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)
    ]
    for _ in range(28):
        improved = False
        for dc, du in dirs:
            val = obj(C + dc * sc, xu + du * su)
            if val > best_val + 1e-12:
                best_val = val
                C += dc * sc
                xu += du * su
                improved = True
        if not improved:
            sc *= 0.5
            su *= 0.5
    return solve_n1_given_cxu(C, xu, alpha, sigma_f, eta, static_only=static_only)


def solve_1d_reset_pde(
    xd: float, xu: float, mu: float, sigma: float, r_disc: float,
    coupon_flow: float, rec_at_def: float, term_val: float,
    T: float = 10.0, ny: int = 80, nt: int = 120
) -> float:
    """Implicit Euler 1D PDE on y = ln(X/xd) in [0, ln(xu/xd)] with reset u(y_u) = u(y_0)."""
    y_max = math.log(xu / xd)
    y0 = math.log(1.0 / xd)
    dy = y_max / ny
    dt = T / nt
    f0 = y0 / dy
    j0 = int(f0)
    w0 = f0 - j0

    a = -dt * (0.5 * sigma ** 2 / dy ** 2 - mu / (2.0 * dy))
    b = 1.0 + dt * (sigma ** 2 / dy ** 2 + r_disc)
    c = -dt * (0.5 * sigma ** 2 / dy ** 2 + mu / (2.0 * dy))

    def solve_tri(rhs: List[float]) -> List[float]:
        m = len(rhs)
        cp = [0.0] * m
        dp = [0.0] * m
        cp[0] = c / b
        dp[0] = rhs[0] / b
        for i in range(1, m):
            denom = b - a * cp[i - 1]
            cp[i] = c / denom
            dp[i] = (rhs[i] - a * dp[i - 1]) / denom
        x = [0.0] * m
        x[m - 1] = dp[m - 1]
        for i in range(m - 2, -1, -1):
            x[i] = dp[i] - cp[i] * x[i + 1]
        return x

    m = ny - 1
    rhs_hom = [0.0] * m
    rhs_hom[-1] = -c
    u_hom = solve_tri(rhs_hom)
    hom_y0 = (1.0 - w0) * (0.0 if j0 == 0 else u_hom[j0 - 1]) + w0 * u_hom[j0]

    u = [term_val] * (ny + 1)
    u[0] = rec_at_def
    for _ in range(nt):
        rhs = [u[i] + dt * coupon_flow for i in range(1, ny)]
        rhs[0] -= a * rec_at_def
        u_part = solve_tri(rhs)
        part_y0 = (1.0 - w0) * (rec_at_def if j0 == 0 else u_part[j0 - 1]) + w0 * u_part[j0]
        u_ny = part_y0 / (1.0 - hom_y0)
        u[0] = rec_at_def
        for i in range(1, ny):
            u[i] = u_part[i - 1] + u_ny * u_hom[i - 1]
        u[ny] = u_ny
    return (1.0 - w0) * u[j0] + w0 * u[j0 + 1]


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black_cox_10yr_spread_bps(
    xd: float, mu_q: float, sigma: float, r_n: float, rec_rate: float,
    T: float = 10.0, n_steps: int = 300
) -> float:
    """Exact Black-Cox 10-yr par coupon credit spread (bps) for fixed default barrier xd (no reset)."""
    b_over_s = -math.log(xd) / sigma
    m_over_s = mu_q / sigma
    dt = T / n_steps

    def fp(t: float) -> float:
        if t <= 0.0:
            return 0.0
        sT = math.sqrt(t)
        d1 = (-b_over_s - m_over_s * t) / sT
        d2 = (-b_over_s + m_over_s * t) / sT
        return norm_cdf(d1) + math.exp(-2.0 * m_over_s * b_over_s) * norm_cdf(d2)

    ann = 0.0
    def_pv = 0.0
    prev_F = 0.0
    for i in range(1, n_steps + 1):
        t = i * dt
        tm = (i - 0.5) * dt
        cur_F = fp(t)
        dF = cur_F - prev_F
        ann += math.exp(-r_n * tm) * (1.0 - 0.5 * (cur_F + prev_F)) * dt
        def_pv += math.exp(-r_n * tm) * dF
        prev_F = cur_F
    p0 = math.exp(-r_n * T) * (1.0 - prev_F) + rec_rate * def_pv
    c_par = (1.0 - p0) / ann
    return (c_par - r_n) * 1e4


def run_stage1_table4() -> List[Dict[str, float]]:
    """Replicate Table IV (no business cycle risks) and footnote 8 (static)."""
    rows = []
    for eta in (0.15, 0.30, 0.50):
        alpha, sigma_f = 0.46, 0.175
        for _ in range(16):
            res = optimize_n1(alpha, sigma_f, eta)
            alpha *= (0.414 / res["rec_rate"]) ** 0.75
            mu_p = res["theta_x"] - 0.5 * res["sigma_x"] ** 2
            pd10 = 1.0 - solve_1d_reset_pde(res["xd"], res["xu"], mu_p, res["sigma_x"], 0.0, 0.0, 0.0, 1.0)
            sigma_f *= (0.049 / max(pd10, 1e-6)) ** 0.12
        res = optimize_n1(alpha, sigma_f, eta)
        mu_p = res["theta_x"] - 0.5 * res["sigma_x"] ** 2
        mu_q = res["theta_x_q"] - 0.5 * res["sigma_x"] ** 2
        pd10 = 1.0 - solve_1d_reset_pde(res["xd"], res["xu"], mu_p, res["sigma_x"], 0.0, 0.0, 0.0, 1.0)
        p0 = solve_1d_reset_pde(res["xd"], res["xu"], mu_q, res["sigma_x"], res["r_n"], 0.0, res["rec_rate"], 1.0)
        p1 = solve_1d_reset_pde(res["xd"], res["xu"], mu_q, res["sigma_x"], res["r_n"], 1.0, res["rec_rate"], 1.0)
        cs10_reset_bps = ((1.0 - p0) / (p1 - p0) - res["r_n"]) * 1e4
        cs10_no_reset_bps = black_cox_10yr_spread_bps(res["xd"], mu_q, res["sigma_x"], res["r_n"], res["rec_rate"])
        res["eta"] = eta
        res["alpha"] = alpha
        res["sigma_f"] = sigma_f
        res["pd10"] = pd10
        res["cs10_reset_bps"] = cs10_reset_bps
        res["cs10_bps"] = cs10_no_reset_bps
        rows.append(res)
    return rows


# ---------------------------------------------------------------------------
# Stage 2: 9-State Markov Chain & Recursive-Preference SDF (Table I, Fig. 3)
# ---------------------------------------------------------------------------

def _mat_exp_3(L: List[List[float]], dt: float, n_terms: int = 20) -> List[List[float]]:
    """3x3 matrix exponential exp(L * dt) via Taylor series."""
    res = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    term = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for k in range(1, n_terms + 1):
        nxt = [[sum(term[i][m] * L[m][j] for m in range(3)) * dt / k for j in range(3)] for i in range(3)]
        for i in range(3):
            for j in range(3):
                res[i][j] += nxt[i][j]
        term = nxt
    return res


def build_jlt_quarterly_lambda(
    kx_ct: float, kv_ct: float, p_tail_x: float = 0.1325, p_tail_v: float = 0.1325,
    delta_yr: float = 0.25
) -> List[List[float]]:
    """
    Construct a full 9x9 continuous-time generator Lambda via Appendix C's
    two-step procedure: build a quarterly (delta=0.25 yr) discrete-time Markov
    transition matrix P(delta) = P_x(delta) (x) P_v(delta) matching Bansal &
    Yaron (2004) persistence rates (kx_ct, kv_ct) and Chen (2010) state-5
    occupancy (pi_5 = 0.54), then apply the Jarrow-Lando-Turnbull (1997)
    generator conversion Lambda = (P - I) / delta_yr. All 81 transitions are
    strictly positive (including simultaneous growth and volatility jumps).

    Note: Naive unadjusted Tauchen-Hussey (1991) quadrature at delta=0.25 yr
    with BY's high persistence (kappa_v=0.987) suffers severe off-diagonal
    underflow (Floden 2008), and Chen's exact Internet Appendix generator table
    is not printed in the journal article.
    """
    def gen3(kappa: float, pt: float) -> List[List[float]]:
        p0 = 1.0 - 2.0 * pt
        l_in = kappa
        l_out = (pt / p0) * kappa
        return [
            [-l_in, l_in, 0.0],
            [l_out, -2.0 * l_out, l_out],
            [0.0, l_in, -l_in],
        ]

    Px = _mat_exp_3(gen3(kx_ct, p_tail_x), delta_yr)
    Pv = _mat_exp_3(gen3(kv_ct, p_tail_v), delta_yr)
    P = [[0.0] * 9 for _ in range(9)]
    for xi in range(3):
        for vi in range(3):
            i = xi * 3 + vi
            for xj in range(3):
                for vj in range(3):
                    P[i][xj * 3 + vj] = Px[xi][xj] * Pv[vi][vj]

    Lam = [[0.0] * 9 for _ in range(9)]
    for i in range(9):
        off = 0.0
        for j in range(9):
            if i != j:
                Lam[i][j] = P[i][j] / delta_yr
                off += Lam[i][j]
        Lam[i][i] = -off
    return Lam


def stationary_dist(Lam: List[List[float]]) -> List[float]:
    n = len(Lam)
    A = [[Lam[j][i] for j in range(n)] for i in range(n)]
    A[-1] = [1.0] * n
    b = [0.0] * n
    b[-1] = 1.0
    return solve_linear(A, b)


def solve_sdf(Lam: List[List[float]]) -> Dict[str, object]:
    """Solve Eq. (A4) for h(i) and compute Proposition 1 SDF quantities (A6)-(A8)."""
    n = len(Lam)
    c_p = RHO / (1.0 - DELTA_PREF)
    y = [1.2] * n
    max_res = 1.0
    for _ in range(60):
        F = [0.0] * n
        J = [[0.0] * n for _ in range(n)]
        for i in range(n):
            sm, tm = STATES_AI[i]
            t_pow = c_p * math.exp((DELTA_PREF - 1.0) * y[i])
            val = t_pow + tm - 0.5 * GAMMA * sm * sm - c_p
            dii = (DELTA_PREF - 1.0) * t_pow
            for j in range(n):
                if j != i:
                    e_ij = math.exp((1.0 - GAMMA) * (y[j] - y[i]))
                    val += (Lam[i][j] / (1.0 - GAMMA)) * (e_ij - 1.0)
                    dii -= Lam[i][j] * e_ij
                    J[i][j] = Lam[i][j] * e_ij
            F[i] = val
            J[i][i] = dii
        max_res = max(abs(x) for x in F)
        if max_res < 1e-13:
            break
        dy = solve_linear(J, [-x for x in F])
        step = min(1.0, 1.0 / max(1e-12, max(abs(x) for x in dy)))
        for i in range(n):
            y[i] += step * dy[i]

    h = [math.exp(yi) for yi in y]
    c_pref = RHO * (1.0 - GAMMA) / (1.0 - DELTA_PREF)
    kappa = [[(DELTA_PREF - GAMMA) * (y[j] - y[i]) for j in range(n)] for i in range(n)]
    r_real = [0.0] * n
    eta = [0.0] * n
    Lam_q = [[0.0] * n for _ in range(n)]
    for i in range(n):
        sm, tm = STATES_AI[i]
        eta[i] = GAMMA * sm
        term1 = -c_pref * (((DELTA_PREF - GAMMA) / (1.0 - GAMMA)) * math.exp((DELTA_PREF - 1.0) * y[i]) - 1.0)
        term2 = GAMMA * tm - 0.5 * GAMMA * (1.0 + GAMMA) * sm * sm
        term3 = -sum(Lam[i][j] * (math.exp(kappa[i][j]) - 1.0) for j in range(n) if j != i)
        r_real[i] = term1 + term2 + term3
        off = 0.0
        for j in range(n):
            if j != i:
                Lam_q[i][j] = Lam[i][j] * math.exp(kappa[i][j])
                off += Lam_q[i][j]
        Lam_q[i][i] = -off

    pi = stationary_dist(Lam)
    # Table I levered dividend claim moments
    bar_tm = sum(pi[i] * STATES_AI[i][1] for i in range(n))
    theta_d = [bar_tm + PHI_D * (STATES_AI[i][1] - bar_tm) for i in range(n)]
    sigma_d = [SIGMA_D * STATES_AI[i][0] for i in range(n)]
    theta_d_q = [theta_d[i] - sigma_d[i] * eta[i] for i in range(n)]
    A_pd = [[-Lam_q[i][j] for j in range(n)] for i in range(n)]
    for i in range(n):
        A_pd[i][i] += r_real[i] - theta_d_q[i]
    pd = solve_linear(A_pd, [1.0] * n)

    er_ex = []
    var_r = []
    for i in range(n):
        rp_bm = sigma_d[i] * eta[i]
        rp_jmp = sum(Lam[i][j] * (1.0 - math.exp(kappa[i][j])) * (pd[j] / pd[i] - 1.0) for j in range(n) if j != i)
        er_ex.append(rp_bm + rp_jmp)
        vr = sigma_d[i] ** 2 + sum(Lam[i][j] * (pd[j] / pd[i] - 1.0) ** 2 for j in range(n) if j != i)
        var_r.append(vr)

    E_rf = sum(pi[i] * r_real[i] for i in range(n))
    sd_rf = math.sqrt(sum(pi[i] * (r_real[i] - E_rf) ** 2 for i in range(n)))
    E_ep = sum(pi[i] * er_ex[i] for i in range(n))
    sd_rm = math.sqrt(sum(pi[i] * var_r[i] for i in range(n)))
    E_pd = sum(pi[i] * pd[i] for i in range(n))
    lpd = [math.log(x) for x in pd]
    m_lpd = sum(pi[i] * lpd[i] for i in range(n))
    sd_lpd = math.sqrt(sum(pi[i] * (lpd[i] - m_lpd) ** 2 for i in range(n)))

    return {
        "h": h, "r_real": r_real, "eta": eta, "kappa": kappa,
        "Lam": Lam, "Lam_q": Lam_q, "pi": pi, "a4_res": max_res,
        "table1": {
            "E_ep": E_ep * 100.0, "E_rf": E_rf * 100.0, "sd_rm": sd_rm * 100.0,
            "sd_rf": sd_rf * 100.0, "SR": E_ep / sd_rm, "E_pd": E_pd,
            "sd_lpd": sd_lpd, "pi5": pi[4], "jrp59": math.exp(kappa[4][8]),
        },
    }


# ---------------------------------------------------------------------------
# Stage 3: Full N-State Jobert-Rogers (2006) Solver (Tables V & VI)
# ---------------------------------------------------------------------------

class RegimeCapitalStructure:
    """N-state Markov-modulated dynamic capital structure model (Proposition 2)."""

    def __init__(
        self, sdf: Dict[str, object], sigma_f: float = SIGMA_F_BENCH,
        a_f: float = A_F, b_f: float = B_F, sigma_fm_bar: float = SIGMA_FM_BAR,
        constant_alpha: bool = False
    ) -> None:
        self.Lam: List[List[float]] = sdf["Lam"]  # type: ignore[assignment]
        self.Lam_q: List[List[float]] = sdf["Lam_q"]  # type: ignore[assignment]
        self.pi: List[float] = sdf["pi"]  # type: ignore[assignment]
        self.r_real: List[float] = sdf["r_real"]  # type: ignore[assignment]
        self.eta: List[float] = sdf["eta"]  # type: ignore[assignment]
        self.kappa: List[List[float]] = sdf["kappa"]  # type: ignore[assignment]
        self.n = len(self.r_real)

        bar_tm = sum(self.pi[i] * STATES_AI[i][1] for i in range(self.n))
        bar_sm = sum(self.pi[i] * STATES_AI[i][0] for i in range(self.n))

        self.r_n = [self.r_real[i] + PI - SIGMA_P ** 2 - SIGMA_P1 * self.eta[i] for i in range(self.n)]
        self.theta_f = [a_f * (STATES_AI[i][1] - bar_tm) + THETA_F_BAR for i in range(self.n)]
        self.sigma_fm = [b_f * (STATES_AI[i][0] - bar_sm) + sigma_fm_bar for i in range(self.n)]
        self.theta_x = [self.theta_f[i] + PI + self.sigma_fm[i] * SIGMA_P1 for i in range(self.n)]
        if b_f == 0.0 and sigma_fm_bar == 0.0:
            # Table VI Panel A: shut down systematic Brownian risk sigma_{X,m}(s_t) = 0
            self.sigma_xm = [0.0] * self.n
            self.theta_x = [self.theta_f[i] + PI for i in range(self.n)]
            self.theta_x_q = [self.theta_x[i] - SIGMA_P2 ** 2 for i in range(self.n)]
        else:
            self.sigma_xm = [self.sigma_fm[i] + SIGMA_P1 for i in range(self.n)]
            self.theta_x_q = [
                self.theta_x[i] - self.sigma_xm[i] * (self.eta[i] + SIGMA_P1) - SIGMA_P2 ** 2
                for i in range(self.n)
            ]
        self.sigma_x = [math.sqrt(self.sigma_xm[i] ** 2 + SIGMA_P2 ** 2 + sigma_f ** 2) for i in range(self.n)]

        alphas = [alpha_recovery(STATES_AI[i][0], STATES_AI[i][1]) for i in range(self.n)]
        if constant_alpha:
            mean_a = sum(self.pi[i] * alphas[i] for i in range(self.n))
            self.alpha = [mean_a] * self.n
        else:
            self.alpha = alphas

        # Eqs. (19) & (21): unlevered P/E v and default-free consol b
        A_v = [[-self.Lam_q[i][j] for j in range(self.n)] for i in range(self.n)]
        A_b = [[-self.Lam_q[i][j] for j in range(self.n)] for i in range(self.n)]
        for i in range(self.n):
            A_v[i][i] += self.r_n[i] - self.theta_x_q[i]
            A_b[i][i] += self.r_n[i]
        self.v = solve_linear(A_v, [1.0] * self.n)
        self.b = solve_linear(A_b, [1.0] * self.n)
        self._eig_cache: Dict[Tuple[int, ...], Tuple[List[float], List[List[float]], List[List[float]], List[List[float]]]] = {}

    def get_eigensystem(self, idx_tuple: Tuple[int, ...]):
        if idx_tuple in self._eig_cache:
            return self._eig_cache[idx_tuple]
        m = len(idx_tuple)
        M = [[0.0] * (2 * m) for _ in range(2 * m)]
        for a, i in enumerate(idx_tuple):
            M[a][m + a] = 1.0
            s2 = self.sigma_x[i] ** 2
            for b_i, j in enumerate(idx_tuple):
                val = self.Lam_q[i][j] - (self.r_n[i] if i == j else 0.0)
                M[m + a][b_i] = -2.0 * val / s2
            M[m + a][m + a] = -(2.0 * self.theta_x_q[i] / s2 - 1.0)
        betas = qr_eigenvalues_real(M)
        gs: List[List[float]] = []
        for lam in betas:
            vec = eigenvector_real(M, lam)
            g = vec[:m]
            norm = math.sqrt(sum(x * x for x in g))
            gs.append([x / norm for x in g])
        Av = [[-self.Lam_q[i][j] for j in idx_tuple] for i in idx_tuple]
        Ab = [[-self.Lam_q[i][j] for j in idx_tuple] for i in idx_tuple]
        for a, i in enumerate(idx_tuple):
            Av[a][a] += self.r_n[i] - self.theta_x_q[i]
            Ab[a][a] += self.r_n[i]
        res = (betas, gs, mat_inv(Av), mat_inv(Ab))
        self._eig_cache[idx_tuple] = res
        return res

    def solve_boundary_system(self, xD: List[float], xU: List[float]) -> Dict[str, object]:
        """Solve the 2n^2 x 2n^2 boundary system (Eqs. A28-A31, A38-A39) once for all 3+n RHS channels."""
        n = self.n
        d_ord = sorted(range(n), key=lambda i: xD[i])
        u_ord = sorted(range(n), key=lambda i: xU[i])
        xD_s = [xD[i] for i in d_ord]
        xU_s = [xU[i] for i in u_ord]

        regions = []
        col_offsets = []
        total_cols = 0
        for r in range(2 * n - 1):
            if r < n - 1:
                xL, xR = xD_s[r], xD_s[r + 1]
                alive = tuple(d_ord[:r + 1])
                dead = tuple(d_ord[r + 1:])
                rtype = "D"
            elif r == n - 1:
                xL, xR = xD_s[n - 1], xU_s[0]
                alive = tuple(range(n))
                dead = ()
                rtype = "M"
            else:
                k = r - (n - 1)
                xL, xR = xU_s[k - 1], xU_s[k]
                alive = tuple(u_ord[k:])
                dead = tuple(u_ord[:k])
                rtype = "U"
            betas, gs, inv_Av, inv_Ab = self.get_eigensystem(alive)
            x_ref = [xL if b < 0.0 else xR for b in betas]
            col_offsets.append(total_cols)
            total_cols += 2 * len(alive)
            regions.append({
                "xL": xL, "xR": xR, "alive": alive, "dead": dead, "rtype": rtype,
                "betas": betas, "gs": gs, "inv_Av": inv_Av, "inv_Ab": inv_Ab,
                "x_ref": x_ref, "pos": {st: idx for idx, st in enumerate(alive)},
            })

        n_rhs = 3 + n
        part_xi = [[[0.0] * len(reg["alive"]) for _ in range(n_rhs)] for reg in regions]
        part_ze = [[[0.0] * len(reg["alive"]) for _ in range(n_rhs)] for reg in regions]

        def mv(M: List[List[float]], vec: List[float]) -> List[float]:
            return [sum(M[a][b] * vec[b] for b in range(len(vec))) for a in range(len(M))]

        for r, reg in enumerate(regions):
            alive, dead, rtype = reg["alive"], reg["dead"], reg["rtype"]
            m = len(alive)
            inv_Av, inv_Ab = reg["inv_Av"], reg["inv_Ab"]
            ones_m = [1.0] * m
            if rtype == "D":
                rhs_xi = [sum(self.Lam_q[i][j] * self.alpha[j] * self.v[j] for j in dead) for i in alive]
                part_xi[r][0] = mv(inv_Av, rhs_xi)
            part_ze[r][0] = [AFTER_TAX_DEBT * x for x in mv(inv_Ab, ones_m)]
            if rtype == "U":
                rhs_ze = [sum(self.Lam_q[i][j] for j in dead) for i in alive]
                part_ze[r][1] = mv(inv_Ab, rhs_ze)
            part_xi[r][2] = [AFTER_TAX_EQ * x for x in mv(inv_Av, ones_m)]
            part_ze[r][2] = [-AFTER_TAX_EQ * x for x in mv(inv_Ab, ones_m)]
            if rtype == "U":
                for st_m in dead:
                    rhs_xi = [self.Lam_q[i][st_m] for i in alive]
                    part_xi[r][3 + st_m] = mv(inv_Av, rhs_xi)

        N = total_cols
        A = [[0.0] * N for _ in range(N)]
        B = [[0.0] * N for _ in range(n_rhs)]
        row = 0

        def add_hom(row_idx: int, reg_idx: int, st: int, X: float, sign: float, deriv: bool) -> None:
            reg = regions[reg_idx]
            p = reg["pos"][st]
            c0 = col_offsets[reg_idx]
            betas, gs, x_ref = reg["betas"], reg["gs"], reg["x_ref"]
            for j in range(len(betas)):
                val = gs[j][p] * ((X / x_ref[j]) ** betas[j])
                if deriv:
                    val *= betas[j]
                A[row_idx][c0 + j] += sign * val

        # Default boundaries (A28, A38)
        for k in range(n):
            st = d_ord[k]
            X = xD_s[k]
            p = regions[k]["pos"][st]
            add_hom(row, k, st, X, 1.0, False)
            for ch in range(n_rhs):
                target = (self.alpha[st] * self.v[st] * X) if ch == 0 else 0.0
                B[ch][row] = target - (part_xi[k][ch][p] * X + part_ze[k][ch][p])
            row += 1

        # Restructuring boundaries (A29, A39)
        for k in range(n):
            st = u_ord[k]
            X = xU_s[k]
            r_idx = (n - 1) + k
            p = regions[r_idx]["pos"][st]
            add_hom(row, r_idx, st, X, 1.0, False)
            for ch in range(n_rhs):
                target = 1.0 if ch == 1 else (X if ch == 3 + st else 0.0)
                B[ch][row] = target - (part_xi[r_idx][ch][p] * X + part_ze[r_idx][ch][p])
            row += 1

        # C^1 pasting across default boundaries (A30)
        for k in range(n - 1):
            X = xD_s[k + 1]
            for st in regions[k]["alive"]:
                pL, pR = regions[k]["pos"][st], regions[k + 1]["pos"][st]
                add_hom(row, k, st, X, 1.0, False)
                add_hom(row, k + 1, st, X, -1.0, False)
                for ch in range(n_rhs):
                    B[ch][row] = (part_xi[k + 1][ch][pR] - part_xi[k][ch][pL]) * X + (part_ze[k + 1][ch][pR] - part_ze[k][ch][pL])
                row += 1
                add_hom(row, k, st, X, 1.0, True)
                add_hom(row, k + 1, st, X, -1.0, True)
                for ch in range(n_rhs):
                    B[ch][row] = (part_xi[k + 1][ch][pR] - part_xi[k][ch][pL]) * X
                row += 1

        # C^1 pasting across restructuring boundaries (A31)
        for k in range(n - 1):
            X = xU_s[k]
            rL, rR = (n - 1) + k, n + k
            for st in regions[rR]["alive"]:
                pL, pR = regions[rL]["pos"][st], regions[rR]["pos"][st]
                add_hom(row, rL, st, X, 1.0, False)
                add_hom(row, rR, st, X, -1.0, False)
                for ch in range(n_rhs):
                    B[ch][row] = (part_xi[rR][ch][pR] - part_xi[rL][ch][pL]) * X + (part_ze[rR][ch][pR] - part_ze[rL][ch][pL])
                row += 1
                add_hom(row, rL, st, X, 1.0, True)
                add_hom(row, rR, st, X, -1.0, True)
                for ch in range(n_rhs):
                    B[ch][row] = (part_xi[rR][ch][pR] - part_xi[rL][ch][pL]) * X
                row += 1

        LU, piv = lu_factor(A)
        W = [lu_solve(LU, piv, B[ch]) for ch in range(n_rhs)]

        def eval_ch(ch: int, reg_idx: int, st: int, X: float, deriv: bool = False) -> float:
            reg = regions[reg_idx]
            p = reg["pos"][st]
            c0 = col_offsets[reg_idx]
            betas, gs, x_ref = reg["betas"], reg["gs"], reg["x_ref"]
            w_ch = W[ch]
            if not deriv:
                s = part_xi[reg_idx][ch][p] * X + part_ze[reg_idx][ch][p]
                for j in range(len(betas)):
                    s += w_ch[c0 + j] * gs[j][p] * ((X / x_ref[j]) ** betas[j])
                return s
            s = part_xi[reg_idx][ch][p]
            for j in range(len(betas)):
                s += w_ch[c0 + j] * gs[j][p] * (betas[j] / X) * ((X / x_ref[j]) ** betas[j])
            return s

        return {"d_ord": d_ord, "u_ord": u_ord, "xD_s": xD_s, "xU_s": xU_s, "eval_ch": eval_ch, "reg_mid": n - 1}

    def eval_given_boundary_sol(self, sol: Dict[str, object], C_vec: List[float], xD: List[float]):
        """Fast O(n^3) evaluation of D0, E0, EU, equity Sharpe ratios, and smooth-pasting residuals."""
        n = self.n
        ev = sol["eval_ch"]
        rm = sol["reg_mid"]
        d0 = [0.0] * n
        for s0 in range(n):
            xh = 1.0 / C_vec[s0]
            d0[s0] = ev(0, rm, s0, xh) / (1.0 - ev(1, rm, s0, xh))

        M_eu = [[0.0] * n for _ in range(n)]
        rhs_eu = [0.0] * n
        for s0 in range(n):
            xh = 1.0 / C_vec[s0]
            M_eu[s0][s0] = 1.0
            for m in range(n):
                M_eu[s0][m] -= C_vec[s0] * ev(3 + m, rm, s0, xh)
            rhs_eu[s0] = C_vec[s0] * ((1.0 - Q_ISS) * d0[s0] + ev(2, rm, s0, xh) - d0[s0] * ev(1, rm, s0, xh))
        eU_vec = solve_linear(M_eu, rhs_eu)
        D0_vec = [C_vec[s0] * d0[s0] for s0 in range(n)]
        E0_vec = [eU_vec[s0] - (1.0 - Q_ISS) * D0_vec[s0] for s0 in range(n)]

        # Smooth-pasting derivatives at xD[st] (evaluated at reference state d0_ref = d0[4] for s0=5, Eq. 24)
        sp = [0.0] * n
        d_ord: List[int] = sol["d_ord"]  # type: ignore[assignment]
        d_ref = d0[min(4, n - 1)]
        for k_pos, st in enumerate(d_ord):
            X = xD[st]
            deriv = ev(2, k_pos, st, X, True) - d_ref * ev(1, k_pos, st, X, True)
            for m in range(n):
                deriv += eU_vec[m] * ev(3 + m, k_pos, st, X, True)
            sp[st] = deriv

        # Equity instantaneous Sharpe ratio in each initial state s0:
        # Diffusion elasticity eps_E = X * E_X / E; jump exposure (E(xh, j; s0) / E(xh, s0; s0) - 1)
        eq_sr = [0.0] * n
        for s0 in range(n):
            xh = 1.0 / C_vec[s0]
            E_s0 = E0_vec[s0]
            if E_s0 <= 1e-8:
                continue
            # E_X(1, s0; s0) = dE_hat/dx_hat
            dE = ev(2, rm, s0, xh, True) - d0[s0] * ev(1, rm, s0, xh, True)
            for m in range(n):
                dE += eU_vec[m] * ev(3 + m, rm, s0, xh, True)
            elast = dE / E_s0  # since X0 = 1
            rp_bm = elast * (self.sigma_xm[s0] * (self.eta[s0] + SIGMA_P1) + SIGMA_P2 ** 2)
            var_bm = (elast * self.sigma_x[s0]) ** 2
            rp_jmp = 0.0
            var_jmp = 0.0
            for j in range(n):
                if j == s0 or self.Lam[s0][j] == 0.0:
                    continue
                Ej = C_vec[s0] * (ev(2, rm, j, xh) - d0[s0] * ev(1, rm, j, xh) + sum(eU_vec[m] * ev(3 + m, rm, j, xh) for m in range(n)))
                ret_j = Ej / E_s0 - 1.0
                rp_jmp += self.Lam[s0][j] * (1.0 - math.exp(self.kappa[s0][j])) * ret_j
                var_jmp += self.Lam[s0][j] * (ret_j ** 2)
            eq_sr[s0] = (rp_bm + rp_jmp) / math.sqrt(max(1e-12, var_bm + var_jmp))

        return D0_vec, E0_vec, eU_vec, d0, sp, eq_sr

    def solve_smooth_pasting(
        self, C_vec: List[float], xD_init: List[float], xU: List[float],
        max_iter: int = 12, diag_J: List[float] | None = None
    ) -> Tuple[List[float], Dict[str, object], List[float]]:
        """Solve smooth-pasting E_X(xD[k], k) = 0 via damped diagonal-secant / Newton updates."""
        n = self.n
        xD = xD_init[:]
        xU_min = min(xU)
        sol = self.solve_boundary_system(xD, xU)
        _, _, _, _, sp, _ = self.eval_given_boundary_sol(sol, C_vec, xD)
        if diag_J is None:
            diag_J = [0.0] * n
            for k in range(n):
                h_step = 0.005 * xD[k]
                xD_p = xD[:]
                xD_p[k] += h_step
                sol_p = self.solve_boundary_system(xD_p, xU)
                _, _, _, _, sp_p, _ = self.eval_given_boundary_sol(sol_p, C_vec, xD_p)
                diag_J[k] = (sp_p[k] - sp[k]) / h_step
        else:
            diag_J = diag_J[:]

        for _ in range(max_iter):
            if max(abs(x) for x in sp) < 1e-5:
                break
            xD_new = xD[:]
            for k in range(n):
                if abs(diag_J[k]) > 1e-6:
                    dx = -sp[k] / diag_J[k]
                    dx = max(-0.25 * xD[k], min(0.25 * xD[k], dx))
                    xD_new[k] = max(0.05, min(0.85 * min(1.0 / max(C_vec), xU_min), xD[k] + dx))
            sol_new = self.solve_boundary_system(xD_new, xU)
            _, _, _, _, sp_new, _ = self.eval_given_boundary_sol(sol_new, C_vec, xD_new)
            for k in range(n):
                dx = xD_new[k] - xD[k]
                if abs(dx) > 1e-7:
                    d_est = (sp_new[k] - sp[k]) / dx
                    if d_est > 0.1:
                        diag_J[k] = 0.5 * diag_J[k] + 0.5 * d_est
            xD, sol, sp = xD_new, sol_new, sp_new
        return xD, sol, diag_J

    def optimize_coupons(self, sol: Dict[str, object], C_vec: List[float], xD: List[float], xU: List[float]) -> List[float]:
        """Fast coordinate golden-section optimization of C(s0) for fixed (xD, xU)."""
        n = self.n
        c_lo = 1.0 / (0.98 * min(xU))
        c_hi = 1.0 / (1.03 * max(xD))
        C = [max(c_lo, min(c_hi, c)) for c in C_vec]
        phi = 0.5 * (math.sqrt(5.0) - 1.0)
        for _ in range(3):
            for s0 in range(n):
                a, b = c_lo, c_hi
                c1 = b - phi * (b - a)
                c2 = a + phi * (b - a)
                C[s0] = c1
                f1 = self.eval_given_boundary_sol(sol, C, xD)[2][s0]
                C[s0] = c2
                f2 = self.eval_given_boundary_sol(sol, C, xD)[2][s0]
                for _ in range(18):
                    if f1 < f2:
                        a = c1
                        c1, f1 = c2, f2
                        c2 = a + phi * (b - a)
                        C[s0] = c2
                        f2 = self.eval_given_boundary_sol(sol, C, xD)[2][s0]
                    else:
                        b = c2
                        c2, f2 = c1, f1
                        c1 = b - phi * (b - a)
                        C[s0] = c1
                        f1 = self.eval_given_boundary_sol(sol, C, xD)[2][s0]
                C[s0] = 0.5 * (a + b)
        return C

    def solve_optimal_policy(self) -> Dict[str, object]:
        """
        Solve Eq. (25) for optimal C*(1..9), xD*(1..9), xU*(1..9).
        Uses alternating optimization: (1) smooth-pasting for xD, (2) exact coupon
        optimization for C, (3) low-dimensional + per-state refinement for xU.
        """
        n = self.n
        # Initial guesses (normalized by C=1)
        xD = [0.22 + 0.025 * i for i in range(n)]
        # Restructuring boundaries in Figure 4D increase with vol and decrease with growth:
        # parameterized initially as u0 * (1 + u_g * (bar_tm - tm) + u_v * (sm - bar_sm))
        bar_tm = sum(self.pi[i] * STATES_AI[i][1] for i in range(n))
        bar_sm = sum(self.pi[i] * STATES_AI[i][0] for i in range(n))

        def make_xU(u0: float, u_g: float, u_v: float) -> List[float]:
            return [
                max(1.5, u0 * (1.0 + u_g * (bar_tm - STATES_AI[i][1]) + u_v * (STATES_AI[i][0] - bar_sm)))
                for i in range(n)
            ]

        C = [0.65, 0.55, 0.45, 0.50, 0.42, 0.36, 0.35, 0.30, 0.26]
        u0, u_g, u_v = 4.2, 6.0, 20.0
        xU = make_xU(u0, u_g, u_v)

        # Warm start xD and C
        diag_J = None
        for _ in range(3):
            xD, sol, diag_J = self.solve_smooth_pasting(C, xD, xU, max_iter=10, diag_J=diag_J)
            C = self.optimize_coupons(sol, C, xD, xU)

        # Optimize (u0, u_g, u_v) to maximize stationary-weighted EU(1, s0)
        def eval_u_params(p_u0: float, p_ug: float, p_uv: float, xD_cur: List[float], C_cur: List[float], dJ_cur: List[float]):
            xU_try = make_xU(p_u0, p_ug, p_uv)
            if min(xU_try) <= max(xD_cur) * 1.5:
                return -1e9, xD_cur, C_cur, None, dJ_cur
            xD_n, sol_n, dJ_n = self.solve_smooth_pasting(C_cur, xD_cur, xU_try, max_iter=6, diag_J=dJ_cur)
            C_n = self.optimize_coupons(sol_n, C_cur, xD_n, xU_try)
            _, _, eU_n, _, _, _ = self.eval_given_boundary_sol(sol_n, C_n, xD_n)
            obj = sum(self.pi[i] * eU_n[i] for i in range(n))
            return obj, xD_n, C_n, sol_n, dJ_n

        best_obj, xD, C, sol, diag_J = eval_u_params(u0, u_g, u_v, xD, C, diag_J)
        steps = [0.8, 4.0, 12.0]
        for _ in range(5):
            improved = False
            for idx, delta in enumerate(steps):
                for sgn in (1.0, -1.0):
                    cand = [u0, u_g, u_v]
                    cand[idx] += sgn * delta
                    if cand[0] < 2.2 or cand[0] > 9.0:
                        continue
                    obj, xD_t, C_t, sol_t, dJ_t = eval_u_params(cand[0], cand[1], cand[2], xD, C, diag_J)
                    if obj > best_obj + 1e-6:
                        best_obj = obj
                        u0, u_g, u_v = cand
                        xD, C, sol, diag_J = xD_t, C_t, sol_t, dJ_t
                        improved = True
            if not improved:
                steps = [s * 0.5 for s in steps]

        xU = make_xU(u0, u_g, u_v)
        # Free per-state coordinate refinement of all n restructuring boundaries X_U(1..n)
        # (removes the 3-parameter warm-start restriction per Eq. 25)
        for step_frac in (0.12, 0.05):
            for k in range(n):
                for sgn in (1.0, -1.0):
                    xU_try = xU[:]
                    xU_try[k] = max(max(xD) * 1.6, xU[k] * (1.0 + sgn * step_frac))
                    xD_t, sol_t, dJ_t = self.solve_smooth_pasting(C, xD, xU_try, max_iter=5, diag_J=diag_J)
                    C_t = self.optimize_coupons(sol_t, C, xD_t, xU_try)
                    _, _, eU_t, _, _, _ = self.eval_given_boundary_sol(sol_t, C_t, xD_t)
                    obj_t = sum(self.pi[i] * eU_t[i] for i in range(n))
                    if obj_t > best_obj + 1e-6:
                        best_obj = obj_t
                        xU, xD, C, sol, diag_J = xU_try, xD_t, C_t, sol_t, dJ_t
                        break

        # Final tight smooth-pasting + coupon convergence
        for _ in range(3):
            xD, sol, diag_J = self.solve_smooth_pasting(C, xD, xU, max_iter=12, diag_J=diag_J)
            C = self.optimize_coupons(sol, C, xD, xU)
        D0, E0, eU, d0, sp, eq_sr = self.eval_given_boundary_sol(sol, C, xD)
        return {
            "C": C, "xD": xD, "xU": xU, "D0": D0, "E0": E0, "eU": eU,
            "d0": d0, "sp": sp, "eq_sr": eq_sr, "sol": sol,
        }

    def compute_10yr_metrics_pde(self, policy: Dict[str, object], T: float = 10.0, ny: int = 70, nt: int = 200) -> Dict[str, List[float]]:
        """
        9-state coupled 1D IMEX PDE on y = ln(X_hat) for:
          - 10-yr physical default probability (each initial state s0)
          - 10-yr physical expected restructuring count
          - 10-yr physical expected bond recovery rate conditional on default
          - 10-yr shadow par coupon bond credit spread (bps) under Q
        Implicit tridiagonal diffusion per state + explicit Markov switching.
        """
        n = self.n
        C: List[float] = policy["C"]  # type: ignore[assignment]
        xD: List[float] = policy["xD"]  # type: ignore[assignment]
        xU: List[float] = policy["xU"]  # type: ignore[assignment]
        d0: List[float] = policy["d0"]  # type: ignore[assignment]

        y_min = math.log(min(xD)) - 1e-5
        y_max = math.log(max(xU)) + 1e-5
        dy = (y_max - y_min) / ny
        dt = T / nt
        y_grid = [y_min + i * dy for i in range(ny + 1)]
        x_grid = [math.exp(y) for y in y_grid]

        # Precompute interpolation weights for reset target y0(s) = ln(1 / C[s])
        reset_idx = []
        reset_w = []
        for s in range(n):
            y0s = math.log(1.0 / C[s])
            f = (y0s - y_min) / dy
            j = max(0, min(ny - 1, int(f)))
            reset_idx.append(j)
            reset_w.append(f - j)

        # Precompute alive masks per state s: y_grid[i] in (ln(xD[s]), ln(xU[s]))
        ln_xD = [math.log(x) for x in xD]
        ln_xU = [math.log(x) for x in xU]

        def run_imex(measure: str, mode: str, s0_ref: int = 0) -> List[List[float]]:
            """
            mode: 'surv' (1 at T, 0 at def), 'restr' (0 at T, 0 at def, +1 on reset),
                  'rec_num' (0 at T, rec_rate(x, s) at def),
                  'bond_p0' (1 at T, rec_rate at def, discounted at r_n),
                  'bond_ann' (0 at T, 0 at def, +1*dt flow, discounted at r_n).
            """
            Lam_m = self.Lam if measure == "P" else self.Lam_q
            drift = [
                (self.theta_x[s] if measure == "P" else self.theta_x_q[s]) - 0.5 * self.sigma_x[s] ** 2
                for s in range(n)
            ]
            disc = [0.0] * n if measure == "P" else self.r_n

            # Precompute tridiagonal coefficients per state
            tri_a, tri_b, tri_c = [], [], []
            for s in range(n):
                s2 = self.sigma_x[s] ** 2
                a = -dt * (0.5 * s2 / dy ** 2 - drift[s] / (2.0 * dy))
                b = 1.0 + dt * (s2 / dy ** 2 + disc[s])
                c = -dt * (0.5 * s2 / dy ** 2 + drift[s] / (2.0 * dy))
                tri_a.append(a)
                tri_b.append(b)
                tri_c.append(c)

            # Terminal values at tau = 0
            init_val = 1.0 if mode in ("surv", "bond_p0") else 0.0
            u = [[init_val] * (ny + 1) for _ in range(n)]

            def def_val(s: int, i: int) -> float:
                if mode in ("rec_num", "bond_p0"):
                    # Bond recovery rate = alpha(s)*V(X_hat, s) / d0(s0_ref), capped at 1.0
                    return min(1.0, self.alpha[s] * self.v[s] * x_grid[i] / d0[s0_ref])
                return 0.0

            # Enforce boundary conditions initially
            for s in range(n):
                for i in range(ny + 1):
                    if y_grid[i] <= ln_xD[s]:
                        u[s][i] = def_val(s, i)

            for _ in range(nt):
                # Explicit Markov switching + flow source
                u_prev = [row[:] for row in u]
                for s in range(n):
                    # Active interior indices for state s
                    i_lo = 1
                    while i_lo < ny and y_grid[i_lo] <= ln_xD[s]:
                        i_lo += 1
                    i_hi = ny - 1
                    while i_hi > 0 and y_grid[i_hi] >= ln_xU[s]:
                        i_hi -= 1
                    # Compute reset value in state s
                    j0, w0 = reset_idx[s], reset_w[s]
                    val_reset = (1.0 - w0) * u_prev[s][j0] + w0 * u_prev[s][j0 + 1]
                    if mode == "restr":
                        val_reset += 1.0

                    # Fill boundary nodes first
                    for i in range(0, i_lo):
                        u[s][i] = def_val(s, i)
                    for i in range(i_hi + 1, ny + 1):
                        u[s][i] = val_reset

                    if i_lo > i_hi:
                        continue
                    m = i_hi - i_lo + 1
                    a, b, c = tri_a[s], tri_b[s], tri_c[s]
                    flow = dt if mode == "bond_ann" else 0.0
                    rhs = [0.0] * m
                    for idx_m in range(m):
                        i = i_lo + idx_m
                        sw = 0.0
                        for k in range(n):
                            sw += Lam_m[s][k] * u_prev[k][i]
                        rhs[idx_m] = u_prev[s][i] + dt * sw + flow
                    rhs[0] -= a * u[s][i_lo - 1]
                    rhs[-1] -= c * u[s][i_hi + 1]

                    # Thomas algorithm
                    cp = [0.0] * m
                    dp = [0.0] * m
                    cp[0] = c / b
                    dp[0] = rhs[0] / b
                    for idx_m in range(1, m):
                        denom = b - a * cp[idx_m - 1]
                        cp[idx_m] = c / denom
                        dp[idx_m] = (rhs[idx_m] - a * dp[idx_m - 1]) / denom
                    sol_m = [0.0] * m
                    sol_m[m - 1] = dp[m - 1]
                    for idx_m in range(m - 2, -1, -1):
                        sol_m[idx_m] = dp[idx_m] - cp[idx_m] * sol_m[idx_m + 1]
                    for idx_m in range(m):
                        u[s][i_lo + idx_m] = sol_m[idx_m]
            return u

        def eval_at_t0(u: List[List[float]], s0: int) -> float:
            j0, w0 = reset_idx[s0], reset_w[s0]
            return (1.0 - w0) * u[s0][j0] + w0 * u[s0][j0 + 1]

        u_surv = run_imex("P", "surv")
        u_restr = run_imex("P", "restr")
        u_ann = run_imex("Q", "bond_ann")

        # Default-free 10-yr par yield in each state s0:
        # P_rf(0) = E^Q[exp(-int_0^T r^n dt)], A_rf = E^Q[int_0^T exp(-int_0^t r^n du) dt]
        # Computed by tiny 9-state ODE (no X dependence):
        p_rf = [1.0] * n
        a_rf = [0.0] * n
        for _ in range(nt):
            p_new = [0.0] * n
            a_new = [0.0] * n
            for s in range(n):
                sw_p = sum(self.Lam_q[s][k] * p_rf[k] for k in range(n))
                sw_a = sum(self.Lam_q[s][k] * a_rf[k] for k in range(n))
                p_new[s] = p_rf[s] + dt * (sw_p - self.r_n[s] * p_rf[s])
                a_new[s] = a_rf[s] + dt * (sw_a - self.r_n[s] * a_rf[s] + 1.0)
            p_rf, a_rf = p_new, a_new
        y_rf10 = [(1.0 - p_rf[s]) / a_rf[s] for s in range(n)]

        pd10 = [1.0 - eval_at_t0(u_surv, s0) for s0 in range(n)]
        restr10 = [eval_at_t0(u_restr, s0) for s0 in range(n)]
        rec10 = [0.0] * n
        cs10_bps = [0.0] * n
        for s0 in range(n):
            u_rec = run_imex("P", "rec_num", s0_ref=s0)
            rec_num = eval_at_t0(u_rec, s0)
            rec10[s0] = (rec_num / pd10[s0]) if pd10[s0] > 1e-6 else (self.alpha[s0] * self.v[s0] * xD[s0] / d0[s0])
            u_p0 = run_imex("Q", "bond_p0", s0_ref=s0)
            p0 = eval_at_t0(u_p0, s0)
            ann = eval_at_t0(u_ann, s0)
            y_corp10 = (1.0 - p0) / ann
            cs10_bps[s0] = (y_corp10 - y_rf10[s0]) * 1e4

        return {
            "pd10": pd10, "restr10": restr10, "rec10": rec10, "cs10_bps": cs10_bps
        }

    def summarize_table_rows(self, policy: Dict[str, object], m10: Dict[str, List[float]]) -> Dict[str, Dict[str, float]]:
        """Summarize Mean (stationary-weighted), State 1, and State 9 rows as in Tables V & VI."""
        n = self.n
        C: List[float] = policy["C"]  # type: ignore[assignment]
        D0: List[float] = policy["D0"]  # type: ignore[assignment]
        E0: List[float] = policy["E0"]  # type: ignore[assignment]
        eU: List[float] = policy["eU"]  # type: ignore[assignment]
        eq_sr: List[float] = policy["eq_sr"]  # type: ignore[assignment]

        lev = [D0[i] / (D0[i] + E0[i]) * 100.0 for i in range(n)]
        ic = [1.0 / C[i] for i in range(n)]
        ntb = [(eU[i] / (AFTER_TAX_EQ * self.v[i]) - 1.0) * 100.0 for i in range(n)]
        rec = [m10["rec10"][i] * 100.0 for i in range(n)]
        pd10 = [m10["pd10"][i] * 100.0 for i in range(n)]
        restr = m10["restr10"]
        cs10 = m10["cs10_bps"]

        def row_for(idx: int) -> Dict[str, float]:
            return {
                "rec": rec[idx], "pd10": pd10[idx], "restr": restr[idx],
                "cs10": cs10[idx], "lev": lev[idx], "ic": ic[idx],
                "ntb": ntb[idx], "eq_sr": eq_sr[idx],
            }

        mean_row = {
            k: sum(self.pi[i] * row_for(i)[k] for i in range(n))
            for k in ("rec", "pd10", "restr", "cs10", "lev", "ic", "ntb", "eq_sr")
        }
        return {"Mean": mean_row, "State 1": row_for(0), "State 9": row_for(8)}


# ---------------------------------------------------------------------------
# Main Runner & Verification Suite
# ---------------------------------------------------------------------------

def print_table_block(title: str, rows: Dict[str, Dict[str, float]]) -> None:
    print(f"\n{title}")
    print(f"{'Case':<10} {'Rec(%)':>7} {'PD10(%)':>8} {'Restr':>7} {'CS10(bp)':>9} {'Lev(%)':>7} {'IC':>6} {'NTB(%)':>7} {'EqSR':>6}")
    for name in ("Mean", "State 1", "State 9"):
        r = rows[name]
        print(f"{name:<10} {r['rec']:7.1f} {r['pd10']:8.1f} {r['restr']:7.2f} {r['cs10']:9.1f} {r['lev']:7.1f} {r['ic']:6.1f} {r['ntb']:7.1f} {r['eq_sr']:6.2f}")


def main() -> None:
    t_start = time.perf_counter()

    # --- Stage 1: Table IV (n=1, no business cycle risks) ---
    print("=== Stage 1: Table IV (Dynamic Capital Structure without Business Cycle Risks) ===")
    t4 = run_stage1_table4()
    print(f"{'Mkt SR':>6} {'CS10(nr)':>9} {'CS10(rs)':>9} {'Lev(%)':>7} {'IC':>6} {'NTB(%)':>7} {'EqSR':>6} {'Rec(%)':>7} {'PD10(%)':>8}")
    for r in t4:
        print(f"{r['eta']:6.2f} {r['cs10_bps']:9.1f} {r['cs10_reset_bps']:9.1f} {r['lev']*100:7.1f} {r['ic']:6.2f} {r['ntb']*100:7.1f} {r['eq_sr']:6.2f} {r['rec_rate']*100:7.1f} {r['pd10']*100:8.2f}")
    static_030 = optimize_n1(t4[1]["alpha"], t4[1]["sigma_f"], 0.30, static_only=True)
    print(f"Footnote 8 static leverage (eta=0.30): {static_030['lev']*100:.1f}% (paper: 59.6%)")

    # --- Stage 2: 9-State Markov Chain & Recursive-Preference SDF (Table I, Fig. 3) ---
    print("\n=== Stage 2: 9-State Markov Chain (Quarterly JLT) & SDF (Table I, Figure 3) ===")
    kx_ct = -12.0 * math.log(KAPPA_X_M)
    kv_ct = -12.0 * math.log(KAPPA_V_M)
    Lam = build_jlt_quarterly_lambda(kx_ct, kv_ct, 0.1325, 0.1325, delta_yr=0.25)
    sdf = solve_sdf(Lam)
    t1 = sdf["table1"]
    print(f"Eq. (A4) max residual: {sdf['a4_res']:.2e}")
    print(f"pi_5 = {t1['pi5']:.3f} (paper: 0.54) | exp(kappa(5,9)) = {t1['jrp59']:.2f} (paper: ~2.5)")
    print(
        f"Table I: E(rm-rf)={t1['E_ep']:.2f}% (6.71%), E(rf)={t1['E_rf']:.2f}% (1.47%), "
        f"sd(rm)={t1['sd_rm']:.2f}% (16.45%), sd(rf)={t1['sd_rf']:.2f}% (1.20%), "
        f"SR={t1['SR']:.2f} (0.41), E(P/D)={t1['E_pd']:.2f} (21.54), sd(log P/D)={t1['sd_lpd']:.2f} (0.23)"
    )

    # --- Stage 3: Full 9-State Jobert-Rogers Dynamic Capital Structure (Tables V & VI) ---
    print("\n=== Stage 3: Full 9-State Jobert-Rogers Dynamic Capital Structure (Tables V & VI) ===")
    m_bench = RegimeCapitalStructure(sdf, sigma_f=SIGMA_F_BENCH, constant_alpha=False)
    pol_bench = m_bench.solve_optimal_policy()
    m10_bench = m_bench.compute_10yr_metrics_pde(pol_bench)
    rows_vA = m_bench.summarize_table_rows(pol_bench, m10_bench)
    print_table_block("Table V Panel A — Benchmark Firm (Paper Mean: Rec 41.8, PD 5.0, Restr 0.48, CS10 104.5, Lev 37.4, IC 2.2, NTB 6.2, SR 0.19)", rows_vA)
    print(f"  Smooth-pasting max residual (Benchmark): {max(abs(x) for x in pol_bench['sp']):.2e}")

    m_const = RegimeCapitalStructure(sdf, sigma_f=SIGMA_F_BENCH, constant_alpha=True)
    pol_const = m_const.solve_optimal_policy()
    m10_const = m_const.compute_10yr_metrics_pde(pol_const)
    rows_vB = m_const.summarize_table_rows(pol_const, m10_const)
    print_table_block("Table V Panel B — Constant Recovery (Paper Mean: Rec 45.4, PD 17.0, Restr 0.52, CS10 203.0, Lev 53.6, IC 1.3, NTB 11.4, SR 0.19)", rows_vB)

    m_jmp = RegimeCapitalStructure(sdf, sigma_f=0.29, b_f=0.0, sigma_fm_bar=0.0, constant_alpha=False)
    pol_jmp = m_jmp.solve_optimal_policy()
    m10_jmp = m_jmp.compute_10yr_metrics_pde(pol_jmp)
    rows_viA = m_jmp.summarize_table_rows(pol_jmp, m10_jmp)
    print_table_block("Table VI Panel A — Jump-Risk Only (Paper Mean: Rec 40.1, PD 4.9, Restr 0.40, CS10 65.0, Lev 32.9, IC 1.0, NTB 12.8, SR 0.09)", rows_viA)

    m_aaa = RegimeCapitalStructure(sdf, sigma_f=0.153, constant_alpha=False)
    pol_aaa = m_aaa.solve_optimal_policy()
    m10_aaa = m_aaa.compute_10yr_metrics_pde(pol_aaa)
    rows_viB = m_aaa.summarize_table_rows(pol_aaa, m10_aaa)
    print_table_block("Table VI Panel B — High Correlation / Aaa (Paper Mean: Rec 41.5, PD 0.6, Restr 0.51, CS10 38.0, Lev 37.0, IC 2.5, NTB 5.8, SR 0.24)", rows_viB)

    # --- 1. Exact Mathematical & Structural Assertions ---
    assert sdf["a4_res"] < 1e-12, "Eq. (A4) SDF residual too large"
    assert max(abs(x) for x in pol_bench["sp"]) < 1e-4, "Smooth-pasting residual too large"
    assert abs(t1["pi5"] - 0.54) < 0.01, "Stationary state-5 occupancy mismatch"
    assert abs(static_030["lev"] * 100.0 - 59.6) < 1.5, "Footnote 8 static leverage mismatch"
    assert rows_vA["Mean"]["lev"] < t4[1]["lev"] * 100.0, "Business cycle should lower leverage vs n=1"
    assert rows_vA["Mean"]["cs10"] > t4[1]["cs10_bps"], "Business cycle should raise 10-yr spread vs n=1"
    assert rows_vA["State 1"]["lev"] > rows_vA["State 9"]["lev"], "Optimal leverage must be procyclical"
    assert rows_vA["State 9"]["ic"] > rows_vA["State 1"]["ic"], "Interest coverage must be higher in State 9"
    assert rows_vB["Mean"]["lev"] > rows_vA["Mean"]["lev"] + 8.0, "Constant recovery must raise leverage sharply"
    assert rows_viA["Mean"]["cs10"] > 40.0 and rows_viA["Mean"]["eq_sr"] < 0.14, "Jump-risk panel check failed"
    assert rows_viB["Mean"]["pd10"] < 2.0 and rows_viB["Mean"]["lev"] > 30.0, "High-correlation panel check failed"

    # --- 2. Explicit Printed-Table Tolerance Scorecard (vs chen-2010-formulas.md) ---
    checks: List[Tuple[str, float, float, float]] = [
        # Table I
        ("Table I E(rm-rf) (%)", t1["E_ep"], 6.71, 0.50),
        ("Table I E(rf) (%)", t1["E_rf"], 1.47, 0.15),
        ("Table I sd(rf) (%)", t1["sd_rf"], 1.20, 0.15),
        ("Fig 3C exp(kappa(5,9))", t1["jrp59"], 2.50, 0.30),
        # Table IV (n=1)
        ("Table IV eta=0.15 CS10 (nr, bps)", t4[0]["cs10_bps"], 37.4, 2.5),
        ("Table IV eta=0.15 Lev (%)", t4[0]["lev"] * 100.0, 49.3, 0.5),
        ("Table IV eta=0.15 IC", t4[0]["ic"], 0.5, 0.1),
        ("Table IV eta=0.15 NTB (%)", t4[0]["ntb"] * 100.0, 29.9, 0.5),
        ("Table IV eta=0.30 CS10 (nr, bps)", t4[1]["cs10_bps"], 57.0, 2.5),
        ("Table IV eta=0.30 Lev (%)", t4[1]["lev"] * 100.0, 50.1, 0.5),
        ("Table IV eta=0.30 IC", t4[1]["ic"], 1.3, 0.1),
        ("Table IV eta=0.30 NTB (%)", t4[1]["ntb"] * 100.0, 11.9, 0.5),
        ("Table IV eta=0.50 CS10 (nr, bps)", t4[2]["cs10_bps"], 101.1, 2.5),
        ("Table IV eta=0.50 Lev (%)", t4[2]["lev"] * 100.0, 52.5, 0.5),
        ("Table IV eta=0.50 IC", t4[2]["ic"], 2.0, 0.1),
        ("Table IV eta=0.50 NTB (%)", t4[2]["ntb"] * 100.0, 8.2, 0.5),
        # Tables V & VI (Mean leverage +-2.5 pp, Mean CS10 +-10 bps)
        ("Table V.A Mean Lev (%)", rows_vA["Mean"]["lev"], 37.4, 2.5),
        ("Table V.A Mean CS10 (bps)", rows_vA["Mean"]["cs10"], 104.5, 10.0),
        ("Table V.B Mean Lev (%)", rows_vB["Mean"]["lev"], 53.6, 2.5),
        ("Table V.B Mean CS10 (bps)", rows_vB["Mean"]["cs10"], 203.0, 10.0),
        ("Table VI.A Mean Lev (%)", rows_viA["Mean"]["lev"], 32.9, 2.5),
        ("Table VI.A Mean CS10 (bps)", rows_viA["Mean"]["cs10"], 65.0, 10.0),
        ("Table VI.B Mean Lev (%)", rows_viB["Mean"]["lev"], 37.0, 2.5),
        ("Table VI.B Mean CS10 (bps)", rows_viB["Mean"]["cs10"], 38.0, 10.0),
    ]
    print("\n=== Printed-Table Numerical Scorecard (Target-List Tolerances) ===")
    passed = 0
    for name, val, tgt, tol in checks:
        diff = val - tgt
        ok = abs(diff) <= tol + 1e-9
        passed += int(ok)
        tag = "PASS" if ok else "MISS"
        print(f"  [{tag}] {name:<34s} model={val:7.2f}  paper={tgt:7.2f}  diff={diff:+7.2f}  (tol +- {tol})")

    print(f"\nExact/structural assertions: PASSED | Printed-table scorecard: {passed}/{len(checks)} within target-list tolerances ({time.perf_counter() - t_start:.1f}s).")


if __name__ == "__main__":
    main()
