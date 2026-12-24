# Ericsson & Reneby (2005) — Formula Reference & Replication Specification

**Citation:** Ericsson, Jan, and Joel Reneby (2005). "Estimating Structural Bond Pricing Models." *The Journal of Business*, 78(2), 707–735.

---

## 1. Core Ideas & Contribution

- **Problem:** Structural corporate bond pricing models treat equity $E(\omega_t, t; \underline{\theta})$ and debt $B(\omega_t, t; \underline{\theta})$ as contingent claims on an unobservable firm asset value $\omega_t$ with unobservable volatility $\sigma$.
- **Traditional Volatility Restriction (VR) Method (Ronn & Verma 1986; KMV):** Estimates historical equity volatility $\hat{\sigma}_E^{\text{VR}}$ assuming constant stock volatility, then solves the two-equation system matching $E(\omega_n, t_n; \sigma) = E_n^{\text{obs}}$ and $\sigma \frac{\partial E}{\partial \omega} \omega_n = \hat{\sigma}_E^{\text{VR}} E_n^{\text{obs}}$. Theoretically inconsistent (one equation is redundant if $\sigma_E$ were exact) and severely biased in practice due to the **volatility restriction effect**: when asset values rise over the estimation window, leverage and instantaneous equity volatility fall, so average historical stock volatility exceeds current stock volatility, causing VR to overestimate $\sigma$ and overpredict credit spreads (and vice versa on falling paths).
- **Transformed-Data Maximum Likelihood (ML) Method (Duan 1994, 2000):** Uses the exact one-to-one inverse equity map $\omega_i = w(E_i^{\text{obs}}, t_i; \underline{\theta}) = E^{-1}(E_i^{\text{obs}}, t_i; \underline{\theta})$ and the Jacobian term $\left|\frac{\partial E_i}{\partial \ln \omega_i}\right|^{-1}$ to form the exact log-likelihood of observed stock prices. ML disentangles time-varying leverage from business risk, is virtually unbiased and far more efficient than VR across all three models, and yields valid delta-method standard errors and confidence intervals even in 250-day samples.

---

## 2. Asset & Interest Rate Dynamics

### Short-Rate Process (Briys & de Varenne only, risk-adjusted measure)

$$ dr_t = a(\bar{r} - r_t)\,dt + \gamma\,dW_t^r $$

### Asset Value Process (Eq. 1)

$$ d\omega_t = (r_t + \lambda\sigma - \beta)\omega_t\,dt + \sigma\omega_t\,dW_t^{\omega}, \qquad \omega_0 = \underline{\omega} $$

where $\lambda$ is the market price of asset risk, $\beta$ is the cash-flow payout/revenue rate ($\beta = 0$ in BSM and BV; $\beta = 2\%$ in LT), and $\operatorname{Corr}(dW_t^r, dW_t^{\omega}) = \rho$.

### Exact Discrete-Time Simulation Dynamics (Section IV.A, p. 718)

For constant interest rate $r$ (BSM and LT):

$$ \ln \omega_{i+1} = \ln \omega_i + \left(r + \lambda\sigma - \beta - \tfrac{1}{2}\sigma^2\right)\Delta t + \sigma\sqrt{\Delta t}\,\varepsilon_i^{\omega}, \qquad i = 1, \dots, n-1 $$

*Erratum (p. 718): The printed equation writes $\ln \omega_2$ instead of $\ln \omega_i$ on the right-hand side.*

For stochastic interest rates (BV, Vasicek short rate), integrating $r_t$ and $\ln \omega_t$ over $[t_i, t_i + \Delta t]$ yields the exact joint Gaussian transition:

$$ r_{i+1} = \bar{r} + (r_i - \bar{r})e^{-a\Delta t} + \sigma_r(\Delta t)\,\varepsilon_i^r, \qquad \sigma_r(\Delta t) = \sqrt{\frac{\gamma^2}{2a}(1 - e^{-2a\Delta t})} $$

$$ \ln \omega_{i+1} = \ln \omega_i + \left(\bar{r} + \lambda\sigma - \tfrac{1}{2}\sigma^2\right)\Delta t + B(0, \Delta t)(r_i - \bar{r}) + \eta_i $$

