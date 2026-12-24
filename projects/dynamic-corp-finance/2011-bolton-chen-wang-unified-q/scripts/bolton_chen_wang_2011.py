"""Replication of Patrick Bolton, Hui Chen, and Neng Wang (2011),
"A Unified Theory of Tobin's q, Corporate Investment, Financing, and Risk Management",
The Journal of Finance, Vol. 66, No. 5, pp. 1545-1578.

Python standard library only.

Method
------
Homogeneity reduces firm value P(K, W) = K * p(w), w = W / K, to the one-dimensional
free-boundary ODE (13) with investment rule (14):

    r p = (i - delta)(p - w p') + ((r - lam) w + mu - i - g(i)) p' + (sigma^2 / 2) p'',
    i(w) = (p / p' - w - 1) / theta,   g(i) = theta i^2 / 2.

The payout boundary w_bar satisfies p'(w_bar) = 1 (eq. 16) and the super-contact
condition p''(w_bar) = 0 (eq. 17). Plugging both into (13) gives a quadratic for
q = p(w_bar) - w_bar, so p(w_bar), p'(w_bar), p''(w_bar) are known for any trial w_bar.
The ODE is integrated backward with RK4, and w_bar is found by bisection so that the
lower boundary condition holds:

    Case I   (liquidation):  p(0) = l                                     (eq. 18)
    Case II  (refinancing):  p(0) = p(m) - phi - (1 + gamma) m,
                             p'(m) = 1 + gamma                            (eqs. 19-20)
    Section V (credit line): same as Case II on [-c, w_bar], with the cash
                             return (r - lam) replaced by (r + alpha) for w < 0 (eq. 31).
    Section IV (hedging):    the second derivative p'' solves the HJB (28) after
                             optimizing the futures hedge ratio psi (eqs. 25-30).

The stationary distribution of w under the physical drift mu_hat = mu + eta*rho*sigma
(Section III.D) is computed in closed form from the zero-flux condition on
(m, w_bar) and the constant-flux condition on (0, m), with reinjection at m.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Optional


@dataclass(frozen=True)
class BCWParams:
    """Table I parameters (benchmark case)."""

    r: float = 0.06
    delta: float = 0.1007
    mu: float = 0.18
    sigma: float = 0.09
    theta: float = 1.5
    lam: float = 0.01
    liq: float = 0.9
    gamma: float = 0.06
    phi: float = 0.01
    eta: float = 0.3
    rho: float = 0.8
    margin_pi: float = 5.0
    margin_eps: float = 0.005
    sigma_m: float = 0.20
    credit_c: float = 0.0
    credit_alpha: float = 0.015

    @property
    def mu_physical(self) -> float:
        return self.mu + self.eta * self.rho * self.sigma


def first_best(p: BCWParams) -> tuple[float, float]:
    """First-best investment-capital ratio (eq. 7) and Tobin's q (eq. 8)."""
    rd = p.r + p.delta
    disc = rd * rd - 2.0 * (p.mu - rd) / p.theta
    i_fb = rd - math.sqrt(disc)
    return i_fb, 1.0 + p.theta * i_fb


# ---------------------------------------------------------------------------
# ODE right-hand side
# ---------------------------------------------------------------------------


def _investment(w: float, pv: float, dp: float, p: BCWParams) -> float:
    return (pv / dp - w - 1.0) / p.theta


def _hedge_g(
    w: float, dp: float, a_term: float, d2: float, p: BCWParams
) -> tuple[float, float]:
    """Return (G, psi*) where G is the HJB right-hand side at curvature d2 < 0 (eq. 28)."""
    pi_, eps, sm, sg, rho = p.margin_pi, p.margin_eps, p.sigma_m, p.sigma, p.rho
    if w <= 1e-12:
        psi = -pi_
    else:
        psi_unc = -rho * sg / (sm * w) - eps * dp / (pi_ * sm * sm * w * d2)
        psi = min(0.0, max(-pi_, psi_unc))
    kappa = -psi / pi_
    var = sg * sg + psi * psi * sm * sm * w * w + 2.0 * rho * sm * sg * psi * w
    return a_term - eps * kappa * w * dp + 0.5 * var * d2, psi


