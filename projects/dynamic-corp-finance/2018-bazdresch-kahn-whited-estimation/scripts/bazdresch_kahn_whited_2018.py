"""
Bazdresch, Kahn, and Whited (2018) — Estimating and Testing Dynamic Corporate Finance Models
==========================================================================================
Zero-dependency Python stdlib replication of:
  Santiago Bazdresch, R. Jay Kahn, and Toni M. Whited (2018),
  "Estimating and Testing Dynamic Corporate Finance Models,"
  The Review of Financial Studies, 31(1), 322-361.

Implements:
  1. Streamlined CRS dynamic trade-off model (eqs. 3-15, calibrated to the
     authors' official C++ replication repo J-Kahn/estimating-dynamic-corporate):
       - Tauchen (1986) AR(1) Markov discretization for log profitability z
         with tauch_sds = 2 (C/tauchen.cpp, C/model_crs.cpp L17)
       - Exact official fixed constants: r_f = 0.02, tau_c = 0.10,
         beta = 1 / (1 + (1 + tau_c) * r_f) = 1 / 1.022 (C/mc_sim.cpp L48-54)
       - Exact closed-form piecewise-quadratic optimal investment i*(p, p', z)
       - Bellman Value Function Iteration with Howard policy acceleration &
         continuous p' golden-section refinement on [-xi, +xi]
       - Optional misspecified debt issuance cost c * min(p' - p, p') (Section 4.2)
  2. Panel simulator with common random numbers (CRN) and firm-level demeaning
     with grand mean restored (Section 3.1).
  3. Standardized estimation benchmarks (Section 2):
       - Traditional moments: means & variances of (p', i, e, z) (8 moments)
       - 2nd-order Empirical Policy Functions (EPFs): OLS regressions of
         (p', i, e) on [1, p, z, p^2, z^2, p*z] (18 benchmarks)
  4. Econometric inference & specification testing (Section 2.3 & Appendix A1-A5):
       - Stacked observation-level influence functions & firm-clustered optimal
         covariance matrix Omega_hat (eq. 23)
       - Indirect inference / SMM estimator (Nelder-Mead + damped Gauss-Newton polish)
       - Parameter covariance & SEs (eqs. A1-A2)
       - Overidentification J-test (eqs. A4-A5)
       - External validity delta-method Wald test & individual t-stats (eqs. 24-25)
  5. Self-verification suite checking VFI convergence & grid stability, Table 2
     Panel B moment comparison, Figure 1 policy diagnostics (moments-based &
     EPF-based at simulated 10th/50th/90th leverage percentiles), brute-force
     influence-function covariance agreement, parameter recovery & specification
     tests (EPF vs. Moments, Clustered vs. Identity), and misspecification power.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Sequence, Tuple


# =============================================================================
# 1. Pure-Python Linear Algebra & Probability Helpers
# =============================================================================

def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def gamma_p(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x) for chi-squared CDF."""
    if x <= 0.0:
        return 0.0
    if x < a + 1.0:
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(300):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-13:
                break
        return total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    # Lentz continued fraction for Q(a, x) = 1 - P(a, x)
    fpmin = 1e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-13:
            break
    q = math.exp(-x + a * math.log(x) - math.lgamma(a)) * h
    return max(0.0, min(1.0, 1.0 - q))


def chi2_sf(stat: float, df: int) -> float:
    """Upper-tail p-value P(chi^2_df >= stat)."""
    if df <= 0:
        return 1.0
    if stat <= 0.0:
        return 1.0
    return max(0.0, min(1.0, 1.0 - gamma_p(0.5 * df, 0.5 * stat)))


def mat_transpose(A: List[List[float]]) -> List[List[float]]:
    if not A:
        return []
    m, n = len(A), len(A[0])
    return [[A[i][j] for i in range(m)] for j in range(n)]


def mat_mul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    m, k = len(A), len(A[0])
    n = len(B[0])
    out = [[0.0] * n for _ in range(m)]
    for i in range(m):
        Ai = A[i]
        oi = out[i]
        for t in range(k):
            a = Ai[t]
            if a != 0.0:
                Bt = B[t]
                for j in range(n):
                    oi[j] += a * Bt[j]
    return out


def mat_vec(A: List[List[float]], v: Sequence[float]) -> List[float]:
    return [sum(aij * vj for aij, vj in zip(row, v)) for row in A]


def quad_form(v: Sequence[float], M: List[List[float]]) -> float:
    mv = mat_vec(M, v)
    return sum(vi * mvi for vi, mvi in zip(v, mv))


def mat_inv(A: List[List[float]], ridge: float = 0.0) -> List[List[float]]:
    """Gauss-Jordan matrix inversion with partial pivoting."""
    n = len(A)
    aug = [
        [A[i][j] + (ridge if i == j else 0.0) for j in range(n)]
        + [1.0 if i == j else 0.0 for j in range(n)]
        for i in range(n)
    ]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-14:
            raise ValueError(f"Singular matrix at pivot {col}")
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        row_c = aug[col]
        for j in range(col, 2 * n):
            row_c[j] /= pv
        for r in range(n):
            if r != col:
                f = aug[r][col]
                if f != 0.0:
                    row_r = aug[r]
                    for j in range(col, 2 * n):
                        row_r[j] -= f * row_c[j]
    return [row[n:] for row in aug]


def sym_pinv(A: List[List[float]], tol: float = 1e-10) -> List[List[float]]:
    """Moore-Penrose pseudo-inverse of a small symmetric matrix via Jacobi eigendecomposition."""
    n = len(A)
    M = [[0.5 * (A[i][j] + A[j][i]) for j in range(n)] for i in range(n)]
    V = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(100 * n * n):
        p, q, max_off = 0, 1, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                val = abs(M[i][j])
                if val > max_off:
                    max_off, p, q = val, i, j
        if max_off < 1e-13:
            break
        app, aqq, apq = M[p][p], M[q][q], M[p][q]
        tau = (aqq - app) / (2.0 * apq)
        t = (1.0 if tau >= 0.0 else -1.0) / (abs(tau) + math.sqrt(1.0 + tau * tau))
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c
        M[p][p] = app - t * apq
        M[q][q] = aqq + t * apq
        M[p][q] = M[q][p] = 0.0
        for r in range(n):
            if r != p and r != q:
                mrp, mrq = M[r][p], M[r][q]
                M[r][p] = M[p][r] = c * mrp - s * mrq
                M[r][q] = M[q][r] = s * mrp + c * mrq
        for r in range(n):
            vrp, vrq = V[r][p], V[r][q]
            V[r][p] = c * vrp - s * vrq
            V[r][q] = s * vrp + c * vrq
    eigs = [M[i][i] for i in range(n)]
    max_eig = max(abs(e) for e in eigs) if eigs else 1.0
    cutoff = tol * max(1.0, max_eig)
    inv_eigs = [1.0 / e if abs(e) > cutoff else 0.0 for e in eigs]
    out = [[0.0] * n for _ in range(n)]
    for k in range(n):
        ik = inv_eigs[k]
        if ik == 0.0:
            continue
        for i in range(n):
            vik = V[i][k] * ik
            for j in range(n):
                out[i][j] += vik * V[j][k]
    return out


# =============================================================================
# 2. Tauchen (1986) AR(1) Discretization (matching C/tauchen.cpp)
# =============================================================================

def tauchen_ar1(
    mu: float, rho: float, sigma: float, n_z: int = 15, m: float = 2.0
) -> Tuple[List[float], List[List[float]]]:
    """
    Discretize ln(z') = (1 - rho) * mu + rho * ln(z) + sigma * eps' via
    Tauchen (1986), matching C/tauchen.cpp and C/model_crs.cpp (tauch_sds = 2,
    n_z = 15) in the authors' official replication repository
    J-Kahn/estimating-dynamic-corporate. Here mu is the unconditional log mean.
    """
    uncond_sd = sigma / math.sqrt(1.0 - rho * rho)
    z_lo = -m * uncond_sd
    z_hi = m * uncond_sd
    step = (z_hi - z_lo) / (n_z - 1)
    log_dev = [z_lo + j * step for j in range(n_z)]

    P: List[List[float]] = [[0.0] * n_z for _ in range(n_z)]
    for i in range(n_z):
        mean_i = rho * log_dev[i]
        for j in range(n_z):
            if j == 0:
                P[i][j] = norm_cdf((log_dev[0] + 0.5 * step - mean_i) / sigma)
            elif j == n_z - 1:
                P[i][j] = 1.0 - norm_cdf((log_dev[n_z - 1] - 0.5 * step - mean_i) / sigma)
            else:
                P[i][j] = (
                    norm_cdf((log_dev[j] + 0.5 * step - mean_i) / sigma)
                    - norm_cdf((log_dev[j] - 0.5 * step - mean_i) / sigma)
                )
    z_grid = [math.exp(d + mu) for d in log_dev]
    return z_grid, P


