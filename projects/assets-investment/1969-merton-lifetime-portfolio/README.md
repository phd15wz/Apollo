# Merton (1969) — Lifetime Portfolio Selection under Uncertainty: The Continuous-Time Case

Replication study of **Robert C. Merton (1969)**, *"Lifetime Portfolio Selection under Uncertainty: The Continuous-Time Case,"* *The Review of Economics and Statistics*, Vol. 51, No. 3 (Aug. 1969), pp. 247–257. Stable URL: https://www.jstor.org/stable/1926560.

This study serves as the **foundational P0 anchor** for the `assets-investment` track—establishing the continuous-time Hamilton–Jacobi–Bellman (HJB) consumption-portfolio framework on which ICAPM hedging demands (Merton 1973), stochastic interest rates, transaction costs, and dynamic allocation extensions build.

---

## 1. Core Theoretical Results

1. **Continuous-time HJB formulation (Sections II–III):** Starting from a discrete-time budget equation over step $h$ with log-return increments driven by Wiener diffusions, the $h \to 0$ limit gives the stochastic budget equation $dW = [(w(a - r) + r)W - C]\,dt + w\sigma Z W\sqrt{dt}$ and the coupled PDE–algebraic optimality system `(*)`.
2. **Closed-form CRRA solution & Bernoulli ODE (Section IV):** For iso-elastic utility $U(C) = C^\gamma/\gamma$ ($\delta \equiv 1 - \gamma$, with log utility at $\gamma = 0$) and terminal bequest $B[W(T), T] = \epsilon^{1-\gamma} e^{-\rho T} [W(T)]^\gamma / \gamma$, the trial function $\bar{I}_t = \frac{b(t)}{\gamma} e^{-\rho t} W^\gamma$ reduces the PDE to the Bernoulli ODE `(23)`:
   $$w^*(t) = \frac{a - r}{\sigma^2(1 - \gamma)}, \qquad C^*(t) = \left[\frac{\nu}{1 + (\nu\epsilon - 1)e^{\nu(t - T)}}\right]W(t) \quad (\nu \ne 0)$$
   with $\nu = 0$ limit $C^*(t) = [1/(T - t + \epsilon)]W(t)$ and logarithmic special case ($\gamma = 0$) in Footnote 6.
3. **Bequest regimes & hump saving (Section V):** Figure 1 partitions the propensity to consume $V(t) \equiv C^*(t)/W(t)$ into four regimes around $\epsilon = 1/\nu$ (diverging as $t \to T^-$ when $\epsilon = 0$ so that $W(T) = 0$ continuously without a consumption impulse). When $a_* > V(0)$, expected wealth accumulates up to peak time $\bar{t} = T + \frac{1}{\nu}\log[(a_* - \nu)/a_*]$ before declining—generating "hump saving" without labor income or retirement phases.
4. **Infinite horizon & transversality (Section VI):** The current-value transform $J(W) \equiv e^{\rho t} I[W, t]$ collapses the PDE `(17')` to the stationary ODE `(35)`–`(36)`. Transversality `(39)` eliminates extraneous ODE solutions and yields $V^* = \nu > 0$ (`(40)`).
5. **Two-fund separation & Hicks–Slutsky decomposition (Section VII):** Portfolio choice $w^*$ decouples from consumption (both ways under log utility, $\delta = 1$), reducing the problem to a continuous-time Phelps–Ramsey problem in composite portfolio mean $a_*$ and variance $\sigma_*^2$. Comparative statics decompose mean and variance shifts into intertemporal substitution and income effects (`(47)`–`(55)`), with normalized elasticities $e_1 = (\delta - 1)/\delta$ and $e_2 = k(\delta - 1)$ ($k \equiv \sigma_*^2/(2a_*)$) intersecting at $\delta = 1$ and $\delta = 1/k$ (Figure 2).
6. **Multi-asset & CARA closed forms (Sections VIII–IX):** With $n$ risky assets and covariance matrix $\Omega$, the optimal risky vector is $w_\infty^* = \frac{1}{1-\gamma}\Omega^{-1}(a - \hat{r})$ (`(60)`), preserving exact two-fund tangency separation. Under CARA utility $U(C) = -e^{-\eta C}/\eta$, consumption is affine in wealth (`(64)`) and dollar risky demand $w^*(t)W(t) = (a - r)/(\eta r \sigma^2)$ is constant (`(65)`), with zero substitution effect $[\partial C^*/\partial \theta]_{I_0} = 0$ for every $\theta \ne r$.

---

## 2. Layout & Usage

```text
1969-merton-lifetime-portfolio/
├── README.md                    # Study overview and verified benchmarks (tracked)
├── scripts/
│   └── merton_1969.py           # Zero-dependency Python replication & verification suite (tracked)
└── papers/                      # Formula sheet (merton-1969-formulas.md) & bibliography (05-references.md); source PDF kept local/gitignored
```

### Run the Replication Suite

From the repository root (Python 3.10+, standard library only):

```bash
python projects/assets-investment/1969-merton-lifetime-portfolio/scripts/merton_1969.py
```

---

## 3. Verified Replication Benchmarks (`scripts/merton_1969.py`)

Baseline parameters: $a = 0.10$, $r = 0.04$, $\sigma = 0.20$, $\rho = 0.05$ ($\rho = 0.09$ for infinite-horizon $\gamma = 0.5$), $T = 20$, $W_0 = 100$.