def policy(
    w: float, pv: float, dp: float, p: BCWParams, hedge: str = "none"
) -> tuple[float, float]:
    """Return (p'', psi) at state (w, p, p'). `hedge` is none, frictionless, or costly."""
    i = _investment(w, pv, dp, p)
    rate = (p.r - p.lam) if w >= 0.0 else (p.r + p.credit_alpha)
    a_term = (i - p.delta) * (pv - w * dp) + (rate * w + p.mu - i - 0.5 * p.theta * i * i) * dp
    gap = p.r * pv - a_term
    s2 = p.sigma**2
    if hedge == "none":
        return 2.0 * gap / s2, 0.0
    if hedge == "frictionless":
        psi = -p.rho * p.sigma / (p.sigma_m * w) if w > 1e-12 else -p.margin_pi
        return 2.0 * gap / (s2 * (1.0 - p.rho**2)), psi
    if gap >= 0.0:
        # Numerically at the payout boundary: no hedging, curvature from the plain HJB.
        return 2.0 * gap / s2, 0.0
    lo_t, hi_t = math.log(1e-12), math.log(1e7)
    for _ in range(55):
        mid = 0.5 * (lo_t + hi_t)
        g_val, _ = _hedge_g(w, dp, a_term, -math.exp(mid), p)
        if g_val > p.r * pv:
            lo_t = mid
        else:
            hi_t = mid
    d2 = -math.exp(0.5 * (lo_t + hi_t))
    _, psi = _hedge_g(w, dp, a_term, d2, p)
    return d2, psi


# ---------------------------------------------------------------------------
# Backward shooting from the payout boundary
# ---------------------------------------------------------------------------


@dataclass
class Path:
    w: list[float]  # ascending
    p: list[float]
    dp: list[float]
    d2p: list[float]


def _payout_start(wbar: float, p: BCWParams) -> tuple[float, float]:
    """Return (p(w_bar), p'(w_bar)=1) from the quadratic implied by (13), (16), (17)."""
    b = 1.0 + p.theta * (p.r + p.delta)
    disc = b * b - 1.0 - 2.0 * p.theta * (p.mu - p.lam * wbar)
    if disc < 0.0:
        raise ValueError("No real q at the payout boundary.")
    q = b - math.sqrt(disc)
    return wbar + q, 1.0


def _shoot(
    wbar: float, w_lo: float, p: BCWParams, hedge: str, h: float
) -> Optional[Path]:
    try:
        p0, dp0 = _payout_start(wbar, p)
    except ValueError:
        return None
    n = max(2, int(math.ceil((wbar - w_lo) / h)))
    step = -(wbar - w_lo) / n

    def f(w: float, pv: float, dp: float) -> tuple[float, float]:
        d2, _ = policy(w, pv, dp, p, hedge)
        return dp, d2

    ws = [wbar]
    ps = [p0]
    dps = [dp0]
    d2s = [0.0]
    w, pv, dp = wbar, p0, dp0
    for _ in range(n):
        k1 = f(w, pv, dp)
        k2 = f(w + 0.5 * step, pv + 0.5 * step * k1[0], dp + 0.5 * step * k1[1])
        k3 = f(w + 0.5 * step, pv + 0.5 * step * k2[0], dp + 0.5 * step * k2[1])
        k4 = f(w + step, pv + step * k3[0], dp + step * k3[1])
        pv += step * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]) / 6.0
        dp += step * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]) / 6.0
        w += step
        if not (math.isfinite(pv) and math.isfinite(dp)) or dp <= 1e-6 or dp > 1e4 or pv <= 0.0:
            return None
        ws.append(w)
        ps.append(pv)
        dps.append(dp)
        d2s.append(f(w, pv, dp)[1])
    ws[-1] = w_lo
    return Path(ws[::-1], ps[::-1], dps[::-1], d2s[::-1])