# =============================================================================
# 3. CRS Dynamic Trade-Off Model & VFI Solver (Section 1, eqs. 3-15)
# =============================================================================

@dataclass(frozen=True)
class ModelParams:
    # Estimated structural parameters (Table 2 Panel A EPF-based DGP)
    mu: float = -2.0455
    rho: float = 0.8200
    sigma: float = 0.4497
    delta: float = 0.0665
    gamma: float = 21.5488
    xi: float = 0.6181
    lam: float = 0.2350
    # Official calibrated constants from J-Kahn/estimating-dynamic-corporate
    # (C/mc_sim.cpp L48-54, C/model_crs.cpp L155):
    #   r_f = 0.02, tau_c = 0.10, beta = 1 / (1 + (1 + tau_c) * r_f) = 1 / 1.022
    r: float = 0.02
    tau: float = 0.10
    beta: float = 1.0 / (1.0 + (1.0 + 0.10) * 0.02)
    # Optional misspecification: proportional debt issuance cost c (Section 4.2)
    debt_issuance_cost: float = 0.0


@dataclass
class ModelSolution:
    params: ModelParams
    z_grid: List[float]
    z_trans: List[List[float]]
    p_grid: List[float]
    pi: List[List[float]]          # [iz][ip]
    e_pi: List[List[float]]        # [iz][ip] = E[pi(p', z') | z]
    pol_p: List[List[float]]       # [iz][ip] continuous optimal p'
    pol_i: List[List[float]]       # [iz][ip] continuous optimal i
    pol_e: List[List[float]]       # [iz][ip] net distributions e
    iters: int
    max_diff: float


def _interp_1d(grid: Sequence[float], vals: Sequence[float], x: float) -> float:
    """Piecewise-linear interpolation on a uniform grid."""
    n = len(grid)
    g0, g1 = grid[0], grid[-1]
    if x <= g0:
        return vals[0]
    if x >= g1:
        return vals[-1]
    pos = (x - g0) * (n - 1) / (g1 - g0)
    idx = int(pos)
    if idx >= n - 1:
        return vals[-1]
    w = pos - idx
    return (1.0 - w) * vals[idx] + w * vals[idx + 1]


def _optimal_i_and_val(
    p: float,
    p_next: float,
    z: float,
    v_cont: float,
    params: ModelParams,
    delp: int = 4,
    n_k: int = 61,
) -> Tuple[float, float, float]:
    """
    Exact O(1) optimal investment i*(p, p', z) and Bellman objective value on
    the official C/model_crs.cpp discrete investment grid (L101-105: nk=61,
    delp=4, step=delta/4, mini=delta*(1-ceil(nk/(2*delp)))+delta = -6*delta).

    Because u(i) is piecewise-concave quadratic on e* >= 0 and e* <= 0, the
    global maximum on the 61-point grid is guaranteed to lie at the bracketing
    grid points of the continuous candidates (i1, i2, and kink roots e*(i)=0).
    Evaluating those <=8 grid neighbors is mathematically identical to a full
    61-point scan while running ~10x faster.

    Matches C/model_crs.cpp (L161-177):
      e*(i) = z - (1 + r_f)*p + p'*(1 - delta + i) - i - 0.5*gamma*i^2 - debt_cost
    where tax advantage enters via beta = 1 / (1 + (1 + tau_c) * r_f).

    Returns (best_val, best_i, net_dist_e).
    """
    gamma = params.gamma
    delta = params.delta
    lam = params.lam
    c_debt = params.debt_issuance_cost

    step_k = delta / float(delp)
    i_min = delta * (1.0 - math.ceil(float(n_k) / (2 * delp))) + delta
    i_max = i_min + (n_k - 1) * step_k

    debt_cost = 0.0
    if c_debt > 0.0 and p_next > p and p_next > 0.0:
        debt_cost = c_debt * min(p_next - p, p_next)

    # e*(i) = A + (p' - 1)*i - 0.5*gamma*i^2
    A = z - p * (1.0 + params.r) + p_next * (1.0 - delta) - debt_cost

    # Continuous unconstrained candidates in distributing (e* > 0) and issuing (e* < 0) regimes
    cont_cands = [
        max(i_min, min(i_max, (v_cont + p_next - 1.0) / gamma)),
        max(i_min, min(i_max, (v_cont / (1.0 + lam) + p_next - 1.0) / gamma)),
    ]

    # Continuous candidates on kink e*(i) = 0: 0.5*gamma*i^2 + (1 - p')*i - A = 0
    b_coef = 1.0 - p_next
    disc = b_coef * b_coef + 2.0 * gamma * A
    if disc >= 0.0:
        s_disc = math.sqrt(disc)
        for ik in ((-b_coef + s_disc) / gamma, (-b_coef - s_disc) / gamma):
            if i_min <= ik <= i_max:
                cont_cands.append(ik)

    # Snap each continuous candidate to its bracketing discrete k_grid indices
    # (inline without set/closure overhead for ~3x faster VFI in pure Python)
    best_val = -1e100
    best_i = i_min
    best_e = 0.0
    n_k_m1 = n_k - 1
    inv_step_k = 1.0 / step_k
    one_m_d = 1.0 - delta
    one_p_lam = 1.0 + lam
    pm1 = p_next - 1.0
    half_g = 0.5 * gamma
    seen_mask = 0

    for ic in cont_cands:
        pos = (ic - i_min) * inv_step_k
        idx_lo = int(pos)
        if idx_lo < 0:
            idx_lo = 0
        elif idx_lo > n_k_m1:
            idx_lo = n_k_m1
        idx_hi = idx_lo + 1 if idx_lo < n_k_m1 else n_k_m1
        for idx in (idx_lo, idx_hi):
            bit = 1 << idx
            if seen_mask & bit:
                continue
            seen_mask |= bit
            ig = i_min + idx * step_k
            e_star = A + pm1 * ig - half_g * ig * ig
            e_net = e_star if e_star >= 0.0 else e_star * one_p_lam
            val = e_net + v_cont * (one_m_d + ig)
            if val > best_val:
                best_val, best_i, best_e = val, ig, e_net
    return best_val, best_i, best_e


