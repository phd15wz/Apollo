"""Replication of Robert C. Merton (1969),
"Lifetime Portfolio Selection under Uncertainty: The Continuous-Time Case",
The Review of Economics and Statistics, Vol. 51, No. 3 (Aug. 1969), pp. 247-257.

Zero external dependencies (Python standard library only).

Reproduces and verifies:
- Section IV: Finite-horizon CRRA solution, Bernoulli ODE (23) vs. (26), log utility (fn. 6)
- Section V: Bequest regimes (Figure 1), V(t) dynamics (30)-(31), hump saving (13'), (32)-(33)
- Section VI: Infinite-horizon HJB (35)-(36), transversality (39)-(41), analytical Note E8
- Section VII: Separation theorem (29'), (44)-(46), Hicks-Slutsky (47)-(55), Figure 2 (56)-(57)
- Section VIII: Multi-asset CRRA extension (58)-(60) with covariance matrix Omega
- Section IX: CARA solution (*''), (61)-(65), zero substitution effect for theta != r
- Footnote 10: Optional Kuhn-Tucker bounds w_bounds with explicit boundary-hit reporting
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Callable


# ---------------------------------------------------------------------------
# Parameters & Portfolio Constraints
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MertonCRRAParams:
    """Parameters for the two-asset CRRA lifetime consumption-portfolio model."""

    a: float = 0.10
    r: float = 0.04
    sigma: float = 0.20
    rho: float = 0.05
    gamma: float = -1.0
    T: float = 20.0
    w0: float = 100.0
    epsilon: float = 0.0
    w_bounds: tuple[float, float] | None = None
    nu_zero_tol: float = 1e-12

    def __post_init__(self) -> None:
        if self.sigma <= 0.0:
            raise ValueError("sigma must be positive.")
        if self.gamma >= 1.0:
            raise ValueError("gamma must be strictly less than 1.")
        if self.T <= 0.0:
            raise ValueError("T must be positive.")
        if self.w0 <= 0.0:
            raise ValueError("w0 must be positive.")
        if self.epsilon < 0.0:
            raise ValueError("epsilon must be nonnegative.")
        if self.nu_zero_tol <= 0.0:
            raise ValueError("nu_zero_tol must be positive.")
        if self.w_bounds is not None and self.w_bounds[0] > self.w_bounds[1]:
            raise ValueError("w_bounds must satisfy lower <= upper.")

    @property
    def delta(self) -> float:
        """Pratt coefficient of relative risk aversion: delta = 1 - gamma > 0."""
        return 1.0 - self.gamma

    @property
    def w_unconstrained(self) -> float:
        """Unconstrained optimal risky share from eqs. (25), (29'), (43)."""
        return (self.a - self.r) / (self.sigma**2 * self.delta)

    @property
    def bound_hit(self) -> str | None:
        """Return 'lower', 'upper', or None if unconstrained / strictly interior."""
        if self.w_bounds is None:
            return None
        w_raw = self.w_unconstrained
        lo, hi = self.w_bounds
        if w_raw <= lo:
            return "lower"
        if w_raw >= hi:
            return "upper"
        return None

    @property
    def w_star(self) -> float:
        """Optimal risky share, clamped to w_bounds when provided (Footnote 10)."""
        w_raw = self.w_unconstrained
        if self.w_bounds is None:
            return w_raw
        lo, hi = self.w_bounds
        return min(max(w_raw, lo), hi)

    @property
    def a_star(self) -> float:
        """Expected return of optimal composite portfolio (eq. 44 when unconstrained)."""
        return self.w_star * (self.a - self.r) + self.r

    @property
    def sigma_star_sq(self) -> float:
        """Variance per unit time of optimal composite portfolio (eq. 45 when unconstrained)."""
        return (self.w_star**2) * (self.sigma**2)

    @property
    def mu(self) -> float:
        """Auxiliary constant mu in Bernoulli ODE (23) (exact under constrained w_star too)."""
        return self.rho - self.gamma * (self.a_star - 0.5 * self.delta * self.sigma_star_sq)

    @property
    def nu(self) -> float:
        """Characteristic rate nu = mu / (1 - gamma) from eq. (26) / eq. (40)."""
        return self.mu / self.delta


@dataclass(frozen=True)
class MertonCARAParams:
    """Parameters for the two-asset infinite-horizon CARA model (Section IX)."""

    a: float = 0.10
    r: float = 0.04
    sigma: float = 0.20
    rho: float = 0.05
    eta: float = 0.02

    def __post_init__(self) -> None:
        if self.sigma <= 0.0:
            raise ValueError("sigma must be positive.")
        if self.eta <= 0.0:
            raise ValueError("eta must be positive.")
        if self.r == 0.0:
            raise ValueError("r must be nonzero for eqs. (62)-(65).")

    @property
    def q(self) -> float:
        """Exponent parameter q = eta * r from eq. (62)."""
        return self.eta * self.r

    @property
    def p_const(self) -> float:
        """Scale parameter p from eq. (63)."""
        sharpe_sq = ((self.a - self.r) ** 2) / (self.sigma**2)
        return math.exp((self.r - self.rho - 0.5 * sharpe_sq) / self.r)

    def value_function(self, w: float) -> float:
        """Current-value function J(W) = -(p/q) * exp(-qW) from eq. (61)."""
        return -(self.p_const / self.q) * math.exp(-self.q * w)

    def consumption(self, w: float) -> float:
        """Optimal affine consumption rule C*(W) from eq. (64)."""
        sharpe_sq = ((self.a - self.r) ** 2) / (self.sigma**2)
        intercept = (self.rho - self.r + 0.5 * sharpe_sq) / (self.eta * self.r)
        return self.r * w + intercept

    def portfolio_weight(self, w: float) -> float:
        """Optimal risky share w*(W) from eq. (65)."""
        if w <= 0.0:
            raise ValueError("wealth w must be positive for portfolio weight.")
        return (self.a - self.r) / (self.eta * self.r * (self.sigma**2) * w)

    def dollar_risky(self, w: float) -> float:
        """Constant dollar allocation w*(W) * W in the risky asset (Section IX)."""
        return self.portfolio_weight(w) * w

    def hjb_residual(self, w: float) -> float:
        """Residual of stationary CARA HJB eq. (17'') in system (*'')."""
        j = self.value_function(w)
        jp = self.p_const * math.exp(-self.q * w)
        jpp = -self.q * jp
        sharpe_sq = ((self.a - self.r) ** 2) / (self.sigma**2)
        return (
            -jp / self.eta
            - self.rho * j
            + jp * self.r * w
            + (jp / self.eta) * math.log(jp)
            - 0.5 * sharpe_sq * (jp**2) / jpp
        )


# ---------------------------------------------------------------------------
# Generic Numerical Utilities (Pure Stdlib)
# ---------------------------------------------------------------------------


def _require(condition: bool, message: str = "Verification check failed.") -> None:
    """Explicit runtime check that remains active under Python -O."""
    if not condition:
        raise AssertionError(message)


def rk4_integrate_backward(
    rhs: Callable[[float, float], float],
    t_end: float,
    t_start: float,
    y_end: float,
    n_steps: int,
) -> list[tuple[float, float]]:
    """Integrate dy/dt = rhs(t, y) backward from t_end to t_start via RK4."""
    if n_steps <= 0:
        raise ValueError("n_steps must be positive.")
    dt = (t_start - t_end) / n_steps  # negative step
    t = t_end
    y = y_end
    path = [(t, y)]
    for step in range(n_steps):
        t_next = t_start if step == n_steps - 1 else t_end + (step + 1) * dt
        t_mid = 0.5 * (t + t_next)
        k1 = rhs(t, y)
        k2 = rhs(t_mid, y + 0.5 * dt * k1)
        k3 = rhs(t_mid, y + 0.5 * dt * k2)
        k4 = rhs(t_next, y + dt * k3)
        y = y + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        t = t_next
        path.append((t, y))
    return path


def solve_linear_system(mat: list[list[float]], rhs: list[float]) -> list[float]:
    """Solve A x = b via Gaussian elimination with partial pivoting."""
    n = len(rhs)
    if len(mat) != n or any(len(row) != n for row in mat):
        raise ValueError("Matrix must be square and match rhs length.")
    a = [row[:] + [rhs[i]] for i, row in enumerate(mat)]
    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot_row][col]) < 1e-15:
            raise ValueError("Matrix is singular or nearly singular.")
        a[col], a[pivot_row] = a[pivot_row], a[col]
        pivot = a[col][col]
        for j in range(col, n + 1):
            a[col][j] /= pivot
        for row in range(n):
            if row == col:
                continue
            factor = a[row][col]
            if factor != 0.0:
                for j in range(col, n + 1):
                    a[row][j] -= factor * a[col][j]
    return [a[i][n] for i in range(n)]


