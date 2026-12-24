# Hennessy & Whited (2007) — Formula Reference & Benchmark Specification

**Citation:** Christopher A. Hennessy and Toni M. Whited (2007), "How Costly Is External Financing? Evidence from a Structural Estimation," *The Journal of Finance*, Vol. 62, No. 4, pp. 1705–1745.

---

## Replication Target List & Verification Contract

This section specifies the exact equations, benchmark tables, parameter values, and numerical tolerances targeted by `scripts/hennessy_whited_2007.py`:

- **Core equations implemented:**
  - Operating profit and upper capital bound: Assumption 1, Eq. (9).
  - Corporate tax schedule with loss-limitation kink and saving rate: Eqs. (1)–(2).
  - Progressive distribution tax schedule and closed-form integral: Eqs. (3)–(5).
  - Linear-quadratic equity flotation cost and bankruptcy cost: Assumptions 4–5.
  - Realized net worth, revised net worth, and Bellman value-function iteration (VFI): Eqs. (6)–(13).
  - Endogenous default threshold $\underline{w}(z')$, critical default shock $z_d'(k', b', z)$, bank recovery $R(k', z')$, and equilibrium bond yield $\tilde{r}(k', b', z)$: Eqs. (14)–(20).
  - Discretized log-AR(1) shock via Tauchen (1986): Eq. (32).
  - Gross-proceeds underwriting fee schedule and marginal slope: Eqs. (33)–(34).
  - Moment elasticity formula and SMM objective / asymptotic variance / Hansen $J$-test ($\chi^2$): Eq. (35) and Appendix B.
- **Fixed calibrated parameters (Section III.A, p. 1722):**
  - $r = 0.025$, $\delta = 0.15$, $\tau_c^+ = 0.40$, $\tau_c^- = 0.20$, $\tau_i = 0.29$, $\bar{\tau}_d = 0.12$.
  - Discount factor: $\beta = [1 + r(1 - \tau_i)]^{-1} \approx 0.9825596$.
- **Estimated parameter benchmarks (Tables I–III, Panel B):**
  - **Full Sample (Table I):** $\alpha = 0.627$, $\lambda_0 = 0.598$, $\lambda_1 = 0.091$, $\lambda_2 = 0.0004$, $\xi = 0.104$, $\phi = 0.732$, $\sigma_\varepsilon = 0.118$, $\rho = 0.684$.
  - **Small Firms (Table II):** $\alpha = 0.693$, $\lambda_0 = 0.951$, $\lambda_1 = 0.120$, $\lambda_2 = 0.0004$, $\xi = 0.151$, $\phi = 0.831$, $\sigma_\varepsilon = 0.159$, $\rho = 0.498$.
  - **Large Firms (Table III):** $\alpha = 0.577$, $\lambda_0 = 0.389$, $\lambda_1 = 0.053$, $\lambda_2 = 0.0002$, $\xi = 0.084$, $\phi = 0.695$, $\sigma_\varepsilon = 0.086$, $\rho = 0.791$.
- **Verification checks and tolerances:**
  1. **Analytical identities & underwriting fee benchmarks (Eqs. 33–34):** Exact match to published first-million marginal fees and slopes within `1.0` dollar per million: Full Sample (`\$83,410`, `\$616`), Small Firms (`\$107,143`, `\$569`), Large Firms (`\$50,332`, `\$343`).
  2. **Overidentifying $\chi^2$ $p$-values (Appendix B, $\text{df} = 12 - 8 = 4$):** Match Tables I–III (`8.018 -> 0.091`, `9.182 -> 0.057`, `7.145 -> 0.128`) within `0.002`.
  3. **Theoretical monotonicity & equilibrium properties (Propositions 1–6):** Value function $V(\tilde{w}, z)$ converges via contraction mapping (sup-norm `< 1e-4`), strictly increasing in $\tilde{w}$, nondecreasing in $z$; default threshold $\underline{w}(z') < 0$ and nonincreasing in $z'$; equilibrium bond yield $\tilde{r}(k', b', z) \ge r$ for risky debt, $\tilde{r} = r$ for $b' \le 0$, and raising $\xi$ strictly raises equilibrium credit spreads on risky debt choices.
  4. **Simulated model qualitative & quantitative checks (Tables I–IV & VII):**
     - Constrained vs. unconstrained counterfactual (Table IV): setting $\lambda_0 = \lambda_1 = \lambda_2 = \xi = 0$ strictly raises Tobin's $q$ for both large and small firms, and raises equity-issuance frequency and net debt/assets for small firms.
     - Moment elasticities (Eq. 35, $\pm 50\%$, Table VII signs): raising $\lambda_1$ does not increase equity issuance/assets; raising $\sigma_\varepsilon$ strongly raises the standard deviation of the income shock and the variance of investment/assets.
  5. **SMM estimator Monte Carlo recovery (Appendix B):** Given synthetic "data" moments generated from a known parameter vector (`alpha = 0.627`, `sigma_eps = 0.118`), the SMM estimator using common random numbers and a 4-moment inverse-scale weighting matrix ($\text{df} = 2$) recovers the true parameters within `0.02` absolute error and produces finite positive Jacobian-based standard errors and a valid Hansen $\chi^2$ overidentification statistic. *(Note: Raw 2004 Compustat data are proprietary and unavailable locally, so empirical Compustat re-estimation is replaced by synthetic-panel SMM parameter recovery plus direct verification against the published Table I–III moments.)*

---

## I. Economic Environment

### A. Operating Profits & Technology

Time is discrete with an infinite horizon. The firm simultaneously chooses next-period capital stock $k'$ and the market value of one-period net debt $b'$ (negative $b'$ represents corporate cash saving). Capital depreciates at rate $\delta \in (0, 1)$.

- **Assumption 1:** Operating profits are $z\pi(k) = z k^{\alpha}$, with $\alpha \in (0, 1)$.
- **Assumption 2:** The profitability shock $z$ takes values in a compact interval $Z = [\underline{z}, \bar{z}]$ ($0 < \underline{z} < \bar{z} < \infty$) with Markov transition function $Q : Z \times \mathcal{Z} \to [0, 1]$ that is strictly positive, atomless, Feller, and monotone increasing.

### B. Tax System

Risk-neutral investors earn pre-tax risk-free rate $r$ and pay personal interest tax rate $\tau_i$, giving an after-tax discount rate $r(1 - \tau_i)$ and discount factor $\beta \equiv [1 + r(1 - \tau_i)]^{-1}$.

- **Corporate tax bill (non-default, Eq. 1):**

$$T^c(k', b', z, z') \equiv [\tau_c^+ \chi + \tau_c^-(1 - \chi)] * [z'\pi(k') - \delta k' - \tilde{r}(k', b', z)b']$$
(1)

where $\chi = \mathbf{1}\{z'\pi(k') - \delta k' - \tilde{r}(k', b', z)b' > 0\}$, $\tau_c^+$ is the statutory corporate tax rate on positive taxable income, $\tau_c^- < \tau_c^+$ is the rebate rate on losses, and $\tilde{r}(k', b', z)$ is the promised bond yield.

- **Corporate saving rate (Eq. 2):**

$$b' < 0 \Rightarrow \tilde{r}(k', b', z) = r \quad \forall (k', z)$$
(2)

- **Shareholder distribution tax liability (Eq. 3):**

$$T^d(X) \equiv \int_0^X \tau_d(x)\,dx$$
(3)

- **Marginal distribution tax rate (Eq. 4):**

$$\tau_d(x) \equiv \bar{\tau}_d * [1 - e^{-\phi x}]$$
(4)

where $\phi > 0$ governs convexity (capturing progressive substitution from share repurchases toward dividends). Evaluating (3) gives the closed-form total tax $T^d(X) = \bar{\tau}_d [X - (1 - e^{-\phi X})/\phi]$.

- **Convexity & comparative statics (Eq. 5):**

$$\frac{\partial^2 T^d(X_0)}{\partial X^2} = \bar{\tau}_d \phi e^{-\phi X_0} > 0 \quad \forall X_0 \ge 0, \qquad \frac{\partial^2 T^d(X_0)}{\partial \phi \partial X} = \bar{\tau}_d X_0 e^{-\phi X_0} > 0 \quad \forall X_0 > 0$$
(5)

- **Assumption 3:** $0 < \tau_c^- < \tau_c^+ < 1$, $\tau_i \in (0, \tau_c^+)$, and $\bar{\tau}_d \in (0, 1)$.

### C. Costs of External Equity and Debt

- **Assumption 4 (Equity flotation costs):**

$$\Lambda(x) \equiv \lambda_0 + \lambda_1 x + \lambda_2 x^2, \qquad \lambda_i \ge 0 \quad (i = 0, 1, 2)$$

applied when external equity issuance $x = k' - \tilde{w} - b' > 0$.

- **Assumption 5 (Deadweight bankruptcy costs):**

$$\text{Deadweight bankruptcy cost} = \xi(1 - \delta)k'$$

*Erratum note: The table captions for Tables I–III, V, and VI loosely state "total bankruptcy costs equal to $\xi$ times the capital stock," whereas Assumption 5, Eq. (18), and Eqs. (24)–(26) define deadweight bankruptcy costs as $\xi(1 - \delta)k'$.*

---

## II. Model

### A. Equity's Problem

- **Realized net worth (Eq. 6):**

$$w(k', b', z, z') \equiv (1 - \delta)k' + z'\pi(k') - T^c(k', b', z, z') - (1 + \tilde{r}(k', b', z))b'$$
(6)

- **Liquid internal funds of a non-defaulting firm (Eq. 7):**

$$z\pi(k) - T^c(k, b, z^-, z) - (1 + \tilde{r}(k, b, z^-))b$$
(7)

- **External funding requirement (Eq. 8):**

$$k' - (1 - \delta)k - [z\pi(k) - T^c(k, b, z^-, z) - (1 + \tilde{r}(k, b, z^-))b] = k' - \tilde{w}(k, b, z^-, z)$$
(8)

Here $\tilde{w}$ is **revised net worth** (the sole endogenous state variable). External equity issuance is $k' - \tilde{w} - b'$ (if positive, indicator $\Phi_i = 1$); cash distribution to shareholders is $\tilde{w} + b' - k'$ (if positive, indicator $\Phi_d = 1$).

- **Maximum economically profitable capital stock (Eq. 9):**

$$\bar{z}\pi_1(\bar{k}) - \delta \equiv 0 \implies \bar{k} = \left(\frac{\alpha \bar{z}}{\delta}\right)^{\frac{1}{1-\alpha}}$$
(9)

- **Compact state space (Eqs. 10–11):**

$$\Omega \equiv \{(\tilde{w}, z') : \tilde{w} \in W(z')\}$$
(10)

$$W(z') \equiv [\underline{w}(z'), \bar{w}(z')]$$
(11)

where $\bar{w}(z') \equiv w(\bar{k}, \underline{b}, z', z')$ and feasible choices are $\Gamma(z) \equiv \{(k', b') : k' \in [0, \bar{k}],\; b' \in [\underline{b}, \bar{b}(k', z)]\}$.

- **Bellman operator (Eq. 12) and Equity value function (Eq. 13):**

$$(Tf)(\tilde{w}, z) \equiv \max_{(k', b') \in \Gamma(z)} \left\{ \Phi_d[\tilde{w} + b' - k' - T^d(\tilde{w} + b' - k')] - \Phi_i[k' - \tilde{w} - b' + \Lambda(k' - \tilde{w} - b')] + \left[\frac{1}{1 + r(1 - \tau_i)}\right] \int_Z f[\tilde{w}(k', b', z, z'), z']\,Q(z, dz') \right\}$$
(12)

subject to: (i) $\Gamma$ compact, convex, continuous, nondecreasing in $z$; (ii) $\tilde{r} \in C(K \times B \times Z)$; (iii) $\tilde{w}(k', b', z, z') \equiv \max\{\underline{w}(z'), w(k', b', z, z')\}$; (iv) $\underline{w} \in C(Z)$, $\underline{w}(z') < 0$ $\forall z' \in Z$, and nonincreasing.

$$V(\tilde{w}, z) = \max_{(k', b') \in \Gamma(z)} \left\{ \Phi_d[\tilde{w} + b' - k' - T^d(\tilde{w} + b' - k')] - \Phi_i[k' - \tilde{w} - b' + \Lambda(k' - \tilde{w} - b')] + \left[\frac{1}{1 + r(1 - \tau_i)}\right] \int_Z V(\tilde{w}(k', b', z, z'), z')\,Q(z, dz') \right\}$$
(13)

- **Key existence & monotonicity results:**
  - **Lemma 1 & Propositions 1–2:** $T$ is a contraction mapping with modulus $\beta = [1 + r(1 - \tau_i)]^{-1}$, so $V \in C(\Omega)$ is unique and $v^{n+1} = T(v^n)$ converges geometrically in sup-norm.
  - **Propositions 3–4:** $V(\cdot, z)$ is strictly increasing in $\tilde{w}$; $V(\tilde{w}, \cdot)$ is nondecreasing in $z$.

### B. Debt Market Equilibrium

In default, the bank has full ex post bargaining power, drives equity value to zero, and resets net worth to $\underline{w}(z') < 0$.

- **Endogenous default schedule (Eqs. 14–16):**

$$V[\underline{w}(z'), z'] = 0 \quad \forall z' \in Z$$
(14)

$$V(\tilde{w}_0, z') = v_0 \Leftrightarrow V^{-1}(v_0, z') = \tilde{w}_0$$
(15)

$$\underline{w}(z') \equiv V^{-1}(0, z')$$
(16)

- **Proposition 5:** $\underline{w}: Z \to \mathbb{R}$ is negative-valued, continuous, and nonincreasing.

- **Critical default-inducing shock $z_d'(k', b', z)$ (Eq. 17 & Figure 1):**

$$w(k', b', z, z_d') = \underline{w}(z_d')$$
(17)

- **Proposition 6:** $z_d(k', b', z)$ is continuous, decreasing in $k'$ and $z$, and increasing in $b'$.

- **Bank recovery in default (Eq. 18):** Interest deductions are disallowed in default, and the bank extracts going-concern value $-\underline{w}(z') > 0$:

$$R(k', z') = (1 - \xi)(1 - \delta)k' + z'\pi(k') - [\tau_c^+ \chi + \tau_c^-(1 - \chi)] * [z'\pi(k') - \delta k'] - \underline{w}(z')$$
(18)

where $\chi = \mathbf{1}\{z'\pi(k') - \delta k' > 0\}$.

- **Bank zero-profit bond pricing identity (Eq. 19):**

$$b' = \left[\frac{1}{1 + r(1 - \tau_i)}\right] \left[ [1 + (1 - \tau_i)\tilde{r}(k', b', z)] b' \int_{z_d(k', b', z)}^{\bar{z}} Q(z, dz') + \int_{\underline{z}}^{z_d(k', b', z)} R(k', z')\,Q(z, dz') \right]$$
(19)

- **Implicit equilibrium bond yield (Eq. 20):** Confined to the efficient (upward-sloping) branch where debt market value $b'$ is increasing in $\tilde{r}$:

$$\tilde{r}(k', b', z) = \left[\frac{1}{1 - \tau_i}\right] \left[ \frac{1 + r(1 - \tau_i) - \int_{\underline{z}}^{z_d(k', b', z)} [R(k', z')/b']\,Q(z, dz')}{\int_{z_d(k', b', z)}^{\bar{z}} Q(z, dz')} - 1 \right]$$
(20)

### C. Optimal Policies (Heuristic First-Order Conditions)

Denoting the Bellman objective by $\Psi(k', b')$ (Eq. 21):

$$\Psi(k', b') \equiv \Phi_d[\tilde{w} + b' - k' - T^d(\tilde{w} + b' - k')] - \Phi_i[k' - \tilde{w} - b' + \Lambda(k' - \tilde{w} - b')] + \int_{z_d(k', b', z)}^{\bar{z}} \frac{V[w(k', b', z, z'), z']}{1 + r(1 - \tau_i)}\,Q(z, dz')$$
(21)

- **Interior financing FOC (Eqs. 22–23):**

$$\Psi_2(k', b') = \Phi_i[1 + \Lambda_1(k' - \tilde{w} - b')] + \Phi_d[1 - \tau_d(\tilde{w} + b' - k')] + \int_{z_d(k', b', z)}^{\bar{z}} \frac{V_1[w(k', b', z, z'), z'] w_2(k', b', z, z')}{1 + r(1 - \tau_i)}\,Q(z, dz')$$
(22)

$$\Phi_i[1 + \Lambda_1(k' - \tilde{w} - b')] + \Phi_d[1 - \tau_d(\tilde{w} + b' - k')] = \int_{z_d'}^{\bar{z}} \frac{\left[1 + (1 - \tau_c)\left(\tilde{r} + b'\frac{\partial \tilde{r}}{\partial b'}\right)\right] V_1(w', z')}{1 + r(1 - \tau_i)}\,Q(z, dz')$$
(23)

- **Linear-tax simplification (Eqs. 24–26, when $\tau_c^- = \tau_c^+$):**

$$1 + (1 - \tau_c^+)\left[\tilde{r} + b'\left(\frac{\partial \tilde{r}}{\partial b'}\right)\right] = \frac{1 + (1 - \tau_i)r + Q_2(z, z_d')(\partial z_d'/\partial b')[\xi(1 - \delta)k' + (\tau_c^+ - \tau_i)\tilde{r}b']}{\Pr(z' \ge z_d')} - (\tau_c^+ - \tau_i)\left[\tilde{r} + b'\left(\frac{\partial \tilde{r}}{\partial b'}\right)\right]$$
(24)

$$1 + \Phi_i \Lambda_1(k' - \tilde{w} - b') - \Phi_d \tau_d(\tilde{w} + b' - k') = \mathbb{E}\{V_1[w(k', b', z, z'), z'] \mid z' \ge z_d'\} \times \left[ 1 + \frac{(\partial z_d'/\partial b') Q_2(z, z_d')[\xi(1 - \delta)k' + (\tau_c^+ - \tau_i)\tilde{r}b'] - \Pr(z' \ge z_d')(\tau_c^+ - \tau_i)[\tilde{r} + b'(\partial \tilde{r}/\partial b')]}{1 + r(1 - \tau_i)} \right]$$
(25)

When distribution taxes and equity flotation costs are zero ($V_1 = 1$), Eq. (25) reduces to the static trade-off condition (Eq. 26):

$$\left[\frac{\partial z_d'}{\partial b'}\right] Q_2(z, z_d')[\xi(1 - \delta)k' + (\tau_c - \tau_i)\tilde{r}b'] = \Pr(z' \ge z_d')(\tau_c - \tau_i)\left[\tilde{r} + b'\left(\frac{\partial \tilde{r}}{\partial b'}\right)\right]$$
(26)

- **Investment FOC for equity-issuers and dividend-payers ($\Psi_2 = 0$, Eqs. 27–29):**

$$\frac{d\Psi}{dk'} = \Psi_1[k', b^*(k')] + \Psi_2[k', b^*(k')]\frac{\partial b^*}{\partial k'}$$
(27)

$$\Psi_1(k', b') = -\Phi_i[1 + \Lambda_1(k' - \tilde{w} - b')] - \Phi_d[1 - \tau_d(\tilde{w} + b' - k')] + \int_{z_d(k', b', z)}^{\bar{z}} \frac{V_1[w(k', b', z, z'), z'] w_1(k', b', z, z')}{1 + r(1 - \tau_i)}\,Q(z, dz')$$
(28)

$$\Phi_i(1 + \Lambda_1(k' - \tilde{w} - b')) + \Phi_d(1 - \tau_d(\tilde{w} + b' - k')) = \int_{z_d'}^{\bar{z}} \frac{V_1(w', z')\left[1 + (1 - \tau_c)\left(z'\pi_1(k') - \delta - b'\frac{\partial \tilde{r}}{\partial k'}\right)\right]}{1 + r(1 - \tau_i)}\,Q(z, dz')$$
(29)

- **Investment FOC in the equity-inertia region ($\partial b^*/\partial k' = 1$, Eqs. 30–31):**

$$\frac{d\Psi}{dk'} = \int_{z_d'}^{\bar{z}} \frac{V_1(w', z')[w_1(k', b', z, z') + w_2(k', b', z, z')]}{1 + r(1 - \tau_i)}\,Q(z, dz') = 0$$
(30)

$$\int_{z_d'}^{\bar{z}} V_1(w', z')(1 - \tau_c)\left[z'\pi_1(k') - \tilde{r} - \delta - b'\left(\frac{\partial \tilde{r}}{\partial k'} + \frac{\partial \tilde{r}}{\partial b'}\right)\right]\,Q(z, dz') = 0$$
(31)

---

## III. Calibration, Numerical Solution & Estimation Results

### A. Discretization & Model Variables

- **Driving process (Eq. 32):**

$$\ln(z') = \rho \ln(z) + \varepsilon', \qquad \varepsilon' \sim N(0, \sigma_\varepsilon^2)$$
(32)

- **Grids (pp. 1722–1723):**
  - $z$: 15-point Tauchen (1986) Markov chain on $[-4\sigma_\varepsilon/\sqrt{1-\rho^2},\; 4\sigma_\varepsilon/\sqrt{1-\rho^2}]$ for VFI; expanded to 60 points via interpolation for simulation.
  - $k$: 31-point grid $[\bar{k},\; \bar{k}(1-\delta)^{1/2},\; \bar{k}(1-\delta),\; \dots,\; \bar{k}(1-\delta)^{15}]$.
  - $b$: half as many points as $k$ (15 points), spanning $[-(1-\tau_c^+)\bar{k}^\alpha / r,\; +(1-\tau_c^+)\bar{k}^\alpha / r]$.
- **Two-step nested fixed point:** (1) Guess $\tilde{r}(k', b', z) = r$ and solve for $V(\tilde{w}, z)$; (2) Identify default states $\underline{w}(z')$ and update $\tilde{r}(k', b', z)$ via (20); iterate until convergence.
- **Simulated panel:** $S = 6$ artificial panels of $20{,}000$ i.i.d. firms simulated for $200$ periods, keeping the last $14$ periods (matching 1988–2001 Compustat).
- **Simulated accounting ratios (p. 1723):**
  - Investment / Book Real Assets: $(k' - (1 - \delta)k)/k$
  - Cash Flow / Book Real Assets: $[z k^\alpha - T^c(k, b, z^-, z) - (1 + \tilde{r}(k, b, z^-))b]/k$
  - Tobin's $q$: $[V(\tilde{w}, z) + (1 + \tilde{r}(k, b, z^-))b]/k$
  - Operating Income / Book Real Assets: $z k^\alpha / k$
  - Debt / Market Value Real Assets: $b' / (V(\tilde{w}, z) + b')$
  - (Equity Issuance or Distributions) / Book Real Assets: $(k' - \tilde{w} - b') / k$

### B. Gross-Proceeds Underwriting Fee Conversion (Eqs. 33–34)

Let $p$ be gross equity proceeds and $c$ be the underwriting fee (so net proceeds are $x = p - c$):

$$c = \lambda_0 + \lambda_1(p - c) + \lambda_2(p - c)^2$$
(33)

$$\frac{\partial c(p_0)}{\partial p} = 1 - [1 + \lambda_1 + 2\lambda_2(p_0 - c_0)]^{-1}, \qquad \frac{\partial^2 c(p_0)}{\partial p^2} = 2\lambda_2[1 + \lambda_1 + 2\lambda_2(p_0 - c_0)]^{-3}$$
(34)

*Erratum note: On p. 1726, the text describes the slope as "evaluated at $p_0 = 0$" (while describing the proportional fee as the fee "on the first million dollars of gross proceeds"). Both published figures (`\$83,410` and `\$616` for Full Sample; `\$107,143` and `\$569` for Small Firms; `\$50,332` and `\$343` for Large Firms) are reproduced by evaluating Eq. (34) at zero net proceeds, $p_0 - c_0 = 0$.*

### C. Published Benchmark Tables (Tables I–IV)

#### Tables I–III, Panel B: SMM Structural Parameter Estimates (Standard Errors in Parentheses)

| Sample | $\alpha$ | $\lambda_0$ | $\lambda_1$ | $\lambda_2$ | $\xi$ | $\phi$ | $\sigma_\varepsilon$ | $\rho$ | $\chi^2$ ($p$-val) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Full Sample (Table I)** | 0.627 (0.219) | 0.598 (0.233) | 0.091 (0.026) | 0.0004 (0.0008) | 0.104 (0.059) | 0.732 (0.844) | 0.118 (0.042) | 0.684 (0.349) | 8.018 (0.091) |
| **Small Firms (Table II)** | 0.693 (0.302) | 0.951 (0.495) | 0.120 (0.039) | 0.0004 (0.0010) | 0.151 (0.072) | 0.831 (0.711) | 0.159 (0.081) | 0.498 (0.280) | 9.182 (0.057) |
| **Large Firms (Table III)** | 0.577 (0.235) | 0.389 (0.302) | 0.053 (0.022) | 0.0002 (0.0003) | 0.084 (0.055) | 0.695 (0.920) | 0.086 (0.045) | 0.791 (0.322) | 7.145 (0.128) |

#### Tables I–III, Panel A: Actual vs. Simulated Moments

| Moment | Full Actual | Full Sim | Small Actual | Small Sim | Large Actual | Large Sim |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Average Equity Issuance / Assets | 0.0892 | 0.0963 | 0.1243 | 0.1389 | 0.0662 | 0.0765 |
| Variance of Equity Issuance / Assets | 0.0911 | 0.0847 | 0.1400 | 0.1352 | 0.0507 | 0.0784 |
| Variance of Investment / Assets | 0.0068 | 0.0117 | 0.0081 | 0.0171 | 0.0052 | 0.0126 |
| Frequency of Equity Issuance | 0.1751 | 0.2305 | 0.2391 | 0.3307 | 0.1470 | 0.1905 |
| Payout Ratio | 0.2226 | 0.2026 | 0.1252 | 0.0971 | 0.3212 | 0.2852 |
| Frequency of Negative Debt | 0.3189 | 0.3258 | 0.4284 | 0.3990 | 0.2282 | 0.2402 |
| Variance of Distributions | 0.0013 | 0.0037 | 0.0031 | 0.0052 | 0.0009 | 0.0013 |
| Average Debt–Assets Ratio (Net of Cash) | 0.1204 | 0.1104 | 0.0840 | 0.0614 | 0.1452 | 0.1610 |
| Cov(Investment, Equity Issuance) | 0.0004 | 0.0005 | 0.0007 | 0.0010 | 0.0004 | 0.0009 |
| Cov(Investment, Leverage) | $-0.0018$ | $-0.0025$ | $-0.0011$ | $-0.0019$ | $-0.0015$ | $-0.0031$ |
| Serial Correlation of Income / Assets | 0.5121 | 0.5661 | 0.4083 | 0.4123 | 0.6455 | 0.6340 |
| Std. Dev. of Shock to Income / Assets | 0.1185 | 0.1057 | 0.1662 | 0.1419 | 0.0796 | 0.0735 |

#### Table IV: Simulated Constrained vs. Unconstrained Firms

| Group | Investment / Assets | Tobin's $q$ | Net Debt / Assets | Equity Issuance / Assets | Frequency of Equity Issuance |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Large — Constrained | 0.140 | 1.592 | 0.160 | 0.077 | 0.191 |
| Large — Unconstrained | 0.151 | 1.913 | 0.178 | 0.081 | 0.203 |
| Small — Constrained | 0.125 | 2.913 | 0.061 | 0.139 | 0.331 |
| Small — Unconstrained | 0.159 | 3.724 | 0.099 | 0.142 | 0.386 |

*Erratum note: On p. 1729, the text describing Table IV writes "direct costs of external equity $(\lambda_1, \lambda_2, \lambda_3)$ to zero," which is a typographical slip for $(\lambda_0, \lambda_1, \lambda_2)$. In Table V (p. 1730), the caption erroneously includes sentences defining the KZ, WW, and Cleary indexes even though Table V reports the 1.09% debt-issuance-cost robustness estimates for Full, Large, and Small samples.*

---

## IV. Elasticities & Financial Constraint Proxies (Eq. 35 & Tables VII–VIII)

- **Parameter elasticity (Eq. 35):** With $\underline{\kappa} \equiv 0.5\hat{\kappa}$ and $\bar{\kappa} \equiv 1.5\hat{\kappa}$:

$$\epsilon_{y\kappa} \equiv \frac{y(\bar{\kappa}) - y(\underline{\kappa})}{\bar{\kappa} - \underline{\kappa}} * \frac{\hat{\kappa}}{y(\hat{\kappa})}$$
(35)

- **Key qualitative findings (Tables VII–VIII):**
  - Raising equity flotation costs ($\lambda_0, \lambda_1, \lambda_2$) lowers equity-issuance frequency/mean, lowers investment variance, lowers investment–$q$ sensitivity, and **lowers** investment–cash flow sensitivity.
  - Raising bankruptcy costs ($\xi$) causes the firm to substitute equity for debt: net debt/assets falls ($\epsilon = -1.2708$), negative-debt frequency rises ($\epsilon = 0.5328$), equity issuance rises ($\epsilon = 1.3606$), investment–cash flow sensitivity **rises** ($\epsilon = 0.5584$), and all three constraint indexes (WW, Cleary, KZ) **fall** because they load positively on leverage.

---

## Appendix B: Simulated Method of Moments (SMM)

Let $\hat{M}_N = \arg\max_M J(Y_N, M)$ be the empirical moment vector from data $Y_N$ of length $N$, and $\hat{m}_n^s(\theta) = \arg\max_m j(y_n^s, m)$ be the simulated moment vector from simulated sample $s \in \{1, \dots, S\}$ of length $n$.

- **SMM objective:**

$$\hat{\theta} = \arg\min_{\theta} \left[\hat{M}_N - \frac{1}{S}\sum_{s=1}^S \hat{m}_n^s(\theta)\right]' \hat{W}_N \left[\hat{M}_N - \frac{1}{S}\sum_{s=1}^S \hat{m}_n^s(\theta)\right] \equiv \arg\min_{\theta} \hat{G}_N' \hat{W}_N \hat{G}_N$$

- **Optimal weighting matrix:** $\hat{W}_N = [N\,\text{var}(\hat{M}_N)]^{-1}$, computed via stacked influence functions (Erickson & Whited, 2000).

- **Asymptotic normality (for fixed $S$):**

$$\sqrt{N}(\hat{\theta} - \theta^*) \xrightarrow{d} \mathcal{N}(0, \text{avar}(\hat{\theta})), \qquad \text{avar}(\hat{\theta}) \equiv \left(1 + \frac{1}{S}\right) \left[ \frac{\partial j^*}{\partial \theta \partial m'} \left(\frac{\partial j^*}{\partial m} \frac{\partial j^{*\prime}}{\partial m}\right)^{-1} \frac{\partial j^*}{\partial m \partial \theta'} \right]^{-1}$$

*(In the standard moment-matching form where $\hat{G}_N(\theta) = \hat{M}_N - \bar{m}(\theta)$ and $D \equiv \partial \bar{m}(\theta)/\partial \theta'$, the optimal-weight asymptotic covariance simplifies to $\text{avar}(\hat{\theta}) = (1 + 1/S)(D' W D)^{-1}$.)*

- **Overidentifying restrictions test ($\chi^2$ with $\text{df} = \dim(M) - \dim(\theta)$):**

$$\frac{NS}{1 + S} \hat{G}_N' \hat{W}_N \hat{G}_N \xrightarrow{d} \chi^2_{\dim(M) - \dim(\theta)}$$

- **Local identification:** For an 8-element subvector $\hat{m}_n^{s\prime}$ matching $\dim(\theta) = 8$, $\det(\partial \hat{m}_n^{s\prime}(\theta)/\partial \theta) \ne 0$.

---

## Appendix C: Constraint Index Definitions

- **Kaplan–Zingales (1997):**

$$\text{KZ} = -1.001909\,\text{CF} + 3.139193\,\text{TLTD} - 39.36780\,\text{TDIV} - 1.314759\,\text{CASH} + 0.2826389\,Q$$

- **Whited–Wu (2006):**

$$\text{WW} = -0.091\,\text{CF} - 0.062\,\text{DIVPOS} + 0.021\,\text{TLTD} - 0.044\,\text{LNTA} + 0.102\,\text{ISG} - 0.035\,\text{SG}$$

- **Cleary (1999) (multiplied by $-1$ in HW 2007 so higher = more constrained):**

$$\text{Cleary}_{\text{raw}} = -0.11905\,\text{CURAT} - 1.903670\,\text{TLTD} + 0.00138\,\text{COVER} + 1.45618\,\text{IMARG} + 2.03604\,\text{SG} - 0.04772\,\text{SLACK}$$