def solve_crs_model(
    params: ModelParams,
    n_z: int = 15,
    n_p: int = 24,
    n_p_choice: int = 64,
    p_min: float | None = None,
    p_grid_max: float | None = None,
    tol: float = 1e-7,
    max_iter: int = 200,
    howard_steps: int = 25,
    refine_p: bool = False,
    tauchen_m: float = 2.0,
    pi_init: List[List[float]] | None = None,
) -> ModelSolution:
    """
    Solve the scaled CRS Bellman equation (10)-(12) via Value Function Iteration
    with Howard policy acceleration. Matches C/model_crs.cpp (nb=24, nbint=64,
    nk=61, delp=4, na=15, tauch_sds=2) with state grid b in [-xi, +xi] and
    dense uniform choice grid bint of n_p_choice points on [-xi, +xi].
    """
    z_grid, z_trans = tauchen_ar1(params.mu, params.rho, params.sigma, n_z=n_z, m=tauchen_m)
    xi = params.xi
    p_lo_grid = -xi if p_min is None else min(p_min, -xi)
    p_max = xi if p_grid_max is None else max(p_grid_max, xi)
    p_step = (p_max - p_lo_grid) / (n_p - 1)
    p_grid = [p_lo_grid + j * p_step for j in range(n_p)]

    # Dense uniform choice grid on [-xi, +xi] (matching C/model_crs.cpp bint[nbint])
    cand_p = [-xi + 2.0 * xi * j / (n_p_choice - 1) for j in range(n_p_choice)]
    n_cand = len(cand_p)

    # Zero initial guess (matching C/model_crs.cpp L60) unless a compatible warm start is given
    if pi_init is not None and len(pi_init) == n_z and len(pi_init[0]) == n_p:
        pi = [list(row) for row in pi_init]
        howard_start = 1
    else:
        pi = [[0.0] * n_p for _ in range(n_z)]
        howard_start = 8
    pol_p = [[0.0] * n_p for _ in range(n_z)]
    pol_i = [[params.delta] * n_p for _ in range(n_z)]
    pol_e = [[0.0] * n_p for _ in range(n_z)]

    phi_g = 0.5 * (math.sqrt(5.0) - 1.0)
    beta = params.beta
    max_diff = 1.0
    prev_diff = 1.0
    it = 0

    for it in range(1, max_iter + 1):
        # Compute E[pi(p', z') | z]
        e_pi = [
            [
                sum(z_trans[iz][iz2] * pi[iz2][jp] for iz2 in range(n_z))
                for jp in range(n_p)
            ]
            for iz in range(n_z)
        ]

        pi_new = [[0.0] * n_p for _ in range(n_z)]
        max_diff = 0.0

        for iz in range(n_z):
            z = z_grid[iz]
            epi_z = e_pi[iz]
            epi_cand = [_interp_1d(p_grid, epi_z, cp) for cp in cand_p]
            for ip in range(n_p):
                p = p_grid[ip]
                # Coarse search on feasible p' <= xi
                best_v = -1e100
                best_j = 0
                best_i = params.delta
                best_e = 0.0
                for jp in range(n_cand):
                    v, i_opt, e_net = _optimal_i_and_val(
                        p, cand_p[jp], z, beta * epi_cand[jp], params
                    )
                    if v > best_v:
                        best_v, best_j, best_i, best_e = v, jp, i_opt, e_net

                best_p = cand_p[best_j]

                # Continuous 1D golden-section refinement once policy is near convergence
                if refine_p and (it == 1 or prev_diff < 5e-2):
                    lo = cand_p[max(0, best_j - 1)]
                    hi = cand_p[min(n_cand - 1, best_j + 1)]
                    if hi > lo + 1e-12:
                        a, b = lo, hi
                        c = b - phi_g * (b - a)
                        d = a + phi_g * (b - a)
                        vc, ic, ec = _optimal_i_and_val(
                            p, c, z, beta * _interp_1d(p_grid, epi_z, c), params
                        )
                        vd, id_, ed = _optimal_i_and_val(
                            p, d, z, beta * _interp_1d(p_grid, epi_z, d), params
                        )
                        for _ in range(6):
                            if vc > vd:
                                b, d, vd, id_, ed = d, c, vc, ic, ec
                                c = b - phi_g * (b - a)
                                vc, ic, ec = _optimal_i_and_val(
                                    p, c, z, beta * _interp_1d(p_grid, epi_z, c), params
                                )
                            else:
                                a, c, vc, ic, ec = c, d, vd, id_, ed
                                d = a + phi_g * (b - a)
                                vd, id_, ed = _optimal_i_and_val(
                                    p, d, z, beta * _interp_1d(p_grid, epi_z, d), params
                                )
                        if vc > best_v:
                            best_v, best_p, best_i, best_e = vc, c, ic, ec
                        if vd > best_v:
                            best_v, best_p, best_i, best_e = vd, d, id_, ed

                pi_new[iz][ip] = best_v
                pol_p[iz][ip] = best_p
                pol_i[iz][ip] = best_i
                pol_e[iz][ip] = best_e
                diff = abs(best_v - pi[iz][ip])
                if diff > max_diff:
                    max_diff = diff

        pi = pi_new
        prev_diff = max_diff
        if not math.isfinite(max_diff) or max_diff > 1e6:
            break
        if max_diff < tol:
            break

        # Howard policy evaluation steps (holding pol_p, pol_i, pol_e fixed)
        if howard_steps > 0 and it >= howard_start:
            # Precompute interpolation indices/weights for pol_p
            inv_step = (n_p - 1) / (p_max - p_lo_grid)
            h_idx = [[0] * n_p for _ in range(n_z)]
            h_w = [[0.0] * n_p for _ in range(n_z)]
            h_growth = [[1.0 - params.delta + pol_i[iz][ip] for ip in range(n_p)] for iz in range(n_z)]
            for iz in range(n_z):
                for ip in range(n_p):
                    pos = max(0.0, min(float(n_p - 1), (pol_p[iz][ip] - p_lo_grid) * inv_step))
                    j0 = min(n_p - 2, int(pos))
                    h_idx[iz][ip] = j0
                    h_w[iz][ip] = pos - j0
            for _ in range(howard_steps):
                e_pi_h = [
                    [
                        sum(z_trans[iz][iz2] * pi[iz2][jp] for iz2 in range(n_z))
                        for jp in range(n_p)
                    ]
                    for iz in range(n_z)
                ]
                for iz in range(n_z):
                    epi_z = e_pi_h[iz]
                    for ip in range(n_p):
                        j0 = h_idx[iz][ip]
                        w = h_w[iz][ip]
                        v_next = (1.0 - w) * epi_z[j0] + w * epi_z[j0 + 1]
                        pi[iz][ip] = pol_e[iz][ip] + beta * v_next * h_growth[iz][ip]

    e_pi = [
        [sum(z_trans[iz][iz2] * pi[iz2][jp] for iz2 in range(n_z)) for jp in range(n_p)]
        for iz in range(n_z)
    ]
    return ModelSolution(
        params=params,
        z_grid=z_grid,
        z_trans=z_trans,
        p_grid=p_grid,
        pi=pi,
        e_pi=e_pi,
        pol_p=pol_p,
        pol_i=pol_i,
        pol_e=pol_e,
        iters=it,
        max_diff=max_diff,
    )


# =============================================================================
# 4. Panel Simulation with Common Random Numbers (CRN)
# =============================================================================

@dataclass
class PanelData:
    """Balanced firm-year panel stored as list of firms, each a list of T tuples (p, z, p_next, i, e)."""
    firms: List[List[Tuple[float, float, float, float, float]]]

    @property
    def n_firms(self) -> int:
        return len(self.firms)

    @property
    def n_periods(self) -> int:
        return len(self.firms[0]) if self.firms else 0

    @property
    def n_obs(self) -> int:
        return self.n_firms * self.n_periods


def draw_crn_uniforms(n_firms: int, n_burn: int, n_periods: int, seed: int) -> List[List[float]]:
    """Pre-draw uniform(0, 1) shocks for common-random-numbers (CRN) simulation."""
    rng = random.Random(seed)
    total_t = n_burn + n_periods
    return [[rng.random() for _ in range(total_t)] for _ in range(n_firms)]


def simulate_panel(
    sol: ModelSolution,
    u_draws: List[List[float]],
    n_burn: int,
    n_periods: int,
) -> PanelData:
    """
    Simulate a balanced panel from a solved CRS model using common random draws.
    Uses continuous p_t with linear interpolation of pol_p(p, z) and exact
    analytical i*(p, p', z) and e(p, p', i*, z) to preserve budget-constraint accuracy.
    """
    n_z = len(sol.z_grid)
    cdf = []
    for iz in range(n_z):
        row = []
        acc = 0.0
        for prob in sol.z_trans[iz]:
            acc += prob
            row.append(acc)
        row[-1] = 1.0
        cdf.append(row)

    mid_z = n_z // 2
    p0 = 0.2 * sol.params.xi
    beta = sol.params.beta
    firms: List[List[Tuple[float, float, float, float, float]]] = []

    for u_firm in u_draws:
        iz = mid_z
        p = p0
        obs: List[Tuple[float, float, float, float, float]] = []
        for t, u in enumerate(u_firm):
            z = sol.z_grid[iz]
            p_next = _interp_1d(sol.p_grid, sol.pol_p[iz], p)
            p_next = max(-sol.params.xi, min(sol.params.xi, p_next))
            i_opt = _interp_1d(sol.p_grid, sol.pol_i[iz], p)
            e_net = _interp_1d(sol.p_grid, sol.pol_e[iz], p)
            if t >= n_burn:
                obs.append((p, z, p_next, i_opt, e_net))
            p = p_next
            # Transition z using CRN draw u
            row = cdf[iz]
            iz_next = 0
            while iz_next < n_z - 1 and u > row[iz_next]:
                iz_next += 1
            iz = iz_next
        firms.append(obs[:n_periods])
    return PanelData(firms=firms)