where $\operatorname{Var}(\eta_i) = \Sigma_{\text{int}}(\Delta t) = \sigma^2 \Delta t + 2\rho\sigma\frac{\gamma}{a}\left(\Delta t - B(0, \Delta t)\right) + \frac{\gamma^2}{a^2}\left[\Delta t - \frac{1}{2a}(e^{-2a\Delta t} - 4e^{-a\Delta t} + 3)\right]$ and $\operatorname{Cov}(\eta_i, r_{i+1} - \mathbb{E}[r_{i+1} \mid r_i]) = \frac{\rho\sigma\gamma}{a}(1 - e^{-a\Delta t}) + \frac{\gamma^2}{a^2}\left[(1 - e^{-a\Delta t}) - \frac{1}{2}(1 - e^{-2a\Delta t})\right]$.

*Erratum (p. 718): The printed stochastic-rate dynamics contain three typesetting errors: (i) $r_{i+1}$ prints an extra $\gamma$ factor outside $\sqrt{\frac{\gamma^2}{2a}(1-e^{-2a\Delta t})}$; (ii) the drift term $\frac{r_i - \bar{r}}{a}(1 - e^{-a\Delta t})$ is printed twice in $\ln \omega_{i+1}$; and (iii) the $\varepsilon_i^r$ coefficient in $\ln \omega_{i+1}$ omits the exact correlation structure needed to match the Appendix conditional variance $s^2 = \Sigma(\Delta t)$ on p. 734.*

---

## 3. Structural Bond Pricing Models

### A. Black & Scholes (1973) / Merton (1974) (BSM)

Single zero-coupon bond of face value $N$ maturing at $T$, with $\beta = 0$, no taxes, and no bankruptcy costs (Eqs. 2–3):

$$ E(\omega_t, t) = \omega_t\,\Phi(d_1) - e^{-r(T-t)} N\,\Phi(d_2), \qquad B(\omega_t, t) = \omega_t - E(\omega_t, t) $$

$$ d_1 = \frac{\ln(\omega_t / N) + (r + \tfrac{1}{2}\sigma^2)(T-t)}{\sigma\sqrt{T-t}}, \qquad d_2 = d_1 - \sigma\sqrt{T-t} $$

Equity log-asset Jacobian and instantaneous equity volatility:

$$ \frac{\partial E}{\partial \ln \omega_t} = \omega_t\,\Phi(d_1), \qquad \sigma_E = \sigma\,\frac{\omega_t\,\Phi(d_1)}{E(\omega_t, t)} $$

Credit spread of the zero-coupon bond:

$$ S_{\text{BSM}}(\omega_t, t) = -\frac{1}{T-t}\ln\!\left(\frac{B(\omega_t, t)}{N}\right) - r $$

*Erratum (p. 712, Eq. 2): The printed equation writes $\varphi(\mathrm{i}_1)$ for $\Phi(d_1)$ and $e^{-t(T-t)}$ for $e^{-r(T-t)}$.*

---

### B. Briys & de Varenne (1997) (BV)

Single zero-coupon bond of face value $N$ maturing at $T$, Vasicek short rate $r_t$, and exogenous default barrier $L_t = \delta N P(t, T)$ ($0 < \delta < 1$). Bondholders recover $f_1 L_t$ upon early default and $f_2 \omega_T$ upon default at $T$ (with $f_1 = f_2 = 0.60$ in Table 1).

Risk-free Vasicek unit zero-coupon bond with remaining maturity $\tau = T - t$:

$$ P(t, T) = A(\tau)\exp\!\left(-B(\tau)\,r_t\right), \qquad B(\tau) = \frac{1 - e^{-a\tau}}{a} $$

$$ A(\tau) = \exp\!\left\{\frac{[B(\tau) - \tau]\left(a^2 \bar{r} - \tfrac{1}{2}\gamma^2\right)}{a^2} - \frac{\gamma^2 B(\tau)^2}{4a}\right\} $$

*Erratum (p. 732): The printed Appendix omits the minus sign in $B(0, T) = (1 - e^{aT})/a$ (should be $1 - e^{-aT}$) and prints $[B(0, T) + T]$ instead of $[B(0, T) - T]$ in $A(0, T)$.*

Integrated log-ratio variance (Eq. 13) for remaining maturity $\tau = T - t$:

$$ \Sigma(\tau) = 2\rho\sigma\frac{\gamma}{a}\left(\tau - \frac{1 - e^{-a\tau}}{a}\right) + \frac{\gamma^2}{a^2}\left[\tau - \frac{1}{2a}\left(e^{-2a\tau} - 4e^{-a\tau} + 3\right)\right] + \sigma^2 \tau $$

