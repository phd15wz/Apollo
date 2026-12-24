# Nikolov & Whited (2014) — Formula Reference & Benchmark Specification

**Citation:** Boris Nikolov and Toni M. Whited (2014), "Agency Conflicts and Cash: Estimates from a Dynamic Model," *The Journal of Finance*, Vol. 69, No. 5, pp. 1883–1921.

---

## Replication Target List & Verification Contract

This section specifies the exact equations, benchmark tables, parameter values, and numerical tolerances targeted by `scripts/nikolov_whited_2014.py`:

- **Core equations implemented:**
  - Log-AR(1) productivity shock discretized via Tauchen (1986): Eq. (1).
  - Capital accumulation and quadratic adjustment costs: Eqs. (2)–(3).
  - Shareholder cash distributions $d(k, k', c, c', \varepsilon)$ with profit sharing $\alpha$, tunneling $s$, corporate tax $\tau$, and linear external financing cost $\phi f$: Eq. (4).
  - Managerial one-period utility $u(k, c, \varepsilon)$ and Bellman equation $U(k, c, \varepsilon)$: Eqs. (5)–(6).
  - Upper capital bound $\bar{k}$ under agency: Eq. (7).
  - Shareholder equity value $V(k, c, \varepsilon)$ evaluated at the manager's optimal policy $p(k, c, \varepsilon)$: Eq. (8).
  - Cash Euler equations with and without agency: Eqs. (9)–(10).
  - SMM objective, cross-model Wald test via stacked influence functions, and clustered panel covariance: Appendix A.2, Eqs. (A1)–(A4).
- **Fixed calibrated parameters (Section III.A, p. 1898):**
  - $r = 0.011$ (real 3-month T-bill rate), $\tau = 0.20$ (corporate tax rate), $\beta = 0.051$ (managerial ownership including options).
- **Estimated structural parameter benchmarks (Table III, p. 1901):**
  - **No Agency** ($\alpha = 0, \beta = 1, s = 0$): $\phi = 0.090$, $\sigma_v = 0.282$, $\rho = 0.597$, $\theta = 0.915$, $a = 0.500$, $\delta = 0.124$.
  - **Tunneling** ($\alpha = 0$): $\phi = 0.065$, $\sigma_v = 0.297$, $\rho = 0.625$, $\theta = 0.917$, $a = 1.059$, $\delta = 0.128$, $s = 0.000095$.
  - **Profit Sharing** ($s = 0$): $\phi = 0.092$, $\sigma_v = 0.311$, $\rho = 0.619$, $\theta = 0.783$, $a = 0.519$, $\delta = 0.129$, $\alpha = 0.00716$.
  - **Full** (tunneling + profit sharing): $\phi = 0.043$, $\sigma_v = 0.262$, $\rho = 0.713$, $\theta = 0.773$, $a = 1.278$, $\delta = 0.130$, $s = 0.000101$, $\alpha = 0.00751$.