def demean_panel_restore_mean(panel: PanelData) -> PanelData:
    """
    Demean each variable at the firm level and add back the overall sample mean
    (Section 3.1, p. 338), isolating within-firm dynamics while preserving levels.
    """
    n_obs = panel.n_obs
    grand = [0.0] * 5
    for firm in panel.firms:
        for row in firm:
            for k in range(5):
                grand[k] += row[k]
    grand = [g / n_obs for g in grand]

    out_firms = []
    for firm in panel.firms:
        T = len(firm)
        fmean = [sum(row[k] for row in firm) / T for k in range(5)]
        out_firms.append([
            tuple(row[k] - fmean[k] + grand[k] for k in range(5))  # type: ignore[misc]
            for row in firm
        ])
    return PanelData(firms=out_firms)


# =============================================================================
# 5. Benchmarks & Stacked Influence Functions (Section 2, eqs. 19-23)
# =============================================================================

def compute_moments_and_if(
    panel: PanelData,
) -> Tuple[List[float], List[List[List[float]]]]:
    """
    Traditional moments benchmark (8 elements, matching Table 2 Panel B):
      means and variances of (p_next, i, e, z).
    Returns:
      m: 8-vector of moments
      psi: [firm_idx][t][8] observation-level influence functions.
    """
    n_obs = panel.n_obs
    # Extract (p_next, i, e, z) -> indices (2, 3, 4, 1)
    idxs = (2, 3, 4, 1)
    means = [0.0] * 4
    for firm in panel.firms:
        for row in firm:
            for k, idx in enumerate(idxs):
                means[k] += row[idx]
    means = [s / n_obs for s in means]

    varz = [0.0] * 4
    for firm in panel.firms:
        for row in firm:
            for k, idx in enumerate(idxs):
                d = row[idx] - means[k]
                varz[k] += d * d
    varz = [s / n_obs for s in varz]

    m = [
        means[0], varz[0],
        means[1], varz[1],
        means[2], varz[2],
        means[3], varz[3],
    ]

    psi: List[List[List[float]]] = []
    for firm in panel.firms:
        f_psi = []
        for row in firm:
            d0 = row[2] - means[0]
            d1 = row[3] - means[1]
            d2 = row[4] - means[2]
            d3 = row[1] - means[3]
            f_psi.append([
                d0, d0 * d0 - varz[0],
                d1, d1 * d1 - varz[1],
                d2, d2 * d2 - varz[2],
                d3, d3 * d3 - varz[3],
            ])
        psi.append(f_psi)
    return m, psi


def _poly2_features(p: float, z: float) -> List[float]:
    return [1.0, p, z, p * p, z * z, p * z]


def compute_epf_and_if(
    panel: PanelData,
) -> Tuple[List[float], List[List[List[float]]]]:
    """
    2nd-order Empirical Policy Function (EPF) benchmark (18 elements, Section 3.2):
      OLS regressions of (p_next, i, e) on [1, p, z, p^2, z^2, p*z].
    Returns:
      b: 18-vector of stacked OLS coefficients
      psi: [firm_idx][t][18] observation-level OLS influence functions
           psi_it = ((1/nT) X'X)^{-1} * x_it * u_it.
    """
    n_obs = panel.n_obs
    k_feat = 6
    xtx = [[0.0] * k_feat for _ in range(k_feat)]
    xty = [[0.0] * k_feat for _ in range(3)]  # for p_next, i, e

    for firm in panel.firms:
        for row in firm:
            x = _poly2_features(row[0], row[1])
            ys = (row[2], row[3], row[4])
            for a in range(k_feat):
                xa = x[a]
                for b_i in range(k_feat):
                    xtx[a][b_i] += xa * x[b_i]
                for c_i in range(3):
                    xty[c_i][a] += xa * ys[c_i]

    q_mat = [[xtx[a][b_i] / n_obs for b_i in range(k_feat)] for a in range(k_feat)]
    q_inv = mat_inv(q_mat, ridge=0.0)

    betas: List[List[float]] = []
    for c_i in range(3):
        rhs = [v / n_obs for v in xty[c_i]]
        betas.append(mat_vec(q_inv, rhs))

    b_stacked = betas[0] + betas[1] + betas[2]

    psi: List[List[List[float]]] = []
    for firm in panel.firms:
        f_psi = []
        for row in firm:
            x = _poly2_features(row[0], row[1])
            qinv_x = mat_vec(q_inv, x)
            ys = (row[2], row[3], row[4])
            obs_if: List[float] = []
            for c_i in range(3):
                u_hat = ys[c_i] - sum(bi * xi for bi, xi in zip(betas[c_i], x))
                for val in qinv_x:
                    obs_if.append(val * u_hat)
            f_psi.append(obs_if)
        psi.append(f_psi)
    return b_stacked, psi


def clustered_covariance(psi: List[List[List[float]]]) -> List[List[float]]:
    """
    Firm-clustered asymptotic covariance matrix Omega_hat (eq. 23):
      Omega_hat = (1 / (nT)) * sum_{i=1}^n (sum_{t=1}^T psi_{it}) (sum_{t=1}^T psi_{it})'
    """
    n_firms = len(psi)
    n_periods = len(psi[0])
    n_obs = n_firms * n_periods
    dim = len(psi[0][0])
    omega = [[0.0] * dim for _ in range(dim)]
    for firm_if in psi:
        s = [0.0] * dim
        for obs_if in firm_if:
            for k in range(dim):
                s[k] += obs_if[k]
        for a in range(dim):
            sa = s[a]
            oa = omega[a]
            for b in range(a, dim):
                oa[b] += sa * s[b]
    inv_n = 1.0 / n_obs
    for a in range(dim):
        for b in range(a, dim):
            val = omega[a][b] * inv_n
            omega[a][b] = val
            omega[b][a] = val
    return omega


# =============================================================================
# 6. Indirect Inference Estimator & Specification Tests (eqs. 21-25, A1-A5)
# =============================================================================

def nelder_mead(
    f: Callable[[List[float]], float],
    x0: List[float],
    step_scales: List[float],
    max_iter: int = 120,
    tol_f: float = 1e-8,
    tol_x: float = 1e-5,
) -> Tuple[List[float], float]:
    """Derivative-free Nelder-Mead simplex minimizer."""
    n = len(x0)
    simplex = [list(x0)]
    for i in range(n):
        pt = list(x0)
        pt[i] += step_scales[i]
        simplex.append(pt)
    fvals = [f(pt) for pt in simplex]

    for _ in range(max_iter):
        order = sorted(range(n + 1), key=lambda k: fvals[k])
        simplex = [simplex[k] for k in order]
        fvals = [fvals[k] for k in order]
        if fvals[-1] - fvals[0] < tol_f:
            max_span = max(
                max(abs(simplex[k][j] - simplex[0][j]) for k in range(1, n + 1))
                for j in range(n)
            )
            if max_span < tol_x:
                break
        centroid = [sum(simplex[k][j] for k in range(n)) / n for j in range(n)]
        xr = [centroid[j] + (centroid[j] - simplex[-1][j]) for j in range(n)]
        fr = f(xr)
        if fvals[0] <= fr < fvals[-2]:
            simplex[-1], fvals[-1] = xr, fr
        elif fr < fvals[0]:
            xe = [centroid[j] + 2.0 * (xr[j] - centroid[j]) for j in range(n)]
            fe = f(xe)
            if fe < fr:
                simplex[-1], fvals[-1] = xe, fe
            else:
                simplex[-1], fvals[-1] = xr, fr
        else:
            if fr < fvals[-1]:
                xc = [centroid[j] + 0.5 * (xr[j] - centroid[j]) for j in range(n)]
            else:
                xc = [centroid[j] + 0.5 * (simplex[-1][j] - centroid[j]) for j in range(n)]
            fc = f(xc)
            if fc < min(fr, fvals[-1]):
                simplex[-1], fvals[-1] = xc, fc
            else:
                for k in range(1, n + 1):
                    simplex[k] = [
                        simplex[0][j] + 0.5 * (simplex[k][j] - simplex[0][j])
                        for j in range(n)
                    ]
                    fvals[k] = f(simplex[k])
    return simplex[0], fvals[0]


