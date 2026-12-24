"""
Replication and numerical verification suite for:
Peter M. DeMarzo and Zhiguo He (2021),
"Leverage Dynamics without Commitment",
The Journal of Finance, Vol. 76, No. 3 (June 2021), pp. 1195-1250.

Pure Python standard-library implementation covering:
1. Exact closed-form lognormal diffusion MPE (Propositions 4-6, eqs. 23-31).
2. Upward cash-flow jump-diffusion MPE (Proposition 7, eqs. 32-35).
3. Positive recovery with pari passu debt (Proposition 8, eqs. 36-39).
4. Target leverage, path-dependent debt simulation, and Maturity Indifference
   (Section III, Propositions 9-10, eqs. 40-43; Figures 2-4).
5. Expected bankruptcy cost finite-difference ODE solver (fn. 48; Figure 5).
6. Zero-leverage credit spread limit (Section III.D.1, eqs. 44-45).
7. Endogenous investment and debt overhang closed-form solver
   (Section IV, Proposition 11, eq. 46 & Appendix D; Figure 6).
"""

from dataclasses import dataclass
import math
import random
from typing import Callable, List, Optional, Tuple


@dataclass(frozen=True)
class ModelParams:
    """Parameters for the DeMarzo and He (2021) scale-invariant MPE."""

    r: float = 0.05
    mu: float = 0.02
    sigma: float = 0.40
    pi_bar: float = 0.30
    xi: float = 0.20
    c: Optional[float] = None
    lam: float = 0.0
    theta: float = 1.5
    alpha: float = 0.0
    beta: float = 0.0

    def resolved_coupon(self) -> float:
        """Return coupon rate c, defaulting to r / (1 - pi_bar) so rho = 1."""
        if self.c is not None:
            return self.c
        return self.r / (1.0 - self.pi_bar)


