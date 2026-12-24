# Berk, Green, and Naik (1999) — Formula Reference & Replication Spec

**Citation:** Berk, Jonathan B., Richard C. Green, and Vasant Naik (1999). "Optimal Investment, Growth Options, and Security Returns." *The Journal of Finance*, 54(5), 1553–1607.

---

## 1. Core Economic Ideas

- **Dynamic asset turnover drives time-varying systematic risk:** A firm consists of *assets in place* (projects already undertaken that randomly expire) plus *growth options* (take-it-or-leave-it future investment opportunities arriving each period with random systematic risk $\beta_j$).
- **Endogenous risk–value feedback:** Projects with low systematic risk $\beta_j$ have high NPV; accepting a low-risk project raises firm value $P(t)$ while *lowering* average systematic risk $\beta(t)$ and subsequent expected return. Losing a low-risk project does the reverse.
- **Separate structural roles for Book-to-Market and Market Value:** Eliminating the unobservable state variable $\beta(t)$ expresses conditional expected return as an exact function of book-to-market $b(t)/P(t)$ (summarizing existing-asset risk relative to scale) and inverse market value $1/P(t)$ (summarizing the weight of growth options relative to assets in place). Even with *zero* growth options, $b(t)/P(t)$ still predicts expected returns.
- **Growth options as a portfolio of bond options:** Because project NPV is monotonic in the single-factor Vasicek short rate $r(s)$, Jamshidian's (1989) decomposition turns each future investment option (conditional on $\beta_s$) into a portfolio of European call options on pure discount bonds, yielding closed-form firm values and conditional expected returns.
- **Simultaneous stylized facts:** Calibrated to U.S. term-structure and aggregate equity moments, the model reproduces (i) positive time-series relation between $b(t)/P(t)$ and expected returns, (ii) negative multivariate relation between interest rates and risk premia, (iii) Fama–French (1992) cross-sectional patterns for $\beta$, $\log P(t)$, and $\log[b(t)/P(t)]$ (except the joint $\beta$ + $\log P(t)$ regression), (iv) short-horizon contrarian profits (1–6 months), and (v) intermediate-horizon momentum profits (peaking around 5 years, near the project half-life).

---

## 2. Model Setup & Pricing Kernel (Section I)

### 2.1 Technology & Obsolescence
Discrete time $t \in \{0, 1, 2, \dots\}$. At each date $j$, one project requiring immediate outlay $I$ arrives (cannot be postponed). If undertaken ($\chi_j(j) = 1$) and still alive at $t > j$, it pays cash flow:

$$ C_j(t) = I \exp\left[\bar{C} - \frac{1}{2}\sigma_j^2 + \sigma_j \epsilon_j(t)\right] \qquad (1) $$

where $\{\epsilon_j(t), t > j\}$ are i.i.d. $\mathcal{N}(0, 1)$, so $E[C_j(t)] = I e^{\bar{C}}$. Project survival $\chi_j(t) \in \{0, 1\}$ obeys:

$$ \chi_j(t + 1) = \chi_j(t) Y_j(t + 1) \qquad (2) $$

with $Y_j(t + 1) \sim \text{Bernoulli}(\pi)$, i.i.d. across $j$ and $t$ and independent of all other shocks.

### 2.2 Pricing Kernel & Discrete-Time Vasicek Interest Rates
With $z(0) = 1$, the pricing kernel evolves as:

$$ z(t + 1) = z(t)\exp\left[-r(t) - \frac{1}{2}\sigma_z^2 - \sigma_z \nu(t + 1)\right] \qquad (3) $$

and the one-period continuously compounded riskless rate follows Vasicek (1977):

$$ r(t + 1) = \kappa r(t) + (1 - \kappa)\bar{r} + \sigma_r \xi(t + 1), \qquad 0 < \kappa < 1 \qquad (4) $$

where $\{\nu(t)\}$ and $\{\xi(t)\}$ are serially independent standard normals with $\beta_{zr} \equiv \sigma_r \sigma_z \operatorname{cov}(\nu(t), \xi(t))$. The price at $t$ of a pure discount bond maturing at $s > t$ is:

$$ B[s - t, r(t)] = \exp\left[-\alpha_1(s - t) r(t) - \psi(s - t)\right] \qquad (5) $$

where $\alpha_1(n)$ and $\psi(n)$ are given recursively in Appendix B, eqs. (B1) and (B3).

### 2.3 Project Systematic Risk
The systematic risk ("beta") of project $j$ is:

$$ \beta_j \equiv \sigma_j \sigma_z \operatorname{cov}(\epsilon_j(t), \nu(t)) \qquad (6) $$

For any gross return $R_{t+1}$ and pricing kernel $m_{t+1} = z(t + 1)/z(t)$:

$$ E_t(R_{t+1}) = e^{r(t)}\left[1 - \operatorname{cov}_t(m_{t+1}, R_{t+1})\right] \qquad (7) $$

For a one-period claim paying $C_j(t + 1)$ at $t + 1$:

$$ E_t\left\{\frac{z(t + 1)}{z(t)} C_j(t + 1)\right\} = I\exp\left\{\bar{C} - \beta_j - r(t)\right\} \qquad (8) $$

$$ \operatorname{cov}_t(m_{t+1}, R_{t+1}) = \frac{I e^{\bar{C} - r(t)}(e^{-\beta_j} - 1)}{I e^{\bar{C} - \beta_j - r(t)}} = 1 - e^{\beta_j} \qquad (9) $$

$$ E_t[R_{t+1}] = \frac{I e^{\bar{C}}}{I e^{\bar{C} - \beta_j - r(t)}} = e^{r(t) + \beta_j} \qquad (10) $$

Each $\beta_j$ is drawn i.i.d. from $F_\beta$ with $E[\exp(-\beta_j)] < \infty$.

---

## 3. Valuation of Assets in Place, Growth Options & Firm Value (Section II)

### 3.1 Firm Value Decomposition
Project value $V_j(t)$, growth-option value $V^*(t)$, and total firm value $P(t)$:

$$ V_j(t) = E_t\left\{\sum_{s=t+1}^{\infty} \frac{z(s)}{z(t)} C_j(s) \chi_j(s)\right\} \qquad (11) $$

$$ V^*(t) = E_t\left[\sum_{s=t+1}^{\infty} \frac{z(s)}{z(t)} \max[V_s(s) - I, 0]\right] \qquad (12) $$

$$ P(t) = \sum_{j=0}^{t} V_j(t) \chi_j(t) + V^*(t) \qquad (13) $$

### 3.2 Assets in Place
By Proposition A.1, an alive project $j \le t$ has value:

$$ V_j(t) = I\exp[\bar{C} - \beta_j] D[r(t)] \qquad (14) $$

$$ D[r(t)] = \sum_{s=t+1}^{\infty} \pi^{s-t} B[s - t, r(t)] = \sum_{k=1}^{\infty} \pi^k B[k, r(t)] \qquad (15) $$

Book value $b(t)$, number of active projects $n(t)$, total value of assets in place, and average systematic risk $\beta(t)$:

$$ b(t) \equiv I \sum_{j=0}^{t} \chi_j(t) \equiv I n(t) \qquad (16) $$

$$ \sum_{j=0}^{t} V_j(t)\chi_j(t) = b(t) e^{\bar{C} - \beta(t)} D[r(t)] \qquad (17) $$

$$ \beta(t) \equiv -\ln\left[\sum_{j=0}^{t} \frac{\chi_j(t)}{n(t)} e^{-\beta_j}\right] \qquad (18) $$

### 3.3 Growth Options via Jamshidian Decomposition
A project arriving at date $s$ has NPV:

$$ V_s(s) - I = I\left(\exp[\bar{C} - \beta_s] D[r(s)] - 1\right) \qquad (20) $$

For a given $\beta_s$, define the critical short rate $r_{\beta_s}^*$ implicitly as the unique root of:

$$ \exp[\bar{C} - \beta_s] \sum_{k=1}^{\infty} \pi^k B[k, r_{\beta_s}^*] = 1 \qquad (21) $$