*Erratum (p. 732, Eq. 13): The printed equation writes $e^{-2a\Delta t} - 4e^{-a\Delta t} + 3$ with $\Delta t$ instead of $T$ (or $\tau$).*

Leverage ratios and normal-CDF integration limits (with Appendix notation $A_0 \equiv \omega_t$, $F \equiv N$, $\alpha \equiv \delta$):

$$ l_0 = \frac{\omega_t}{N P(t, T)}, \qquad q_0 = \frac{\omega_t}{\delta N P(t, T)} = \frac{l_0}{\delta} $$

$$ d_1 = \frac{\ln l_0 + \tfrac{1}{2}\Sigma(\tau)}{\sqrt{\Sigma(\tau)}} = d_2 + \sqrt{\Sigma(\tau)}, \qquad d_3 = \frac{\ln q_0 + \tfrac{1}{2}\Sigma(\tau)}{\sqrt{\Sigma(\tau)}} = d_4 + \sqrt{\Sigma(\tau)}, \qquad d_5 = \frac{\ln(q_0^2 / l_0) + \tfrac{1}{2}\Sigma(\tau)}{\sqrt{\Sigma(\tau)}} = d_6 + \sqrt{\Sigma(\tau)} $$

Auxiliary put functions:

$$ P_E(l_0, 1) = -l_0 \Phi(-d_1) + \Phi(-d_2), \qquad P_E\!\left(q_0, \frac{l_0}{q_0}\right) = -q_0 \Phi(-d_5) + \frac{l_0}{q_0}\Phi(-d_6) $$

Bond and equity values (Eqs. 4–5):

$$ B(\omega_t, t) = N P(t, T)\left\{1 - P_E(l_0, 1) + P_E\!\left(q_0, \frac{l_0}{q_0}\right) - (1 - f_1)l_0\left[\Phi(-d_3) + \frac{\Phi(-d_4)}{q_0}\right] - (1 - f_2)l_0\left[\Phi(d_3) - \Phi(d_1) + \frac{\Phi(d_4) - \Phi(d_6)}{q_0}\right]\right\} $$

$$ E(\omega_t, t) = \omega_t - B(\omega_t, t) $$

Credit spread of the BV zero-coupon bond (above the risk-free Vasicek yield $y_{\text{rf}}(\tau) = -\frac{1}{\tau}\ln P(t, T)$):

$$ S_{\text{BV}}(\omega_t, t) = -\frac{1}{T-t}\ln\!\left(\frac{B(\omega_t, t)}{N P(t, T)}\right) $$

*Errata (p. 713, Eq. 4 & p. 730): Eq. (4) prints $P_E(q_0, I_0/q_0)$ instead of $P_E(q_0, l_0/q_0)$. Page 730 states bondholder recovery is $(1-f_1)L$, contradicting p. 713 where bondholders receive $f_1 L_t$ and equity holders receive $(1-f_1)L_t$.*

---

### C. Leland & Toft (1996) (LT)

Stationary continuously rolled finite-maturity coupon debt of maturity $T$, total principal $N$, total coupon $C = c \cdot T$, individual bond principal $P = N/T$ and coupon $c = C/T$, corporate tax rate $\tau$, bankruptcy cost fraction $k$ (denoted $K$ in Table 1), and cash-flow payout rate $\beta$.

Auxiliary parameters (Appendix, p. 733):

$$ y = \frac{r - \beta - \tfrac{1}{2}\sigma^2}{\sigma^2}, \qquad z = \frac{\sqrt{y^2 \sigma^4 + 2r\sigma^2}}{\sigma^2}, \qquad x = y + z, \qquad b(\omega) = \ln\!\left(\frac{\omega}{L}\right) $$

*Erratum (p. 733): The printed Appendix uses $b$ both for the payout rate $\beta$ in $y = (r - b - 0.5\sigma^2)/\sigma^2$ and for $\ln(\omega/L)$ four lines below.*

Endogenous default barrier $L$ (Appendix, pp. 732–733):

$$ L = \frac{\frac{C}{r}\left(\frac{A}{rT} - B\right) - \frac{AN}{rT} - \frac{\tau C x}{r}}{1 + k x - (1 - k)B} $$