def cholesky_check_spd(omega: list[list[float]], sym_tol: float = 1e-12) -> list[list[float]]:
    """Verify symmetry and positive definiteness via Cholesky factorization."""
    n = len(omega)
    if n == 0 or any(len(row) != n for row in omega):
        raise ValueError("Omega must be a nonempty square matrix.")
    for i in range(n):
        for j in range(n):
            if abs(omega[i][j] - omega[j][i]) > sym_tol:
                raise ValueError("Omega is not symmetric.")
    chol = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(chol[i][k] * chol[j][k] for k in range(j))
            if i == j:
                diag = omega[i][i] - s
                if diag <= 0.0:
                    raise ValueError("Omega is not positive definite.")
                chol[i][j] = math.sqrt(diag)
            else:
                chol[i][j] = (omega[i][j] - s) / chol[j][j]
    return chol


# ---------------------------------------------------------------------------
# Section IV: Finite-Horizon CRRA Solution & Bernoulli ODE (22)-(29)
# ---------------------------------------------------------------------------


def g_factor_finite(t: float, p: MertonCRRAParams) -> float:
    """Compute g(t) = [1 + (nu*epsilon - 1)*exp(nu*(t - T))] / nu (eq. 26 inner factor)."""
    if t < 0.0 or t > p.T:
        raise ValueError(f"t={t} must lie in [0, T={p.T}].")
    dt_rem = p.T - t
    if abs(p.nu) <= p.nu_zero_tol:
        # Smooth Taylor expansion around nu = 0 avoids 0/0 cancellation.
        val = (
            dt_rem
            + p.epsilon
            - p.nu * p.epsilon * dt_rem
            - 0.5 * p.nu * (dt_rem**2)
            + (p.nu**2) * (dt_rem**2) * (0.5 * p.epsilon + dt_rem / 6.0)
        )
    else:
        val = p.epsilon * math.exp(-p.nu * dt_rem) - math.expm1(-p.nu * dt_rem) / p.nu
    if val < -1e-15:
        raise ValueError(f"Condition (27) violated at t={t}: g(t)={val}.")
    return max(val, 0.0)


def b_closed_form(t: float, p: MertonCRRAParams) -> float:
    """Closed-form time-varying coefficient b(t) from eq. (26)."""
    return g_factor_finite(t, p) ** p.delta


def propensity_finite(t: float, p: MertonCRRAParams) -> float:
    """Optimal propensity to consume V(t) = C*(t)/W(t) from eq. (28) / fn. 6."""
    g = g_factor_finite(t, p)
    if g == 0.0:
        return math.inf
    return 1.0 / g


def consumption_finite(w: float, t: float, p: MertonCRRAParams) -> float:
    """Optimal consumption flow C*(t) = V(t) * W(t) from eq. (28)."""
    return propensity_finite(t, p) * w


def log_utility_additive_h(t: float, p: MertonCRRAParams, n_steps: int = 4000) -> float:
    """Additive term h(t) in I[W, t] = exp(-rho*t) * [g(t)*log(W) + h(t)] for gamma = 0."""
    if p.gamma != 0.0:
        raise ValueError("log_utility_additive_h is defined only for gamma = 0.")
    t_end = p.T if p.epsilon > 0.0 else p.T - 0.05
    if t > t_end:
        raise ValueError(f"t={t} exceeds integration end {t_end}.")
    drift_log = p.a_star - 0.5 * p.sigma_star_sq

    def rhs(s: float, h_val: float) -> float:
        s_clamped = min(max(s, 0.0), p.T)
        g_s = g_factor_finite(s_clamped, p)
        return p.rho * h_val + math.log(g_s) + 1.0 - g_s * drift_log

    path = rk4_integrate_backward(rhs, t_end=t_end, t_start=t, y_end=0.0, n_steps=n_steps)
    return path[-1][1]


def value_function_finite(w: float, t: float, p: MertonCRRAParams) -> float:
    """Optimal value function I[W, t] from eq. (22) (or log limit for gamma = 0)."""
    if w <= 0.0:
        raise ValueError("wealth w must be positive.")
    disc = math.exp(-p.rho * t)
    if p.gamma == 0.0:
        g_t = g_factor_finite(t, p)
        h_t = log_utility_additive_h(t, p)
        return disc * (g_t * math.log(w) + h_t)
    return disc * (b_closed_form(t, p) / p.gamma) * (w**p.gamma)