def _locate_m(path: Path, target: float) -> Optional[tuple[float, float]]:
    """Find m with p'(m) = target (p' decreases in w), returning (m, p(m))."""
    for j in range(len(path.w) - 1):
        d0, d1 = path.dp[j], path.dp[j + 1]
        if d0 >= target >= d1:
            frac = 0.0 if d0 == d1 else (d0 - target) / (d0 - d1)
            m = path.w[j] + frac * (path.w[j + 1] - path.w[j])
            pm = path.p[j] + frac * (path.p[j + 1] - path.p[j])
            return m, pm
    return None


def _residual(wbar: float, kind: str, p: BCWParams, hedge: str, h: float) -> Optional[float]:
    w_lo = -p.credit_c if kind == "refi" else 0.0
    path = _shoot(wbar, w_lo, p, hedge, h)
    if path is None:
        return None
    if kind == "liq":
        return path.p[0] - p.liq
    target = 1.0 + p.gamma
    if kind == "refi" and p.phi == 0.0 and p.credit_c == 0.0:
        return path.dp[0] - target
    loc = _locate_m(path, target)
    if loc is None:
        return None
    m, pm = loc
    return path.p[0] - (pm - p.phi - target * (m - w_lo))


@dataclass
class Solution:
    wbar: float
    m: float
    path: Path
    params: BCWParams
    hedge: str
    kind: str

    def interp(self, series: list[float], w: float) -> float:
        ws = self.path.w
        if w <= ws[0]:
            return series[0]
        if w >= ws[-1]:
            return series[-1]
        lo, hi = 0, len(ws) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ws[mid] <= w:
                lo = mid
            else:
                hi = mid
        frac = (w - ws[lo]) / (ws[hi] - ws[lo])
        return series[lo] + frac * (series[hi] - series[lo])

    def p_at(self, w: float) -> float:
        return self.interp(self.path.p, w)

    def dp_at(self, w: float) -> float:
        return self.interp(self.path.dp, w)

    def i_at(self, w: float) -> float:
        return _investment(w, self.p_at(w), self.dp_at(w), self.params)

    def di_at(self, w: float) -> float:
        pv, dp, d2 = self.p_at(w), self.dp_at(w), self.interp(self.path.d2p, w)
        return -pv * d2 / (self.params.theta * dp * dp)


def solve(
    p: BCWParams,
    kind: str,
    hedge: str = "none",
    h: float = 5e-5,
    scan: Optional[list[float]] = None,
) -> Solution:
    """Solve the model. kind is 'liq' (Case I) or 'refi' (Case II / credit line)."""
    grid = scan or [0.02 + 0.01 * k for k in range(0, 45)]
    prev_w, prev_r = None, None
    bracket = None
    for wb in grid:
        res = _residual(wb, kind, p, hedge, h)
        if res is None:
            prev_w, prev_r = None, None
            continue
        if prev_r is not None and prev_r * res <= 0.0:
            bracket = (prev_w, wb, prev_r, res)
            break
        prev_w, prev_r = wb, res
    if bracket is None:
        raise RuntimeError("Could not bracket the payout boundary w_bar.")
    lo, hi, f_lo, f_hi = bracket
    for _ in range(48):
        mid = 0.5 * (lo + hi)
        f_mid = _residual(mid, kind, p, hedge, h)
        if f_mid is None:
            hi = mid
            continue
        if f_lo * f_mid <= 0.0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
        if hi - lo < 1e-9:
            break
    wbar = 0.5 * (lo + hi)
    w_lo = -p.credit_c if kind == "refi" else 0.0
    path = _shoot(wbar, w_lo, p, hedge, h)
    assert path is not None
    m = 0.0
    if kind == "refi":
        loc = _locate_m(path, 1.0 + p.gamma)
        m = loc[0] if loc else 0.0
    return Solution(wbar, m, path, p, hedge, kind)