$$ A = 2y e^{-rT}\Phi(y\sigma\sqrt{T}) - 2z\Phi(z\sigma\sqrt{T}) - \frac{2}{\sigma\sqrt{T}}\phi(z\sigma\sqrt{T}) + \frac{2e^{-rT}}{\sigma\sqrt{T}}\phi(y\sigma\sqrt{T}) + (z - y) $$

$$ B = -\left(2z + \frac{2}{z\sigma^2 T}\right)\Phi(z\sigma\sqrt{T}) - \frac{2}{\sigma\sqrt{T}}\phi(z\sigma\sqrt{T}) + (z - y) + \frac{1}{z\sigma^2 T} $$

*Erratum (p. 732): The printed formula for $L$ retains Leland & Toft's original symbols $P$ (for total principal $N$) and $a$ (for bankruptcy cost fraction $k$).*

First-passage functions (Appendix, p. 733):

$$ q_1(s) = \frac{-b - z\sigma^2 s}{\sigma\sqrt{s}}, \qquad q_2(s) = \frac{-b + z\sigma^2 s}{\sigma\sqrt{s}}, \qquad h_1(s) = \frac{-b - y\sigma^2 s}{\sigma\sqrt{s}}, \qquad h_2(s) = \frac{-b + y\sigma^2 s}{\sigma\sqrt{s}} $$

$$ i(\omega, s) = \Phi(h_1(s)) + \left(\frac{\omega}{L}\right)^{-2y}\Phi(h_2(s)), \qquad j(\omega, s) = \left(\frac{\omega}{L}\right)^{-y+z}\Phi(q_1(s)) + \left(\frac{\omega}{L}\right)^{-y-z}\Phi(q_2(s)) $$

$$ I(\omega) = \frac{1}{rT}\left[j(\omega, T) - e^{-rT}i(\omega, T)\right], \qquad J(\omega) = \frac{1}{z\sigma\sqrt{T}}\left\{-\left(\frac{\omega}{L}\right)^{-y+z}\Phi(q_1(T))q_1(T) + \left(\frac{\omega}{L}\right)^{-y-z}\Phi(q_2(T))q_2(T)\right\} $$