def solve_bernoulli_ode_rk4(
    p: MertonCRRAParams,
    t_end: float | None = None,
    n_steps: int = 4000,
) -> list[tuple[float, float]]:
    """Integrate Bernoulli ODE (23) backward via RK4."""
    if t_end is None:
        t_end = p.T if p.epsilon > 0.0 else p.T - 0.05
    b_end = (p.epsilon**p.delta) if (p.epsilon > 0.0 and t_end == p.T) else b_closed_form(t_end, p)
    exp_pow = -p.gamma / p.delta

    def rhs(_t: float, b_val: float) -> float:
        return p.mu * b_val - p.delta * (b_val**exp_pow)

    return rk4_integrate_backward(rhs, t_end=t_end, t_start=0.0, y_end=b_end, n_steps=n_steps)


def hjb_residual_finite(
    w: float,
    t: float,
    p: MertonCRRAParams,
    fd_eps: float = 1e-5,
) -> float:
    """Evaluate residual of finite-horizon HJB PDE (17') at (w, t)."""
    c_star = consumption_finite(w, t, p)
    w_star = p.w_star
    disc = math.exp(-p.rho * t)
    if p.gamma == 0.0:
        g_t = g_factor_finite(t, p)
        g_dot = p.rho * g_t - 1.0
        drift_log = p.a_star - 0.5 * p.sigma_star_sq
        h_t = log_utility_additive_h(t, p)
        h_dot = p.rho * h_t + math.log(g_t) + 1.0 - g_t * drift_log
        i_t = disc * ((g_dot - p.rho * g_t) * math.log(w) + (h_dot - p.rho * h_t))
        i_w = disc * g_t / w
        i_ww = -disc * g_t / (w**2)
        u_c = math.log(c_star)
    else:
        b_t = b_closed_form(t, p)
        b_dot = p.mu * b_t - p.delta * (b_t ** (-p.gamma / p.delta))
        i_t = disc * ((b_dot - p.rho * b_t) / p.gamma) * (w**p.gamma)
        i_w = disc * b_t * (w ** (p.gamma - 1.0))
        i_ww = disc * b_t * (p.gamma - 1.0) * (w ** (p.gamma - 2.0))
        u_c = (c_star**p.gamma) / p.gamma

    _ = fd_eps  # retained in signature for interface parity with FD checks
    return (
        disc * u_c
        + i_t
        + i_w * (p.a_star * w - c_star)
        + 0.5 * i_ww * p.sigma_star_sq * (w**2)
    )


def hjb_residual_finite_fd(
    w: float,
    t: float,
    p: MertonCRRAParams,
    dt_fd: float = 1e-4,
    dw_fd: float = 1e-2,
) -> float:
    """Central finite-difference residual check of HJB PDE (17')."""
    c_star = consumption_finite(w, t, p)
    disc = math.exp(-p.rho * t)
    u_c = math.log(c_star) if p.gamma == 0.0 else (c_star**p.gamma) / p.gamma
    if t - dt_fd < 0.0:
        i_t = (
            -3.0 * value_function_finite(w, t, p)
            + 4.0 * value_function_finite(w, t + dt_fd, p)
            - value_function_finite(w, t + 2.0 * dt_fd, p)
        ) / (2.0 * dt_fd)
    else:
        i_t = (value_function_finite(w, t + dt_fd, p) - value_function_finite(w, t - dt_fd, p)) / (
            2.0 * dt_fd
        )
    vp = value_function_finite(w + dw_fd, t, p)
    v0 = value_function_finite(w, t, p)
    vm = value_function_finite(w - dw_fd, t, p)
    i_w = (vp - vm) / (2.0 * dw_fd)
    i_ww = (vp - 2.0 * v0 + vm) / (dw_fd**2)
    return (
        disc * u_c
        + i_t
        + i_w * (p.a_star * w - c_star)
        + 0.5 * i_ww * p.sigma_star_sq * (w**2)
    )


# ---------------------------------------------------------------------------
# Section V: Propensity Dynamics, n-Fold Time & Hump Saving (30)-(33)
# ---------------------------------------------------------------------------


def propensity_derivative_zero_bequest(t: float, p: MertonCRRAParams) -> float:
    """Instantaneous derivative V_dot(t) = V(t)^2 * exp(nu*(t - T)) from eq. (30)."""
    if p.epsilon != 0.0:
        raise ValueError("eq. (30) requires epsilon = 0.")
    v_t = propensity_finite(t, p)
    return (v_t**2) * math.exp(p.nu * (t - p.T))


def n_fold_growth_time(n_multiple: float, p: MertonCRRAParams) -> float:
    """Time tau such that V(tau) = n * V(0) for epsilon = 0 (eq. 31)."""
    if p.epsilon != 0.0:
        raise ValueError("eq. (31) requires epsilon = 0.")
    if n_multiple <= 1.0:
        raise ValueError("n_multiple must exceed 1.")
    if abs(p.nu) <= p.nu_zero_tol:
        return ((n_multiple - 1.0) / n_multiple) * p.T
    inner = math.exp(p.nu * p.T) * (1.0 - 1.0 / n_multiple) + 1.0 / n_multiple
    return math.log(inner) / p.nu


def expected_wealth_growth_rate(t: float, p: MertonCRRAParams) -> float:
    """Expected instantaneous wealth growth rate W_ring / W = a* - V(t) (eq. 13')."""
    return p.a_star - propensity_finite(t, p)


def hump_saving_peak_time(p: MertonCRRAParams) -> float | None:
    """Peak expected-wealth time t_bar from eq. (33) when epsilon = 0 and a* > V(0)."""
    if p.epsilon != 0.0:
        raise ValueError("eq. (33) requires epsilon = 0.")
    if p.a_star <= propensity_finite(0.0, p):
        return None
    if abs(p.nu) <= p.nu_zero_tol:
        return p.T - 1.0 / p.a_star
    ratio = (p.a_star - p.nu) / p.a_star
    if ratio <= 0.0:
        return None
    return p.T + math.log(ratio) / p.nu


def expected_wealth_trajectory_zero_bequest(t: float, p: MertonCRRAParams) -> float:
    """Exact integrated E[W(t)] for epsilon = 0 under optimal rules."""
    if p.epsilon != 0.0:
        raise ValueError("Expected trajectory helper assumes epsilon = 0.")
    if abs(p.nu) <= p.nu_zero_tol:
        return p.w0 * math.exp(p.a_star * t) * ((p.T - t) / p.T)
    ratio = (1.0 - math.exp(p.nu * (t - p.T))) / (1.0 - math.exp(-p.nu * p.T))
    return p.w0 * math.exp((p.a_star - p.nu) * t) * ratio