Because $B[k, r(s)]$ is strictly decreasing in $r(s)$ for all $k \ge 1$, the project is accepted iff $r(s) \le r_{\beta_s}^*$ (equivalently $\beta_s \le \bar{C} + \ln D[r(s)]$), and Jamshidian's (1989) decomposition yields:

$$ E_t\left\{\frac{z(s)}{z(t)} \max[V_s(s) - I, 0] \mid \beta_s\right\} = I\exp[\bar{C} - \beta_s] \sum_{k=1}^{\infty} \pi^k J[r(t), s - t, k, r_{\beta_s}^*] \qquad (26\text{, corrected}) $$

where the European call option on a pure discount bond is (Lemma B.5):

$$ J[r(t), s - t, k, r_{\beta_s}^*] \equiv E_t\left\{\frac{z(s)}{z(t)} \max\left[B[k, r(s)] - B[k, r_{\beta_s}^*], 0\right] \mid \beta_s\right\} \qquad (27) $$

$$ J[r(t), s - t, k, r_{\beta_s}^*] = B[s - t + k, r(t)] N(d_1) - B[k, r_{\beta_s}^*] B[s - t, r(t)] N(d_2) \qquad (28) $$

$$ d_1 = \frac{\ln B[s - t + k, r(t)] - \ln B[s - t, r(t)] - \ln B[k, r_{\beta_s}^*] + \frac{1}{2}\alpha_1^2(k)\sigma_2^2(s - t)}{\alpha_1(k)\sigma_2(s - t)} \qquad (29) $$

$$ d_2 = d_1 - \alpha_1(k)\sigma_2(s - t) \qquad (30) $$

Integrating over $\beta_s$ and summing over $s > t$:

$$ V^*(t) = I e^{\bar{C}} \sum_{s=t+1}^{\infty} \sum_{k=1}^{\infty} \pi^k \int_{\mathcal{B}} J[r(t), s - t, k, r_{\beta_s}^*] e^{-\beta_s}\,dF_\beta(\beta_s) \equiv I e^{\bar{C}} J^*[r(t)] \qquad (31) $$

Total firm value is:

$$ P(t) = b(t) e^{\bar{C} - \beta(t)} D[r(t)] + I e^{\bar{C}} J^*[r(t)] \qquad (32) $$

---

## 4. Conditional Expected Returns (Section III)

Define the one-step-ahead conditional expectations:

$$ D_e[r(t)] \equiv E_t\{D[r(t + 1)]\} = \sum_{k=1}^{\infty} \pi^k \exp\left[-\alpha_1(k)[\kappa r(t) + (1 - \kappa)\bar{r}] - \psi(k) + \frac{1}{2}\alpha_1^2(k)\sigma_r^2\right] \qquad (33, \text{A20}) $$

$$ I e^{\bar{C}} J_e^*[r(t)] \equiv E_t\left[V^*(t + 1) + \max[V_{t+1}(t + 1) - I, 0]\right] \qquad (34, \text{A21}, \text{A23}) $$

$$ J_e^*[r(t)] \equiv \sum_{s=t+1}^{\infty} \sum_{k=1}^{\infty} \pi^k \int_{\mathcal{B}} J_e[r(t), s - t, k, r_{\beta_s}^*] e^{-\beta_s}\,dF_\beta(\beta_s) \qquad (35) $$

where for $n = s - t \ge 1$ (Proposition A.3 / Lemma B.10 with constant $I$):

$$ J_e[r(t), n, k, r_{\beta_s}^*] = e^{r(t)} \left(B[n + k, r(t)] \exp\left[-\frac{\beta_{zr}}{1 - \kappa}(1 - \kappa^{n+k-1})\right] N(d_1^*) - B[k, r_{\beta_s}^*] B[n, r(t)] \exp\left[-\frac{\beta_{zr}}{1 - \kappa}(1 - \kappa^{n-1})\right] N(d_2^*)\right) \qquad (37) $$

$$ d_1^* = d_1 - \frac{\beta_{zr}\kappa^{n-1}}{\sigma_2(n)} \qquad (38) $$

$$ d_2^* = d_1^* - \alpha_1(k)\sigma_2(n) \qquad (39) $$

### 4.1 Expected Return in State Variables & Limiting Cases
By Proposition A.4:

$$ E_t[1 + R_{t+1}] = \frac{\pi n(t)\left[D_e[r(t)] e^{-\beta(t)} + 1\right] + J_e^*[r(t)]}{n(t) D[r(t)] e^{-\beta(t)} + J^*[r(t)]} \qquad (40) $$

Pure growth firm ($n(t) = 0$) and mature firm ($n(t) \to \infty$):

$$ E_t[1 + R_{t+1}]\big|_{n(t)=0} = \frac{J_e^*[r(t)]}{J^*[r(t)]} \qquad (41) $$

$$ \lim_{n(t) \to \infty} E_t[1 + R_{t+1}] = \frac{\pi\left[e^{\beta(t)} + D_e(r(t))\right]}{D(r(t))} \qquad (42) $$

### 4.2 Expected Return in Observables ($b/P$ and $1/P$)
Solving (32) for $e^{\bar{C} - \beta(t)} b(t)$:

$$ e^{\bar{C} - \beta(t)} b(t) = \frac{P(t) - I e^{\bar{C}} J^*[r(t)]}{D[r(t)]} \qquad (43) $$

Substituting (43) into (40) eliminates $\beta(t)$:

$$ E_t[1 + R_{t+1}] = \frac{\pi D_e(r(t))}{D(r(t))} + \pi e^{\bar{C}}\left[\frac{b(t)}{P(t)}\right] + I e^{\bar{C}}\left[J_e^*[r(t)] - J^*[r(t)]\frac{\pi D_e(r(t))}{D(r(t))}\right]\left[\frac{1}{P(t)}\right] \qquad (44) $$

In the **constant interest rate** special case ($r(t) \equiv r$):

$$ E_t[1 + R_{t+1}] = \pi + \pi e^{\bar{C}}\frac{b(t)}{P(t)} + K\left[\frac{1 - \pi e^{-r}}{1 - e^{-r}}\right]\frac{1}{P(t)} \qquad (45) $$

with $K \equiv I E_t\left\{\max\left[e^{\bar{C} - \beta_s} \frac{\pi e^{-r}}{1 - \pi e^{-r}} - 1, 0\right]\right\}$ (see errata note below).

---

## 5. Calibration Equations & Parameterization (Section IV & Table I)

### 5.1 Vasicek Term Structure Moments
Standard deviation of the continuously compounded yield on a $T$-period discount bond:

$$ \operatorname{std}(y_T) = \frac{1 - \kappa^T}{(1 - \kappa)T} \frac{\sigma_r}{\sqrt{1 - \kappa^2}} \qquad (46) $$

Limiting long-maturity yield (limiting forward rate):

$$ r_\infty \equiv \bar{r} + \frac{\sigma_r^2}{2}\left[\left(\frac{\beta_{zr}}{\sigma_r^2}\right)^2 - \left(\frac{\beta_{zr}}{\sigma_r^2} + \frac{1}{1 - \kappa}\right)^2\right] \qquad (47) $$

### 5.2 Project Beta & Volatility Distributions
Each arriving project draws $\beta_j$ from a translated exponential distribution on $(-\infty, \beta^*]$ with $\bar{\beta} < \beta^*$:

$$ f(\beta) = \frac{\exp\left(\frac{\beta - \beta^*}{\beta^* - \bar{\beta}}\right)}{\beta^* - \bar{\beta}}, \qquad F_\beta(x) = \exp\left(\frac{x - \beta^*}{\beta^* - \bar{\beta}}\right) \quad (x \le \beta^*) \qquad (48) $$

Setting $\lambda \equiv \beta^* - \bar{\beta} > 0$, we have $E[\beta] = \bar{\beta}$, $\operatorname{Var}(\beta) = \lambda^2$, and $E[e^{-\beta}] = \frac{e^{-\beta^*}}{1 - \lambda} < \infty$ iff $\lambda < 1$. From the two Table I acceptance probabilities ($p_1 = \Pr(\chi_t(t)=1 \mid r=\bar{r}) = 0.05$ and $p_0 = \Pr(\chi_t(t)=1 \mid r=0) = 0.10$), since acceptance holds iff $\beta \le \beta_{\max}(r) \equiv \bar{C} + \ln D[r]$:

$$ \lambda = \beta^* - \bar{\beta} = \frac{\ln D[0] - \ln D[\bar{r}]}{\ln(p_0 / p_1)}, \qquad \beta^* = \bar{C} + \ln D[\bar{r}] - \lambda \ln p_1, \qquad \bar{\beta} = \beta^* - \lambda $$

Conditional on $\beta_j$, the project cash-flow shock volatility $\sigma_j$ is drawn uniformly on:

$$ \sigma_j \mid \beta_j \sim \text{Uniform}\left[\frac{|\beta_j|}{\sigma_z},\ \frac{|\beta_j|}{\sigma_z} + \sigma\right], \qquad \sigma = 0.3|\bar{C}| $$

so that the correlation $\rho_{\epsilon_j, \nu} = \beta_j / (\sigma_j \sigma_z) \in [-1, 1]$ is always well-defined.

### 5.3 Table I Parameter Values (Monthly Frequency)

| Interest Rate Process | Value | Firm's Technology | Value |
| :--- | :---: | :--- | :---: |
| $\bar{r}$ | $0.006236$ ($= 0.07483/12$) | $I$ | $1.0$ |
| $\kappa$ | $0.95$ | $\bar{C}$ | $-3.7$ |
| $\sigma_r$ | $0.002$ | $\sigma$ | $0.3|\bar{C}| = 1.11$ |
| $\beta_{zr}$ | $-0.00014$ | $\pi$ | $0.99$ |
| $\sigma_z$ | $0.4$ | $\Pr(\chi_t(t)=1 \mid r(t)=\bar{r})$ | $0.05$ |
| | | $\Pr(\chi_t(t)=1 \mid r(t)=0)$ | $0.10$ |

---

## 6. Appendices A & B: Generalizations & Vasicek Recursions

### 6.1 Vasicek Recursions (Appendix B, eqs. B1–B3)
With boundary conditions $\alpha_2(0) = 1$ and $\alpha_1(0) = \phi_1(0) = \phi_2(0) = \sigma_1^2(0) = \sigma_2^2(0) = \sigma_{12}(0) = 0$, for $n \ge 0$:

$$ \alpha_1(n + 1) = \alpha_1(n) + \alpha_2(n), \qquad \alpha_2(n + 1) = \kappa \alpha_2(n) \qquad (\text{B1a}) $$

$$ \phi_1(n + 1) = \phi_1(n) + \phi_2(n) + \frac{1}{2}\sigma_z^2, \qquad \phi_2(n + 1) = \kappa \phi_2(n) + (1 - \kappa)\bar{r} \qquad (\text{B1b}) $$

$$ \sigma_1^2(n + 1) = \sigma_1^2(n) + \sigma_2^2(n) + 2\sigma_{12}(n) + \sigma_z^2, \qquad \sigma_2^2(n + 1) = \kappa^2 \sigma_2^2(n) + \sigma_r^2, \qquad \sigma_{12}(n + 1) = \kappa \sigma_{12}(n) + \kappa \sigma_2^2(n) + \beta_{zr} \qquad (\text{B1c}) $$

$$ \psi(n) \equiv \phi_1(n) - \frac{1}{2}\sigma_1^2(n) \qquad (\text{B3}) $$

*(Note: $\frac{1}{2}\sigma_z^2$ cancels out of $\psi(n)$, so bond prices, $D[r]$, $J^*[r]$, and $J_e^*[r]$ depend on $\beta_{zr}$ and not on $\sigma_z$.)*

### 6.2 Stochastic Investment Scale $I(t)$ (Appendix A & Lemmas B.6–B.10)
When $I(t + 1) = I(t)\exp[\mu_I - \frac{1}{2}\sigma_I^2 + \sigma_I \zeta(t + 1)]$ (A1) with $\beta_{zi} \equiv \sigma_z \sigma_I \operatorname{cov}(\zeta, \nu)$, $\beta_{ri} \equiv \sigma_r \sigma_I \operatorname{cov}(\zeta, \xi)$, convergence of $V^*(t)$ requires:

$$ r_\infty > \mu_I - \beta_{zi} - \frac{\beta_{ri}}{1 - \kappa}, \qquad \sigma_\infty > 0 \qquad (\text{A2}) $$

The generalized bond-option pricing and expectation functions (Propositions A.2–A.3; Lemmas B.8 & B.10) are:

$$ G_1(n, k) = \exp\left[-\beta_{zi} n - \frac{\beta_{ri}}{1 - \kappa} n + \frac{\beta_{ri}}{(1 - \kappa)^2} \kappa^k(1 - \kappa^n)\right], \qquad G_2(n) = \exp\left[-\beta_{zi} n - \frac{\beta_{ri}}{1 - \kappa} n + \frac{\beta_{ri}}{(1 - \kappa)^2}(1 - \kappa^n)\right] \qquad (\text{B31–B32}) $$

$$ \hat{d}_1(n, k) = d_1(n, k) - \frac{\beta_{ri}(1 - \kappa^n)}{(1 - \kappa)\sigma_2(n)}, \qquad \hat{d}_2(n, k) = \hat{d}_1(n, k) - \alpha_1(k)\sigma_2(n) \qquad (\text{B33–B34}) $$

$$ H_1(n, k) = G_1(n, k)\exp\left[\beta_{zi} - \frac{\beta_{zr}}{1 - \kappa}(1 - \kappa^{n+k-1})\right], \qquad H_2(n) = G_2(n)\exp\left[\beta_{zi} - \frac{\beta_{zr}}{1 - \kappa}(1 - \kappa^{n-1})\right] \qquad (\text{B47–B48}) $$

$$ d_1^*(n, k) = \hat{d}_1(n, k) - \frac{\beta_{zr}\kappa^{n-1}}{\sigma_2(n)}, \qquad d_2^*(n, k) = d_1^*(n, k) - \alpha_1(k)\sigma_2(n) \qquad (\text{B49–B50}) $$

Setting $\mu_I = \sigma_I = \beta_{zi} = \beta_{ri} = 0$ recovers the constant-$I$ formulas (28)–(30) and (37)–(39) identically.

---

## 7. Target Benchmarks & Verification Spec (for `scripts/berk_green_naik_1999.py`)

### 7.1 Analytical & Quadrature Benchmarks (Tight Deterministic Tolerances)
1. **Vasicek Recursion Identities (Lemmas B.3, B.4, B.9):**
   - Verify (B8), (B9), (B38), (B39), (B40) for $(n, k)$ pairs to `< 1e-12`.
   - Verify $B[n, r]$ is independent of $\sigma_z$ to `< 1e-12`.
   - Verify Table I derived quantities: $\rho_{zr} = \beta_{zr} / (\sigma_r \sigma_z) = -0.175$ (exact); annualized limiting spread $12(r_\infty - \bar{r}) \approx 2.4\%$ (within `0.05%`); project survival half-life $\ln(0.5)/\ln(\pi) / 12 \approx 5.75$ years ($\approx 5\frac{2}{3}$ years).
2. **Exactness of Bond-Option Formulas (Lemmas B.5, B.8, B.10 & Propositions A.2–A.3):**
   - Compare closed-form $J[r, n, k, r^*]$ (28) and $J_e[r, n, k, r^*]$ (37) — including the $n = 1$ boundary term — against high-order Gauss–Hermite numerical expectation over $(r(t+1), \dots, r(t+n))$ to `< 1e-8`.
   - Verify stochastic-$I$ formulas (B30) and (B46) reduce exactly to constant-$I$ formulas when $\mu_I = \sigma_I = \beta_{zi} = \beta_{ri} = 0$ (to `< 1e-12`) and match bivariate Gauss–Hermite integration when $\sigma_I > 0$ (to `< 1e-6`).
3. **Expected-Return Identities (Eqs. 40, 41, 42, 44, 45):**
   - Verify state-variable formula (40) equals observable-variable formula (44) to `< 1e-12` across $(n, \beta, r)$.
   - Verify $n = 0$ limit (41) and $n \to \infty$ limit (42) to `< 1e-10` / `< 1e-6`.
   - Verify constant-$r$ limit ($\sigma_r \to 0, \kappa \to 1, r = \bar{r}$) matches eq. (45) with corrected $K$ to `< 1e-6`.
