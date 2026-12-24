# Optimal Capital Structure, Endogenous Bankruptcy, and the Term Structure of Credit Spreads — Formula Reference

Structured mathematical reference aligned with the notation and equation numbering of Hayne E. Leland and Klaus Bjerre Toft (1996), *The Journal of Finance*, Vol. 51, No. 3, pp. 987–1019.

---

## 1. Finite-Maturity Bond Valuation (Section I)

Unlevered firm asset value $V$ follows a continuous diffusion with constant volatility $\sigma > 0$ and constant proportional payout rate $\delta \ge 0$:

$$ \frac{dV}{V} = [\mu(V, t) - \delta] \, dt + \sigma \, dz . $$
(1)

Let $r > 0$ be the constant default-free interest rate and $V_{B}$ be a constant bankruptcy-triggering asset value. A bond with remaining maturity $t$, continuous coupon $c(t)$, principal $p(t)$, and bankruptcy recovery fraction $\rho(t)$ of $V_{B}$ has risk-neutral value:

$$ d(V; V_{B}, t) = \int_{0}^{t} e^{-r s} c(t) [1 - F(s; V, V_{B})] \, ds + e^{-r t} p(t) [1 - F(t; V, V_{B})] + \int_{0}^{t} e^{-r s} \rho(t) V_{B} f(s; V, V_{B}) \, ds , $$
(2)

where $f(s; V, V_{B})$ and $F(s; V, V_{B})$ are the risk-neutral first-passage density and CDF from $V$ to $V_{B}$ under drift $(r - \delta)$. Integrating by parts gives:

$$ d(V; V_{B}, t) = \frac{c(t)}{r} + e^{-r t} \left[ p(t) - \frac{c(t)}{r} \right] [1 - F(t)] + \left[ \rho(t) V_{B} - \frac{c(t)}{r} \right] G(t) , $$
(3)

where $G(t) := \int_{0}^{t} e^{-r s} f(s; V, V_{B}) \, ds$, and:

$$ F(t) = N[h_{1}(t)] + \left( \frac{V}{V_{B}} \right)^{-2 a} N[h_{2}(t)] , $$
(4)

$$ G(t) = \left( \frac{V}{V_{B}} \right)^{-a + z} N[q_{1}(t)] + \left( \frac{V}{V_{B}} \right)^{-a - z} N[q_{2}(t)] , $$
(5)

with standard normal CDF $N(\cdot)$ and auxiliary parameters:

$$ a = \frac{r - \delta - \sigma^{2} / 2}{\sigma^{2}}, \qquad b = \ln \left( \frac{V}{V_{B}} \right), \qquad z = \frac{[(a \sigma^{2})^{2} + 2 r \sigma^{2}]^{1/2}}{\sigma^{2}}, \qquad x = a + z , $$

$$ h_{1}(t) = \frac{-b - a \sigma^{2} t}{\sigma \sqrt{t}}, \quad h_{2}(t) = \frac{-b + a \sigma^{2} t}{\sigma \sqrt{t}}, \quad q_{1}(t) = \frac{-b - z \sigma^{2} t}{\sigma \sqrt{t}}, \quad q_{2}(t) = \frac{-b + z \sigma^{2} t}{\sigma \sqrt{t}} . $$

As $t \to \infty$, (3) converges to Leland (1994) perpetual risky debt:

$$ d(V; V_{B}, t) \rightarrow \frac{c(\infty)}{r} \left[ 1 - \left( \frac{V}{V_{B}} \right)^{-x} \right] + \rho(\infty) V_{B} \left( \frac{V}{V_{B}} \right)^{-x} . $$
(6)

---

## 2. Stationary Debt Structure and Endogenous Bankruptcy (Section II & Appendices A–B)

The firm continuously issues new debt of maturity $T$ with principal rate $p = P / T$, coupon rate $c = C / T$, and equal-seniority recovery fraction $\rho(t) = (1 - \alpha) / T$, where $\alpha \in [0, 1]$ is the proportional bankruptcy cost. Total outstanding debt value is:

$$ D(V; V_{B}, T) = \int_{0}^{T} d(V; V_{B}, t) \, dt = \frac{C}{r} + \left( P - \frac{C}{r} \right) \left( \frac{1 - e^{-r T}}{r T} - I(T) \right) + \left( (1 - \alpha) V_{B} - \frac{C}{r} \right) J(T) , $$
(7)

where (Appendix A):

$$ I(T) = \frac{1}{T} \int_{0}^{T} e^{-r t} F(t) \, dt = \frac{1}{r T} \left( G(T) - e^{-r T} F(T) \right) , $$

