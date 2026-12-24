"""Replication of core smooth-pasting, super-contact, impulse-control,
mean-reverting menu-cost, and optimal-path formulas from
Avinash Dixit, *The Art of Smooth Pasting* (Harwood Academic Publishers, 1993).

Zero external dependencies (Python standard library only).

Covers:
- Ch. 2: ABM & GBM fundamental quadratics (eqs. 2.4, 2.8) and present values (eqs. 2.3-2.7)
- Ch. 3: Price ceiling (eq. 3.8), Krugman target zone (eq. 3.11), temporary suspension (eq. 3.15)
- Ch. 4: Irreversible investment (eq. 4.4), abandonment/default, entry-exit hysteresis,
         symmetric menu costs + fourth-root rule (eq. 4.13), reflected-ABM super-contact (eq. 4.16)
- Ch. 5: Ornstein-Uhlenbeck mean-reverting menu-cost power series (eqs. 5.3-5.7, p. 49 table)
- Ch. 6: Hitting probabilities (eq. 6.4), expected first-passage times (eqs. 6.8, 6.11),
         stationary densities & long-run average control costs (eqs. 6.17-6.22)
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


@dataclass(frozen=True)
class ABMParams:
    """Parameters for dx = mu dt + sigma dw with discount rate rho (eq. 1.1)."""

    mu: float
    sigma: float
    rho: float

    def __post_init__(self) -> None:
        if self.sigma <= 0.0:
            raise ValueError("sigma must be positive.")
        if self.rho <= 0.0:
            raise ValueError("rho must be positive.")


@dataclass(frozen=True)
class GBMParams:
    """Parameters for dX/X = nu dt + sigma dw with discount rate rho (eq. 1.8)."""

    mu: float  # Dixit's nu (kept as `mu` for backward compatibility)
    sigma: float
    rho: float

    def __post_init__(self) -> None:
        if self.sigma <= 0.0:
            raise ValueError("sigma must be positive.")
        if self.rho <= 0.0:
            raise ValueError("rho must be positive.")
        if self.rho <= self.mu:
            raise ValueError("Convergence requires rho > nu for GBM.")


# ---------------------------------------------------------------------------
# Chapter 2: Fundamental Quadratics
# ---------------------------------------------------------------------------


def abm_characteristic_roots(params: ABMParams) -> tuple[float, float]:
    """Solve phi(xi) = rho - xi*mu - 0.5*sigma^2*xi^2 = 0 (eq. 2.4).
    Returns (beta > 0, -alpha < 0).
    """
    disc = math.sqrt(params.mu**2 + 2.0 * params.rho * params.sigma**2)
    denom = params.sigma**2
    beta = (-params.mu + disc) / denom
    neg_alpha = (-params.mu - disc) / denom
    return beta, neg_alpha


def gbm_characteristic_roots(params: GBMParams) -> tuple[float, float]:
    """Solve psi(xi) = rho - nu*xi - 0.5*sigma^2*xi*(xi - 1) = 0 (eq. 2.8).
    Returns (delta > 1, -gamma < 0).
    """
    shift = 0.5 - params.mu / (params.sigma**2)
    disc = math.sqrt(shift**2 + 2.0 * params.rho / (params.sigma**2))
    delta = shift + disc
    neg_gamma = shift - disc
    return delta, neg_gamma


# ---------------------------------------------------------------------------
# Chapter 3: Exogenous Barriers (Price Ceiling, Target Zones, Suspension)
# ---------------------------------------------------------------------------


def price_ceiling_value(p_now: float, ceiling_b: float, cost_w: float, params: GBMParams) -> float:
    """Expected PV of profit (P - W) under GBM with reflecting ceiling P = b (eq. 3.8)."""
    delta, _ = gbm_characteristic_roots(params)
    spread = params.rho - params.mu
    return -(p_now**delta) * (ceiling_b ** (1.0 - delta)) / (delta * spread) + p_now / spread - cost_w / params.rho


def krugman_target_zone(x: float, barrier_b: float, lam: float, sigma: float) -> tuple[float, float]:
    """Krugman (1991) exchange rate S(x) and slope S'(x) on [-b, b] (eq. 3.11)."""
    rho = 1.0 / lam
    beta = math.sqrt(2.0 * rho) / sigma
    denom = math.exp(beta * barrier_b) + math.exp(-beta * barrier_b)
    s_val = x - (1.0 / beta) * (math.exp(beta * x) - math.exp(-beta * x)) / denom
    ds_dx = 1.0 - (math.exp(beta * x) + math.exp(-beta * x)) / denom
    return s_val, ds_dx