# ---------------------------------------------------------------------------
# Stationary distribution (Section III.D)
# ---------------------------------------------------------------------------


def _weighted_stats(x: list[float], wt: list[float]) -> dict[str, float]:
    tot = sum(wt)
    mean = sum(a * b for a, b in zip(x, wt)) / tot
    var = sum(b * (a - mean) ** 2 for a, b in zip(x, wt)) / tot
    sd = math.sqrt(var)
    skew = sum(b * (a - mean) ** 3 for a, b in zip(x, wt)) / tot / sd**3
    kurt = sum(b * (a - mean) ** 4 for a, b in zip(x, wt)) / tot / sd**4
    order = sorted(range(len(x)), key=lambda j: x[j])
    cum = 0.0
    median = x[order[-1]]
    for j in order:
        cum += wt[j] / tot
        if cum >= 0.5:
            median = x[j]
            break
    return {"mean": mean, "median": median, "std": sd, "skew": skew, "kurt": kurt}


def stationary_moments(sol: Solution, mu_hat: Optional[float] = None) -> dict[str, dict[str, float]]:
    """Moments of w, i, p', q_a, q_m, i' under the stationary law (Table II)."""
    p = sol.params
    mu_h = p.mu_physical if mu_hat is None else mu_hat
    w = sol.path.w
    n = len(w)
    pv, dp, d2 = sol.path.p, sol.path.dp, sol.path.d2p
    inv = [_investment(w[j], pv[j], dp[j], p) for j in range(n)]
    drift = [
        (p.r - p.lam) * w[j] - inv[j] - 0.5 * p.theta * inv[j] ** 2 + mu_h - w[j] * (inv[j] - p.delta)
        for j in range(n)
    ]
    s2 = p.sigma**2
    ln_phi = [0.0] * n
    for j in range(1, n):
        ln_phi[j] = ln_phi[j - 1] - 0.5 * (w[j] - w[j - 1]) * (2.0 * drift[j] / s2 + 2.0 * drift[j - 1] / s2)
    jm = 0
    while jm < n - 1 and w[jm] < sol.m:
        jm += 1
    psi = [math.exp(ln_phi[j] - ln_phi[jm]) for j in range(n)]
    dens = [0.0] * n
    if sol.m > 1e-9:
        cum = [0.0] * n
        for j in range(1, n):
            cum[j] = cum[j - 1] + 0.5 * (w[j] - w[j - 1]) * (psi[j] + psi[j - 1])
        for j in range(n):
            dens[j] = cum[min(j, jm)] / psi[j]
    else:
        dens = [1.0 / psi[j] for j in range(n)]
    wt = [0.0] * n
    for j in range(n):
        left = 0.5 * (w[j] - w[j - 1]) if j > 0 else 0.0
        right = 0.5 * (w[j + 1] - w[j]) if j < n - 1 else 0.0
        wt[j] = dens[j] * (left + right)
    series = {
        "w": list(w),
        "i": inv,
        "dp": list(dp),
        "qa": [pv[j] - w[j] for j in range(n)],
        "qm": [pv[j] - w[j] * dp[j] for j in range(n)],
        "di": [-pv[j] * d2[j] / (p.theta * dp[j] ** 2) for j in range(n)],
    }
    return {name: _weighted_stats(vals, wt) for name, vals in series.items()}


def hedge_boundaries(sol: Solution) -> tuple[float, float]:
    """Return (w_minus, w_plus): maximum-hedging and zero-hedging boundaries (Section IV.B)."""
    p = sol.params
    w_minus, w_plus = 0.0, 0.0
    for j in range(1, len(sol.path.w)):
        w = sol.path.w[j]
        _, psi = policy(w, sol.path.p[j], sol.path.dp[j], p, "costly")
        if psi <= -p.margin_pi + 1e-9:
            w_minus = w
        if psi < -1e-9:
            w_plus = w
    return w_minus, w_plus