*Errata (p. 733): (i) The printed formula for $I(\omega)$ swaps $i(\omega, T)$ and $j(\omega, T)$ (writing $i(\omega, T) - e^{-rT}j(\omega, T)$ instead of Leland & Toft's $G(T) - e^{-rT}F(T) = j(\omega, T) - e^{-rT}i(\omega, T)$); using the swapped form produces negative equity near $L$, whereas the corrected form reproduces Section V.C's exact equity volatilities ($95\%, 246\%, 439\%, 2{,}046\%$). (ii) The printed formulae for $i(\omega, s)$ and $J(\omega)$ write exponent $a$ instead of $y$.*

Firm, total debt, equity, and individual bond values (Eqs. 6–7, p. 714):

$$ F(\omega_t) = \omega_t + \frac{\tau C}{r}\left[1 - \left(\frac{\omega_t}{L}\right)^{-x}\right] - kL\left(\frac{\omega_t}{L}\right)^{-x} $$

$$ D(\omega_t) = \frac{C}{r} + \left(N - \frac{C}{r}\right)\left[\frac{1 - e^{-rT}}{rT} - I(\omega_t)\right] + \left[(1 - k)L - \frac{C}{r}\right]J(\omega_t) $$

$$ E(\omega_t) = F(\omega_t) - D(\omega_t) $$

$$ B(\omega_t, s) = \frac{c}{r} + e^{-rs}\left(P - \frac{c}{r}\right)[1 - i(\omega_t, s)] + \left[\frac{1}{T}(1 - k)L - \frac{c}{r}\right]j(\omega_t, s) $$

*Erratum (p. 714, Eq. 7): The printed bond formula omits the $1/T$ factor on $(1 - k)L$; total default recovery $(1-k)L$ is split equally across the $T$ cohorts so each bond of principal $P = N/T$ recovers $\frac{1}{T}(1-k)L$.*

The yield $y_B$ of an individual newly issued bond ($s = T$) satisfies $B(\omega_t, T) = \frac{c}{y_B}(1 - e^{-y_B T}) + P e^{-y_B T}$, and its credit spread is $S_{\text{LT}} = y_B - r$.

---

## 4. Estimation Methods

### A. Maximum Likelihood Estimation (Eqs. 8–12)

Given daily observed equity prices $\mathbf{E}^{\text{obs}} = \{E_i^{\text{obs}} : i = 1, \dots, n\}$ with step $\Delta t = 1/250$ (250 trading days per year), let $\omega_i(\sigma) = E^{-1}(E_i^{\text{obs}}, t_i; \sigma)$ be the unique implied asset value. With conditional log-asset moments $(m_i, s_i^2)$ from Appendix (p. 734), the log-likelihood is (Eq. 11):

$$ L_E(\mathbf{E}^{\text{obs}}; \boldsymbol{\theta}) = -\frac{n-1}{2}\ln(2\pi) - \sum_{i=2}^n \ln s_i - \sum_{i=2}^n \frac{(\ln \omega_i - m_i)^2}{2 s_i^2} - \sum_{i=2}^n \ln\!\left(\left.\frac{\partial E(\omega_i, t_i; \sigma)}{\partial \ln \omega_i}\right|_{\omega_i = w(E_i^{\text{obs}}, t_i; \sigma)}\right) $$

- **Profile-likelihood reduction:** Because $\lambda$ enters only through the Gaussian drift $m_i$ and not through $w(\cdot; \sigma)$ or $\frac{\partial E}{\partial \ln \omega}$, for any candidate $\sigma$ the conditional MLE $\hat{\lambda}(\sigma)$ has an exact closed form:

$$ \hat{\lambda}_{\text{const}}(\sigma) = \frac{1}{\sigma}\left[\frac{\ln \omega_n(\sigma) - \ln \omega_1(\sigma)}{(n-1)\Delta t} - r + \beta + \tfrac{1}{2}\sigma^2\right] $$

$$ \hat{\lambda}_{\text{BV}}(\sigma) = \frac{1}{\sigma}\left[\frac{1}{(n-1)\Delta t}\sum_{i=2}^n \left(\ln \omega_i(\sigma) - \ln \omega_{i-1}(\sigma) - B(0, \Delta t)(r_{i-1} - \bar{r})\right) - \bar{r} + \tfrac{1}{2}\sigma^2\right] $$

- **Delta-method asymptotic standard errors (Eq. 12):** With observed information $\hat{\mathcal{I}}(\hat{\boldsymbol{\theta}}) = -\nabla^2 L_E(\mathbf{E}^{\text{obs}}; \hat{\boldsymbol{\theta}})$ and covariance $\hat{\mathbf{V}}_{\hat{\boldsymbol{\theta}}} = \hat{\mathcal{I}}^{-1}$, for any differentiable scalar function $g(\hat{\sigma}) \in \{\hat{\sigma}, \hat{\omega}_n, \hat{B}, \hat{S}\}$ (all independent of $\lambda$),

$$ \widehat{\operatorname{SE}}(g) = \left|\frac{dg}{d\sigma}\right|\sqrt{\left(\hat{\mathbf{V}}_{\hat{\boldsymbol{\theta}}}\right)_{\sigma\sigma}} $$

*Erratum (p. 716, Eq. 12): The printed asymptotic variance writes $\Sigma_{\hat\theta}\frac{dw}{d\theta}$ and calls $\Sigma_{\hat\theta}$ a standard deviation; by the delta method, the asymptotic variance is $(\nabla g)' \mathbf{V}_{\hat\theta} (\nabla g)$ and the standard error is $|\frac{dg}{d\sigma}|\operatorname{SE}(\hat{\sigma})$.*

### B. Volatility Restriction (VR) Method (Section III.B, p. 717)

1. Estimate constant equity return volatility $\hat{\sigma}_E^{\text{VR}} = \sqrt{\frac{1}{(n-2)\Delta t}\sum_{i=2}^n (r_i^E - \bar{r}^E)^2}$, where $r_i^E = \ln(E_i^{\text{obs}} / E_{i-1}^{\text{obs}})$.
2. Solve the two-equation system for $(\hat{\omega}_n^{\text{VR}}, \hat{\sigma}^{\text{VR}})$:

$$ E(\omega_n, t_n; \sigma) = E_n^{\text{obs}}, \qquad \sigma \frac{\partial E(\omega_n, t_n; \sigma)}{\partial \omega}\omega_n = \hat{\sigma}_E^{\text{VR}} E_n^{\text{obs}} $$

---

## 5. Replication Target Specification

### Target Equations
- Asset & short-rate dynamics: Eq. (1), Section IV.A discrete dynamics, Appendix conditional moments (p. 734).
- Pricing & Jacobians: BSM Eqs. (2)–(3); BV Eqs. (4)–(5) & Eq. (13); LT Eqs. (6)–(7) & Appendix barrier $L$, $I(\omega)$, $J(\omega)$, $i(\omega, s)$, $j(\omega, s)$.
- Estimation: ML log-likelihood Eq. (11), profile $\hat{\lambda}(\sigma)$, delta-method SEs Eq. (12), and VR system (p. 717).

### Base-Case Parameters (Table 1)
- $\omega_1 = 1{,}000$, $r_1 = 5\%$, $\lambda = 0.5$, $T = 10$, $\Delta t = 1/250$, base sample size $n = 250$ days.
- Business risk: low $\sigma = 20\%$, high $\sigma = 40\%$.
- Financial risk (quasi-debt ratio $D_{\text{rf}}/\omega_1 \in \{0.75, 1.00\}$):
  - BSM & BV: $N \in \{1{,}237,\; 1{,}649\}$; BV has $f_1 = f_2 = 60\%$, $\delta = 60\%$, $\rho = -0.25$, $a = 0.2$, $\bar{r} = 6\%$, $\gamma = 2\%$.
  - LT: $N \in \{665,\; 887\}$, $\beta = 2\%$, $K = 15\%$, $\tau = 20\%$, $P = N/T$, $c = 8\% \times P$, $C = c \cdot T$.

### Benchmark Targets & Numerical Tolerances

| Check | Target Value (Paper) | Tolerance |
| :--- | :--- | :--- |
| Quasi-debt ratios ($D_{\text{rf}}/\omega_1$) for BSM & LT | $0.75,\; 1.00$ | $\pm 0.002$ |
| LT spread range across Table 1 scenarios (p. 718) | $104\text{ bps}$ (LF/LB) to $\sim 600\text{ bps}$ (HF/HB) | $\pm 1\text{ bp}$ |
| LT low-bus / high-fin barrier & $\sigma_E(\omega)$ (p. 729) | $L = 687$; $\sigma_E(1000)=95\%$, $\sigma_E(800)=246\%$, $\sigma_E(750)=439\%$, $\sigma_E(700)=2046\%$ | $\pm 1$ on $L$; $\pm 1.5\%$ rel on $\sigma_E$ |
| BV boundary, risk-free, and BSM-limit identities | $B(L_t)=f_1 L_t$, $B(\infty)=N P(t,T)$, $\lim_{\delta,\gamma\to 0} B_{\text{BV}} = B_{\text{BSM}}$ | $< 10^{-6}$ |
| Analytical vs. FD Jacobians $\partial E / \partial \ln \omega$ (BSM, BV, LT) | Exact agreement | Relative error $< 10^{-7}$ |

*Note on Section IV.A (p. 718) BV prose example: The text cites leverage $82\%$ with a $270\text{ bps}$ spread for BV HF/LB, which is incompatible with a 10-year zero-coupon bond having $D_{\text{rf}}/\omega_1 \le 1.00$ (since $B/\omega_1 = (D_{\text{rf}}/\omega_1)e^{-10 \times 0.0270} \le 76.3\%$) and likely reflects an earlier working-paper parameterization. Our BV pricing formula is instead verified directly via its exact boundary, risk-free, and BSM-limit identities.*
| Table 3 (LT low-bus / low-fin): VR effect on increasing vs. decreasing paths | ML mean spread error $\approx 0\%$; VR positive bias on increasing paths & negative bias on decreasing paths | Qualitative + directional bounds (MC) |
| Table 4 (BSM low-bus / high-fin): sample size $n \in \{90, 250, 500, 750\}$ | ML $\hat{\sigma}$ std drops monotonically ($\sim 3.3\% \to 1.9\% \to 1.2\% \to 1.0\%$); VR std fails to vanish ($\sim 3\text{--}4\%$) | Monotonic ML decrease; ML std $<$ VR std for $n \ge 250$ |
| Table 2 (Panel E overview): ML vs. VR across all 3 models | ML nearly unbiased & strictly lower std/MAE than VR on $\hat{\sigma}$, $\hat{\omega}_n$, spreads, and prices | ML std $<$ VR std across all 3 models |

*Table errata noted: Table 2 Panel E prints Asset risk ML Sk. = `1` (typo for `.1`) and Asset value VR Mean Error = `4%` (typo for `.4%`); Table 3 Full Sample Asset risk VR MAE prints `34%` (typo for `3.4%`).*