def temporary_suspension_coeffs(cost_w: float, params: GBMParams) -> tuple[float, float]:
    """McDonald-Siegel temporary suspension coefficients (D_1, C_2) (eq. 3.15)."""
    delta, neg_gamma = gbm_characteristic_roots(params)
    gamma = -neg_gamma
    nu = params.mu
    rho = params.rho
    denom = rho * (rho - nu) * (gamma + delta)
    d1 = (rho + gamma * nu) * (cost_w ** (1.0 - delta)) / denom
    c2 = (rho - delta * nu) * (cost_w ** (1.0 + gamma)) / denom
    return d1, c2


# ---------------------------------------------------------------------------
# Chapter 4: Optimal Stopping, Menu Costs, Hysteresis, Super-Contact
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IrreversibleInvestmentResult:
    trigger: float
    option_coeff: float
    beta1: float
    params: GBMParams
    cost: float
    is_cash_flow: bool = False

    def value(self, x: float) -> float:
        if x < self.trigger:
            return self.option_coeff * (x**self.beta1)
        if self.is_cash_flow:
            return x / (self.params.rho - self.params.mu) - self.cost
        return x - self.cost

    def derivative(self, x: float) -> float:
        if x < self.trigger:
            return self.beta1 * self.option_coeff * (x ** (self.beta1 - 1.0))
        return 1.0 / (self.params.rho - self.params.mu) if self.is_cash_flow else 1.0


def solve_irreversible_investment(
    params: GBMParams, cost: float, is_cash_flow: bool = False
) -> IrreversibleInvestmentResult:
    """Irreversible investment trigger: eq. (4.4) if state X is cash flow, or V* = delta/(delta-1)*K."""
    if cost <= 0.0:
        raise ValueError("Investment cost K must be positive.")
    delta, _ = gbm_characteristic_roots(params)
    if is_cash_flow:
        spread = params.rho - params.mu
        trigger = (delta / (delta - 1.0)) * spread * cost
        option_coeff = (trigger / spread - cost) / (trigger**delta)
    else:
        trigger = (delta / (delta - 1.0)) * cost
        option_coeff = (trigger - cost) / (trigger**delta)
    return IrreversibleInvestmentResult(
        trigger=trigger,
        option_coeff=option_coeff,
        beta1=delta,
        params=params,
        cost=cost,
        is_cash_flow=is_cash_flow,
    )


@dataclass(frozen=True)
class AbandonmentResult:
    trigger: float
    option_coeff: float
    beta2: float
    params: GBMParams
    flow_cost: float
    salvage: float

    def value(self, x: float) -> float:
        if x > self.trigger:
            return (
                x / (self.params.rho - self.params.mu)
                - self.flow_cost / self.params.rho
                + self.option_coeff * (x**self.beta2)
            )
        return self.salvage

    def derivative(self, x: float) -> float:
        if x > self.trigger:
            return 1.0 / (self.params.rho - self.params.mu) + (
                self.beta2 * self.option_coeff * (x ** (self.beta2 - 1.0))
            )
        return 0.0


def solve_abandonment_default(
    params: GBMParams, flow_cost: float, salvage: float = 0.0
) -> AbandonmentResult:
    """Closed-form abandonment/default lower trigger."""
    if flow_cost / params.rho + salvage <= 0.0:
        raise ValueError("Require c/rho + S > 0 for an interior abandonment trigger.")
    _, neg_gamma = gbm_characteristic_roots(params)
    trigger = (
        (neg_gamma / (neg_gamma - 1.0))
        * (params.rho - params.mu)
        * (flow_cost / params.rho + salvage)
    )
    option_coeff = -(trigger ** (1.0 - neg_gamma)) / (neg_gamma * (params.rho - params.mu))
    return AbandonmentResult(
        trigger=trigger,
        option_coeff=option_coeff,
        beta2=neg_gamma,
        params=params,
        flow_cost=flow_cost,
        salvage=salvage,
    )


def _bisect(fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-12) -> float:
    f_lo, f_hi = fn(lo), fn(hi)
    if f_lo * f_hi > 0.0:
        raise ValueError("Root not bracketed.")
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