# ---------------------------------------------------------------------------
# Verification against numbers printed in the paper
# ---------------------------------------------------------------------------


def _check(label: str, got: float, want: float, tol: float, results: list[bool]) -> None:
    ok = abs(got - want) <= tol
    results.append(ok)
    print(f"  [{'OK ' if ok else 'FAIL'}] {label}: model {got:.4f} vs paper {want:.4f} (tol {tol})")


def run_verification() -> None:
    base = BCWParams()
    results: list[bool] = []

    print("First-best benchmark (eqs. 7-8)")
    i_fb, q_fb = first_best(base)
    _check("i_FB", i_fb, 0.151, 0.001, results)
    _check("q_FB", q_fb, 1.23, 0.005, results)

    print("Case I - liquidation (Section III.A)")
    liq = solve(base, "liq")
    _check("w_bar", liq.wbar, 0.22, 0.006, results)
    _check("i(w_bar)", liq.i_at(liq.wbar), 0.106, 0.003, results)
    _check("p'(0)", liq.dp_at(0.0), 30.0, 3.0, results)
    _check("p(0)", liq.p_at(0.0), 0.9, 1e-6, results)

    print("Case II - refinancing, phi = 1% (Section III.B)")
    r1 = solve(base, "refi")
    _check("w_bar", r1.wbar, 0.19, 0.006, results)
    _check("m", r1.m, 0.06, 0.006, results)
    _check("i(w_bar)", r1.i_at(r1.wbar), 0.11, 0.004, results)
    _check("p'(0)", r1.dp_at(0.0), 1.69, 0.03, results)
    _check("i(0)", r1.i_at(0.0), -0.214, 0.012, results)

    print("Case II - refinancing, phi = 0")
    r0 = solve(BCWParams(phi=0.0), "refi")
    _check("w_bar", r0.wbar, 0.14, 0.006, results)
    _check("m", r0.m, 0.0, 1e-6, results)

    print("Table II - stationary moments, phi = 1%")
    mom = stationary_moments(r1)
    paper = {
        "w": (0.159, 0.169, 0.034),
        "i": (0.104, 0.108, 0.013),
        "dp": (1.006, 1.001, 0.018),
        "qa": (1.164, 1.164, 0.001),
        "qm": (1.163, 1.164, 0.001),
    }
    for name, (mean_p, med_p, sd_p) in paper.items():
        stats = mom[name]
        print(
            f"  {name:>2}: mean {stats['mean']:.3f} (paper {mean_p:.3f}) | median {stats['median']:.3f} "
            f"(paper {med_p:.3f}) | std {stats['std']:.3f} (paper {sd_p:.3f}) | "
            f"skew {stats['skew']:.2f} | kurt {stats['kurt']:.1f}"
        )
        _check(f"{name} mean", stats["mean"], mean_p, max(0.004, 0.03 * mean_p), results)

    print("Section V - credit line c = 20%, alpha = 1.5%")
    cl = solve(BCWParams(credit_c=0.20), "refi", scan=[0.02 + 0.005 * k for k in range(0, 60)])
    _check("w_bar", cl.wbar, 0.08, 0.006, results)
    _check("c + m", 0.20 + cl.m, 0.10, 0.008, results)
    _check("p'(0)", cl.dp_at(0.0), 1.01, 0.02, results)
    _check("i(0)", cl.i_at(0.0), 0.117, 0.006, results)
    _check("i(-c)", cl.i_at(-0.20), -0.079, 0.008, results)

    print("Section IV - costly margin hedging")
    hd = solve(base, "refi", hedge="costly", h=1e-4)
    w_minus, w_plus = hedge_boundaries(hd)
    _check("w_minus", w_minus, 0.07, 0.01, results)
    _check("w_plus", w_plus, 0.11, 0.01, results)

    print(f"\n{sum(results)} of {len(results)} checks within tolerance.")


if __name__ == "__main__":
    run_verification()