def simulate_wealth_mc(
    p: MertonCRRAParams,
    t_target: float,
    n_paths: int = 8000,
    n_steps: int = 200,
    seed: int = 1969,
    infinite_horizon: bool = False,
) -> tuple[float, float]:
    """Simulate SDE (12) under optimal rules; return (mean W, mean exp(-rho*t)*W^gamma)."""
    rng = random.Random(seed)
    dt = t_target / n_steps
    sqrt_dt = math.sqrt(dt)
    vol = abs(p.w_star) * p.sigma
    v_inf = propensity_infinite(p) if infinite_horizon else 0.0
    # Precompute deterministic consumption ratios on the grid for speed.
    c_ratios = [v_inf if infinite_horizon else propensity_finite(k * dt, p) for k in range(n_steps)]
    sum_w = 0.0
    sum_disc_pow = 0.0
    disc = math.exp(-p.rho * t_target)
    log_w0 = math.log(p.w0)
    half_vol_sq = 0.5 * (vol**2)
    for _ in range(n_paths):
        log_w = log_w0
        for k in range(n_steps):
            drift = p.a_star - c_ratios[k] - half_vol_sq
            log_w += drift * dt + vol * sqrt_dt * rng.gauss(0.0, 1.0)
        w_t = math.exp(log_w)
        sum_w += w_t
        if p.gamma == 0.0:
            sum_disc_pow += disc * log_w
        else:
            sum_disc_pow += disc * (w_t**p.gamma)
    return sum_w / n_paths, sum_disc_pow / n_paths


# ---------------------------------------------------------------------------
# Section VI: Infinite Time Horizon & Transversality (34)-(43)
# ---------------------------------------------------------------------------


def propensity_infinite(p: MertonCRRAParams) -> float:
    """Stationary propensity to consume V* = nu from eq. (40)."""
    return p.nu


def consumption_infinite(w: float, p: MertonCRRAParams) -> float:
    """Infinite-horizon optimal consumption C_inf*(t) from eq. (42)."""
    return propensity_infinite(p) * w


def portfolio_infinite(p: MertonCRRAParams) -> float:
    """Infinite-horizon optimal risky share w_inf*(t) from eq. (43)."""
    return p.w_star


def merton_eq41_rho_bound(p: MertonCRRAParams) -> float:
    """Lower bound on rho printed in eq. (41) (strictly tighter than V* > 0 for 0 < gamma < 1)."""
    if p.gamma <= 0.0:
        return 0.0
    sharpe_sq = ((p.a - p.r) ** 2) / (p.sigma**2)
    return p.gamma * (sharpe_sq * (2.0 - p.gamma) / (2.0 * p.delta) + p.r)


def exact_transversality_rho_bound(p: MertonCRRAParams) -> float:
    """Exact lower bound on rho for V* > 0 (and E[exp(-rho*t)*W^gamma] -> 0)."""
    if p.gamma <= 0.0:
        return 0.0
    sharpe_sq = ((p.a - p.r) ** 2) / (p.sigma**2)
    return p.gamma * (sharpe_sq / (2.0 * p.delta) + p.r)


def check_transversality_conditions(p: MertonCRRAParams) -> tuple[bool, bool, float]:
    """Return (v_star_positive, merton_eq41_satisfied, ito_decay_rate)."""
    v_star = propensity_infinite(p)
    exact_ok = v_star > 0.0
    eq41_ok = p.rho > merton_eq41_rho_bound(p)
    return exact_ok, eq41_ok, v_star


def hjb_residual_infinite(w: float, p: MertonCRRAParams) -> tuple[float, float]:
    """Return residuals of stationary HJB (35) and reduced ODE (36) at wealth w."""
    v_star = propensity_infinite(p)
    if v_star <= 0.0:
        raise ValueError("Stationary solution requires V* > 0.")
    c_star = v_star * w
    if p.gamma == 0.0:
        j = (math.log(w) + (p.a_star - 0.5 * p.sigma_star_sq) / p.rho - 1.0 + math.log(p.rho)) / p.rho
        jp = 1.0 / (p.rho * w)
        jpp = -1.0 / (p.rho * (w**2))
        u_c = math.log(c_star)
        res_35 = u_c - p.rho * j + jp * (p.a_star * w - c_star) + 0.5 * jpp * p.sigma_star_sq * (w**2)
        return res_35, res_35
    b_inf = v_star ** (-p.delta)
    j = (b_inf / p.gamma) * (w**p.gamma)
    jp = b_inf * (w ** (p.gamma - 1.0))
    jpp = b_inf * (p.gamma - 1.0) * (w ** (p.gamma - 2.0))
    u_c = (c_star**p.gamma) / p.gamma
    res_35 = u_c - p.rho * j + jp * (p.a_star * w - c_star) + 0.5 * jpp * p.sigma_star_sq * (w**2)
    sharpe_sq = ((p.a - p.r) ** 2) / (p.sigma**2)
    res_36 = (
        (p.delta / p.gamma) * (jp ** (p.gamma / (p.gamma - 1.0)))
        - p.rho * j
        + p.r * w * jp
        - 0.5 * sharpe_sq * (jp**2) / jpp
    )
    return res_35, res_36


# ---------------------------------------------------------------------------
# Section VII: Hicks-Slutsky Decomposition & Figure 2 (44)-(57)
# ---------------------------------------------------------------------------


def propensity_from_composite(rho: float, delta: float, a_star: float, sigma_star_sq: float) -> float:
    """Consumption propensity V from eq. (46) expressed in composite (a*, sigma*^2)."""
    return rho / delta + (delta - 1.0) * (a_star / delta - 0.5 * sigma_star_sq)


def consumption_eq46(w: float, p: MertonCRRAParams) -> float:
    """Optimal consumption C*(t) written in terms of (a*, sigma*^2) from eq. (46)."""
    return propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq) * w


def hicks_slutsky_mean(p: MertonCRRAParams) -> dict[str, float]:
    """Analytical Hicks-Slutsky decomposition for a shift in a* (eqs. 49-52)."""
    v = propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq)
    dv_da = (p.delta - 1.0) / p.delta
    dw0_da = -p.w0 / v
    sub = -p.w0 / p.delta
    inc = p.w0
    tot = dv_da * p.w0
    return {"V": v, "dV_da": dv_da, "dW0_da_comp": dw0_da, "sub": sub, "inc": inc, "total": tot}