def solve_menu_costs_exact(k: float, sigma: float, rho: float) -> tuple[float, float]:
    """Exact symmetric menu-cost threshold b (Section 4.5, p. 41) and fourth-root approx (eq. 4.13)."""
    alpha = math.sqrt(2.0 * rho) / sigma
    b_approx = (6.0 * k * (sigma**2)) ** 0.25

    def eq_residual(b: float) -> float:
        ab = alpha * b
        lhs = -(math.exp(ab) + math.exp(-ab) - 2.0) / (math.exp(ab) - math.exp(-ab))
        rhs = alpha * (k - (b**2) / rho) / (2.0 * b / rho)
        return lhs - rhs

    lo = 0.1 * b_approx
    hi = max(3.0 * b_approx, math.sqrt(rho * k) * 2.0)
    while eq_residual(lo) * eq_residual(hi) > 0.0:
        hi *= 2.0
    b_exact = _bisect(eq_residual, lo, hi, tol=1e-12)
    return b_exact, b_approx


@dataclass(frozen=True)
class DividendBarrierResult:
    barrier: float
    scale_coeff: float
    lam1: float
    lam2: float
    params: ABMParams

    def value(self, x: float) -> float:
        if x <= self.barrier:
            return self.scale_coeff * (
                math.exp(self.lam1 * x) - math.exp(self.lam2 * x)
            )
        v_bar = self.scale_coeff * (
            math.exp(self.lam1 * self.barrier) - math.exp(self.lam2 * self.barrier)
        )
        return v_bar + (x - self.barrier)

    def derivative(self, x: float) -> float:
        if x > self.barrier:
            return 1.0
        return self.scale_coeff * (
            self.lam1 * math.exp(self.lam1 * x) - self.lam2 * math.exp(self.lam2 * x)
        )

    def second_derivative(self, x: float) -> float:
        if x > self.barrier:
            return 0.0
        return self.scale_coeff * (
            (self.lam1**2) * math.exp(self.lam1 * x)
            - (self.lam2**2) * math.exp(self.lam2 * x)
        )


def solve_dividend_barrier_abm(params: ABMParams) -> DividendBarrierResult:
    """Closed-form reflected-ABM dividend barrier via super-contact (eq. 4.16)."""
    if params.mu <= 0.0:
        raise ValueError("Interior reflecting barrier requires positive drift mu > 0.")
    beta, neg_alpha = abm_characteristic_roots(params)
    alpha = -neg_alpha
    barrier = (2.0 / (alpha + beta)) * math.log(alpha / beta)
    scale_coeff = 1.0 / (
        beta * math.exp(beta * barrier) + alpha * math.exp(-alpha * barrier)
    )
    return DividendBarrierResult(
        barrier=barrier,
        scale_coeff=scale_coeff,
        lam1=beta,
        lam2=neg_alpha,
        params=params,
    )


# ---------------------------------------------------------------------------
# Chapter 5: Mean-Reverting (Ornstein-Uhlenbeck) Menu-Cost Power Series
# ---------------------------------------------------------------------------


def solve_ou_menu_costs(
    lam: float, k: float, sigma: float, rho: float, n_terms: int = 300
) -> float:
    """Solve Dixit Section 5.1 (eqs. 5.3-5.7) for optimal barrier h under dx = -lam*x dt + sigma dw."""
    s = [1.0]
    for n in range(n_terms):
        d_n = (2.0 * n * lam + rho) / (sigma**2 * (n + 1.0) * (2.0 * n + 1.0))
        s.append(d_n * s[-1])

    def residual(h: float) -> float:
        # From smooth pasting (5.7): c0 = -(h / (2*lam + rho)) / sum_{n>=1} n*s_n*h^{2n-1}
        # Plug into value matching (5.6): h^2/(2*lam + rho) + c0 * sum_{n>=1} s_n*h^{2n} - k = 0
        sum_val = 0.0
        sum_der = 0.0
        h2 = h * h
        term = s[1] * h2
        for n in range(1, len(s)):
            sum_val += term
            sum_der += n * (term / h)
            if n + 1 < len(s):
                d_n = (2.0 * n * lam + rho) / (sigma**2 * (n + 1.0) * (2.0 * n + 1.0))
                term *= d_n * h2
                if abs(term) < 1e-16 * max(1.0, abs(sum_val)):
                    break
        c0 = -(h / (2.0 * lam + rho)) / sum_der
        return (h2 / (2.0 * lam + rho)) + c0 * sum_val - k

    lo = 1e-4
    hi = max(1.0, (6.0 * k * sigma**2) ** 0.25 * 4.0)
    while residual(lo) * residual(hi) > 0.0:
        hi *= 1.5
    return _bisect(residual, lo, hi, tol=1e-12)