4. **Appendix C Truncation & Interpolation Accuracy:**
   - Truncation $K_{\max} = 400$, $N_{\max} = 950$ (per Appendix C); $\beta_s$ integration via exact exponential change of variables $u = e^{-(1-\lambda)y} \in (0, 1]$ with Gauss–Legendre quadrature, and Simpson-accelerated double sums cross-checked against the exact $400 \times 950$ sum (`< 1e-5` rel. error).
   - Verify interpolation of $J^*[r]$ and $J_e^*[r]$ on the $r$-grid (4-point cubic Lagrange in the script, exceeding Appendix C's linear-interpolation `0.01%` target) achieves `< 0.01%` relative error on firm prices.
5. **Figure 1 (Expected-Return Error from Constant-$\beta$ Assumption at $r = 0.07/12$):**
   - Verify the qualitative and quantitative surface at $r = 0.07/12$: error (misspecified minus true annualized expected return, in %) is increasing in $\beta(t)$ at low $b/P$ (mostly growth options), reaches ~3–5% at high $\beta$ and low $b/P$, turns negative at very low $\beta$ and low $b/P$, and shrinks toward 0 as $b/P$ increases.

### 7.2 Simulation Benchmarks (Monte Carlo Tolerances)
Using the Table I parameterization and Appendix C 200-month burn-in:

1. **Table II — Aggregate Portfolio Descriptive Statistics (50 firms, long time series):**

| Variable | Paper Monthly Mean | Paper Monthly Std | Paper Monthly Ex. Kurt | Paper Annual Mean | Paper Annual Std |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Short bond return | $0.60\%$ | $0.65\%$ | $-0.01$ | $7.40\%$ | $2.37\%$ |
| Portfolio expected return | $1.25\%$ | $0.66\%$ | $-0.05$ | — | — |
| Portfolio realized return | $1.28\%$ | $4.12\%$ | $3.02$ | $16.43\%$ | $16.35\%$ |
| Predictability $R^2$ | $2.38\%$ | | | | |

   *Tolerance (for 5,000–20,000 simulated months, 50 firms):* means within `±0.15%` (monthly) / `±1.5%` (annual), stds within `±0.5%` (monthly) / `±2.0%` (annual), positive excess kurtosis on realized returns (`> 1.0`), predictability $R^2 \in [1.5\%, 3.5\%]$.

2. **Table III — Time-Series Regressions (50-firm equally weighted portfolio):**

| Dep. Variable | Intercept | $b(t)/P(t)$ | $r(t)$ | $E_{t-1}(R_t)$ | $R_t$ | $R^2$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| $E_t(R_{t+1})$ | $-0.0387$ | $0.0638$ | — | — | — | $0.6845$ |
| $E_t(R_{t+1}) - r(t)$ | $0.0011$ | $0.0067$ | — | — | — | $0.4523$ |
| $E_t(R_{t+1})$ | $-0.0044$ | $0.0147$ | $0.8601$ | — | — | $0.9992$ |
| $E_t(R_{t+1}) - r(t)$ | $-0.0044$ | $0.0147$ | $-0.1399$ | — | — | $0.9543$ |
| $E_t(R_{t+1})$ | $0.0007$ | — | — | $0.9463$ | — | $0.8956$ |
| $E_t(R_{t+1})$ | $0.0128$ | — | — | — | $-0.0228$ | $0.0206$ |
| $z(t)/z(t-1)$ | $1.084$ | — | — | — | $-3.985$ | $0.1454$ |

   *Additional Table III / text checks:* $\operatorname{corr}(r(t), b(t)/P(t)) \approx 0.72$; $\operatorname{corr}(z(t)/z(t-1), R_t) \approx -0.38$; all 7 slope signs match, $R^2$ of row 3 `> 0.99`, row 4 `> 0.90`, row 5 `> 0.85`, and slope magnitudes close to Table III.

3. **Table IV (Cross-Sectional Fama–MacBeth Regressions, Panels A–D) & Figure 6 (Contrarian/Momentum Horizon Profile):**
   - Verify signs and approximate magnitudes on a representative simulated panel (e.g., 500–1,000 firms $\times$ 400 months post-burn-in):
     - Panel A ($\beta$): positive slope (paper mean $+0.377\%$).
     - Panel B ($\log P$): negative slope (paper mean $-0.035\%$).
     - Panel C ($\log P$ and $\log[b/P]$): negative slope on $\log P$ (paper mean $-0.093\%$) and positive slope on $\log[b/P]$ (paper mean $+0.393\%$).
     - Panel D ($\beta$ and $\log P$): positive slope on $\beta$ (paper mean $+0.642\%$) and positive/small slope on $\log P$ (paper mean $+0.053\%$).
   - Verify Figure 6 qualitative horizon pattern: negative annualized long-short decile payoff at short horizons (1–3 months), turning positive at 1–5 years (peaking near 5 years), and decaying at longer horizons (10+ years).

---

## 8. Errata Identified in the Original Paper

- *Erratum 1 (p. 1563, eqs. 25–26):* The factor $\pi^k$ inside the summation $\sum_{k=1}^\infty$ is omitted in the second line of eq. (25) and in eq. (26). It is correctly restored in eq. (31), eq. (A9), eq. (A12), eq. (A22), and eq. (A23).
- *Erratum 2 (p. 1565, eq. 34):* Eq. (34) writes $J_e^*[r(t)] \equiv E_t\{J^*[r(t + 1)]\}$ as shorthand, whereas Appendix A (eqs. A21 and A23) shows that $I e^{\bar{C}} J_e^*[r(t)] = E_t[V^*(t + 1) + \max[V_{t+1}(t + 1) - I, 0]]$, which also includes the $s = t + 1$ option payoff expiring at $t + 1$.
- *Erratum 3 (p. 1569, text below eq. 45):* In the constant-interest-rate special case, the paper prints $K \equiv I E_t\{\max[e^{\bar{C} - \beta_s}[1/(e^{-r} - 1)] - 1, 0]\}$. Since $D(r) = \sum_{k=1}^\infty \pi^k e^{-rk} = \frac{\pi e^{-r}}{1 - \pi e^{-r}} = \frac{\pi}{e^r - \pi}$ (and $e^{-r} - 1 < 0$ for $r > 0$), the bracketed factor should be $\frac{\pi e^{-r}}{1 - \pi e^{-r}}$ (which equals $\frac{1}{e^r - 1}$ only if $\pi = 1$). Eq. (45) itself is exact with the corrected $K$.
- *Erratum 4 (p. 1594, Proposition A.3 text):* The text states "By setting $\beta_{zi} = \beta_{zr} = 0$ in these functions, $J_e[r(t), s - t, k, r_{\beta_s}^*]$ for the special case when $I(t)$ is constant can be obtained." Setting $I(t)$ constant sets $\beta_{zi} = \beta_{ri} = 0$, while $\beta_{zr}$ remains nonzero as in eq. (37).
- *Erratum 5 (p. 1596, below eq. B3):* References "equation (B5)" for the bond pricing formula; the bond pricing formula is in Lemma B.3 (p. 1598) and eq. (5) (p. 1559), while eq. (B5) is inside the proof of Lemma B.1.
- *Erratum 6 (p. 1604, below eq. B51):* Refers twice to "Expression (B52)" / "equation (B52)" when comparing with eq. (B35); both references mean eq. (B51).
- *Erratum 7 (p. 1574, Table II, Annual Short Bond Std):* Table II prints `2.37%` for the standard deviation of compounded annual short-bond returns. Under the calibrated Vasicek process ($\sigma_r = 0.002$, $\kappa = 0.95$), the monthly short-rate std is $\sigma_r/\sqrt{1-\kappa^2} \approx 0.64\%$, so the 12-month compounded return std with autocorrelation $\kappa^h = 0.95^h$ is $\approx 7.3\%$–$7.4\%$ (whereas $\sqrt{12}\times 0.65\% \approx 2.25\%$ would hold only if monthly rates were i.i.d.). This appears to be either a printed digit slip (`2.37%` for `7.37%`) or an i.i.d.-annualized figure.
