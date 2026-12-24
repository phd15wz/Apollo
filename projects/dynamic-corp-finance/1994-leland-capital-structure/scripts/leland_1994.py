"""Replication of Hayne E. Leland (1994),
"Corporate Debt Value, Bond Covenants, and Optimal Capital Structure",
The Journal of Finance, Vol. 49, No. 4, pp. 1213-1252.

Zero external dependencies (Python standard library only).

Reproduces:
- Section I-III: Unprotected debt, endogenous default (eqs. 5, 7, 9, 11-25)
- Section IV-V: Protected debt with positive net-worth covenant (eqs. 26-29)
- Section VI & Appendix A: Tax-shelter loss (V < V_T), net payouts (d), APR violations (b)
- Section VII / Table IV: Asset substitution under unprotected vs. protected debt
- Section VIII: Debt repurchase externality numerical example (pp. 1246-1247)
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


@dataclass(frozen=True)
class LelandParams:
    """Core parameters for Leland (1994)."""

    v0: float = 100.0
    sigma: float = 0.20
    r: float = 0.06
    tau: float = 0.35
    alpha: float = 0.50
    payout_rate: float = 0.0  # d in Section VI.B (eq. 32)
    apr_violation: float = 0.0  # b in Section VI.C (eqs. 36-37)

    def __post_init__(self) -> None:
        if self.v0 <= 0.0 or self.sigma <= 0.0 or self.r <= 0.0:
            raise ValueError("v0, sigma, and r must be positive.")
        if not (0.0 <= self.tau < 1.0):
            raise ValueError("tau must lie in [0, 1).")
        if not (0.0 <= self.alpha <= 1.0):
            raise ValueError("alpha must lie in [0, 1].")
        if self.payout_rate < 0.0:
            raise ValueError("payout_rate d must be nonnegative.")
        if not (0.0 <= self.apr_violation < 1.0):
            raise ValueError("apr_violation b must lie in [0, 1).")

    @property
    def X(self) -> float:
        """Positive exponent X from eq. (5) (when d=0) or eq. (34) (when d>0)."""
        s2 = self.sigma**2
        if self.payout_rate == 0.0:
            return 2.0 * self.r / s2
        drift_adj = self.r - self.payout_rate - 0.5 * s2
        return (drift_adj + math.sqrt(drift_adj**2 + 2.0 * s2 * self.r)) / s2


# ---------------------------------------------------------------------------
# Section I-III: Unprotected Debt (Endogenous Bankruptcy)
# ---------------------------------------------------------------------------


def endogenous_vb(coupon: float, p: LelandParams) -> float:
    """Endogenous bankruptcy trigger V_B from eq. (14) or eq. (37) with APR violation b."""
    x = p.X
    denom = p.r * (1.0 - p.apr_violation + p.alpha * p.apr_violation)
    return ((1.0 - p.tau) * coupon / denom) * (x / (1.0 + x))


def debt_value_given_vb(v: float, coupon: float, vb: float, p: LelandParams) -> float:
    """Debt value D(V) for arbitrary bankruptcy trigger V_B (eq. 7 / eq. 36)."""
    if v <= vb:
        return (1.0 - p.apr_violation) * (1.0 - p.alpha) * vb
    pb = (v / vb) ** (-p.X)
    return coupon / p.r + ((1.0 - p.apr_violation) * (1.0 - p.alpha) * vb - coupon / p.r) * pb


def bankruptcy_cost_value(v: float, vb: float, p: LelandParams) -> float:
    """Present value of bankruptcy costs BC(V) (eq. 9)."""
    if v <= vb:
        return p.alpha * vb
    return p.alpha * vb * ((v / vb) ** (-p.X))


def tax_benefit_value(v: float, coupon: float, vb: float, p: LelandParams) -> float:
    """Present value of tax shield TB(V) with full deductibility above V_B (eq. 11)."""
    if v <= vb:
        return 0.0
    return (p.tau * coupon / p.r) * (1.0 - (v / vb) ** (-p.X))


def firm_value_given_vb(v: float, coupon: float, vb: float, p: LelandParams) -> float:
    """Total levered firm value v(V) = V + TB(V) - BC(V) (eq. 12)."""
    return v + tax_benefit_value(v, coupon, vb, p) - bankruptcy_cost_value(v, vb, p)


def equity_value_given_vb(v: float, coupon: float, vb: float, p: LelandParams) -> float:
    """Equity value E(V) = v(V) - D(V) (eq. 13)."""
    return firm_value_given_vb(v, coupon, vb, p) - debt_value_given_vb(v, coupon, vb, p)


def equity_volatility(
    v: float,
    eq_fn: Callable[[float], float],
    sigma: float,
    rel_h: float = 1e-5,
) -> float:
    """Instantaneous equity return volatility sigma_E = sigma * (V / E) * (dE / dV)."""
    e_val = eq_fn(v)
    if e_val <= 0.0:
        return float("nan")
    h = rel_h * v
    de_dv = (eq_fn(v + h) - eq_fn(v - h)) / (2.0 * h)
    return sigma * (v / e_val) * de_dv


def unprotected_m_h_k(p: LelandParams) -> tuple[float, float, float]:
    """Constants m, h, k from p. 1223 (valid for b = 0)."""
    if p.apr_violation != 0.0:
        raise ValueError("m, h, k closed forms assume absolute priority (b = 0).")
    x = p.X
    m = (((1.0 - p.tau) * x) / (p.r * (1.0 + x))) ** x / (1.0 + x)
    h = (1.0 + x + p.alpha * (1.0 - p.tau) * x / p.tau) * m
    k = (1.0 + x - (1.0 - p.alpha) * (1.0 - p.tau) * x) * m
    return m, h, k


@dataclass(frozen=True)
class CapitalStructureSummary:
    coupon: float
    vb: float
    debt: float
    equity: float
    firm_value: float
    leverage: float
    debt_yield: float
    yield_spread_bps: float
    equity_vol: float


def optimal_unprotected(p: LelandParams) -> CapitalStructureSummary:
    """Optimal capital structure for unprotected debt (eqs. 21-25 when b=0; golden-section when b>0)."""
    if p.apr_violation == 0.0:
        _, h, _ = unprotected_m_h_k(p)
        c_star = p.v0 * ((1.0 + p.X) * h) ** (-1.0 / p.X)
    else:
        c_star = _maximize_1d(
            lambda c: firm_value_given_vb(p.v0, c, endogenous_vb(c, p), p),
            lo=1e-4,
            hi=0.30 * p.v0,
        )

    vb = endogenous_vb(c_star, p)
    d_val = debt_value_given_vb(p.v0, c_star, vb, p)
    v_val = firm_value_given_vb(p.v0, c_star, vb, p)
    e_val = v_val - d_val
    r_debt = c_star / d_val
    eq_vol = equity_volatility(
        p.v0, lambda v: equity_value_given_vb(v, c_star, vb, p), p.sigma
    )
    return CapitalStructureSummary(
        coupon=c_star,
        vb=vb,
        debt=d_val,
        equity=e_val,
        firm_value=v_val,
        leverage=d_val / v_val,
        debt_yield=r_debt,
        yield_spread_bps=(r_debt - p.r) * 1e4,
        equity_vol=eq_vol,
    )


# ---------------------------------------------------------------------------
# Section IV-V: Protected Debt (Positive Net-Worth Covenant, V_B = D_0)
# ---------------------------------------------------------------------------


def _bisect_root(
    fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-12
) -> float:
    f_lo = fn(lo)
    f_hi = fn(hi)
    if f_lo * f_hi > 0.0:
        raise ValueError("Root not bracketed in bisection.")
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


def _maximize_1d(
    fn: Callable[[float], float], lo: float, hi: float, tol: float = 1e-9
) -> float:
    """Golden-section search for a unimodal scalar function on [lo, hi]."""
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc = fn(c)
    fd = fn(d)
    for _ in range(200):
        if abs(hi - lo) < tol:
            break
        if fc < fd:
            lo = c
            c = d
            fc = fd
            d = lo + gr * (hi - lo)
            fd = fn(d)
        else:
            hi = d
            d = c
            fd = fc
            c = hi - gr * (hi - lo)
            fc = fn(c)
    return 0.5 * (lo + hi)


def protected_debt_d0(coupon: float, p: LelandParams) -> float:
    """Solve eq. (26) for initial protected debt value D_0(V_0) = V_B."""
    if coupon <= 0.0:
        return 0.0
    if p.alpha == 0.0 and p.apr_violation == 0.0:
        return min(coupon / p.r, p.v0)

    def eq26_residual(d0: float) -> float:
        rhs = (
            coupon / p.r
            + ((1.0 - p.apr_violation) * (1.0 - p.alpha) * d0 - coupon / p.r)
            * ((p.v0 / d0) ** (-p.X))
        )
        return d0 - rhs

    hi = min(coupon / p.r, p.v0 * (1.0 - 1e-12))
    lo = 1e-9
    return _bisect_root(eq26_residual, lo, hi, tol=1e-12)


def optimal_protected(p: LelandParams) -> CapitalStructureSummary:
    """Optimal capital structure for protected debt (Section V; closed form eqs. 27-29 if alpha=0)."""
    if p.alpha == 0.0 and p.apr_violation == 0.0:
        m, h, _ = unprotected_m_h_k(p)
        d0_star = p.v0 * (m / h) ** (1.0 / p.X)
        c_star = p.r * d0_star
    else:
        # Upper coupon bound where D_0(V_0) stays strictly below V_0.
        c_max_grid = 0.25 * p.v0

        def obj(c: float) -> float:
            d0 = protected_debt_d0(c, p)
            return firm_value_given_vb(p.v0, c, d0, p)

        c_star = _maximize_1d(obj, lo=1e-4, hi=c_max_grid)

    vb = protected_debt_d0(c_star, p)
    d_val = vb
    v_val = firm_value_given_vb(p.v0, c_star, vb, p)
    e_val = v_val - d_val
    r_debt = c_star / d_val
    eq_vol = equity_volatility(
        p.v0, lambda v: equity_value_given_vb(v, c_star, vb, p), p.sigma
    )
    return CapitalStructureSummary(
        coupon=c_star,
        vb=vb,
        debt=d_val,
        equity=e_val,
        firm_value=v_val,
        leverage=d_val / v_val,
        debt_yield=r_debt,
        yield_spread_bps=(r_debt - p.r) * 1e4,
        equity_vol=eq_vol,
    )


# ---------------------------------------------------------------------------
# Section VI.A & Appendix A: Loss of Tax Deductibility Below V_T
# ---------------------------------------------------------------------------


def tax_cutoff_unprotected_values(
    v: float, coupon: float, vt: float, p: LelandParams
) -> tuple[float, float, float, float]:
    """Appendix A (eqs. 44-56): returns (V_B, D(V), v(V), E(V)) when TB flow = 0 for V <= V_T."""
    x = p.X
    vb_full = endogenous_vb(coupon, p)
    if vt <= vb_full:
        d_val = debt_value_given_vb(v, coupon, vb_full, p)
        v_val = firm_value_given_vb(v, coupon, vb_full, p)
        return vb_full, d_val, v_val, v_val - d_val

    # Eq. (55) / (57)
    vb = (coupon * vt * x) / (p.r * vt * (1.0 + x) + p.tau * coupon * x)
    # Eqs. (49)-(51)
    factor = (p.tau * coupon / p.r) * (x / (x + 1.0)) / vt
    a1 = factor
    a2 = -factor * (vb ** (x + 1.0))
    b2 = -factor * (vb ** (x + 1.0) + (1.0 / x) * (vt ** (x + 1.0)))

    if v <= vt:
        tb_val = a1 * v + a2 * (v ** (-x))
    else:
        tb_val = (p.tau * coupon / p.r) + b2 * (v ** (-x))

    bc_val = bankruptcy_cost_value(v, vb, p)
    v_val = v + tb_val - bc_val
    d_val = debt_value_given_vb(v, coupon, vb, p)
    return vb, d_val, v_val, v_val - d_val


# ---------------------------------------------------------------------------
# Verification Suite Reproducing Leland (1994) Benchmarks
# ---------------------------------------------------------------------------


def run_verification() -> None:
    base = LelandParams(v0=100.0, sigma=0.20, r=0.06, tau=0.35, alpha=0.50)

    # 1. Base case: Unprotected & Protected (Section VI, pp. 1239-1240 & Section VII, p. 1243)
    unp = optimal_unprotected(base)
    pro = optimal_protected(base)

    assert abs(unp.coupon - 6.50) < 0.02
    assert abs(unp.vb - 52.80) < 0.05
    assert abs(unp.firm_value - 128.4) < 0.1
    assert abs(unp.leverage - 0.75) < 0.005
    assert abs(unp.yield_spread_bps - 75.0) < 1.0
    assert abs(unp.equity_vol - 0.57) < 0.01

    assert abs(pro.coupon - 3.26) < 0.02
    assert abs(pro.vb - 50.6) < 0.1
    assert abs(pro.firm_value - 113.3) < 0.1
    assert abs(pro.leverage - 0.45) < 0.005
    assert abs(pro.yield_spread_bps - 45.0) < 1.0
    assert abs(pro.equity_vol - 0.34) < 0.01

    # 2. Low tax rate tau = 0.15 (p. 1240)
    low_tax = optimal_unprotected(LelandParams(tau=0.15))
    assert abs(low_tax.leverage - 0.59) < 0.01
    assert abs(low_tax.yield_spread_bps - 35.0) < 1.5

    # 3. Protected debt alpha = 0 identity: V_B*(protected) == V_B*(unprotected) (eqs. 25, 27)
    no_bc = LelandParams(alpha=0.0)
    unp_0 = optimal_unprotected(no_bc)
    pro_0 = optimal_protected(no_bc)
    assert abs(unp_0.vb - pro_0.vb) < 1e-10

    # 4. Table IV: Asset substitution (p. 1244)
    expected_table4 = {
        0.20: (96.3, 32.1, 50.6, 62.7),
        0.40: (70.4, 45.9, 36.9, 55.5),
        0.60: (52.6, 59.1, 31.2, 52.5),
    }
    print("Table IV Replication (Unprotected vs. Protected Debt):")
    for sig, (du_exp, eu_exp, dp_exp, ep_exp) in expected_table4.items():
        p_sig = LelandParams(sigma=sig)
        vb_u = endogenous_vb(unp.coupon, p_sig)
        du = debt_value_given_vb(base.v0, unp.coupon, vb_u, p_sig)
        eu = equity_value_given_vb(base.v0, unp.coupon, vb_u, p_sig)
        # Protected debt keeps V_B = D_0 = 50.6 fixed ex post!
        dp = debt_value_given_vb(base.v0, pro.coupon, pro.vb, p_sig)
        ep = equity_value_given_vb(base.v0, pro.coupon, pro.vb, p_sig)
        assert abs(du - du_exp) < 0.15 and abs(eu - eu_exp) < 0.15
        assert abs(dp - dp_exp) < 0.15 and abs(ep - ep_exp) < 0.15
        print(
            f"  sigma={int(sig*100):2d}% | Unprotected: D={du:5.1f} (paper {du_exp:4.1f}), "
            f"E={eu:4.1f} (paper {eu_exp:4.1f}) | Protected: D={dp:4.1f} (paper {dp_exp:4.1f}), "
            f"E={ep:4.1f} (paper {ep_exp:4.1f})"
        )

    # 5. Section VI.A: No tax shelter below V_T = 90 and V_T = 60 + 6C (pp. 1240-1241)
    c_vt90 = _maximize_1d(
        lambda c: tax_cutoff_unprotected_values(base.v0, c, 90.0, base)[2], 1.0, 12.0
    )
    _, d90, v90, _ = tax_cutoff_unprotected_values(base.v0, c_vt90, 90.0, base)
    assert abs(d90 / v90 - 0.70) < 0.01
    assert abs((c_vt90 / d90 - base.r) * 1e4 - 87.0) < 1.5

    c_ebit = _maximize_1d(
        lambda c: tax_cutoff_unprotected_values(base.v0, c, 60.0 + 6.0 * c, base)[2],
        1.0,
        12.0,
    )
    _, de, ve, _ = tax_cutoff_unprotected_values(base.v0, c_ebit, 60.0 + 6.0 * c_ebit, base)
    assert abs(c_ebit - 5.08) < 0.05
    assert abs(de / ve - 0.65) < 0.01
    assert abs((c_ebit / de - base.r) * 1e4 - 61.0) < 1.5

    # 6. Section VI.B: Net cash payouts d = 0.01 and d = 0.0065*C + 0.01 (pp. 1241-1242)
    pay_1 = optimal_unprotected(LelandParams(payout_rate=0.01))
    assert abs(pay_1.leverage - 0.74) < 0.01
    assert abs(pay_1.yield_spread_bps - 86.0) < 1.5

    c_pay_endog = _maximize_1d(
        lambda c: firm_value_given_vb(
            base.v0,
            c,
            endogenous_vb(c, LelandParams(payout_rate=0.0065 * c + 0.01)),
            LelandParams(payout_rate=0.0065 * c + 0.01),
        ),
        1.0,
        12.0,
    )
    p_endog = LelandParams(payout_rate=0.0065 * c_pay_endog + 0.01)
    vb_pe = endogenous_vb(c_pay_endog, p_endog)
    d_pe = debt_value_given_vb(base.v0, c_pay_endog, vb_pe, p_endog)
    v_pe = firm_value_given_vb(base.v0, c_pay_endog, vb_pe, p_endog)
    assert abs(d_pe / v_pe - 0.64) < 0.01
    assert abs((c_pay_endog / d_pe - base.r) * 1e4 - 124.0) < 2.0
    assert abs(v_pe - 122.0) < 0.2

    # 7. Section VI.C: APR violation b = 0.10 (p. 1243)
    apr = optimal_unprotected(LelandParams(apr_violation=0.10))
    assert abs(apr.leverage - 0.72) < 0.01
    assert abs(apr.yield_spread_bps - 75.0) < 1.5

    # 8. Section VIII: Debt repurchase externality example (pp. 1246-1247)
    v_drop = 90.0
    c_old = 6.50
    vb_old = endogenous_vb(c_old, base)
    d_old = debt_value_given_vb(v_drop, c_old, vb_old, base)
    e_old = equity_value_given_vb(v_drop, c_old, vb_old, base)
    v_old = d_old + e_old
    assert abs(d_old - 91.79) < 0.05
    assert abs(e_old - 23.14) < 0.05
    assert abs(v_old - 114.93) < 0.05

    c_new = 5.85
    vb_new = endogenous_vb(c_new, base)
    d_new = debt_value_given_vb(v_drop, c_new, vb_new, base)
    e_new = equity_value_given_vb(v_drop, c_new, vb_new, base)
    repurchase_cost = 0.10 * d_old
    e_orig_after = e_new - repurchase_cost
    assert abs(d_new - 86.65) < 0.05
    assert abs(e_new - 28.95) < 0.05
    assert abs(e_orig_after - 19.77) < 0.05
    assert e_orig_after < e_old  # Original shareholders lose despite v_new > v_old

    print("\nAll Leland (1994) benchmark replications passed:")
    print(
        f"  Unprotected base: C*=${unp.coupon:.2f}, V_B=${unp.vb:.2f}, D*=${unp.debt:.2f}, "
        f"E*=${unp.equity:.2f}, v*=${unp.firm_value:.2f}, L*={unp.leverage*100:.1f}%, "
        f"YS={unp.yield_spread_bps:.1f} bps, sigma_E={unp.equity_vol*100:.1f}%"
    )
    print(
        f"  Protected base:   C*=${pro.coupon:.2f}, V_B=${pro.vb:.2f}, D*=${pro.debt:.2f}, "
        f"E*=${pro.equity:.2f}, v*=${pro.firm_value:.2f}, L*={pro.leverage*100:.1f}%, "
        f"YS={pro.yield_spread_bps:.1f} bps, sigma_E={pro.equity_vol*100:.1f}%"
    )
    print(
        f"  Repurchase (V=90): v rises ${v_old:.2f} -> ${d_new+e_new:.2f}, "
        f"but orig. equity falls ${e_old:.2f} -> ${e_orig_after:.2f}"
    )


if __name__ == "__main__":
    run_verification()
