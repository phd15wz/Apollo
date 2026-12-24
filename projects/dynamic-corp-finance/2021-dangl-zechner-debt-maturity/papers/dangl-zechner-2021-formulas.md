# Dangl & Zechner (2021) — Debt Maturity and the Dynamics of Leverage

**Citation:** Thomas Dangl and Josef Zechner (2021), *"Debt Maturity and the Dynamics of Leverage,"* *The Review of Financial Studies*, Vol. 34, No. 12 (December 2021), pp. 5796–5840. DOI: `10.1093/rfs/hhaa148`.

---

## 1. Replication Target List (Pre-Coding Contract)

- **Target Equations:** Eqs. `(1)`–`(23)` and Appendix Eqs. `(A1)`–`(A10)`, Propositions `1`–`5`.
- **Base Case Parameters (Table 2, p. 5816):**
  - Riskless rate $r = 5\%$, personal tax rate on debt $\tau_p = 19.6\%$, corporate tax rate $\tau_c = 30.6\%$, cash-flow volatility $\sigma = 13\%$, risk-adjusted drift $\hat\mu = 0\%$, proportional bankruptcy cost $g = 34.39\%$ (calibrated to 37% of asset value at optimal maturity), rollover transaction cost $k_i = 0.5\%$, recapitalization issuance cost $k_r = 1\%$, call premium $\lambda = 0\%$.
- **Target Benchmarks & Tolerances:**
  1. **Critical maturity $T^{\text{crit}}$ (Fig. 2, p. 5817 & p. 5819):**
     - Base ($\tau_c = 30.6\%, g = 34.39\%$): `23.86` years (`m = 0.04192`), tol `±0.25y`.
     - Graham MTR ($\tau_c = 25.9\%, g = 34.39\%$): `33.4` years, tol `±0.5y`.
     - $g = 25\%$: `15.49` years ($\tau_c = 30.6\%$) and `21.53` years ($\tau_c = 25.9\%$), tol `±0.3y`.
     - $g = 45\%$: `37.16` years ($\tau_c = 30.6\%$) and `53.07` years ($\tau_c = 25.9\%$), tol `±0.5y`.
  2. **Optimal maturity, tax advantage & debt capacity (Figs. 3–4, 9, pp. 5820–5825):**
     - Base ($\tau_c = 30.6\%$): **gross** Fig. 3 peak ($V/\text{Unlev} - 1 = v_0 + k_r/\acute y - 1$) at $T^* \approx 4.26$ years (`±0.15y`), tax advantage `~5.4%` (`±0.15%`), optimal initial leverage $1/\acute y \approx 65\%$ (`±1.5%`). *(Net-of-$k_r$ Eq. 21 objective $v_0$ peaks at $T^* \approx 4.55$ years.)*
     - Perpetual bond benchmark ($m \to 0$): initial leverage $1/\acute y \approx 39\%$ (`±1.5%`).
     - Peak debt capacity: $1/\acute y \approx 80\%$ near $T \approx 1.5$ years (Fig. 4, p. 5821).
     - Upper restructuring leverage (fn. 27, p. 5821): $1/\bar y = 35.16\%$ vs. $34.59\%$ (`< 1 bp` effect on initial firm value; see label-swap erratum in Section 5).
     - Graham MTR ($\tau_c = 25.9\%$, Fig. 9, p. 5825): **gross** Fig. 9 peak at $T^* \approx 6.25$ years (`±0.15y`); *(net Eq. 21 objective $v_0$ peaks at $T^* \approx 7.05$ years).*
  3. **Proposition 5 & Rollover Nonmonotonicity (Fig. 1, p. 5817):**
     - At $T = 30$ years ($m = 1/30$): full rollover $\delta = m$ in all bad states below $\acute y$.
     - At $T = 10$ years ($m = 0.1$): interior partial rollover $0 < \delta^*(y) < m$ on $(\tilde y_1, \tilde y_2)$ below $\acute y$, returning to full rollover $\delta = m$ on $[\underline y, \tilde y_1]$ near default.
  4. **Monte Carlo Simulation Check (fn. 26, p. 5821):**
     - At $T^* \approx 4.26$ years: `~8.9%` of time spent in debt-reduction states; risk-neutral default probability `~0.3%/yr` vs. `~1.3%/yr` for perpetual full rollover.
  5. **Comparative Statics Signs (Section 4.1, Figs. 5–9):**
     - Higher $g$ increases maximum attainable tax advantage and optimal maturity (p. 5822).
     - Lower $k_i$, higher $\sigma$, lower $\hat\mu$, or higher $\tau_c$ shifts optimal maturity toward shorter-term debt.