| Check | Result | Residual / Error |
| :--- | :---: | :---: |
| **Sec. IV Bernoulli ODE `(23)` vs. `(26)`** ($\epsilon = 0.5$, $\gamma \in \{-3,-1,0,0.5\}$) | `RK4` (`8000` steps) matches closed form | Max rel. err. `3.21e-10` (`4.73e-12` at $\nu = 0$) |
| **Sec. IV Finite-horizon HJB `(17')`** ($\gamma \in \{-3,-1,0,0.5\}$) | Analytic / central FD | `<= 8.88e-16` (FD `<= 6.73e-08`) |
| **Sec. V Figure 1 regimes** ($\gamma = -1$, $1/\nu = 17.7778$) | $\epsilon = 0$: $0.0833 \to \infty$; $\epsilon = 1/\nu$: flat `0.05625`; $\epsilon = 2/\nu$: $0.0425 \to 0.0281$ | Exact boundary checks passed |
| **Sec. V Dynamics `(30)`–`(33)` & MC** ($\gamma = -1$, $\epsilon = 0$) | $\tau(n=2) = 12.6756\text{ yr}$; peak $\bar{t} = 0.7286\text{ yr}$; $E[W(10)] = 84.922$ vs. MC `84.651` | `V_dot` `1.11e-11`, $\tau$ `0.00e+00`, MC `0.32%` |
| **Sec. VI Infinite-horizon HJB `(35)`–`(36)`** ($\gamma \in \{-3,-1,0,0.5\}$) | $V^* = 0.050937, 0.056250, 0.050000, 0.050000$ | `<= 8.88e-16` |
| **Note `E8` transversality** ($\gamma = 0.5$, $\rho = 0.075$) | Exact bound `0.0650` $<$ $\rho$ $<$ printed `(41)` `0.0875`; $E[e^{-\rho \cdot 10}W(10)^{0.5}] = 8.1873$ vs. MC `8.2159` | MC `0.35%` ($V^* = 0.0200$) |
| **Sec. VII Hicks–Slutsky `(46)`–`(55)`** ($\delta \in \{4,2,1,0.5\}$) | Adding-up & FD compensated wealth match | `< 1e-12` analytic, `< 1e-7` FD |
| **Sec. VII Figure 2** ($k = 0.25$) | $e_1 = e_2$ at $\delta = 1$ (`0.0000`) and $\delta = 1/k = 4$ (`0.7500`) | `< 1e-14` |
| **Sec. VIII 3-asset CRRA `(58)`–`(60)`** ($\gamma = -1$ vs. $-3$) | $w^* = [0.3834, 0.3524, 0.4250]$, $r_f = -0.1608$, $V^* = 0.066584$ | HJB `5.55e-17`; tangency diff `0.00e+00` |
| **Sec. IX CARA `(*'')`, `(61)`–`(65)`** ($\eta = 0.02$) | $q = 0.00080$, $p = 0.252840$, $C^*(100) = 72.7500$, risky \$1875.00 | HJB `1.78e-15`; $[\partial C^*/\partial r]_{I_0} = -1250.00$ (`0` for $a,\sigma,\rho$) |
| **Footnote 10 bounds** ($\gamma = 0.5$, $w \in [0, 1]$) | Unconstrained `3.00` clamped to `1.00` | `bound_hit='upper'` flagged |

---

## 4. Printed Errata & Analytical Notes (`E1`–`E9`)

- **`E1` (`(5)`, `(9)`, p. 248):** Misplaced parenthesis in exponents (`e^{(a_i - \sigma_i^2/2(h + \Delta Y_i)}` → `e^{(a_i - \sigma_i^2/2)h + \Delta Y_i}`).
- **`E2` (`(14)`, p. 249):** Upper integral limit printed as $t$ instead of $T$.
- **`E3` (`(17)`, p. 249):** Missing step factor $h$ on $e^{-\rho\bar{t}} U[C(\bar{t})]h$ and $(\partial I/\partial t)h$.
- **`E4` (`(19)`–`(21)`, pp. 249–250):** Canceled $W > 0$ factor in `(19)`, missing $e^{-\rho t}$ (and lowercase $c$) in `(20)`, and $W(t)$ instead of $W^2(t)$ in `(21)`.
- **`E5` (`(*')` `(17'')`, p. 250):** Prefactor $(1-\gamma)/\gamma$ grouped inside the $\gamma/(\gamma-1)$ power rather than outside (Merton's own `(23)` and `(36)` use the correct form).
- **`E6` (`(50)`, p. 254):** LHS prints $(\partial C^*/\partial a_*)_{I_0}$ instead of $(\partial W_0/\partial a_*)_{I_0} = -W_0/V$.
- **`E7` (pp. 247, 256):** `Mirrless [5]` → `Mirrlees [5]`; `Pratt's [17]` → `Pratt's [7]`.
- **`E8` (`(41)`, p. 252, analytical note):** Including the Itô convexity term $-\frac{1}{2}\gamma(1-\gamma)\sigma_*^2$ in $E[e^{-\rho t} W(t)^\gamma]$ yields exact decay rate $-V^*$, so `(39)` holds iff $V^* > 0$, i.e., $\rho > \gamma[(a-r)^2/(2\sigma^2(1-\gamma)) + r]$. Requiring $\rho > \gamma \mathring{W}/W$ without that Jensen term gives Merton's stricter `(2 - \gamma)` factor in `(41)`.
- **`E9` (minor slips):** `(36)` omits denominator parentheses in $-\gamma/(1-\gamma)$; Section X writes $I[X_2, \dots, X_m, W, t]$ instead of $X_1$; Ref. `[8]` prints volume `L` (50) instead of `LI` (51).