$$ J(T) = \frac{1}{T} \int_{0}^{T} G(t) \, dt = \frac{1}{z \sigma \sqrt{T}} \left( -\left( \frac{V}{V_{B}} \right)^{-a + z} N[q_{1}(T)] q_{1}(T) + \left( \frac{V}{V_{B}} \right)^{-a - z} N[q_{2}(T)] q_{2}(T) \right) . $$

### 2.1 Full Tax Deductibility ($V_{T} \le V_{B}$)

Total levered firm value and equity value are:

$$ v(V; V_{B}) = V + \frac{\tau C}{r} \left[ 1 - \left( \frac{V}{V_{B}} \right)^{-x} \right] - \alpha V_{B} \left( \frac{V}{V_{B}} \right)^{-x} , $$
(8)

$$ E(V; V_{B}, T) = v(V; V_{B}) - D(V; V_{B}, T) . $$
(9)

Applying the smooth-pasting condition:

$$ \left. \frac{\partial E(V; V_{B}, T)}{\partial V} \right|_{V = V_{B}} = 0 $$
(10)

yields the closed-form constant endogenous bankruptcy trigger:

$$ V_{B} = \frac{(C / r) (A / (r T) - B) - A P / (r T) - \tau C x / r}{1 + \alpha x - (1 - \alpha) B} , $$
(11)

where, with standard normal PDF $n(\cdot)$:

$$ A = 2 a e^{-r T} N(a \sigma \sqrt{T}) - 2 z N(z \sigma \sqrt{T}) - \frac{2}{\sigma \sqrt{T}} n(z \sigma \sqrt{T}) + \frac{2 e^{-r T}}{\sigma \sqrt{T}} n(a \sigma \sqrt{T}) + (z - a) , $$

$$ B = -\left( 2 z + \frac{2}{z \sigma^{2} T} \right) N(z \sigma \sqrt{T}) - \frac{2}{\sigma \sqrt{T}} n(z \sigma \sqrt{T}) + (z - a) + \frac{1}{z \sigma^{2} T} . $$

At $V = V_{B}$, Itô's Lemma gives the smooth-pasting flow condition:

$$ \left. dE \right|_{V = V_{B}} = \left( (1 - \tau) C + \frac{P}{T} - \frac{(1 - \alpha) V_{B}}{T} - \delta V_{B} \right) dt \ge 0 . $$
(12)

As $T \to 0$, $V_{B} \to P / (1 - \alpha) > P$ for $\alpha > 0$. As $T \to \infty$, $B \to -x$, $A / (r T) \to 0$, and $V_{B} \to (1 - \tau) (C x / r) / (1 + x)$.

### 2.2 Tax-Deductibility Cutoff ($V_{T} > V_{B}$, Appendix B)

When tax shields are lost whenever $V \le V_{T}$ (in the base case, $V_{T} = C / \delta$), firm value becomes:

$$ v(V; V_{B}) = \begin{cases} V + A_{1} V + A_{2} V^{-x} - \alpha V_{B} (V / V_{B})^{-x}, & V_{B} < V \le V_{T}, \\ V + \frac{\tau C}{r} + B_{2} V^{-x} - \alpha V_{B} (V / V_{B})^{-x}, & V > V_{T}, \end{cases} $$
(B1)

with $A_{1} = \frac{\tau C}{r} \frac{x}{x + 1} \frac{1}{V_{T}}$, $A_{2} = -A_{1} V_{B}^{x + 1}$, and $B_{2} = -A_{1} \left( V_{B}^{x + 1} + \frac{1}{x} V_{T}^{x + 1} \right)$. Smooth pasting yields:

$$ V_{B} = \frac{(C / r) (A / (r T) - B) - A P / (r T)}{1 + x (\tau C / (r V_{T}) + \alpha) - (1 - \alpha) B} . $$
(13)

---

## 3. Par Issuance, Duration, and Default Probabilities (Section III)

- **Par-issuance condition at $V_{0} = 100$ (eq. 14):** Choose the smallest coupon $c = C / T$ solving

$$ \left. d(V; c, p) \right|_{V = 100} = p . $$
(14)

- **Macaulay duration of a par bond with continuous yield $R = c / p$:**

$$ \text{Dur} = \frac{1 - e^{-R T}}{R} . $$

- **Cumulative physical default probability over $(0, s]$ (eq. 15):** With physical drift $\mu$ and $\lambda = \mu - \delta - 0.5 \sigma^{2}$,

$$ \Pr(\tau_{V_{B}} \le s) = N \left( \frac{-b - \lambda s}{\sigma \sqrt{s}} \right) + e^{-2 \lambda b / \sigma^{2}} N \left( \frac{-b + \lambda s}{\sigma \sqrt{s}} \right) . $$
(15)

---

## 4. Base-Case Benchmarks (Table I, p. 998)

Base parameters: $V_{0} = 100$, $r = 7.5\%$, $\delta = 7\%$, $\sigma = 20\%$, $\alpha = 50\%$, $\tau = 35\%$, tax cutoff $V_{T} = C / \delta$, newly issued debt priced at par.