- **Verification checks and tolerances:**
  1. **Analytical identities (Eqs. 7, 9, 10):** Exact upper capital bound $\bar{k}$ from Eq. (7); Euler condition check verifying that for $r > s$ and $\beta < \tau$, managerial tunneling strictly raises the marginal incentive to hoard cash (RHS of Eq. 9 > RHS of Eq. 10).
  2. **Bellman VFI convergence & agency value loss (Eqs. 6 & 8):** On the script's sub-grid discretization (`n_k = 15`, `n_c = 7` on `[0, k*]`, `n_e = 7`, `n_sub = 5`), both $U(k, c, \varepsilon)$ and $V(k, c, \varepsilon)$ converge cleanly (`rel sup-norm < 1e-7`), and under the Full model parameters, shareholder equity value $V$ is strictly lower than in the frictionless-agency ($\beta = 1, \alpha = s = 0$) benchmark while average cash/assets is strictly higher (noting that the clean $\phi = 0.043$ benchmark holds `0.000` cash under smooth sub-grid VFI, making this a qualitative directional check).
  3. **Simulated moments across specifications (Table IV, pp. 1902–1904):** Using continuous-state interpolated policies and firm-level within-transformed variances (Appendix A.2.3, p. 1919), verify close quantitative alignment against Table IV on `Average investment` ($\pm 0.010$), `Serial correlation of investment` ($\pm 0.080$), `Average profits` ($\pm 0.015$), `Average bonus` ($\pm 0.015$), `Variance of cash` ($\pm 0.004$, Full), `Variance of Tobin's q` ($\pm 0.015$), and `Average Tobin's q` ($\pm 0.250$). Explicitly flag as **not reproduced (`DIVERGES`)** in both the output and summary: (a) **average cash** (`0.064` No Agency vs. `0.121`; `0.173` Full on `15x7x7x5` vs. `0.133`, falling to `0.105` on `20x9x9x5` and `0.070–0.082` on `25x7..11x11x10` because the Full net cash carrying cost $r\tau - s(1+r)/\beta$ is only ~2 bps/yr), (b) **average external finance** (`~0.001` vs. `0.024–0.027`), and (c) **average distributions** (`~0.020` vs. `0.039–0.042`, even though net cash flow $E[(d - f(1-\phi))/(k+c)] \approx 0.020$ matches Table IV's `0.016`).
  4. **Local agency counterfactuals (Table VIII, p. 1915):** Perturb $\hat{s}$ and $\hat{\alpha}$ by $\pm 5\%$ around the Full specification and verify both Tobin's $q$ and cash-difference directional signs on all 4 tunneling and joint perturbations (`-5% s`, `+5% s`, `-5% s & alpha`, `+5% s & alpha`); report the isolated $\pm 5\%$ $\alpha$ perturbations with an explicit `MATCH` / `DIVERGES` status (on the default grid at `tol = 1e-7`, both isolated $\alpha$ cash responses diverge in sign — `+1.01%` vs. `-3.16%` and `-2.64%` vs. `+1.27%` — because $V$ is flat in cash and a 5% shift in $\alpha$ is only `0.000375`).
  5. **SMM estimator, synthetic-covariance sandwich SEs & cross-model Wald sanity check (Appendix A.2, Eqs. A1–A4):** Recover the 2-parameter subset (`phi`, `theta`) from synthetic `No Agency` panel moments within `0.015` for both $\phi$ and $\theta$, verify positive finite sandwich standard errors (Appendix A.2.3) computed with a **synthetic** diagonal moment covariance $\omega_h = 0.01 I$ (not estimated from data or the simulated panel), and run an algebraic sanity check of the stacked influence-function Wald test (Eqs. A2–A4) using the same synthetic $\omega_h = 0.01 I$ and a perturbed Jacobian $G_2$ (identical models $= 0$, shifted models $> 0$).

---

## I. The Model

### A. Production Technology

Per-period after-tax operating profits are $(1 - \tau)\varepsilon k^\theta$, where $\tau < 1$ is the corporate tax rate and $\theta \in (0, 1)$ captures decreasing returns to scale / market power.

- **Productivity shock process (Eq. 1):**

$$\ln(\varepsilon') = \rho \ln(\varepsilon) + v'$$
(1)

where $v'$ is truncated normal with mean zero and variance $\sigma_v^2$, $\varepsilon \in [\underline{\varepsilon}, \bar{\varepsilon}]$, and $q(\varepsilon', \varepsilon)$ is the associated Markov transition function.

- **Capital accumulation (Eq. 2):**

$$I \equiv k' - (1 - \delta)k$$
(2)

where $\delta \in (0, 1)$ is the capital depreciation rate.

- **Quadratic capital adjustment cost (Eq. 3):**

$$\Psi(I, k) = \frac{a}{2}\left(\frac{I}{k}\right)^2 k$$
(3)

where $a > 0$.

### B. Financing

The firm holds cash $c \in [0, \bar{c}]$ earning pre-tax risk-free interest $r$ (taxed at rate $\tau$), and may raise external finance $f \ge 0$ at linear flotation cost $\phi(f) \equiv \phi f$ ($\phi > 0$). Debt and equity external financing are not modeled separately.

### C. Compensation, Incentives & Objective Function

The risk-neutral manager receives:
- an equity ownership share $\beta \in (0, 1)$ of shareholder distributions $d$,
- a linear profit-sharing bonus $\alpha \in (0, 1)$ of current after-tax operating earnings $(1 - \tau)\varepsilon k^\theta$ (excluding interest on cash; p. 1888 — note that Eq. 5 on p. 1889 prints the pre-tax term $(\alpha + s)\varepsilon k^\theta$), and
- private-benefit resource diversion (tunneling) of a fraction $s$ of both operating profits and cash stock (with principal plus interest).

- **Shareholder cash distributions (Eq. 4):**

$$d(k, k', c, c', \varepsilon) \equiv (1 - \tau)(1 - (\alpha + s))\varepsilon k^\theta + \delta k \tau - I - \Psi(I, k) - c' + c(1 + r(1 - \tau))(1 - s) + f(1 - \phi)$$
(4)

with $d(k, k', c, c', \varepsilon) \ge 0$ and $f \ge 0$. Since external financing is costly ($\phi > 0$), $d$ and $f$ are never simultaneously positive. Defining pre-financing cash flow $d^*(k, k', c, c', \varepsilon) \equiv d(k, k', c, c', \varepsilon) - f(1 - \phi)$: when $d^* \ge 0$, $d = d^*$ and $f = 0$; when $d^* < 0$, $d = 0$ and gross external finance is $f = -d^*/(1 - \phi)$. In the rewritten one-period utility on p. 1891, the paper instead evaluates a financing deficit using the linear-cost form $\beta d^*(1 + \phi \mathbf{1}_{d^* < 0})$ (so existing shareholders contribute $-d^*(1 + \phi) > 0$, i.e. a first-order approximation to $f = -d^*/(1 - \phi)$).

- **Manager's one-period utility (Eq. 5):**

$$u(k, c, \varepsilon) = (\alpha + s)\varepsilon k^\theta + s c(1 + r) + \beta d(k, k', c, c', \varepsilon)$$
(5)

- **Manager's Bellman equation (Eq. 6):**

$$U(k, c, \varepsilon) = \max_{k', c'} \left\{ u(k, c, \varepsilon) + \frac{1}{1 + r} \int U(k', c', \varepsilon')\,dq(\varepsilon', \varepsilon) \right\}$$
(6)

yielding the unique optimal policy function $\{k', c'\} = p(k, c, \varepsilon)$.

- **Upper bound on capital stock $\bar{k}$ under agency (Eq. 7):**

$$(\alpha + \beta)(1 - \tau)\bar{\varepsilon}\bar{k}^\theta - \delta \beta \bar{k} \equiv 0 \implies \bar{k} = \left[\frac{(\alpha + \beta)(1 - \tau)\bar{\varepsilon}}{\delta \beta}\right]^{\frac{1}{1 - \theta}}$$
(7)

- **Shareholder equity value (Eq. 8):** Evaluated recursively at the manager's optimal policy $\{k', c'\} = p(k, c, \varepsilon)$ (denoted $\max^*$):

$$V(k, c, \varepsilon) = \max_{k', c'}{}^* \left\{ d(k, k', c, c', \varepsilon) + \frac{1}{1 + r} \int V(k', c', \varepsilon')\,dq(\varepsilon', \varepsilon) \right\}$$
(8)

*Erratum note: On p. 1890, Eq. (8) prints $dq(\varepsilon, \varepsilon)$ inside the integral (missing the prime on the first argument), whereas Eq. (6) on p. 1889 prints $dq(\varepsilon', \varepsilon)$.*

### D. Optimal Cash Euler Equations (Eqs. 9–10)

Rewriting one-period managerial utility using $d^*$ (p. 1891):

$$u(k, c, \varepsilon) = (\alpha + s)\varepsilon k^\theta + s c(1 + r) + \beta d^*(k, k', c, c', \varepsilon)(1 + \phi \mathbf{1}_{d^* < 0})$$

- **Manager's cash Euler equation (Eq. 9):**

$$1 + r = \frac{\int [s(1 + r) + \beta(1 - s)(1 + r(1 - \tau))(1 + \phi \mathbf{1}_{d^{*\prime} < 0})]\,dq(\varepsilon', \varepsilon)}{\beta(1 + \phi \mathbf{1}_{d^* < 0})}$$
(9)

- **No-agency benchmark ($\beta = 1, s = 0$, Eq. 10):**

$$1 + r = \frac{\int (1 + r(1 - \tau))(1 + \phi \mathbf{1}_{d^{*\prime} < 0})\,dq(\varepsilon', \varepsilon)}{1 + \phi \mathbf{1}_{d^* < 0}}$$
(10)

When $r > s$ and $\beta < \tau$, tunneling raises the manager's marginal benefit of holding cash — the RHS of Eq. (9) exceeds the RHS of Eq. (10) — because the private benefit $s(1 + r)$ is not scaled down by the manager's ownership share $\beta$.

*Erratum note: On p. 1891, the printed sentence states the reverse inequality ("the right side of (10) exceeds the right side of (9), so that optimal cash holdings rise"). Algebraically, with $r > s$ and $\beta < \tau$ (e.g., Full estimates $r = 0.011$, $s = 0.000101$, $\beta = 0.051$, $\tau = 0.20$), the RHS of Eq. (9) exceeds the RHS of Eq. (10), which is what drives higher optimal cash holdings.*

*Erratum note: On p. 1895 (Section I.G), the text writes "Next, increasing the convex adjustment cost, $a$, increase cash holdings," which contradicts both the immediately following sentence ("so precautionary cash holdings fall") and Figure 2's middle-center panel, which slopes downward.*

---

## II. Calibration, Numerical Solution & Benchmark Tables

### A. Discretization & Model Ratios (Section III & Appendix A.1)

- **Calibrated parameters (p. 1898):** $r = 0.011$, $\beta = 0.051$, $\tau = 0.20$.
- **Grids (Appendix A.1, p. 1917, vs. script implementation):**
  - **Paper (Appendix A.1):** 25 points for $k$ centered at $k^*$ (where $\text{MPK}(\varepsilon = 1) = r + \delta$); 11-point Tauchen (1986) Markov chain for $\varepsilon$ on $[-4\sigma_v, 4\sigma_v]$ (expanded to 120 points via interpolation for simulation); 7 equally spaced points for $c$ on $[0, k^*]$; 10 equally spaced intermediate policy choices between adjacent $(k, c)$ grid points.
  - **Script (`scripts/nikolov_whited_2014.py`):** Compact zero-dependency pure-Python discretization using `n_k = 15` geometric capital points on $[0.20 k^*, 4.50 k^*]$, `n_c = 7` equally spaced cash points on $[0, k^*]$, `n_e = 7` Tauchen shock points on $[-4\sigma_\varepsilon, +4\sigma_\varepsilon]$ (matching Figure 1's `[-1.49, +1.49]` axis), `n_sub = 5` intermediate sub-grid policy choices with bilinear value interpolation, and continuous-state panel simulation (250 firms, 80-period burn-in, 17-year panel, within-firm variances per Appendix A.2.3).
- **Simulated moment definitions (pp. 1899–1900, Table IV):**
  - Cash: $c/(k + c)$ (mean, variance, AR(1) serial correlation).
  - Investment: $I/k$ (mean, variance, AR(1) serial correlation).
  - Operating profits: $\varepsilon k^\theta/(k + c)$ (mean, AR(1) error variance, AR(1) serial correlation).
  - Tobin's $q$: $V/(k + c)$ (mean, variance).
  - External finance: $f/(k + c)$ (mean, variance).
  - Distributions: $d/(k + c)$ (mean, variance).
  - Managerial bonus: $(\alpha \varepsilon k^\theta / (k + c)) \times 100$ (mean).

*Erratum note: On p. 1898 (Section III.A), the shock innovation standard deviation is written $\sigma_\varepsilon$, whereas Eq. (1) and Tables III and V–VII use $\sigma_v$. In Table VI Panel B (p. 1910), the second subperiod label prints `2000 to 2007` instead of `2000 to 2008`.*

### B. Table III: Structural Parameter Estimates (p. 1901)

| Specification | $\phi$ | $\sigma_v$ | $\rho$ | $\theta$ | $a$ | $\delta$ | $s \times 1{,}000$ | $\alpha \times 100$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No Agency** | 0.090 (0.003) | 0.282 (0.020) | 0.597 (0.046) | 0.915 (0.006) | 0.500 (0.037) | 0.124 (0.009) | — | — |
| **Tunneling** | 0.065 (0.013) | 0.297 (0.042) | 0.625 (0.038) | 0.917 (0.027) | 1.059 (0.235) | 0.128 (0.012) | 0.095 (0.019) | — |
| **Profit Sharing** | 0.092 (0.002) | 0.311 (0.027) | 0.619 (0.045) | 0.783 (0.056) | 0.519 (0.058) | 0.129 (0.010) | — | 0.716 (0.110) |
| **Full** | 0.043 (0.028) | 0.262 (0.032) | 0.713 (0.075) | 0.773 (0.066) | 1.278 (1.271) | 0.130 (0.008) | 0.101 (0.023) | 0.751 (0.161) |

### C. Table IV: Actual vs. Simulated Moments (pp. 1902–1904)

| Moment | Actual | No Agency | Tunneling | Profit Sharing | Full |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Average cash $c/(k+c)$ | 0.134 | 0.121 | 0.132 | 0.107 | 0.133 |
| Variance of cash | 0.004 | 0.007 | 0.004 | 0.007 | 0.004 |
| Serial correlation of cash | 0.930 | 0.918 | 0.940 | 0.889 | 0.936 |
| Average investment $I/k$ | 0.124 | 0.127 | 0.129 | 0.132 | 0.131 |
| Variance of investment | 0.006 | 0.006 | 0.003 | 0.007 | 0.003 |
| Serial correlation of investment | 0.570 | 0.428 | 0.507 | 0.402 | 0.549 |
| Average profits $\varepsilon k^\theta/(k+c)$ | 0.158 | 0.138 | 0.144 | 0.145 | 0.148 |
| Error variance of profits | 0.004 | 0.003 | 0.004 | 0.004 | 0.003 |
| Serial correlation of profits | 0.804 | 0.626 | 0.646 | 0.613 | 0.707 |
| Average Tobin's $q$ $V/(k+c)$ | 2.012 | 1.908 | 1.949 | 1.903 | 1.949 |
| Variance of Tobin's $q$ | 0.515 | 0.019 | 0.022 | 0.016 | 0.016 |
| Average external finance $f/(k+c)$ | 0.037 | 0.027 | 0.027 | 0.031 | 0.024 |
| Variance of external finance | 0.009 | 0.001 | 0.001 | 0.001 | 0.001 |
| Average distributions $d/(k+c)$ | 0.045 | 0.042 | 0.040 | 0.045 | 0.039 |
| Variance of distributions | 0.002 | 0.002 | 0.001 | 0.002 | 0.001 |
| Average bonus $(\alpha\varepsilon k^\theta/(k+c)) \times 100$ | 0.114 | — | — | 0.104 | 0.111 |

### D. Table VIII: Value Loss & Cash Changes from Agency Counterfactuals (p. 1915)

| Perturbation (around Full Table III estimates) | Value Loss / Gain in $q$ (%) | Cash Difference (%) |
| :--- | :---: | :---: |
| 5% decrease in $\hat{s}$ | $+3.30$ | $-33.15$ |
| 5% increase in $\hat{s}$ | $-3.19$ | $+34.95$ |
| 5% decrease in $\hat{\alpha}$ | $+4.74$ | $-3.16$ |
| 5% increase in $\hat{\alpha}$ | $-4.47$ | $+1.27$ |
| 5% decrease in $\hat{s}$ and $\hat{\alpha}$ | $+8.22$ | $-34.95$ |
| 5% increase in $\hat{s}$ and $\hat{\alpha}$ | $-7.73$ | $+40.74$ |

---

## Appendix A.2: SMM Estimation & Cross-Model Wald Tests (pp. 1917–1920)

- **Moment conditions (Eq. A1):**

$$g_n(x_i, b) = n^{-1}\sum_{i=1}^n \left[h(x_i) - K^{-1}\sum_{k=1}^K h(y_{ik}(b))\right]$$
(A1)

- **SMM estimator:**

$$\hat{b} = \arg\min_b g_n(x_i, b)' \hat{W}_n g_n(x_i, b)$$

- **Null hypothesis for cross-model moment equality (Eq. A2):**

$$H(b_1, b_2) \equiv h(y_{ik}(b_2)) - h(y_{ik}(b_1)) = 0$$
(A2)

- **Delta-method influence function for $H(b_1, b_2)$ (Eqs. A3–A4):** With Jacobian $G(x_i, b)$ and observation-level influence function $\psi_b = (G' W G)^{-1} G' W g(x_i, b)$:

$$\psi_{H(x_i, b_1, b_2)} = G(x_i, b_1)(G(x_i, b_1)' W G(x_i, b_1))^{-1} G(x_i, b_1)' W g(x_i, b_1) - G(x_i, b_2)(G(x_i, b_2)' W G(x_i, b_2))^{-1} G(x_i, b_2)' W g(x_i, b_2)$$
(A3)

$$\psi_{H(x_i, b_1, b_2)} = \left(G(x_i, b_1)(G(x_i, b_1)' W G(x_i, b_1))^{-1} G(x_i, b_1)' W - G(x_i, b_2)(G(x_i, b_2)' W G(x_i, b_2))^{-1} G(x_i, b_2)' W\right)\psi_{h(x_i)}$$
(A4)

- **Asymptotic variance of cross-model moment & parameter differences (pp. 1918–1919):**

$$\operatorname{avar}(H(x_i, b_1, b_2)) = \frac{1}{n}\left(1 + \frac{1}{K}\right) E\left[\psi_{H(x_i, b_1, b_2)}\psi_{H(x_i, b_1, b_2)}'\right], \qquad \operatorname{avar}(b_1 - b_2) = \frac{1}{n}\left(1 + \frac{1}{K}\right) E\left[(\psi_{b_1} - \psi_{b_2})(\psi_{b_1} - \psi_{b_2})'\right]$$

- **Clustered panel SMM sandwich covariance (Section A.2.3, p. 1919):**

$$\hat{\Omega} = \frac{1}{nT}\sum_{i=1}^n \left(\sum_{t=1}^T \psi_{h(x_{it})}\right)\left(\sum_{t=1}^T \psi_{h(x_{it})}\right)', \qquad \operatorname{var}(\hat{b}) = \left(1 + \frac{1}{K}\right)(G'\hat{W}G)^{-1} G'\hat{W}\hat{\Omega}\hat{W}G (G'\hat{W}G)^{-1}$$