---

## 2. Model Setup & State Dynamics (Section 1)

Unlevered after-corporate-tax free cash flow $c_t$ follows GBM:

$$ \frac{dc_t}{c_t} = \mu\,dt + \sigma\,dW_t, \qquad c_0 = c(0). \tag{1} $$

Inverse leverage ratio (unlevered firm value per unit face value of debt $B_t$):

$$ y_t = \frac{1}{B_t}\frac{c_t}{r(1-\tau_p) - \hat\mu}. \tag{2} $$

Debt face value dynamics (rollover rate $\delta_t \in [0, m]$, discrete upward recapitalization from $B_t$ to $B_t^*$):

$$ \frac{dB_t}{B_t} = \begin{cases} \frac{B_t^*}{B_t} - 1 & \text{if debt is increased from } B_t \text{ to } B_t^* \text{ at time } t, \\ -(m - \delta_t)\,dt & \text{if maturing debt is replaced at rate } \delta_t \in [0, m]. \end{cases} \tag{3} $$

Risk-neutral dynamics of $y_t$:

$$ \frac{dy_t}{y_t} = \begin{cases} \frac{B_t}{B_t^*} - 1 & \text{if debt is increased from } B_t \text{ to } B_t^* \text{ at time } t, \\ (\hat\mu + (m - \delta_t))\,dt + \sigma\,dW_t & \text{if maturing debt is replaced at rate } \delta_t. \end{cases} \tag{4} $$

---

## 3. Claim Valuation & Equilibrium Rollover (Section 2, Propositions 1–5)

By linear homogeneity in $B$, $E(B, y) = B\tilde E(y)$ and $D(B, y) = B\tilde D(y)$ for strategy $S = \{\delta(y), \underline y, \bar y \mid \acute y, m\}$ with $0 \le \underline y \le \acute y \le \bar y$ and $0 \le \delta \le m$ (Eq. 7).

### Proposition 1 — HJB Valuation Equations

$$ \left(r(1-\tau_p) + [m - \delta(y)]\right)\tilde E(y) = \frac{1}{2}\sigma^2 y^2 \tilde E''(y) + (\hat\mu + [m - \delta(y)]) y \tilde E'(y) + (1 - k_i)\delta(y)\tilde D(y) - (i(1-\tau_c) + m) + (r(1-\tau_p) - \hat\mu)y. \tag{8} $$

Boundary conditions for equity (default at $\underline y$, recapitalization at $\bar y$):

$$ \tilde E(\underline y) = 0, \tag{9} $$

$$ \tilde E(\bar y) = \left[\tilde E(\acute y) + \tilde D(\acute y) - k_r\right]\frac{\bar y}{\acute y} - (1 + \lambda). \tag{10} $$

Debt valuation ODE and boundary conditions:

$$ (r(1-\tau_p) + m)\tilde D(y) = \frac{1}{2}\sigma^2 y^2 \tilde D''(y) + (\hat\mu + (m - \delta(y))) y \tilde D'(y) + (i(1-\tau_p) + m), \tag{11} $$

$$ \tilde D(\underline y) = \max\left\{\left[\tilde E(\acute y) + \tilde D(\acute y) - k_r\right]\frac{\underline y}{\acute y} - g,\, 0\right\}, \tag{12} $$

$$ \tilde D(\bar y) = 1 + \lambda. \tag{13} $$

### Propositions 2 & 3 — Optimal Rollover Threshold & Interior Equilibrium

Critical indifference threshold for debt value:

$$ \tilde D^I(y) = \frac{1}{1 - k_i}\left(y\tilde E'(y) - \tilde E(y)\right), \tag{14} $$

$$ \delta^*(y) = \begin{cases} m & \text{if } \tilde D(y) > \tilde D^I(y), \\ 0 & \text{if } \tilde D(y) < \tilde D^I(y). \end{cases} \tag{15} $$

In an interior equilibrium $0 < \delta^*(y) < m$, $\tilde D(y) = \tilde D^I(y)$, so $\delta$ drops out of Eq. `(8)`:

$$ [r(1-\tau_p) + m]\tilde E(y) = \frac{1}{2}\sigma^2 y^2 \tilde E''(y) + (\hat\mu + m) y \tilde E'(y) - (i(1-\tau_c) + m) + (r(1-\tau_p) - \hat\mu)y, \tag{16} $$

and the equilibrium rollover rate is recovered from Eq. `(11)`:

$$ 0 < \delta^*(y) = \frac{1}{y\tilde D'(y)}\left[\frac{1}{2}\sigma^2 y^2 \tilde D''(y) + (\hat\mu + m) y \tilde D'(y) + (i(1-\tau_p) + m) - (r(1-\tau_p) + m)\tilde D(y)\right] < m. \tag{17} $$

Stability requires $\tilde D'(y) > 0 \iff \tilde E''(y) > 0$.

### Proposition 4 — Closed-Form Piecewise Solutions

Characteristic roots:

$$ \beta_{m1,m2} = \frac{1}{2} - \frac{\hat\mu}{\sigma^2} \pm \sqrt{\left(\frac{1}{2} - \frac{\hat\mu}{\sigma^2}\right)^2 + \frac{2 r(1-\tau_p)}{\sigma^2}} $$

$$ \beta_{01,02} = \frac{1}{2} - \frac{\hat\mu + m}{\sigma^2} \pm \sqrt{\left(\frac{1}{2} - \frac{\hat\mu + m}{\sigma^2}\right)^2 + \frac{2(r(1-\tau_p) + m)}{\sigma^2}} $$

$$ \gamma_{1,2} = \frac{1}{2} - \frac{\hat\mu}{\sigma^2} \pm \sqrt{\left(\frac{1}{2} - \frac{\hat\mu}{\sigma^2}\right)^2 + \frac{2(r(1-\tau_p) + m)}{\sigma^2}} $$

- **Full rollover ($\delta = m$):**

$$ \tilde D(y) = D_1 y^{\gamma_1} + D_2 y^{\gamma_2} + \frac{i(1-\tau_p) + m}{r(1-\tau_p) + m} $$

$$ \tilde E(y) = E_1 y^{\beta_{m1}} + E_2 y^{\beta_{m2}} - \frac{i(1-\tau_c) + m}{r(1-\tau_p)} + m(1-k_i)\left[\frac{1}{r(1-\tau_p)}\frac{i(1-\tau_p)+m}{r(1-\tau_p)+m} + \frac{D_1 y^{\gamma_1}}{r(1-\tau_p) - \hat\mu\gamma_1 - \frac{1}{2}\sigma^2\gamma_1(\gamma_1-1)} + \frac{D_2 y^{\gamma_2}}{r(1-\tau_p) - \hat\mu\gamma_2 - \frac{1}{2}\sigma^2\gamma_2(\gamma_2-1)}\right] + y $$

*Algebraic simplification note: since $\gamma_{1,2}$ satisfy $\frac{1}{2}\sigma^2\gamma(\gamma-1) + \hat\mu\gamma = r(1-\tau_p) + m$, the denominators $r(1-\tau_p) - \hat\mu\gamma - \frac{1}{2}\sigma^2\gamma(\gamma-1)$ simplify identically to $-m$, so the particular debt-term contribution is $-(1-k_i)(D_1 y^{\gamma_1} + D_2 y^{\gamma_2})$.*

- **Interior rollover ($0 < \delta^* < m$):**

$$ \tilde E(y) = E_1 y^{\beta_{01}} + E_2 y^{\beta_{02}} - \frac{i(1-\tau_c) + m}{r(1-\tau_p) + m} + y, \qquad \tilde D(y) = \tilde D^I(y). $$

- **Zero rollover ($\delta = 0$):**

$$ \tilde E(y) = E_1 y^{\beta_{01}} + E_2 y^{\beta_{02}} - \frac{i(1-\tau_c) + m}{r(1-\tau_p) + m} + y, \qquad \tilde D(y) = D_1 y^{\beta_{01}} + D_2 y^{\beta_{02}} + \frac{i(1-\tau_p) + m}{r(1-\tau_p) + m}. $$

### Smooth-Pasting, Par Pricing & Initial Optimization

$$ \tilde E'(\underline y) = 0 \tag{18} $$

$$ \tilde E'(\bar y) = \frac{1}{\acute y}\left[\tilde E(\acute y) + (1 - k_r)\right] \tag{19} $$

$$ \tilde D(\acute y) = 1 \quad (\text{par coupon } i) \tag{20} $$

$$ \max_{\acute y,\, m}\; \left(V(y, B; \acute y, m) - k_r B\right)\big|_{y = \acute y} = B \max_{\acute y,\, m}\; \frac{\tilde E(\acute y) + 1 - k_r}{\acute y} \tag{21} $$

First-order conditions:

$$ \frac{\partial V}{\partial m}(\acute y, B; \acute y, m) = 0 \tag{22} $$

$$ \frac{\partial V}{\partial y}(y, B; \acute y, m)\big|_{y=\acute y} + \frac{\partial V}{\partial \acute y}(\acute y, B; \acute y, m) - \frac{1}{\acute y}\left(V(\acute y, B; \acute y, m) - k_r B\right) = 0 \tag{23} $$

At every interior regime boundary $\tilde y$, both $\tilde E(y)$ and $\tilde D(y)$ satisfy $C^1$ value-matching and smooth-pasting (Appendix A.5). By Proposition 5, whenever loss-given-default is strictly less than 100%, $\delta = m$ holds in a neighborhood above $\underline y$.

---

## 4. Appendix Equations (A1)–(A10)

- **A.1 (Eq. 4 derivation):** $dy_t = \left(\frac{1}{B_t^*} - \frac{1}{B_t}\right)\frac{c_t}{r(1-\tau_p)-\hat\mu}$ `(A1)`, $dy_t / y_t = B_t / B_t^* - 1$ `(A2)`, Itô expansion `(A3)`, diffusion $dy_t = y_t\left((\hat\mu + m - \delta)\,dt + \sigma\,dW_t\right)$ `(A4)`.
- **A.2 (Prop. 1):** PDEs for $E(B, y)$ `(A5)` and $D(B, y)$ `(A6)`.
- **A.3 (Prop. 2):** HJB optimization `(A7)`, pointwise verification `(A8)`, debt PDE `(A9)`.
- **A.4 (Prop. 3):** Stability perturbation $\Delta_{\tilde D} = -\frac{\partial \tilde D}{\partial y}(\delta - \delta^*)\,dt$ `(A10)`, requiring $\partial \tilde D / \partial y > 0 \iff \partial^2 \tilde E / \partial y^2 > 0$.

---

## 5. Printed Errata Noted
- *Erratum (p. 5806, Eq. 6 underbrace): Prints `vaule in default` (typo for `value in default`).*
- *Erratum (p. 5810, line 11): Prints `either at its minimum, \delta^* = 0, or at its maximum, \delta^* = 0` (typo for `\delta^* = m`).*
- *Erratum (p. 5819, line 15): Prints `25.8%` for the Graham corporate tax rate (typo for `25.9%`, used consistently elsewhere in Section 3, Fig. 2, and Fig. 9).*
- *Erratum (p. 5821, fn. 27): Swaps the two recapitalization leverage ratios—prints `35.16%` with $\delta=0$ near $\bar y$ vs. `34.59%` without stopping rollover. Exact replication at $T^* = 4.26$ years yields `35.15%` without stopping rollover (3-region) vs. `34.58%` with $\delta=0$ near $\bar y$ (4-region, $\Delta V < 1$ bp), because $\delta=0$ adds $+m$ to the drift of $dy/y$ and delays recapitalization to a higher $\bar y$.*