def hicks_slutsky_neg_variance(p: MertonCRRAParams) -> dict[str, float]:
    """Analytical Hicks-Slutsky decomposition for a reduction in variance -sigma*^2 (eqs. 53-55)."""
    v = propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq)
    dv_dnegv = 0.5 * (p.delta - 1.0)
    dw0_dnegv = -0.5 * p.delta * p.w0 / v
    sub = -0.5 * p.w0
    inc = 0.5 * p.delta * p.w0
    tot = dv_dnegv * p.w0
    return {"V": v, "dV_dnegv": dv_dnegv, "dW0_dnegv_comp": dw0_dnegv, "sub": sub, "inc": inc, "total": tot}


def hicks_slutsky_numerical(p: MertonCRRAParams, theta_name: str, h: float = 1e-6) -> dict[str, float]:
    """Central-difference Hicks-Slutsky verification holding I_0[W_0] fixed."""
    v0 = propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq)

    def v_of_theta(shift: float) -> float:
        if theta_name == "a_star":
            return propensity_from_composite(p.rho, p.delta, p.a_star + shift, p.sigma_star_sq)
        if theta_name == "neg_sigma_star_sq":
            return propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq - shift)
        raise ValueError(f"Unsupported theta_name: {theta_name}")

    def w0_comp(shift: float) -> float:
        v_s = v_of_theta(shift)
        if p.delta == 1.0:
            # For log utility, V = rho is independent of (a*, sigma*^2); compensate via additive drift.
            return p.w0 * math.exp(-shift / p.rho) if theta_name == "a_star" else p.w0 * math.exp(-0.5 * shift / p.rho)
        return p.w0 * ((v_s / v0) ** (p.delta / (1.0 - p.delta)))

    dw0_comp = (w0_comp(h) - w0_comp(-h)) / (2.0 * h)
    c_comp_p = v_of_theta(h) * w0_comp(h)
    c_comp_m = v_of_theta(-h) * w0_comp(-h)
    sub = (c_comp_p - c_comp_m) / (2.0 * h)
    tot = ((v_of_theta(h) - v_of_theta(-h)) / (2.0 * h)) * p.w0
    return {"dW0_comp": dw0_comp, "sub": sub, "inc": tot - sub, "total": tot}


def elasticities_eq56_57(p: MertonCRRAParams) -> tuple[float, float]:
    """Mean and variance consumption elasticities E_1, E_2 from eqs. (56)-(57)."""
    v = propensity_from_composite(p.rho, p.delta, p.a_star, p.sigma_star_sq)
    e1 = p.a_star * (p.delta - 1.0) / (p.delta * v)
    e2 = -p.sigma_star_sq * (p.delta - 1.0) / (2.0 * v)
    return e1, e2


def figure2_curves(delta: float, k: float) -> tuple[float, float]:
    """Normalized Figure 2 curves e_1 = (delta - 1)/delta and e_2 = k*(delta - 1)."""
    return (delta - 1.0) / delta, k * (delta - 1.0)


# ---------------------------------------------------------------------------
# Section VIII: Multi-Asset CRRA Extension (58)-(60)
# ---------------------------------------------------------------------------


def solve_multi_asset_crra(
    a_vec: list[float],
    r: float,
    omega: list[list[float]],
    rho: float,
    gamma: float,
    w: float = 100.0,
) -> dict[str, object]:
    """Solve infinite-horizon m-asset CRRA problem (eqs. 58-60)."""
    cholesky_check_spd(omega)
    delta = 1.0 - gamma
    if delta <= 0.0:
        raise ValueError("gamma must be < 1.")
    excess = [ai - r for ai in a_vec]
    inv_omega_excess = solve_linear_system(omega, excess)
    w_star = [x / delta for x in inv_omega_excess]
    quad = sum(excess[i] * inv_omega_excess[i] for i in range(len(excess)))
    v_star = rho / delta - gamma * (quad / (2.0 * (delta**2)) + r / delta)
    if v_star <= 0.0:
        raise ValueError(f"Transversality failed: V*={v_star} <= 0.")
    c_star = v_star * w
    # Verify HJB eq. (58) residual directly.
    a_port = sum(w_star[i] * excess[i] for i in range(len(excess))) + r
    omega_w = [sum(omega[i][j] * w_star[j] for j in range(len(w_star))) for i in range(len(w_star))]
    var_port = sum(w_star[i] * omega_w[i] for i in range(len(w_star)))
    if gamma == 0.0:
        j = (math.log(w) + (a_port - 0.5 * var_port) / rho - 1.0 + math.log(rho)) / rho
        jp = 1.0 / (rho * w)
        jpp = -1.0 / (rho * (w**2))
        u_c = math.log(c_star)
    else:
        b_inf = v_star ** (-delta)
        j = (b_inf / gamma) * (w**gamma)
        jp = b_inf * (w ** (gamma - 1.0))
        jpp = b_inf * (gamma - 1.0) * (w ** (gamma - 2.0))
        u_c = (c_star**gamma) / gamma
    hjb_res = u_c - rho * j + jp * (a_port * w - c_star) + 0.5 * jpp * var_port * (w**2)
    return {
        "w_star": w_star,
        "w_risk_free": 1.0 - sum(w_star),
        "V_star": v_star,
        "C_star": c_star,
        "a_port": a_port,
        "var_port": var_port,
        "quad": quad,
        "hjb_residual": hjb_res,
    }


# ---------------------------------------------------------------------------
# Section IX: CARA Utility Verification Helper
# ---------------------------------------------------------------------------


def cara_substitution_effect_numerical(
    p: MertonCARAParams,
    w0: float,
    theta_name: str,
    h: float = 1e-6,
) -> float:
    """Numerical [dC*/dtheta]_{I_0} under CARA holding J(W_0) = -(p/q)*exp(-q*W_0) constant."""
    j_ref = p.value_function(w0)

    def make_params(shift: float) -> MertonCARAParams:
        if theta_name == "a":
            return MertonCARAParams(a=p.a + shift, r=p.r, sigma=p.sigma, rho=p.rho, eta=p.eta)
        if theta_name == "sigma":
            return MertonCARAParams(a=p.a, r=p.r, sigma=p.sigma + shift, rho=p.rho, eta=p.eta)
        if theta_name == "rho":
            return MertonCARAParams(a=p.a, r=p.r, sigma=p.sigma, rho=p.rho + shift, eta=p.eta)
        if theta_name == "r":
            return MertonCARAParams(a=p.a, r=p.r + shift, sigma=p.sigma, rho=p.rho, eta=p.eta)
        raise ValueError(f"Unsupported theta_name: {theta_name}")

    def c_compensated(shift: float) -> float:
        ps = make_params(shift)
        # Solve -(p_s / q_s) * exp(-q_s * W_comp) = j_ref (note j_ref < 0).
        w_comp = -math.log((-j_ref) * ps.q / ps.p_const) / ps.q
        return ps.consumption(w_comp)

    return (c_compensated(h) - c_compensated(-h)) / (2.0 * h)