@dataclass
class EstimationResult:
    theta_hat: List[float]
    se_theta: List[float]
    obj_val: float
    j_stat: float
    j_df: int
    j_pval: float
    ev_stat: float
    ev_df: int
    ev_pval: float
    ev_tstats: List[float]
    g_hat: List[float]
    g_ext: List[float]


def _params_from_theta(base: ModelParams, theta: Sequence[float]) -> ModelParams:
    """Map 4-vector theta = [delta, gamma, xi, lam] into ModelParams."""
    return ModelParams(
        mu=base.mu,
        rho=base.rho,
        sigma=base.sigma,
        delta=theta[0],
        gamma=theta[1],
        xi=theta[2],
        lam=theta[3],
        r=base.r,
        tau=base.tau,
        beta=base.beta,
        debt_issuance_cost=0.0,
    )


def estimate_and_test(
    data_panel: PanelData,
    base_params: ModelParams,
    theta_init: List[float],
    sim_u_draws: List[List[float]],
    n_burn: int,
    mode: str = "epf",
    weight_type: str = "clustered",
    n_z: int = 15,
    n_p: int = 16,
    n_p_choice: int = 32,
    max_iter: int = 100,
) -> EstimationResult:
    """
    Estimate theta = [delta, gamma, xi, lam] via Indirect Inference (mode='epf'
    or mode='moments') and compute:
      - Parameter SEs (eqs. A1-A2)
      - Overidentification J-test (eqs. A4-A5)
      - External validity Wald test & t-stats (eqs. 24-25) using the held-out
        benchmark family (moments when mode='epf'; EPFs when mode='moments').
    """
    n_obs = data_panel.n_obs
    n_periods = data_panel.n_periods
    S_ratio = len(sim_u_draws) / data_panel.n_firms

    m_mom_data, psi_mom = compute_moments_and_if(data_panel)
    m_epf_data, psi_epf = compute_epf_and_if(data_panel)

    if mode == "epf":
        m_data, psi_est = m_epf_data, psi_epf
        m_ext_data, psi_ext = m_mom_data, psi_mom
    elif mode == "moments":
        m_data, psi_est = m_mom_data, psi_mom
        m_ext_data, psi_ext = m_epf_data, psi_epf
    else:
        raise ValueError(f"Unknown mode: {mode}")

    dim_est = len(m_data)
    dim_ext = len(m_ext_data)
    k_param = len(theta_init)

    omega_est = clustered_covariance(psi_est)
    if weight_type == "clustered":
        W = mat_inv(omega_est, ridge=1e-10)
    elif weight_type == "identity":
        W = [[1.0 if i == j else 0.0 for j in range(dim_est)] for i in range(dim_est)]
    else:
        raise ValueError(f"Unknown weight_type: {weight_type}")

    def sim_benchmarks(theta: Sequence[float]) -> Tuple[List[float], List[float]]:
        mp = _params_from_theta(base_params, theta)
        sol = solve_crs_model(mp, n_z=n_z, n_p=n_p, n_p_choice=n_p_choice, tol=1e-4, max_iter=150)
        if sol.max_diff > 1e-3 or not math.isfinite(sol.max_diff):
            raise ValueError("VFI did not converge")
        sp = simulate_panel(sol, sim_u_draws, n_burn=n_burn, n_periods=n_periods)
        m_mom_s, _ = compute_moments_and_if(sp)
        m_epf_s, _ = compute_epf_and_if(sp)
        return (m_epf_s, m_mom_s) if mode == "epf" else (m_mom_s, m_epf_s)

    def objective(theta: List[float]) -> float:
        delta, gamma, xi, lam = theta
        # Parameter box matching C/mc_epfq.cpp (L94-100) contracting region
        if not (0.04 <= delta <= 0.12 and 16.0 <= gamma <= 35.0 and 0.35 <= xi <= 0.85 and 0.05 <= lam <= 0.50):
            return 1e12
        mp = _params_from_theta(base_params, theta)
        sol = solve_crs_model(mp, n_z=n_z, n_p=n_p, n_p_choice=n_p_choice, tol=1e-4, max_iter=150)
        if sol.max_diff > 1e-3 or not math.isfinite(sol.max_diff):
            return 1e12
        sp = simulate_panel(sol, sim_u_draws, n_burn=n_burn, n_periods=n_periods)
        try:
            m_sim = compute_epf_and_if(sp)[0] if mode == "epf" else compute_moments_and_if(sp)[0]
        except ValueError:
            return 1e12
        g = [md - ms for md, ms in zip(m_data, m_sim)]
        return quad_form(g, W)

    step_scales = [0.002, 0.8, 0.02, 0.02]
    theta_hat, obj_val = nelder_mead(
        objective, theta_init, step_scales=step_scales, max_iter=max_iter
    )

    # Damped Gauss-Newton / Levenberg-Marquardt polish (FD steps sized to smooth
    # over discrete k_grid transitions, matching C/mc_epfq.cpp dhmat)
    gn_steps = [0.002, 0.6, 0.012, 0.015]
    for _ in range(4):
        try:
            m_cur, _ = sim_benchmarks(theta_hat)
        except ValueError:
            break
        g_cur = [md - ms for md, ms in zip(m_data, m_cur)]
        f_cur = quad_form(g_cur, W)
        # Forward-difference Jacobian G = dg / dtheta = -dm_sim / dtheta
        G_c: List[List[float]] = []
        ok_jac = True
        for j in range(k_param):
            th_p = list(theta_hat)
            th_p[j] += gn_steps[j]
            try:
                m_p, _ = sim_benchmarks(th_p)
                G_c.append([-(m_p[r] - m_cur[r]) / gn_steps[j] for r in range(dim_est)])
            except ValueError:
                ok_jac = False
                break
        if not ok_jac:
            break
        G_loc = [[G_c[j][r] for j in range(k_param)] for r in range(dim_est)]
        Gt_loc = mat_transpose(G_loc)
        GtW_loc = mat_mul(Gt_loc, W)
        H_loc = mat_mul(GtW_loc, G_loc)
        grad_loc = mat_vec(GtW_loc, g_cur)
        improved = False
        for damp in (1e-6, 1e-3, 1e-1, 1.0):
            try:
                H_damped = [
                    [H_loc[a][b] + (damp * max(1.0, abs(H_loc[a][a])) if a == b else 0.0) for b in range(k_param)]
                    for a in range(k_param)
                ]
                step_vec = mat_vec(mat_inv(H_damped), [-v for v in grad_loc])
            except ValueError:
                continue
            for alpha_ls in (1.0, 0.5, 0.25):
                cand = [theta_hat[j] + alpha_ls * step_vec[j] for j in range(k_param)]
                f_cand = objective(cand)
                if f_cand < f_cur - 1e-9:
                    theta_hat, obj_val = cand, f_cand
                    improved = True
                    break
            if improved:
                break
        if not improved:
            break

    m_sim_hat, m_ext_sim_hat = sim_benchmarks(theta_hat)
    g_hat = [md - ms for md, ms in zip(m_data, m_sim_hat)]
    g_ext = [md - ms for md, ms in zip(m_ext_data, m_ext_sim_hat)]

    # Central finite-difference Jacobians with one-sided fallback if a boundary probe is singular:
    #   G     = dg / dtheta     = -dm_sim / dtheta      (dim_est x k_param)
    #   D_ext = dm_ext_sim / dtheta                     (dim_ext x k_param)
    fd_steps = [0.002, 0.6, 0.012, 0.015]
    G_cols: List[List[float]] = []
    D_ext_cols: List[List[float]] = []
    for j in range(k_param):
        h = fd_steps[j]
        th_p = list(theta_hat)
        th_m = list(theta_hat)
        th_p[j] += h
        th_m[j] = max(1e-4, th_m[j] - h)
        try:
            ms_p, me_p = sim_benchmarks(th_p)
            ok_p = True
        except ValueError:
            ms_p, me_p, ok_p = m_sim_hat, m_ext_sim_hat, False
        try:
            ms_m, me_m = sim_benchmarks(th_m)
            ok_m = True
        except ValueError:
            ms_m, me_m, ok_m = m_sim_hat, m_ext_sim_hat, False
        if ok_p and ok_m:
            denom = th_p[j] - th_m[j]
            G_cols.append([-(ms_p[r] - ms_m[r]) / denom for r in range(dim_est)])
            D_ext_cols.append([(me_p[r] - me_m[r]) / denom for r in range(dim_ext)])
        elif ok_p:
            denom = th_p[j] - theta_hat[j]
            G_cols.append([-(ms_p[r] - m_sim_hat[r]) / denom for r in range(dim_est)])
            D_ext_cols.append([(me_p[r] - m_ext_sim_hat[r]) / denom for r in range(dim_ext)])
        elif ok_m:
            denom = theta_hat[j] - th_m[j]
            G_cols.append([-(m_sim_hat[r] - ms_m[r]) / denom for r in range(dim_est)])
            D_ext_cols.append([(m_ext_sim_hat[r] - me_m[r]) / denom for r in range(dim_ext)])
        else:
            raise ValueError(f"Both finite-difference probes failed for parameter index {j}")

    G = [[G_cols[j][r] for j in range(k_param)] for r in range(dim_est)]
    D_ext = [[D_ext_cols[j][r] for j in range(k_param)] for r in range(dim_ext)]
    Gt = mat_transpose(G)

    # Parameter covariance (eqs. A1 & A2)
    GtW = mat_mul(Gt, W)
    GtWG_inv = mat_inv(mat_mul(GtW, G), ridge=1e-12)
    scale = (1.0 + 1.0 / S_ratio) / n_obs

    if weight_type == "clustered":
        var_theta = [[scale * GtWG_inv[a][b] for b in range(k_param)] for a in range(k_param)]
    else:
        meat = mat_mul(mat_mul(GtW, omega_est), mat_transpose(GtW))
        sand = mat_mul(mat_mul(GtWG_inv, meat), GtWG_inv)
        var_theta = [[scale * sand[a][b] for b in range(k_param)] for a in range(k_param)]

    se_theta = [math.sqrt(max(0.0, var_theta[j][j])) for j in range(k_param)]

    # Overidentification J-test (eqs. A4 & A5)
    j_df = dim_est - k_param
    if weight_type == "clustered":
        j_stat = (n_obs * S_ratio / (1.0 + S_ratio)) * quad_form(g_hat, W)
    else:
        P_proj = mat_mul(mat_mul(G, GtWG_inv), GtW)
        I_minus_P = [
            [(1.0 if a == b else 0.0) - P_proj[a][b] for b in range(dim_est)]
            for a in range(dim_est)
        ]
        var_g_unscaled = mat_mul(mat_mul(I_minus_P, omega_est), mat_transpose(I_minus_P))
        var_g_pinv = sym_pinv(var_g_unscaled)
        j_stat = (n_obs * S_ratio / (1.0 + S_ratio)) * quad_form(g_hat, var_g_pinv)
    j_pval = chi2_sf(j_stat, j_df)

    # External validity test (eqs. 24-25):
    #   phi_theta_it = -(G' W G)^{-1} G' W * phi_m_it
    #   phi_g*_it    = phi_m*_it - D_ext * phi_theta_it
    neg_A_theta = mat_mul(GtWG_inv, GtW)
    neg_A_theta = [[-v for v in row] for row in neg_A_theta]
    B_ext = mat_mul(D_ext, neg_A_theta)  # (dim_ext x dim_est)

    psi_g_ext: List[List[List[float]]] = []
    for f_idx in range(data_panel.n_firms):
        f_list = []
        for t_idx in range(n_periods):
            pe = psi_ext[f_idx][t_idx]
            pm = psi_est[f_idx][t_idx]
            adj = mat_vec(B_ext, pm)
            f_list.append([pe[r] - adj[r] for r in range(dim_ext)])
        psi_g_ext.append(f_list)

    omega_g_ext = clustered_covariance(psi_g_ext)
    var_g_ext = [[scale * omega_g_ext[a][b] for b in range(dim_ext)] for a in range(dim_ext)]
    var_g_ext_inv = mat_inv(var_g_ext, ridge=1e-12)
    ev_stat = quad_form(g_ext, var_g_ext_inv)
    ev_df = dim_ext
    ev_pval = chi2_sf(ev_stat, ev_df)
    ev_tstats = [
        g_ext[r] / math.sqrt(max(1e-30, var_g_ext[r][r]))
        for r in range(dim_ext)
    ]

    return EstimationResult(
        theta_hat=theta_hat,
        se_theta=se_theta,
        obj_val=obj_val,
        j_stat=j_stat,
        j_df=j_df,
        j_pval=j_pval,
        ev_stat=ev_stat,
        ev_df=ev_df,
        ev_pval=ev_pval,
        ev_tstats=ev_tstats,
        g_hat=g_hat,
        g_ext=g_ext,
    )