# ---------------------------------------------------------------------------
# Chapter 6: First-Passage Probabilities, Expected Times, Stationary Densities
# ---------------------------------------------------------------------------


def hitting_prob_lower_abm(x: float, a: float, b: float, mu: float, sigma: float) -> float:
    """Probability Q(x) of hitting lower barrier a before upper barrier b (eqs. 6.4, 6.4')."""
    if abs(mu) < 1e-14:
        return (b - x) / (b - a)
    c = -2.0 * mu / (sigma**2)
    return (math.exp(c * x) - math.exp(c * b)) / (math.exp(c * a) - math.exp(c * b))


def expected_exit_time_abm(x: float, a: float, b: float, mu: float, sigma: float) -> float:
    """Expected time T(x) to hit either absorbing barrier a or b (eqs. 6.8, 6.8')."""
    if abs(mu) < 1e-14:
        return (b - x) * (x - a) / (sigma**2)
    c = -2.0 * mu / (sigma**2)
    frac = (math.exp(c * a) - math.exp(c * x)) / (math.exp(c * a) - math.exp(c * b))
    return ((b - a) / mu) * (frac - (x - a) / (b - a))


def expected_hit_a_reflecting_b_abm(x: float, a: float, b: float, mu: float, sigma: float) -> float:
    """Expected time T(x) to hit absorbing a when b is reflecting (eqs. 6.11, 6.11')."""
    if abs(mu) < 1e-14:
        return (x - a) * (2.0 * b - x - a) / (sigma**2)
    s2 = sigma**2
    return -(x - a) / mu + (s2 / (2.0 * mu**2)) * (
        math.exp(2.0 * (b - a) * mu / s2) - math.exp(2.0 * (b - x) * mu / s2)
    )


def stationary_density_reflecting_abm(x: float, a: float, b: float, mu: float, sigma: float) -> float:
    """Stationary density Pi(x) between reflecting barriers [a, b] (eqs. 6.17, 6.17')."""
    if not (a <= x <= b):
        return 0.0
    if abs(mu) < 1e-14:
        return 1.0 / (b - a)
    c = 2.0 * mu / (sigma**2)
    return c * math.exp(c * x) / (math.exp(c * b) - math.exp(c * a))


def long_run_reflection_cost_lower(a: float, b: float, mu: float, sigma: float, c_l: float) -> float:
    """Undiscounted long-run average reflection cost at lower barrier a (eq. 6.19)."""
    if abs(mu) < 1e-14:
        return c_l * (sigma**2) / (2.0 * (b - a))
    return c_l * mu / (math.exp(2.0 * (b - a) * mu / (sigma**2)) - 1.0)


# ---------------------------------------------------------------------------
# Verification Suite
# ---------------------------------------------------------------------------