def bisect_root(
    func: Callable[[float], float],
    lo: float,
    hi: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> float:
    """Find a root of func in [lo, hi] via bisection."""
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
        if hi - lo <= tol:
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


class DeMarzoHe2021Model:
    """Exact MPE valuation, issuance dynamics, and welfare analytics."""

    def __init__(self, params: ModelParams) -> None:
        if params.r <= params.mu:
            raise ValueError("Convergence requires r > mu.")
        if params.sigma <= 0.0:
            raise ValueError("Volatility sigma must be positive.")
        if params.xi <= 0.0:
            raise ValueError("Amortization rate xi must be positive.")
        if not (0.0 <= params.pi_bar < 1.0):
            raise ValueError("Tax rate pi_bar must lie in [0, 1).")

        self.p = params
        self.c = params.resolved_coupon()
        self.phi = (1.0 - params.pi_bar) / (params.r - params.mu)
        self.rho = (self.c * (1.0 - params.pi_bar) + params.xi) / (
            params.r + params.xi
        )
        self.gamma = self._solve_gamma()
        self.y_b_base = (self.gamma / (1.0 + self.gamma)) * (self.rho / self.phi)

        if params.alpha == 0.0 and params.beta == 0.0:
            self.Lambda_J = 1.0
            self.y_b = self.y_b_base
        else:
            self.Lambda_J = ((1.0 - params.beta) ** (self.gamma + 1.0)) / (
                (1.0 - params.alpha) ** self.gamma
            )
            self.y_b = ((1.0 - params.beta) / (1.0 - params.alpha)) * self.y_b_base

    def _solve_gamma(self) -> float:
        """Compute characteristic root gamma (eq. 25 or jump-diffusion eq. 35)."""
        r = self.p.r
        mu = self.p.mu
        sigma = self.p.sigma
        xi = self.p.xi
        lam = self.p.lam
        theta = self.p.theta

        if lam == 0.0:
            b = mu + xi - 0.5 * sigma * sigma
            disc = b * b + 2.0 * sigma * sigma * (r + xi)
            return (b + math.sqrt(disc)) / (sigma * sigma)

        if theta <= 1.0:
            raise ValueError("Proposition 7 requires upward jumps (theta > 1).")

        mu_hat = mu - lam * (theta - 1.0)
        drift_coeff = mu_hat + xi - 0.5 * sigma * sigma

        def W(g: float) -> float:
            return (
                lam * (theta ** (-g))
                + 0.5 * sigma * sigma * g * g
                - drift_coeff * g
                - (r + xi + lam)
            )

        hi = 1.0
        while W(hi) <= 0.0:
            hi *= 2.0
        return bisect_root(W, 0.0, hi)

    def v_bar(self, y: float) -> float:
        """No-default scaled equity value phi * y - rho (eq. 24)."""
        return self.phi * y - self.rho

    def v(self, y: float) -> float:
        """Scaled equity value v(y) (eq. 26 / eq. 38)."""
        if y < self.y_b:
            return max(self.p.alpha * self.phi * y - self.p.beta * self.rho, 0.0)
        return (
            self.phi * y
            - self.rho
            - self.Lambda_J
            * ((y / self.y_b_base) ** (-self.gamma))
            * (self.phi * self.y_b_base - self.rho)
        )

    def v_prime(self, y: float) -> float:
        """First derivative v'(y) = TEV / Y (eq. 31 / eq. 38)."""
        if y < self.y_b:
            return 0.0
        return self.phi * (
            1.0
            - self.Lambda_J
            * self.gamma
            / (1.0 + self.gamma)
            * ((y / self.y_b_base) ** (-self.gamma - 1.0))
            * ((self.rho / (self.phi * self.y_b_base)))
        )

    def v_prime_exact(self, y: float) -> float:
        """Analytical derivative using (phi * y_b_base - rho) = -rho/(1+gamma)."""
        if y < self.y_b:
            return 0.0
        return self.phi - (
            self.gamma
            * self.Lambda_J
            * (self.rho / (1.0 + self.gamma))
            * ((y / self.y_b_base) ** (-self.gamma - 1.0))
            / self.y_b_base
        )

    def v_double_prime(self, y: float) -> float:
        """Second derivative v''(y) = F * V_FF / y^2 (eq. 22)."""
        if y < self.y_b:
            return 0.0
        return (
            self.gamma
            * (1.0 + self.gamma)
            * self.Lambda_J
            * (self.rho / (1.0 + self.gamma))
            * ((y / self.y_b_base) ** (-self.gamma - 2.0))
            / (self.y_b_base * self.y_b_base)
        )

    def debt_price(self, y: float) -> float:
        """Equilibrium debt price p(y) per unit face value (eq. 28 / eq. 39)."""
        if y < self.y_b:
            return self.p.beta * self.rho
        return self.rho * (1.0 - self.Lambda_J * ((y / self.y_b_base) ** (-self.gamma)))

    def debt_price_no_trade(self, y: float) -> float:
        """Hypothetical no-trade debt price p^0(y) (eq. 30, baseline Lambda_J=1)."""
        if y <= self.y_b:
            return self.p.beta * self.rho
        riskless_pretax = (self.c + self.p.xi) / (self.p.r + self.p.xi)
        return riskless_pretax * (
            1.0 - self.Lambda_J * ((y / self.y_b_base) ** (-self.gamma))
        )

    def g_star(self, y: float) -> float:
        """Equilibrium normalized issuance rate g*(y) = G*(Y, F) / F (eq. 29 / 39)."""
        if y <= self.y_b:
            return 0.0
        return (
            (self.p.pi_bar * self.c)
            / (self.Lambda_J * self.rho * self.gamma)
            * ((y / self.y_b_base) ** self.gamma)
        )

    def net_issuance(self, y: float) -> float:
        """Net debt growth rate g*(y) - xi."""
        return self.g_star(y) - self.p.xi

    def tev_over_unlevered(self, y: float) -> float:
        """Ratio (v(y) + p(y)) / (phi * y) (eq. 31)."""
        if y <= self.y_b:
            return self.p.alpha
        return (self.v(y) + self.debt_price(y)) / (self.phi * y)

    def market_leverage(self, y: float) -> float:
        """Market leverage L(y) = p(y) / (v(y) + p(y))."""
        if y <= self.y_b:
            return 1.0
        denom = self.v(y) + self.debt_price(y)
        return self.debt_price(y) / denom

    def debt_to_unlevered(self, y: float) -> float:
        """Initial debt raised per unit of unlevered firm value d(y) = p(y)/(phi*y)."""
        if y <= self.y_b:
            return self.p.beta * self.rho / (self.phi * y)
        return self.debt_price(y) / (self.phi * y)

    def target_y_xi(self) -> float:
        """Target scaled cash flow y_xi^* solving g*(y_xi^*) = xi (eq. 40)."""
        factor = (
            self.p.xi * self.Lambda_J * self.rho * self.gamma
        ) / (self.p.pi_bar * self.c)
        return self.y_b_base * (factor ** (1.0 / self.gamma))

    def target_f_xi(self) -> float:
        """Target debt-to-earnings ratio f_xi^* = 1 / y_xi^* (eq. 40)."""
        return 1.0 / self.target_y_xi()

    def target_market_leverage(self) -> float:
        """Target market leverage ratio p(y_xi*) / (v(y_xi*) + p(y_xi*))."""
        return self.market_leverage(self.target_y_xi())

    def credit_spread(self, y: float) -> float:
        """Instantaneous credit spread over riskless rate r (eq. 44)."""
        p_val = self.debt_price(y)
        return (self.c + self.p.xi * (1.0 - p_val)) / p_val - self.p.r

    def zero_leverage_credit_spread_limit(self) -> float:
        """Asymptotic credit spread limit pi_bar * c / rho as y -> inf (eq. 45)."""
        return (self.p.pi_bar * self.c) / self.rho

    def debt_capacity(self) -> Tuple[float, float]:
        """Return (y_max_cap, d_max) maximizing d(y) = p(y)/(phi*y) for Lambda_J=1."""
        y_max = ((1.0 + self.gamma) * self.Lambda_J) ** (1.0 / self.gamma) * self.y_b_base
        d_max = self.debt_to_unlevered(y_max)
        return y_max, d_max

    def y_from_debt_to_unlevered(self, d_target: float) -> float:
        """Invert d(y) = p(y)/(phi*y) on the right (higher-y) branch."""
        y_cap, d_max = self.debt_capacity()
        if d_target <= 0.0:
            return math.inf
        if d_target > d_max:
            raise ValueError(
                f"Requested d={d_target:.4f} exceeds debt capacity d_max={d_max:.4f}."
            )
        if abs(d_target - d_max) < 1e-12:
            return y_cap
        hi = y_cap * 2.0
        while self.debt_to_unlevered(hi) > d_target:
            hi *= 2.0
        return bisect_root(
            lambda y: self.debt_to_unlevered(y) - d_target, y_cap, hi
        )

    def simulate_debt_path(
        self, Y_path: List[float], F0: float, dt: float
    ) -> List[float]:
        """Simulate debt face value F_t via eq. (42) along path Y_path."""
        f_star = self.target_f_xi()
        g = self.gamma
        w = g * self.p.xi * dt
        F_vals = [F0]
        F_curr = F0
        for t in range(len(Y_path) - 1):
            Y_t = Y_path[t]
            if Y_t / F_curr <= self.y_b:
                F_vals.append(F_curr)
                continue
            F_next_pow = ((f_star * Y_t) ** g) * w + (F_curr ** g) * (1.0 - w)
            F_curr = F_next_pow ** (1.0 / g)
            F_vals.append(F_curr)
        return F_vals

    def solve_expected_bankruptcy_cost(
        self, n_grid: int = 2500, u_max: float = 4.5
    ) -> Tuple[List[float], List[float], float]:
        """
        Solve the expected bankruptcy cost ODE (fn. 48, p. 1227) in log-space
        u = ln(y / y_b):

            0.5*sigma^2 BC_uu + (mu + xi - g*(y) + 0.5*sigma^2) BC_u + (mu - r) BC = 0

        with Dirichlet BC(0) = 1 and Neumann BC'(u_max) = 0 using upwind
        finite differences for stability at large g*(y).
        Returns (y_grid, bc_grid, bc_infinity).
        """
        du = u_max / n_grid
        sigma2 = self.p.sigma * self.p.sigma
        a = 0.5 * sigma2 / (du * du)
        c_term = self.p.mu - self.p.r  # negative

        u_grid = [i * du for i in range(n_grid + 1)]
        y_grid = [self.y_b * math.exp(u) for u in u_grid]

        # Unknowns are indices i = 1 .. n_grid (size n_grid).
        # i = 0 is known: BC[0] = 1.0.
        m = n_grid
        sub = [0.0] * m
        diag = [0.0] * m
        sup = [0.0] * m
        rhs = [0.0] * m

        for idx in range(m):
            i = idx + 1
            if i < n_grid:
                b_drift = (
                    self.p.mu
                    + self.p.xi
                    - self.g_star(y_grid[i])
                    + 0.5 * sigma2
                )
                # Upwind discretization of b_drift * BC_u
                if b_drift >= 0.0:
                    sub_i = a
                    diag_i = -2.0 * a - b_drift / du + c_term
                    sup_i = a + b_drift / du
                else:
                    sub_i = a - b_drift / du
                    diag_i = -2.0 * a + b_drift / du + c_term
                    sup_i = a

                if i == 1:
                    rhs[idx] = -sub_i * 1.0
                else:
                    sub[idx] = sub_i
                diag[idx] = diag_i
                sup[idx] = sup_i
            else:
                # Neumann BC at i = n_grid: BC[n] - BC[n-1] = 0
                sub[idx] = -1.0
                diag[idx] = 1.0
                sup[idx] = 0.0
                rhs[idx] = 0.0

        # Thomas algorithm (tridiagonal solver)
        c_prime = [0.0] * m
        d_prime = [0.0] * m
        c_prime[0] = sup[0] / diag[0]
        d_prime[0] = rhs[0] / diag[0]
        for idx in range(1, m):
            denom = diag[idx] - sub[idx] * c_prime[idx - 1]
            c_prime[idx] = sup[idx] / denom if idx < m - 1 else 0.0
            d_prime[idx] = (rhs[idx] - sub[idx] * d_prime[idx - 1]) / denom

        sol = [0.0] * m
        sol[m - 1] = d_prime[m - 1]
        for idx in range(m - 2, -1, -1):
            sol[idx] = d_prime[idx] - c_prime[idx] * sol[idx + 1]

        bc_grid = [1.0] + sol
        return y_grid, bc_grid, bc_grid[-1]

    def eval_bc(self, y: float, y_grid: List[float], bc_grid: List[float]) -> float:
        """Log-linear interpolation of solved BC(y) on y_grid."""
        if y <= self.y_b:
            return 1.0
        if y >= y_grid[-1]:
            return bc_grid[-1]
        u_target = math.log(y / self.y_b)
        u_max = math.log(y_grid[-1] / self.y_b)
        pos = (u_target / u_max) * (len(y_grid) - 1)
        i = int(math.floor(pos))
        frac = pos - i
        if i >= len(bc_grid) - 1:
            return bc_grid[-1]
        return bc_grid[i] * (1.0 - frac) + bc_grid[i + 1] * frac


class EndogenousInvestmentModel:
    """
    Exact Appendix D closed-form solver for Section IV (Endogenous Investment
    and Debt Overhang, pp. 1229-1232, 1246-1248).
    """

    def __init__(
        self,
        r: float = 0.05,
        mu: float = 0.02,
        mu0: float = 0.0,
        sigma: float = 0.10,
        pi_bar: float = 0.30,
        xi: float = 0.01,
        kappa: float = 22.0,
        c: Optional[float] = None,
    ) -> None:
        self.base_params = ModelParams(
            r=r, mu=mu, sigma=sigma, pi_bar=pi_bar, xi=xi, c=c
        )
        self.base = DeMarzoHe2021Model(self.base_params)
        self.mu0 = mu0
        self.kappa = kappa

        if kappa >= self.base.phi:
            raise ValueError(
                f"Requires kappa ({kappa}) < phi ({self.base.phi:.4f})."
            )

        self.phi = self.base.phi
        self.rho = self.base.rho
        self.gamma = self.base.gamma
        self.y_b_frictionless = self.base.y_b  # frictionless-investment default y_b

        self.phi_d = (1.0 - pi_bar + kappa * (mu - mu0)) / r
        b_d = mu0 + xi - 0.5 * sigma * sigma
        self.gamma_d = (
            b_d + math.sqrt(b_d * b_d + 2.0 * sigma * sigma * (r + xi))
        ) / (sigma * sigma)
        self.eta_d = self.gamma_d + 1.0 - 2.0 * xi / (sigma * sigma)
        if self.eta_d <= 1.0:
            raise ValueError(f"Expected eta_d > 1, got eta_d={self.eta_d:.4f}.")

        self._solve_appendix_d()

    def _solve_appendix_d(self) -> None:
        """Solve unnumbered Appendix D system (pp. 1247-1248) for y_b^inv, y_i^inv, Lambda_I, A_d, B_d."""
        rho = self.rho
        phi = self.phi
        phi_d = self.phi_d
        kappa = self.kappa
        g = self.gamma
        gd = self.gamma_d
        ed = self.eta_d

        den_L = (1.0 + gd) * (phi - phi_d) + (gd / g - 1.0) * (phi - kappa)
        den_R = (ed - 1.0) * (phi - phi_d) + (ed / g + 1.0) * (phi - kappa)

        y_upper_L = (rho * gd) / (phi_d * (1.0 + gd))
        y_upper_R = (rho * ed) / (phi_d * (ed - 1.0))
        y_upper = min(y_upper_L, y_upper_R) * (1.0 - 1e-12)

        def lhs_rhs_diff(yb_inv: float) -> float:
            num_L = (rho * gd - phi_d * yb_inv * (1.0 + gd)) * (yb_inv ** (-ed))
            num_R = (rho * ed - phi_d * yb_inv * (ed - 1.0)) * (yb_inv ** gd)
            lhs = (num_L / den_L) ** (1.0 / (1.0 - ed))
            rhs = (num_R / den_R) ** (1.0 / (1.0 + gd))
            return lhs - rhs

        # Scan on fine grid in (0, y_upper) to locate bracket safely
        n_scan = 2000
        lo_scan = y_upper * 0.05
        xs = [
            lo_scan + (y_upper - lo_scan) * i / n_scan for i in range(n_scan + 1)
        ]
        prev_x = xs[0]
        prev_val = lhs_rhs_diff(prev_x)
        bracket = None
        for x in xs[1:]:
            val = lhs_rhs_diff(x)
            if prev_val * val <= 0.0:
                bracket = (prev_x, x)
                break
            prev_x, prev_val = x, val

        if bracket is None:
            raise RuntimeError("Failed to bracket Appendix D root for y_b^inv.")

        self.y_b_inv = bisect_root(lhs_rhs_diff, bracket[0], bracket[1])
        num_R = (rho * ed - phi_d * self.y_b_inv * (ed - 1.0)) * (
            self.y_b_inv ** gd
        )
        self.y_i_inv = (num_R / den_R) ** (1.0 / (1.0 + gd))
        self.Lambda_I = (1.0 - kappa / phi) * (
            (self.y_i_inv / self.base.y_b) ** (1.0 + g)
        )
        self.A_d = (
            -(phi_d * self.y_b_inv * (ed - 1.0) - rho * ed)
            / (gd + ed)
            * (self.y_b_inv ** gd)
        )
        self.B_d = (
            -(phi_d * self.y_b_inv * (1.0 + gd) - rho * gd)
            / (gd + ed)
            * (self.y_b_inv ** (-ed))
        )

    def v(self, y: float) -> float:
        """Scaled equity value across overhang [y_b^inv, y_i^inv) and invest [y_i^inv, inf)."""
        if y <= self.y_b_inv:
            return 0.0
        if y < self.y_i_inv:
            return (
                self.phi_d * y
                - self.rho
                + self.A_d * (y ** (-self.gamma_d))
                + self.B_d * (y ** self.eta_d)
            )
        return (
            self.phi * y
            - self.rho
            - self.Lambda_I
            * ((y / self.base.y_b) ** (-self.gamma))
            * (self.phi * self.base.y_b - self.rho)
        )

    def v_prime(self, y: float) -> float:
        """Marginal equity value v'(y) = marginal q = dV/dY."""
        if y <= self.y_b_inv:
            return 0.0
        if y < self.y_i_inv:
            return (
                self.phi_d
                - self.gamma_d * self.A_d * (y ** (-self.gamma_d - 1.0))
                + self.eta_d * self.B_d * (y ** (self.eta_d - 1.0))
            )
        return self.phi * (
            1.0
            - self.Lambda_I
            * ((y / self.base.y_b) ** (-self.gamma - 1.0))
            / (1.0 + self.gamma)
            * (self.gamma * self.rho / (self.phi * self.base.y_b))
        )

    def v_double_prime(self, y: float) -> float:
        """Second derivative v''(y)."""
        if y <= self.y_b_inv:
            return 0.0
        if y < self.y_i_inv:
            return (
                self.gamma_d
                * (self.gamma_d + 1.0)
                * self.A_d
                * (y ** (-self.gamma_d - 2.0))
                + self.eta_d
                * (self.eta_d - 1.0)
                * self.B_d
                * (y ** (self.eta_d - 2.0))
            )
        return (
            self.Lambda_I
            * self.gamma
            * self.rho
            * ((y / self.base.y_b) ** (-self.gamma - 2.0))
            / (self.base.y_b * self.base.y_b)
        )

    def debt_price(self, y: float) -> float:
        """Debt price p(y) = -V_F(Y, F) = y * v'(y) - v(y) (eq. 8 & 22)."""
        if y <= self.y_b_inv:
            return 0.0
        return y * self.v_prime(y) - self.v(y)

    def g_star(self, y: float) -> float:
        """Issuance rate g*(y) = pi_bar * c / (y^2 * v''(y)) (eq. 29)."""
        if y <= self.y_b_inv:
            return 0.0
        return (self.base.p.pi_bar * self.base.c) / (
            y * y * self.v_double_prime(y)
        )


def run_verification() -> None:
    """Verify propositions, closed-form limits, ODE solvers, and paper figures."""
    print("=" * 72)
    print("DeMarzo & He (2021) - Replication & Verification Suite")
    print("=" * 72)

    # 1. Baseline Diffusion Verification (Propositions 4-6, 10, 11)
    base = DeMarzoHe2021Model(
        ModelParams(r=0.05, mu=0.02, sigma=0.40, pi_bar=0.30, xi=0.20)
    )
    assert abs(base.rho - 1.0) < 1e-12
    assert abs(base.v(base.y_b)) < 1e-12, "Value matching at y_b failed"
    assert abs(base.v_prime_exact(base.y_b)) < 1e-12, "Smooth pasting at y_b failed"

    y_test = base.target_y_xi()
    assert abs(base.g_star(y_test) - base.p.xi) < 1e-12, "Target g*(y_xi*) != xi"

    # Check p(y) == y * v'(y) - v(y) == -V_F (eq. 8 & 22)
    p_from_v = y_test * base.v_prime_exact(y_test) - base.v(y_test)
    assert abs(p_from_v - base.debt_price(y_test)) < 1e-12

    # Check g*(y) == pi_bar * c / (y^2 * v''(y)) (eq. 29)
    g_from_vpp = (base.p.pi_bar * base.c) / (
        y_test * y_test * base.v_double_prime(y_test)
    )
    assert abs(g_from_vpp - base.g_star(y_test)) < 1e-12

    # Check HJB ODE for v(y) at y_test (eq. 9 with G=0, V(Y,F)=v(y)F)
    # No-trade ODE: (r+xi)*v(y) = (1-pi_bar)*y - c*(1-pi_bar) - xi + (mu+xi)*y*v'(y) + 0.5*sigma^2*y^2*v''(y)
    lhs_hjb = (base.p.r + base.p.xi) * base.v(y_test)
    rhs_hjb = (
        (1.0 - base.p.pi_bar) * y_test
        - (base.c * (1.0 - base.p.pi_bar) + base.p.xi)
        + (base.p.mu + base.p.xi) * y_test * base.v_prime_exact(y_test)
        + 0.5 * (base.p.sigma ** 2) * (y_test ** 2) * base.v_double_prime(y_test)
    )
    assert abs(lhs_hjb - rhs_hjb) < 1e-11, f"HJB mismatch: {lhs_hjb} vs {rhs_hjb}"

    # Check Proposition 6: p^0(y) > p(y) and exact tax shield wedge
    wedge = (
        base.debt_price_no_trade(y_test) - base.debt_price(y_test)
    ) - (base.p.pi_bar * base.c / (base.p.r + base.p.xi)) * (
        1.0 - (y_test / base.y_b) ** (-base.gamma)
    )
    assert abs(wedge) < 1e-12

    # Check Section III.D.1 zero-leverage spread limit (eq. 45)
    spread_large_y = base.credit_spread(1000.0 * base.y_b)
    spread_limit = base.zero_leverage_credit_spread_limit()
    assert abs(spread_large_y - spread_limit) < 1e-6
    print(
        f"[OK] Baseline diffusion (xi=20%): gamma={base.gamma:.6f}, "
        f"y_b={base.y_b:.6f}, y_xi*={y_test:.6f}, "
        f"zero-lev spread={spread_limit*100:.4f}%"
    )

    # 2. Figure 3 Target Leverage Ratios Across Maturities (p. 1223)
    print("\n[Figure 3] Target Market Leverage across Maturities (sigma=40%):")
    for mat_yr in (20, 10, 5, 2):
        xi_m = 1.0 / mat_yr
        m = DeMarzoHe2021Model(
            ModelParams(r=0.05, mu=0.02, sigma=0.40, pi_bar=0.30, xi=xi_m)
        )
        y_star = m.target_y_xi()
        lev_star = m.target_market_leverage()
        assert 0.0 < lev_star < 1.0
        print(
            f"  Maturity {mat_yr:2d} yr (xi={xi_m:5.2f}): "
            f"y_b={m.y_b:.5f}, y*={y_star:.5f}, target L*={lev_star*100:5.2f}%"
        )

    # 3. Proposition 7 (Upward Jump-Diffusion) Verification
    jump_m = DeMarzoHe2021Model(
        ModelParams(
            r=0.05, mu=0.02, sigma=0.25, pi_bar=0.30, xi=0.20, lam=0.10, theta=1.5
        )
    )
    assert jump_m.gamma > 0.0
    assert abs(jump_m.v(jump_m.y_b)) < 1e-12
    assert abs(jump_m.v_prime_exact(jump_m.y_b)) < 1e-12
    print(
        f"\n[OK] Jump-diffusion (lam=0.10, theta=1.5): "
        f"gamma={jump_m.gamma:.6f}, y_b={jump_m.y_b:.6f}"
    )

    # 4. Proposition 8 (Positive Recovery with Pari Passu Debt) Verification
    rec_m = DeMarzoHe2021Model(
        ModelParams(
            r=0.05, mu=0.02, sigma=0.40, pi_bar=0.30, xi=0.20, alpha=0.50, beta=0.40
        )
    )
    assert rec_m.Lambda_J >= 1.0
    assert rec_m.y_b >= base.y_b
    assert abs(rec_m.v(rec_m.y_b) - rec_m.p.alpha * rec_m.phi * rec_m.y_b + rec_m.p.beta * rec_m.rho) < 1e-12
    assert abs(rec_m.v_prime_exact(rec_m.y_b) - rec_m.p.alpha * rec_m.phi) < 1e-12
    print(
        f"[OK] Positive recovery (alpha=0.5, beta=0.4): "
        f"Lambda_J={rec_m.Lambda_J:.6f}, y_b^J={rec_m.y_b:.6f}"
    )

    # 5. Proposition 9 (Path-Dependent Debt Simulation vs Integral Eq. 41)
    rng = random.Random(42)
    T = 5.0
    N = 2000
    dt = T / N
    Y_path = [1.0]
    for _ in range(N):
        z = rng.gauss(0.0, 1.0)
        Y_next = Y_path[-1] * math.exp(
            (base.p.mu - 0.5 * base.p.sigma ** 2) * dt
            + base.p.sigma * math.sqrt(dt) * z
        )
        Y_path.append(Y_next)

    F0 = 2.0
    F_disc = base.simulate_debt_path(Y_path, F0, dt)
    # Compare terminal F_T with closed-form integral eq. (41)
    f_star = base.target_f_xi()
    g = base.gamma
    integral_sum = 0.0
    for k in range(N):
        s = k * dt
        integrand = math.exp(g * base.p.xi * (s - T)) * ((f_star * Y_path[k]) ** g)
        integral_sum += integrand * dt
    F_T_int = (
        (F0 ** g) * math.exp(-g * base.p.xi * T) + g * base.p.xi * integral_sum
    ) ** (1.0 / g)
    rel_err = abs(F_disc[-1] - F_T_int) / F_T_int
    assert rel_err < 1e-3, f"Path simulation vs integral mismatch: {rel_err}"
    print(
        f"[OK] Proposition 9 simulation (N={N}): F_T(eq.42)={F_disc[-1]:.6f}, "
        f"F_T(eq.41)={F_T_int:.6f}, rel_err={rel_err:.2e}"
    )

    # 6. Figure 4 (Debt Capacity & TEV Drop) Verification
    print("\n[Figure 4] Debt Capacity and TEV/Unlevered at d=40%:")
    for mat_yr in (20, 10, 5, 2, 1):
        m = DeMarzoHe2021Model(
            ModelParams(r=0.05, mu=0.02, sigma=0.40, pi_bar=0.30, xi=1.0 / mat_yr)
        )
        _, d_cap = m.debt_capacity()
        assert d_cap > 0.0
        if d_cap >= 0.40:
            y_40 = m.y_from_debt_to_unlevered(0.40)
            tev_40 = m.tev_over_unlevered(y_40)
            print(
                f"  Maturity {mat_yr:2d} yr: debt_cap={d_cap*100:5.2f}%, "
                f"TEV/(phi*Y) at d=40% -> {tev_40*100:5.2f}%"
            )
        else:
            print(f"  Maturity {mat_yr:2d} yr: debt_cap={d_cap*100:5.2f}% (< 40%)")

    # 7. Figure 5 (Expected Bankruptcy Costs ODE, fn. 48) Verification
    print("\n[Figure 5] Expected Bankruptcy Cost BC(y) via fn. 48 ODE (sigma=25%):")
    for mat_yr in (20, 10, 5, 2, 1):
        m = DeMarzoHe2021Model(
            ModelParams(r=0.05, mu=0.02, sigma=0.25, pi_bar=0.30, xi=1.0 / mat_yr)
        )
        y_grid, bc_grid, bc_inf = m.solve_expected_bankruptcy_cost()
        assert 0.0 < bc_inf < 1.0, f"Invalid BC(inf)={bc_inf}"
        # Monotonicity check
        assert all(
            bc_grid[i] >= bc_grid[i + 1] - 1e-12 for i in range(len(bc_grid) - 1)
        ), "BC(y) must be monotone non-increasing"
        _, d_cap = m.debt_capacity()
        bc_40_str = "N/A (exceeds cap)"
        if d_cap >= 0.40:
            y_40 = m.y_from_debt_to_unlevered(0.40)
            bc_40 = m.eval_bc(y_40, y_grid, bc_grid)
            assert bc_40 > bc_inf
            bc_40_str = f"{bc_40*100:5.2f}%"
        print(
            f"  Maturity {mat_yr:2d} yr: BC(d=0)={bc_inf*100:5.2f}%, "
            f"BC(d=40%)={bc_40_str}"
        )

    # 8. Figure 6 & Appendix D (Endogenous Investment) Verification
    inv = EndogenousInvestmentModel(
        r=0.05, mu=0.02, mu0=0.0, sigma=0.10, pi_bar=0.30, xi=0.01, kappa=22.0
    )
    # Verify exact boundary & pasting conditions stated in Appendix D (p. 1247):
    # v_NI(y_b^inv) = v_NI'(y_b^inv) = 0, v_I(y_i^inv) = v_NI(y_i^inv),
    # and v_I'(y_i^inv) = v_NI'(y_i^inv) = kappa.
    assert abs(inv.v(inv.y_b_inv)) < 1e-11, "v_NI(y_b^inv) != 0"
    assert abs(inv.v_prime(inv.y_b_inv)) < 1e-11, "v_NI'(y_b^inv) != 0"

    eps = 1e-12
    v_left = inv.v(inv.y_i_inv - eps)
    v_right = inv.v(inv.y_i_inv + eps)
    vp_left = inv.v_prime(inv.y_i_inv - eps)
    vp_right = inv.v_prime(inv.y_i_inv + eps)
    vpp_left = inv.v_double_prime(inv.y_i_inv - eps)
    vpp_right = inv.v_double_prime(inv.y_i_inv + eps)

    assert abs(vp_left - inv.kappa) < 1e-6, f"v_NI'(y_i^inv)={vp_left} != kappa"
    assert abs(vp_right - inv.kappa) < 1e-6, f"v_I'(y_i^inv)={vp_right} != kappa"
    assert abs(v_left - v_right) < 1e-6, "Value continuity at y_i^inv failed"
    # HJB-implied consistency check: v'' continuity holds automatically once v and v'=kappa match.
    assert abs(vpp_left - vpp_right) / vpp_right < 1e-6, (
        f"HJB-implied v'' continuity at y_i^inv failed: {vpp_left} vs {vpp_right}"
    )
    assert inv.y_b_inv < inv.base.y_b < inv.y_i_inv
    assert inv.Lambda_I > 1.0

    # Verify g*(y_i^inv) continuity
    g_left = inv.g_star(inv.y_i_inv - eps)
    g_right = inv.g_star(inv.y_i_inv + eps)
    assert abs(g_left - g_right) < 1e-6

    print("\n[Figure 6 / Appendix D] Endogenous Investment Solution:")
    print(f"  phi         = {inv.phi:.6f}, phi_d = {inv.phi_d:.6f}")
    print(f"  gamma       = {inv.gamma:.6f}, gamma_d = {inv.gamma_d:.6f}, eta_d = {inv.eta_d:.6f}")
    print(
        f"  Cutoffs     : y_b^inv={inv.y_b_inv:.6f} < y_b={inv.base.y_b:.6f} "
        f"< y_i^inv={inv.y_i_inv:.6f}"
    )
    print(f"  Lambda_I    = {inv.Lambda_I:.6f}")
    print(f"  A_d, B_d    = {inv.A_d:.6e}, {inv.B_d:.6e}")
    print("\nAll verification checks passed.")


if __name__ == "__main__":
    run_verification()