| Maturity $T$ (Yrs) | Coupon $C$ (\$) | Firm Value $v$ (\$) | $V_{B}$ (\$) | Optimal Leverage (%) | Total Debt Spread (bps) | New Debt Spread (bps) | Equity Vol (%) | Total Debt Vol (%) | New Debt Vol (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 0.5 | 1.45 | 104.10 | 27.70 | 19 | 0 | 0 | 24.6 | 0.0 | 0.0 |
| 1.0 | 1.70 | 104.85 | 28.80 | 22 | 0 | 0 | 25.5 | 0.0 | 0.0 |
| 2.0 | 2.10 | 106.00 | 30.55 | 26 | 0 | 0 | 27.2 | 0.0 | 0.0 |
| 5.0 | 3.15 | 108.25 | 35.75 | 37 | 13 | 31 | 32.3 | 0.4 | 1.5 |
| 10.0 | 3.95 | 110.45 | 36.60 | 43 | 55 | 89 | 34.6 | 1.8 | 3.9 |
| 20.0 | 4.35 | 111.95 | 35.30 | 46 | 86 | 110 | 34.9 | 3.0 | 4.7 |
| $\infty$ | 4.80 | 113.80 | 32.80 | 49 | 107 | 107 | 34.9 | 4.6 | 4.6 |

---

## 5. Comparative Statics Benchmarks (Table II, p. 1004)

Newly issued debt credit spreads (bps) and bankruptcy triggers $V_{B}$ (\$) for $T \in \{0.5, 5, 20\}$ around the base case ($V_{0} = 100, r = 7.5\%, \delta = 7\%, \sigma = 20\%, \alpha = 50\%, \tau = 35\%$).

### Panel A: Fixed $P$ and $C$, Endogenous $V_{B}$

| Parameter Case | Metric | $T = 0.5$ | $T = 5$ | $T = 20$ |
| :--- | :--- | :---: | :---: | :---: |
| Base ($\sigma = 20\%, r = 7.5\%, \alpha = 50\%$) | Credit spread (bps) | 0.00 | 31.27 | 110.10 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |
| Higher volatility ($\sigma = 25\%$) | Credit spread (bps) | 0.00 | 86.74 | 178.09 |
| | $V_{B}$ (\$) | 26.98 | 33.72 | 32.48 |
| Higher risk-free rate ($r = 10\%$) | Credit spread (bps) | 0.00 | 10.23 | 39.56 |
| | $V_{B}$ (\$) | 26.15 | 33.03 | 32.14 |
| Lower bankruptcy costs ($\alpha = 25\%$) | Credit spread (bps) | 0.00 | 11.52 | 77.54 |
| | $V_{B}$ (\$) | 20.94 | 31.83 | 33.80 |

### Panel B: Fixed $P$, $C$, and $V_{B}$ (Exogenous Bankruptcy)

| Parameter Case | Metric | $T = 0.5$ | $T = 5$ | $T = 20$ |
| :--- | :--- | :---: | :---: | :---: |
| Base ($\sigma = 20\%, r = 7.5\%, \alpha = 50\%$) | Credit spread (bps) | 0.00 | 31.27 | 110.10 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |
| Higher volatility ($\sigma = 25\%$) | Credit spread (bps) | 0.00 | 103.94 | 196.41 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |
| Higher risk-free rate ($r = 10\%$) | Credit spread (bps) | 0.00 | 16.03 | 48.93 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |
| Lower bankruptcy costs ($\alpha = 25\%$) | Credit spread (bps) | 0.00 | 18.83 | 81.90 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |

### Panel C: Re-Optimized $P$, $C$, and $V_{B}$

| Parameter Case | Metric | $T = 0.5$ | $T = 5$ | $T = 20$ |
| :--- | :--- | :---: | :---: | :---: |
| Base ($\sigma = 20\%, r = 7.5\%, \alpha = 50\%$) | Credit spread (bps) | 0.00 | 31.27 | 110.10 |
| | $V_{B}$ (\$) | 27.70 | 35.75 | 35.32 |
| Higher volatility ($\sigma = 25\%$) | Credit spread (bps) | 0.00 | 52.63 | 149.36 |
| | $V_{B}$ (\$) | 20.47 | 29.88 | 29.32 |
| Higher risk-free rate ($r = 10\%$) | Credit spread (bps) | 0.00 | 42.54 | 66.22 |
| | $V_{B}$ (\$) | 39.64 | 42.10 | 38.67 |
| Lower bankruptcy costs ($\alpha = 25\%$) | Credit spread (bps) | 0.00 | 66.86 | 109.94 |
| | $V_{B}$ (\$) | 38.27 | 43.92 | 39.63 |