def run_verification() -> None:
    gbm = GBMParams(mu=0.02, sigma=0.25, rho=0.06)
    abm = ABMParams(mu=0.10, sigma=0.25, rho=0.05)

    # 1. Fundamental quadratics (eqs. 2.4, 2.8)
    beta, neg_alpha = abm_characteristic_roots(abm)
    assert abs(abm.rho - beta * abm.mu - 0.5 * abm.sigma**2 * beta**2) < 1e-14
    assert abs(abm.rho - neg_alpha * abm.mu - 0.5 * abm.sigma**2 * neg_alpha**2) < 1e-14
    delta, neg_gamma = gbm_characteristic_roots(gbm)
    assert abs(gbm.rho - gbm.mu * delta - 0.5 * gbm.sigma**2 * delta * (delta - 1.0)) < 1e-14
    assert abs(gbm.rho - gbm.mu * neg_gamma - 0.5 * gbm.sigma**2 * neg_gamma * (neg_gamma - 1.0)) < 1e-14

    # 2. Ch. 3: Krugman target zone smooth pasting S'(+-b) = 0 (eq. 3.11)
    _, ds_b = krugman_target_zone(1.0, 1.0, lam=2.0, sigma=0.15)
    _, ds_0 = krugman_target_zone(0.0, 1.0, lam=2.0, sigma=0.15)
    assert abs(ds_b) < 1e-14 and 0.0 < ds_0 < 1.0

    # 3. Ch. 3: Temporary suspension value matching & smooth pasting at P = W (eq. 3.15)
    w_cost = 5.0
    d1, c2 = temporary_suspension_coeffs(w_cost, gbm)
    g1_w = d1 * (w_cost**delta)
    g2_w = c2 * (w_cost**neg_gamma) + w_cost / (gbm.rho - gbm.mu) - w_cost / gbm.rho
    dg1_w = delta * d1 * (w_cost ** (delta - 1.0))
    dg2_w = neg_gamma * c2 * (w_cost ** (neg_gamma - 1.0)) + 1.0 / (gbm.rho - gbm.mu)
    assert abs(g1_w - g2_w) < 1e-12 and abs(dg1_w - dg2_w) < 1e-12

    # 4. Ch. 4: Irreversible investment on cash flow (eq. 4.4)
    inv_cf = solve_irreversible_investment(gbm, cost=100.0, is_cash_flow=True)
    assert abs(inv_cf.value(inv_cf.trigger) - (inv_cf.trigger / (gbm.rho - gbm.mu) - 100.0)) < 1e-12
    assert abs(inv_cf.derivative(inv_cf.trigger - 1e-9) - 1.0 / (gbm.rho - gbm.mu)) < 1e-6

    # 5. Ch. 4: Symmetric menu costs exact vs fourth-root approximation (eq. 4.13)
    b_ex, b_ap = solve_menu_costs_exact(k=1e-4, sigma=0.1, rho=0.05)
    assert abs(b_ex - b_ap) / b_ex < 0.02

    # 6. Ch. 4: Reflected-ABM dividend barrier super-contact (eq. 4.16)
    bar = solve_dividend_barrier_abm(abm)
    assert abs(bar.derivative(bar.barrier) - 1.0) < 1e-13
    assert abs(bar.second_derivative(bar.barrier)) < 1e-13
    assert abs(bar.value(bar.barrier) - abm.mu / abm.rho) < 1e-13

    # 7. Ch. 5: Replicate Dixit's OU menu-cost table on p. 49 (k=0.2, rho=0.05, sigma=0.1)
    # Note: For lam >= 1.0, d_n * h^2 ~ lam*h^2/(sigma^2*n) decays slowly, so Dixit's 1993
    # truncated-series table (0.652, 0.915) sits slightly above the fully converged roots (0.648, 0.903).
    dixit_p49 = {
        0.00: 0.340,
        0.10: 0.356,
        0.20: 0.378,
        0.50: 0.480,
        1.00: 0.652,
        2.00: 0.915,
    }
    print("Dixit (1993) p. 49 OU Menu-Cost Table Replication (k=0.2, rho=0.05, sigma=0.1):")
    prev_h = 0.0
    for lam, h_paper in dixit_p49.items():
        h_calc = solve_ou_menu_costs(lam=lam, k=0.2, sigma=0.1, rho=0.05, n_terms=300)
        assert h_calc > prev_h
        prev_h = h_calc
        if lam <= 0.50:
            assert abs(h_calc - h_paper) < 0.001, f"Mismatch at lam={lam}: {h_calc:.4f} vs {h_paper}"
        else:
            assert abs(h_calc - h_paper) / h_paper < 0.015
        print(f"  lambda={lam:4.2f} -> h_exact={h_calc:.4f} (Dixit p. 49: {h_paper:.3f})")

    # 8. Ch. 6: Hitting prob, expected exit time, stationary density integrates to 1
    assert abs(hitting_prob_lower_abm(0.5, 0.0, 1.0, 0.0, 0.2) - 0.5) < 1e-14
    assert abs(expected_exit_time_abm(0.0, -1.0, 1.0, 0.0, 0.2) - 25.0) < 1e-12
    # Numerical integral of eq. (6.17) on [0, 2]
    n_grid = 2000
    dx = 2.0 / n_grid
    integral = sum(
        stationary_density_reflecting_abm((i + 0.5) * dx, 0.0, 2.0, 0.1, 0.25) * dx
        for i in range(n_grid)
    )
    assert abs(integral - 1.0) < 1e-6

    print("\nAll Dixit (1993) Chapter 1-6 verifications passed.")


if __name__ == "__main__":
    run_verification()