# ---------------------------------------------------------------------------
# Full Replication & Verification Suite
# ---------------------------------------------------------------------------


def run_verification() -> None:
    """Execute all analytical, ODE, HJB, Monte Carlo, and comparative-static checks."""
    print("=" * 72)
    print("MERTON (1969) REPLICATION & VERIFICATION SUITE")
    print("=" * 72)

    # 1. Section IV: Bernoulli ODE (23) vs. closed form (26) & HJB (17') across gamma grid.
    print("\n[1] Section IV — Finite-Horizon CRRA, Bernoulli ODE (23) & HJB (17')")
    print(f"{'gamma':>6} {'delta':>6} {'w*':>8} {'nu':>10} {'ODE err':>12} {'HJB (17\')':>12} {'FD HJB':>12}")
    max_ode_err = 0.0
    max_hjb_fin = 0.0
    for gamma in (-3.0, -1.0, 0.0, 0.5):
        p = MertonCRRAParams(gamma=gamma, epsilon=0.5, T=20.0, w0=100.0)
        ode_path = solve_bernoulli_ode_rk4(p, n_steps=8000)
        rel_errs = []
        for t_i, b_num in ode_path[::200]:
            b_exact = b_closed_form(t_i, p)
            rel_errs.append(abs(b_num - b_exact) / abs(b_exact))
        ode_err = max(rel_errs)
        hjb_err = abs(hjb_residual_finite(p.w0, 5.0, p))
        fd_err = abs(hjb_residual_finite_fd(p.w0, 5.0, p))
        max_ode_err = max(max_ode_err, ode_err)
        max_hjb_fin = max(max_hjb_fin, hjb_err)
        print(
            f"{gamma:6.1f} {p.delta:6.1f} {p.w_star:8.4f} {p.nu:10.6f} "
            f"{ode_err:12.2e} {hjb_err:12.2e} {fd_err:12.2e}"
        )
        _require(ode_err < 1e-9, f"ODE error too large for gamma={gamma}: {ode_err}")
        _require(hjb_err < 1e-10, f"Finite HJB residual too large for gamma={gamma}: {hjb_err}")
        _require(fd_err < 1e-6, f"FD HJB residual too large for gamma={gamma}: {fd_err}")

    # Verify log-utility value function and HJB residual at t = 0.0 across epsilon.
    for eps_log in (0.0, 0.5, 2.0):
        p_log0 = MertonCRRAParams(gamma=0.0, epsilon=eps_log, T=20.0, w0=100.0)
        _ = value_function_finite(100.0, 0.0, p_log0)
        _require(
            abs(hjb_residual_finite(100.0, 0.0, p_log0)) < 1e-14,
            f"Log-utility HJB residual at t=0 too large for epsilon={eps_log}",
        )
        _require(
            abs(hjb_residual_finite_fd(100.0, 0.0, p_log0)) < 1e-6,
            f"Log-utility FD HJB residual at t=0 too large for epsilon={eps_log}",
        )

    # Verify nu = 0 exact limit (choose rho so mu = 0 for gamma = -1).
    p_nu0 = MertonCRRAParams(gamma=-1.0, a=0.10, r=0.04, sigma=0.20, epsilon=1.0, T=20.0)
    rho_nu0 = p_nu0.gamma * (p_nu0.a_star - 0.5 * p_nu0.delta * p_nu0.sigma_star_sq)
    p_nu0 = MertonCRRAParams(gamma=-1.0, a=0.10, r=0.04, sigma=0.20, rho=rho_nu0, epsilon=1.0, T=20.0)
    _require(abs(p_nu0.nu) < 1e-15, f"Expected nu=0, got {p_nu0.nu}")
    ode_nu0 = solve_bernoulli_ode_rk4(p_nu0, n_steps=4000)
    err_nu0 = max(abs(b_num - b_closed_form(t_i, p_nu0)) / b_closed_form(t_i, p_nu0) for t_i, b_num in ode_nu0[::200])
    _require(err_nu0 < 1e-9, f"ODE error too large at nu=0: {err_nu0}")
    print(f"   nu = 0 limit (rho={rho_nu0:.6f}): V(0)={propensity_finite(0.0, p_nu0):.6f} "
          f"(1/(T+eps)={1.0/21.0:.6f}), ODE rel err={err_nu0:.2e}")

    # Verify first-order Taylor expansion near nu = 0 (epsilon > 0).
    nu_small = 5e-7
    p_ns = MertonCRRAParams(
        gamma=-1.0, a=0.10, r=0.04, sigma=0.20,
        rho=rho_nu0 + 2.0 * nu_small, epsilon=2.0, T=20.0, nu_zero_tol=1e-6,
    )
    p_ns_exact = MertonCRRAParams(
        gamma=-1.0, a=0.10, r=0.04, sigma=0.20,
        rho=rho_nu0 + 2.0 * nu_small, epsilon=2.0, T=20.0, nu_zero_tol=1e-15,
    )
    g_taylor = g_factor_finite(0.0, p_ns)
    g_exact = g_factor_finite(0.0, p_ns_exact)
    _require(abs(g_taylor - g_exact) < 1e-10, f"nu~0 Taylor error too large: {abs(g_taylor - g_exact)}")
    print(f"   nu ~ 0 Taylor check (nu={p_ns.nu:.1e}): |g_taylor - g_exact|={abs(g_taylor - g_exact):.2e}")

    # 2. Section V: Figure 1 four bequest regimes, eqs. (30)-(33) & MC wealth check.
    print("\n[2] Section V — Figure 1 Regimes, Eqs. (30)-(33) & Hump Saving")
    p_base = MertonCRRAParams(gamma=-1.0, T=20.0, epsilon=0.0)
    inv_nu = 1.0 / p_base.nu
    for label, eps in (
        ("eps = 0", 0.0),
        ("0 < eps < 1/nu", 0.5 * inv_nu),
        ("eps = 1/nu", inv_nu),
        ("eps > 1/nu", 2.0 * inv_nu),
    ):
        pe = MertonCRRAParams(gamma=-1.0, T=20.0, epsilon=eps)
        v0 = propensity_finite(0.0, pe)
        v10 = propensity_finite(10.0, pe)
        vT = propensity_finite(pe.T, pe)
        print(f"   {label:15s} (eps={eps:7.4f}): V(0)={v0:.6f}, V(10)={v10:.6f}, V(T)={vT:.6f}")
        if eps == 0.0:
            _require(v0 < v10 and math.isinf(vT), "eps=0 regime failed")
        elif eps < inv_nu:
            _require(v0 < v10 < vT and abs(vT - 1.0 / eps) < 1e-12, "0<eps<1/nu regime failed")
        elif abs(eps - inv_nu) < 1e-12:
            _require(
                abs(v0 - pe.nu) < 1e-12 and abs(v10 - pe.nu) < 1e-12 and abs(vT - pe.nu) < 1e-12,
                "eps=1/nu regime failed",
            )
        else:
            _require(v0 > v10 > vT and abs(vT - 1.0 / eps) < 1e-12, "eps>1/nu regime failed")

    # Check eq. (30) against finite difference of V(t).
    h_t = 1e-6
    v_dot_num = (propensity_finite(10.0 + h_t, p_base) - propensity_finite(10.0 - h_t, p_base)) / (2.0 * h_t)
    v_dot_ana = propensity_derivative_zero_bequest(10.0, p_base)
    _require(abs(v_dot_num - v_dot_ana) < 1e-10, "eq. (30) V_dot mismatch")
    # Check eq. (31) n-fold growth time.
    tau_2 = n_fold_growth_time(2.0, p_base)
    fold_err = abs(propensity_finite(tau_2, p_base) / propensity_finite(0.0, p_base) - 2.0)
    _require(fold_err < 1e-12, "eq. (31) n-fold growth time mismatch")
    # Check eq. (33) hump-saving peak time (gamma = -1 gives a* = 0.085 > V(0) ~ 0.0833).
    t_bar = hump_saving_peak_time(p_base)
    _require(t_bar is not None and 0.0 < t_bar < p_base.T, "eq. (33) hump-saving peak out of range")
    g_at_peak = expected_wealth_growth_rate(t_bar, p_base)
    _require(abs(g_at_peak) < 1e-13, f"Expected W_ring/W=0 at peak, got {g_at_peak}")
    # Monte Carlo check at t = 10.0.
    e_w_exact = expected_wealth_trajectory_zero_bequest(10.0, p_base)
    e_w_mc, _ = simulate_wealth_mc(p_base, t_target=10.0, n_paths=10000, n_steps=200, seed=1969)
    mc_rel_err = abs(e_w_mc - e_w_exact) / e_w_exact
    print(f"   V_dot(10) err={abs(v_dot_num - v_dot_ana):.2e}; tau(n=2)={tau_2:.4f} yr (err={fold_err:.2e})")
    print(f"   Hump saving: a*={p_base.a_star:.4f} > V(0)={propensity_finite(0.0, p_base):.4f} "
          f"-> peak t_bar={t_bar:.4f} yr (W_ring/W={g_at_peak:.2e})")
    print(f"   E[W(10)] exact={e_w_exact:.3f} vs. MC={e_w_mc:.3f} (rel err={mc_rel_err:.2%})")
    _require(mc_rel_err < 0.02, f"MC E[W(10)] relative error too large: {mc_rel_err}")

    # 3. Section VI: Infinite-horizon HJB (35)-(36) & Analytical Note E8.
    print("\n[3] Section VI — Infinite-Horizon HJB (35)-(36) & Note E8")
    for gamma, rho_val in ((-3.0, 0.05), (-1.0, 0.05), (0.0, 0.05), (0.5, 0.09)):
        p = MertonCRRAParams(gamma=gamma, rho=rho_val)
        r35, r36 = hjb_residual_infinite(100.0, p)
        _require(abs(r35) < 1e-11 and abs(r36) < 1e-11, f"Infinite HJB residual too large for gamma={gamma}")
        print(f"   gamma={gamma:4.1f}, rho={rho_val:.2f}: V*={propensity_infinite(p):.6f}, w*={portfolio_infinite(p):.4f}, "
              f"res(35)={abs(r35):.2e}, res(36)={abs(r36):.2e}")

    # Demonstrate Analytical Note E8: 0.065 < rho=0.075 < 0.0875 for gamma=0.5.
    p_e8 = MertonCRRAParams(gamma=0.5, a=0.10, r=0.04, sigma=0.20, rho=0.075, w0=100.0)
    ok_exact, ok_41, decay_rate = check_transversality_conditions(p_e8)
    _require(ok_exact and not ok_41 and abs(decay_rate - 0.020) < 1e-12, "Note E8 condition mismatch")
    _, disc_pow_mc = simulate_wealth_mc(
        p_e8, t_target=10.0, n_paths=12000, n_steps=200, seed=42, infinite_horizon=True
    )
    disc_pow_exact = (p_e8.w0**p_e8.gamma) * math.exp(-decay_rate * 10.0)
    e8_rel_err = abs(disc_pow_mc - disc_pow_exact) / disc_pow_exact
    print(f"   Note E8 (gamma=0.5, rho=0.075): exact bound={exact_transversality_rho_bound(p_e8):.4f}, "
          f"eq(41) bound={merton_eq41_rho_bound(p_e8):.4f}, V*={decay_rate:.4f}")
    print(f"   E[e^(-rho*10) W(10)^0.5]: exact={disc_pow_exact:.4f} vs. MC={disc_pow_mc:.4f} (rel err={e8_rel_err:.2%})")
    _require(e8_rel_err < 0.03, f"Note E8 MC relative error too large: {e8_rel_err}")

    # 4. Section VII: Eq. (46), Hicks-Slutsky adding-up & Figure 2 intersections.
    print("\n[4] Section VII — Hicks-Slutsky Decomposition (46)-(55) & Figure 2 (56)-(57)")
    for gamma, rho_val in ((-3.0, 0.05), (-1.0, 0.05), (0.0, 0.05), (0.5, 0.09)):
        p = MertonCRRAParams(gamma=gamma, rho=rho_val, w0=100.0)
        _require(abs(consumption_eq46(p.w0, p) - consumption_infinite(p.w0, p)) < 1e-12, "eq. (46) mismatch")
        hs_m = hicks_slutsky_mean(p)
        hs_m_fd = hicks_slutsky_numerical(p, "a_star")
        hs_v = hicks_slutsky_neg_variance(p)
        hs_v_fd = hicks_slutsky_numerical(p, "neg_sigma_star_sq")
        _require(abs((hs_m["sub"] + hs_m["inc"]) - hs_m["total"]) < 1e-12, "Mean adding-up failed")
        _require(abs((hs_v["sub"] + hs_v["inc"]) - hs_v["total"]) < 1e-12, "Variance adding-up failed")
        _require(abs(hs_m["sub"] - hs_m_fd["sub"]) < 1e-7, "Mean FD substitution mismatch")
        _require(abs(hs_v["sub"] - hs_v_fd["sub"]) < 1e-7, "Variance FD substitution mismatch")
        e1, e2 = elasticities_eq56_57(p)
        print(f"   delta={p.delta:3.1f}: sub_a={hs_m['sub']:7.2f}, inc_a={hs_m['inc']:6.2f}, "
              f"sub_-s2={hs_v['sub']:6.2f}, inc_-s2={hs_v['inc']:6.2f}, E1={e1:+.4f}, E2={e2:+.4f}")

    # Figure 2 intersections at delta = 1 and delta = 1/k.
    k_val = 0.25
    e1_a, e2_a = figure2_curves(1.0, k_val)
    e1_b, e2_b = figure2_curves(1.0 / k_val, k_val)
    _require(abs(e1_a - e2_a) < 1e-14 and abs(e1_b - e2_b) < 1e-14, "Figure 2 intersection mismatch")
    print(f"   Figure 2 (k={k_val}): intersections at delta=1 ({e1_a:.4f}) and delta=1/k={1.0/k_val:.1f} ({e1_b:.4f})")

    # 5. Section VIII: Multi-asset CRRA (58)-(60) & two-fund separation.
    print("\n[5] Section VIII — Multi-Asset CRRA (58)-(60)")
    # Reduce n = 1 to Section VI.
    p_1a = MertonCRRAParams(gamma=-1.0)
    sol_1a = solve_multi_asset_crra([p_1a.a], p_1a.r, [[p_1a.sigma**2]], p_1a.rho, p_1a.gamma, p_1a.w0)
    _require(abs(sol_1a["w_star"][0] - portfolio_infinite(p_1a)) < 1e-14, "1-asset weight reduction failed")
    _require(abs(sol_1a["C_star"] - consumption_infinite(p_1a.w0, p_1a)) < 1e-12, "1-asset consumption reduction failed")

    a_vec = [0.09, 0.11, 0.14]
    omega = [
        [0.0400, 0.0144, 0.0108],
        [0.0144, 0.0576, 0.0216],
        [0.0108, 0.0216, 0.0900],
    ]
    sol_g1 = solve_multi_asset_crra(a_vec, 0.04, omega, 0.05, -1.0, 100.0)
    sol_g2 = solve_multi_asset_crra(a_vec, 0.04, omega, 0.05, -3.0, 100.0)
    _require(
        abs(sol_g1["hjb_residual"]) < 1e-12 and abs(sol_g2["hjb_residual"]) < 1e-12,
        "Multi-asset HJB residual too large",
    )
    # Two-fund tangency ratio invariance across gamma.
    tot1 = sum(sol_g1["w_star"])
    tot2 = sum(sol_g2["w_star"])
    tang1 = [x / tot1 for x in sol_g1["w_star"]]
    tang2 = [x / tot2 for x in sol_g2["w_star"]]
    tang_diff = max(abs(x - y) for x, y in zip(tang1, tang2))
    _require(tang_diff < 1e-14, f"Tangency weights differ across gamma: {tang_diff}")
    print(f"   3-asset (gamma=-1): w*={[round(x, 4) for x in sol_g1['w_star']]}, "
          f"rf={sol_g1['w_risk_free']:.4f}, V*={sol_g1['V_star']:.6f}, res(58)={abs(sol_g1['hjb_residual']):.2e}")
    print(f"   Tangency weights: {[round(x, 4) for x in tang1]} (max diff gamma=-1 vs -3: {tang_diff:.2e})")

    # 6. Section IX: CARA (*''), (61)-(65) & zero substitution effect for theta != r.
    print("\n[6] Section IX — CARA (*''), Eqs. (61)-(65)")
    pc = MertonCARAParams(a=0.10, r=0.04, sigma=0.20, rho=0.05, eta=0.02)
    hjb_c1 = abs(pc.hjb_residual(100.0))
    hjb_c2 = abs(pc.hjb_residual(500.0))
    dollar_100 = pc.dollar_risky(100.0)
    dollar_500 = pc.dollar_risky(500.0)
    _require(hjb_c1 < 1e-12 and hjb_c2 < 1e-12, "CARA HJB residual too large")
    _require(abs(dollar_100 - dollar_500) < 1e-12, "CARA dollar risky allocation not constant")
    sub_a = cara_substitution_effect_numerical(pc, 100.0, "a")
    sub_sig = cara_substitution_effect_numerical(pc, 100.0, "sigma")
    sub_rho = cara_substitution_effect_numerical(pc, 100.0, "rho")
    sub_r = cara_substitution_effect_numerical(pc, 100.0, "r")
    print(f"   q={pc.q:.5f}, p={pc.p_const:.6f}, C*(100)={pc.consumption(100.0):.4f}, "
          f"dollar risky={dollar_100:.2f} (w*(100)={pc.portfolio_weight(100.0):.4f}, w*(500)={pc.portfolio_weight(500.0):.4f})")
    print(f"   CARA HJB res={max(hjb_c1, hjb_c2):.2e}; "
          f"[dC*/dtheta]_I0: a={sub_a:.2e}, sigma={sub_sig:.2e}, rho={sub_rho:.2e}, r={sub_r:.4f} (exact -1/(eta*r)={-1.0/(pc.eta*pc.r):.4f})")
    _require(
        abs(sub_a) < 1e-7 and abs(sub_sig) < 1e-7 and abs(sub_rho) < 1e-7,
        "CARA substitution effect nonzero for theta != r",
    )
    _require(abs(sub_r - (-1.0 / (pc.eta * pc.r))) < 1e-3, "CARA substitution effect for r mismatch")

    # 7. Footnote 10: Constrained portfolio bounds flag check.
    print("\n[7] Footnote 10 — Constrained Portfolio Bounds Check")
    p_lim = MertonCRRAParams(gamma=0.5, a=0.10, r=0.04, sigma=0.20, rho=0.05, w_bounds=(0.0, 1.0))
    _require(p_lim.bound_hit == "upper" and p_lim.w_star == 1.0, "Footnote 10 upper bound check failed")
    print(f"   gamma=0.5 unconstrained w*={p_lim.w_unconstrained:.2f} -> clamped to {p_lim.w_star:.2f} "
          f"(bound_hit='{p_lim.bound_hit}')")

    print("\n" + "=" * 72)
    print("ALL MERTON (1969) REPLICATION CHECKS PASSED.")
    print("=" * 72)


if __name__ == "__main__":
    run_verification()