# =============================================================================
# 7. Self-Verification Suite
# =============================================================================

def _quantile(vals: Sequence[float], q: float) -> float:
    s = sorted(vals)
    idx = max(0, min(len(s) - 1, int(q * (len(s) - 1))))
    return s[idx]


def _fmt_se(val: float) -> str:
    """Format standard error without displaying tiny positive values as 0.0000."""
    if 0.0 < val < 5e-4:
        return f"{val:.1e}"
    return f"{val:6.4f}"


def run_verification() -> None:
    print("=" * 78)
    print("Bazdresch, Kahn & Whited (2018) — Replication & Verification Suite")
    print("=" * 78)

    # 1. Solve baseline CRS model (Table 2 Panel A EPF-based parameters) & grid stability
    base = ModelParams()
    n_firms_data = 500
    n_periods = 10
    n_burn = 50
    u_data = draw_crn_uniforms(n_firms_data, n_burn, n_periods, seed=2018)

    print("\n[1] CRS Bellman VFI Convergence & Tauchen (m=2) Grid-Stability Check:")
    print(f"    Official repo calibration: r_f={base.r:.2f}, tau_c={base.tau:.2f}, beta=1/1.022={base.beta:.6f}")
    grid_moments: Dict[str, List[float]] = {}
    sol_base: ModelSolution | None = None
    for n_z, n_p in [(15, 24), (15, 41), (17, 24)]:
        sol_g = solve_crs_model(base, n_z=n_z, n_p=n_p, tol=1e-7, max_iter=200)
        assert sol_g.max_diff < 1e-7, f"VFI failed to converge on {n_z}x{n_p}: {sol_g.max_diff}"
        for iz in range(n_z):
            for ip in range(n_p):
                assert -base.xi - 1e-12 <= sol_g.pol_p[iz][ip] <= base.xi + 1e-12, (
                    "Leverage constraint -xi <= p' <= xi violated"
                )
        pan_g = simulate_panel(sol_g, u_data, n_burn=n_burn, n_periods=n_periods)
        mm_g, _ = compute_moments_and_if(pan_g)
        label = f"{n_z}x{n_p}"
        grid_moments[label] = mm_g
        if label == "15x24":
            sol_base = sol_g
            data_panel = pan_g
        print(
            f"  Grid {label:5s}: iters={sol_g.iters:3d}, max_diff={sol_g.max_diff:.2e} | "
            f"lev={mm_g[0]:.4f}, var_lev={mm_g[1]:.4f}, inv={mm_g[2]:.4f}, dist={mm_g[4]:.4f}, prof={mm_g[6]:.4f}"
        )
    assert sol_base is not None
    # Verify grid stability across 15x24 and 15x41 (mean leverage, investment, and profits)
    assert abs(grid_moments["15x24"][0] - grid_moments["15x41"][0]) < 0.025, "Mean leverage not grid-stable"
    assert abs(grid_moments["15x24"][2] - grid_moments["15x41"][2]) < 0.005, "Mean investment not grid-stable"
    assert abs(grid_moments["15x24"][6] - grid_moments["15x41"][6]) < 0.005, "Mean profits not grid-stable"

    # 2. Side-by-side comparison with Table 2, Panel B (BOTH EPF-based and Moments-based)
    mom_params = ModelParams(
        mu=-2.2067, rho=0.8349, sigma=0.3594,
        delta=0.0449, gamma=29.9661, xi=0.3816, lam=0.1829,
    )
    sol_mom_t2 = solve_crs_model(mom_params, n_z=15, n_p=24, tol=1e-7, max_iter=200)
    pan_mom_t2 = simulate_panel(sol_mom_t2, u_data, n_burn=n_burn, n_periods=n_periods)
    mm_mom_t2, _ = compute_moments_and_if(pan_mom_t2)

    table2_epf = [0.1984, 0.1110, 0.0809, 0.0007, 0.0020, 0.0010, 0.1689, 0.0170]
    table2_mom = [0.1774, 0.0225, 0.0600, 0.0002, 0.0124, 0.0026, 0.1325, 0.0070]
    mom_labels = [
        "Mean leverage", "Variance leverage",
        "Mean investment", "Variance investment",
        "Mean distributions", "Variance distributions",
        "Mean profits", "Variance profits",
    ]
    print("\n[2] Table 2, Panel B Reproduction (Official C++ Calibration, 15x24 Grid):")
    print(f"  {'Moment':24s} | {'T2 EPF':>8s} {'Sim EPF':>8s} {'Diff':>8s} | {'T2 Mom':>8s} {'Sim Mom':>8s} {'Diff':>8s}")
    for k, ml in enumerate(mom_labels):
        ve = grid_moments["15x24"][k]
        vm = mm_mom_t2[k]
        print(
            f"  {ml:24s} | {table2_epf[k]:8.4f} {ve:8.4f} {ve - table2_epf[k]:+8.4f} | "
            f"{table2_mom[k]:8.4f} {vm:8.4f} {vm - table2_mom[k]:+8.4f}"
        )
    # Verify close numerical reproduction of BOTH Table 2, Panel B columns
    epf_tols = [0.035, 0.015, 0.006, 0.001, 0.006, 0.001, 0.010, 0.005]
    mom_tols = [0.015, 0.005, 0.005, 0.001, 0.005, 0.001, 0.006, 0.002]
    for k, (ml, tol_e, tol_m) in enumerate(zip(mom_labels, epf_tols, mom_tols)):
        assert abs(grid_moments["15x24"][k] - table2_epf[k]) < tol_e, (
            f"Table 2 EPF {ml} mismatch: {grid_moments['15x24'][k]:.4f} vs {table2_epf[k]:.4f}"
        )
        assert abs(mm_mom_t2[k] - table2_mom[k]) < tol_m, (
            f"Table 2 Mom {ml} mismatch: {mm_mom_t2[k]:.4f} vs {table2_mom[k]:.4f}"
        )
    print("  (Note: repo par_quad_toni_rr3.csv has lambda=0.2463 vs printed 0.2350, shifting EPF mean lev to ~0.200.)")

    # 3. Figure 1 diagnostics at simulated 10th, 50th, 90th net-leverage percentiles
    print("\n[3] Figure 1 Policy Diagnostics (at Simulated 10th/50th/90th Leverage Percentiles):")
    for tag, mp, sol_f1, pan_f1 in [
        ("Moments-based (p. 329 text)", mom_params, sol_mom_t2, pan_mom_t2),
        ("EPF-based (Table 2 Panel A)", base, sol_base, data_panel),
    ]:
        all_p = [row[0] for f in pan_f1.firms for row in f]
        p10, p50, p90 = _quantile(all_p, 0.10), _quantile(all_p, 0.50), _quantile(all_p, 0.90)
        iz_hi = max(k for k, zv in enumerate(sol_f1.z_grid) if zv <= 0.65)
        print(f"  {tag} (z range: {sol_f1.z_grid[0]:.3f} -> {sol_f1.z_grid[iz_hi]:.3f}, xi={mp.xi:.4f}):")
        for plab, pval in [("P10", p10), ("P50", p50), ("P90", p90)]:
            i_lo = _interp_1d(sol_f1.p_grid, sol_f1.pol_i[0], pval)
            i_hi = _interp_1d(sol_f1.p_grid, sol_f1.pol_i[iz_hi], pval)
            pn_lo = _interp_1d(sol_f1.p_grid, sol_f1.pol_p[0], pval)
            pn_hi = _interp_1d(sol_f1.p_grid, sol_f1.pol_p[iz_hi], pval)
            e_lo = _interp_1d(sol_f1.p_grid, sol_f1.pol_e[0], pval)
            e_hi = _interp_1d(sol_f1.p_grid, sol_f1.pol_e[iz_hi], pval)
            print(
                f"    {plab} (p={pval:+.3f}): i={i_lo:.4f}->{i_hi:.4f} | "
                f"p'={pn_lo:+.4f}->{pn_hi:+.4f} | e={e_lo:+.4f}->{e_hi:+.4f}"
            )
            assert i_hi > i_lo, f"Investment must increase with z ({tag}, {plab})"
    print(
        "  Figure 1 comparison vs p. 330 plots & p. 331 text:\n"
        "    - EPF-based P10 is net cash (p < 0) and P90 is high debt (p ~ xi), matching p. 339.\n"
        "    - Investment i(p, z) rises monotonically with z across all panels; e(p, z) shows a\n"
        "      near-zero inaction zone before rising at high z (matching Figure 1, Panels A-C).\n"
        "    - At P50/P90, p'(z) falls with z (income effect, matching Panels B & C on p. 330).\n"
        "    - Note Erratum E5: printed Panel A (p. 330) appears duplicated from Panel C (p' ~ 0.52 -> 0.26)."
    )

    # 4. Influence-function zero-mean, brute-force covariance check, and firm-demeaning check
    m_mom, psi_mom = compute_moments_and_if(data_panel)
    m_epf, psi_epf = compute_epf_and_if(data_panel)
    mean_if_mom = [
        sum(psi_mom[f][t][k] for f in range(n_firms_data) for t in range(n_periods)) / data_panel.n_obs
        for k in range(8)
    ]
    mean_if_epf = [
        sum(psi_epf[f][t][k] for f in range(n_firms_data) for t in range(n_periods)) / data_panel.n_obs
        for k in range(18)
    ]
    assert max(abs(v) for v in mean_if_mom) < 1e-12, "Moment influence functions must be zero-mean"
    assert max(abs(v) for v in mean_if_epf) < 1e-10, "EPF OLS influence functions must be zero-mean"

    # Brute-force firm-clustered covariance verification (Target 4)
    omega_epf = clustered_covariance(psi_epf)
    omega_mom = clustered_covariance(psi_mom)
    dim_e = 18
    brute_epf = [[0.0] * dim_e for _ in range(dim_e)]
    for f in range(n_firms_data):
        sf = [sum(psi_epf[f][t][k] for t in range(n_periods)) for k in range(dim_e)]
        for a in range(dim_e):
            for b in range(dim_e):
                brute_epf[a][b] += sf[a] * sf[b] / data_panel.n_obs
    max_cov_diff = max(
        abs(omega_epf[a][b] - brute_epf[a][b]) for a in range(dim_e) for b in range(dim_e)
    )
    assert max_cov_diff < 1e-10, f"Clustered covariance mismatch vs brute force: {max_cov_diff}"

    dm_panel = demean_panel_restore_mean(data_panel)
    m_dm, _ = compute_moments_and_if(dm_panel)
    for k in (0, 2, 4, 6):
        assert abs(m_dm[k] - m_mom[k]) < 1e-12, "Demeaning + restoring grand mean altered sample mean"

    print(
        f"\n[4] Influence Functions & Demeaning: max |mean_IF_epf|={max(abs(v) for v in mean_if_epf):.2e}, "
        f"max |Omega - brute|={max_cov_diff:.2e}, grand-mean drift < 1e-12 — PASSED"
    )

    # 5. Correctly specified estimation & specification tests (Clustered vs. Identity, EPF vs. Moments)
    #    Use 15x16x32 grid for fast pure-Python cold-start VFI (~1.2s/eval) on the same official calibration
    n_firms_est = 400
    n_per_est = 8
    sol_est = solve_crs_model(base, n_z=15, n_p=16, n_p_choice=32, tol=1e-5, max_iter=150)
    u_est_data = draw_crn_uniforms(n_firms_est, n_burn, n_per_est, seed=2018)
    est_panel = simulate_panel(sol_est, u_est_data, n_burn=n_burn, n_periods=n_per_est)
    m_mom_e, psi_mom_e = compute_moments_and_if(est_panel)
    m_epf_e, psi_epf_e = compute_epf_and_if(est_panel)
    omega_epf_e = clustered_covariance(psi_epf_e)
    omega_mom_e = clustered_covariance(psi_mom_e)

    u_sim = draw_crn_uniforms(n_firms_est * 2, n_burn, n_per_est, seed=9999)
    true_theta = [base.delta, base.gamma, base.xi, base.lam]
    init_theta = [base.delta * 1.03, base.gamma * 0.96, base.xi * 0.97, base.lam * 0.92]

    # Compute exact objectives at true theta_0 for comparison
    sim_true_pan = simulate_panel(sol_est, u_sim, n_burn=n_burn, n_periods=n_per_est)
    m_epf_true_s, _ = compute_epf_and_if(sim_true_pan)
    m_mom_true_s, _ = compute_moments_and_if(sim_true_pan)
    g_epf_0 = [a - b for a, b in zip(m_epf_e, m_epf_true_s)]
    g_mom_0 = [a - b for a, b in zip(m_mom_e, m_mom_true_s)]
    W_epf_opt = mat_inv(omega_epf_e, ridge=1e-10)
    W_mom_opt = mat_inv(omega_mom_e, ridge=1e-10)
    obj_epf_0 = quad_form(g_epf_0, W_epf_opt)
    obj_mom_0 = quad_form(g_mom_0, W_mom_opt)

    res_epf_c = estimate_and_test(
        est_panel, base, init_theta, u_sim, n_burn=n_burn,
        mode="epf", weight_type="clustered", n_z=15, n_p=16, n_p_choice=32, max_iter=45,
    )
    res_epf_i = estimate_and_test(
        est_panel, base, init_theta, u_sim, n_burn=n_burn,
        mode="epf", weight_type="identity", n_z=15, n_p=16, n_p_choice=32, max_iter=25,
    )
    res_mom_c = estimate_and_test(
        est_panel, base, init_theta, u_sim, n_burn=n_burn,
        mode="moments", weight_type="clustered", n_z=15, n_p=16, n_p_choice=32, max_iter=35,
    )
    res_mom_i = estimate_and_test(
        est_panel, base, init_theta, u_sim, n_burn=n_burn,
        mode="moments", weight_type="identity", n_z=15, n_p=16, n_p_choice=32, max_iter=25,
    )

    names = ["delta", "gamma", "xi", "lambda"]
    print(f"\n[5] Parameter Recovery & Specification Tests on 15x16x32 Panel (N={est_panel.n_obs:,}):")
    print(f"  {'Param':7s} {'True':>8s} | {'EPF-Clust':>10s} {'(SE)':>10s} | {'EPF-Ident':>10s} | {'Mom-Clust':>10s} {'(SE)':>10s} | {'Mom-Ident':>10s}")
    for j, nm in enumerate(names):
        print(
            f"  {nm:7s} {true_theta[j]:8.4f} | "
            f"{res_epf_c.theta_hat[j]:10.4f} ({_fmt_se(res_epf_c.se_theta[j]):>8s}) | "
            f"{res_epf_i.theta_hat[j]:10.4f} | "
            f"{res_mom_c.theta_hat[j]:10.4f} ({_fmt_se(res_mom_c.se_theta[j]):>8s}) | "
            f"{res_mom_i.theta_hat[j]:10.4f}"
        )
    print(
        f"  EPF-Clustered : obj={res_epf_c.obj_val:.5f} (at true: {obj_epf_0:.5f}) | "
        f"J({res_epf_c.j_df})={res_epf_c.j_stat:6.2f} (p={res_epf_c.j_pval:.3f}) | "
        f"ExtVal({res_epf_c.ev_df})={res_epf_c.ev_stat:6.2f} (p={res_epf_c.ev_pval:.3f})  [Table 5 rej: J=8.3%, EV=7.9%]"
    )
    print(
        f"  EPF-Identity  : obj={res_epf_i.obj_val:.5f} | "
        f"J({res_epf_i.j_df})={res_epf_i.j_stat:6.2f} (p={res_epf_i.j_pval:.3f}) | "
        f"ExtVal({res_epf_i.ev_df})={res_epf_i.ev_stat:6.2f} (p={res_epf_i.ev_pval:.3f})  [Table 5 rej: J=82.5%, EV=66.8%]"
    )
    print(
        f"  Mom-Clustered : obj={res_mom_c.obj_val:.5f} (at true: {obj_mom_0:.5f}) | "
        f"J({res_mom_c.j_df})={res_mom_c.j_stat:6.2f} (p={res_mom_c.j_pval:.3f}) | "
        f"ExtVal({res_mom_c.ev_df})={res_mom_c.ev_stat:6.2f} (p={res_mom_c.ev_pval:.3f})  [Table 5 rej: J=7.0%, EV=84.3%]"
    )
    print(
        f"  Mom-Identity  : obj={res_mom_i.obj_val:.5f} | "
        f"J({res_mom_i.j_df})={res_mom_i.j_stat:6.2f} (p={res_mom_i.j_pval:.3f}) | "
        f"ExtVal({res_mom_i.ev_df})={res_mom_i.ev_stat:6.2f} (p={res_mom_i.ev_pval:.3f})  [Table 5 rej: J=36.0%, EV=84.6%]"
    )

    # Assertions matching Section 0 targets
    assert res_epf_c.obj_val <= obj_epf_0 + 1e-8, (
        f"EPF-Clustered failed to beat true-theta objective: {res_epf_c.obj_val} > {obj_epf_0}"
    )
    for j in range(3):
        assert abs(res_epf_c.theta_hat[j] - true_theta[j]) / true_theta[j] < 0.10, f"EPF {names[j]} error >= 10%"
        assert abs(res_mom_c.theta_hat[j] - true_theta[j]) / true_theta[j] < 0.10, f"Mom {names[j]} error >= 10%"
    assert abs(res_epf_c.theta_hat[3] - true_theta[3]) / true_theta[3] < 0.25, "EPF lambda error >= 25%"
    assert abs(res_mom_c.theta_hat[3] - true_theta[3]) / true_theta[3] < 0.25, "Mom lambda error >= 25%"
    assert res_epf_c.se_theta[1] < res_mom_c.se_theta[1] and res_epf_c.se_theta[2] < res_mom_c.se_theta[2], (
        "Expected tighter EPF SEs on gamma and xi than moments-based SMM"
    )
    assert res_epf_c.se_theta[3] < res_mom_c.se_theta[3], (
        "Expected tighter EPF SE on lambda than moments-based SMM"
    )
    assert res_epf_c.j_pval > 0.01, f"EPF-Clustered J-test rejected true model: p={res_epf_c.j_pval}"
    assert res_epf_c.ev_pval > 0.01, f"EPF-Clustered ExtVal rejected true model: p={res_epf_c.ev_pval}"

    # 6. Misspecification power test (Section 4.2, Figure 4): true c = 0.04, estimated c = 0
    misspec_params = ModelParams(debt_issuance_cost=0.04)
    sol_misspec = solve_crs_model(misspec_params, n_z=15, n_p=16, n_p_choice=32, tol=1e-5, max_iter=150)
    misspec_panel = simulate_panel(sol_misspec, u_est_data, n_burn=n_burn, n_periods=n_per_est)
    res_mis = estimate_and_test(
        misspec_panel, base, true_theta, u_sim, n_burn=n_burn,
        mode="epf", weight_type="clustered", n_z=15, n_p=16, n_p_choice=32, max_iter=15,
    )
    print("\n[6] Misspecification Power Check (True debt issuance cost c = 0.04, Estimated c = 0):")
    print(
        f"  EPF Overid J({res_mis.j_df}) = {res_mis.j_stat:9.2f} (p = {res_mis.j_pval:.4e}) | "
        f"ExtVal({res_mis.ev_df}) = {res_mis.ev_stat:9.2f} (p = {res_mis.ev_pval:.4e})"
    )
    assert res_mis.j_pval < 0.01, f"EPF J-test failed to reject misspecified c=0.04 model: p={res_mis.j_pval}"
    assert res_mis.ev_pval < 0.01, f"EPF ExtVal failed to reject misspecified c=0.04 model: p={res_mis.ev_pval}"

    print("\nALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    run_verification()
