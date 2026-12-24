# Optimal Priority Structure, Capital Structure, and Investment — Formula Reference

Structured mathematical reference aligned with the notation and equation numbering of Dirk Hackbarth and David C. Mauer (2012), *The Review of Financial Studies*, Vol. 25, No. 3, pp. 747–796.

---

## 1. Model Setup and Fundamental Quadratic (Section 1.1 & Appendix 1)

Assets-in-place generate pre-tax EBIT $X_{t}$ evolving as geometric Brownian motion under the risk-neutral measure:

$$ \frac{dX_{t}}{X_{t}} = \mu \, dt + \sigma \, dW_{t}, \qquad X_{0} > 0, \quad r > \mu . $$

Exercising an irreversible growth option at cost $I_{s} > 0$ permanently scales EBIT from $X$ to $\Pi X$ ($\Pi > 1$). Corporate profits are taxed at rate $\tau$ with full loss offset; default incurs proportional bankruptcy cost $\alpha$ of asset value. Define unlevered after-tax asset multiplier $U := (1 - \tau) / (r - \mu)$.

The characteristic roots $a < 0$ and $z > 1$ solve the fundamental quadratic:

$$ \frac{1}{2} \sigma^{2} x (x - 1) + \mu x - r = 0 \implies a, z = -b \mp \sqrt{b^{2} + \frac{2 r}{\sigma^{2}}}, \qquad b := \frac{\mu - \sigma^{2} / 2}{\sigma^{2}} . $$

---

## 2. Post-Investment Valuation ($t \ge T_{s}$, Section 1.3)

After exercising the growth option, total perpetual coupon is $C = C_{0} + C_{s}$. For $X > X_{dh}$, equity value is:

$$ E_{h}(X, C) = (1 - \tau) \left[ \left( \frac{\Pi X}{r - \mu} - \frac{C}{r} \right) - \left( \frac{\Pi X_{dh}}{r - \mu} - \frac{C}{r} \right) \left( \frac{X}{X_{dh}} \right)^{a} \right] . $$
(2)

Smooth pasting $\partial E_{h} / \partial X |_{X = X_{dh}} = 0$ yields the post-investment endogenous default trigger:

$$ X_{dh} = \frac{a (r - \mu) C}{r (a - 1) \Pi} . $$
(3)

Let $L_{h}(X_{dh}) := (1 - \alpha) \Pi U X_{dh}$ be liquidation proceeds in post-investment default, and let $R_{0}(X_{dh}) + R_{s}(X_{dh}) = L_{h}(X_{dh})$ be the priority allocation to initial debt ($C_{0}$) and expansion debt ($C_{s}$). Under equal priority (*pari passu*), $R_{0} = \beta_{0} L_{h}(X_{dh})$ and $R_{s} = \beta_{s} L_{h}(X_{dh})$ with $\beta_{0} = C_{0} / C$ and $\beta_{s} = 1 - \beta_{0}$:

$$ D_{h}(X, C_{0}) = \frac{C_{0}}{r} \left[ 1 - \left( \frac{X}{X_{dh}} \right)^{a} \right] + R_{0}(X_{dh}) \left( \frac{X}{X_{dh}} \right)^{a} , $$
(4)

$$ D_{h}(X, C_{s}) = \frac{C_{s}}{r} \left[ 1 - \left( \frac{X}{X_{dh}} \right)^{a} \right] + R_{s}(X_{dh}) \left( \frac{X}{X_{dh}} \right)^{a} . $$
(5)

Summing (2), (4), and (5) gives post-investment total firm value:

$$ V_{h}(X, C) = \Pi U X + \frac{\tau C}{r} \left[ 1 - \left( \frac{X}{X_{dh}} \right)^{a} \right] - \alpha \Pi U X_{dh} \left( \frac{X}{X_{dh}} \right)^{a} . $$
(6)

---

## 3. Pre-Investment Valuation and Smooth Pasting ($t < T_{s}$, Sections 1.4–1.5 & Appendix 1)

Let $X_{dl} < X < X_{s}$ be the pre-investment default and investment thresholds. The two-sided Arrow–Debreu hitting claims for reaching $X_{dl}$ before $X_{s}$ ($\Delta(X)$) and reaching $X_{s}$ before $X_{dl}$ ($\Sigma(X)$) are:

$$ \Delta(X) = \frac{X^{z} X_{s}^{a} - X^{a} X_{s}^{z}}{X_{dl}^{z} X_{s}^{a} - X_{dl}^{a} X_{s}^{z}} , \qquad \Sigma(X) = \frac{X_{dl}^{z} X^{a} - X_{dl}^{a} X^{z}}{X_{dl}^{z} X_{s}^{a} - X_{dl}^{a} X_{s}^{z}} . $$
(A1–A2)

Pre-investment equity, initial debt, and total firm value satisfy value matching at $X_{dl}$ ($E_{l} = 0$, $D_{l} = L_{l}(X_{dl}) = (1 - \alpha) U X_{dl}$) and at $X_{s}$ ($E_{l}(X_{s}) = E_{h}(X_{s}, C) - [I_{s} - D_{h}(X_{s}, C_{s})]$, $D_{l}(X_{s}) = D_{h}(X_{s}, C_{0})$):

$$ E_{l}(X, C_{0}) = (1 - \tau) \left[ \left( \frac{X}{r - \mu} - \frac{C_{0}}{r} \right) - \left( \frac{X_{dl}}{r - \mu} - \frac{C_{0}}{r} \right) \Delta(X) \right] + (1 - \tau) \left[ \frac{(\Pi - 1) X_{s}}{r - \mu} - \frac{I_{s} - D_{h}(X_{s}, C_{s})}{1 - \tau} - \frac{C_{s}}{r} - \frac{C}{r} \left( \frac{1}{a - 1} \right) \left( \frac{X_{s}}{X_{dh}} \right)^{a} \right] \Sigma(X) , $$
(7)

$$ D_{l}(X, C_{0}) = \frac{C_{0}}{r} \left[ 1 - \Delta(X) - \left( \frac{X_{s}}{X_{dh}} \right)^{a} \Sigma(X) \right] + L_{l}(X_{dl}) \Delta(X) + R_{0}(X_{dh}) \left( \frac{X_{s}}{X_{dh}} \right)^{a} \Sigma(X) , $$
(8)

$$ V_{l}(X, C_{0}) = U X + (1 - \tau) \left( \frac{(\Pi - 1) X_{s}}{r - \mu} - \frac{I_{s}}{1 - \tau} \right) \Sigma(X) + \frac{\tau C_{0}}{r} \left[ 1 - \Delta(X) - \left( \frac{X_{s}}{X_{dh}} \right)^{a} \Sigma(X) \right] + \frac{\tau C_{s}}{r} \left[ 1 - \left( \frac{X_{s}}{X_{dh}} \right)^{a} \right] \Sigma(X) - \alpha \left[ U X_{dl} \Delta(X) + \Pi U X_{dh} \left( \frac{X_{s}}{X_{dh}} \right)^{a} \Sigma(X) \right] . $$
(9)

### Smooth-Pasting Conditions for $(X_{dl}, X_{s})$

- **Pre-investment default threshold $X_{dl}$ (eq. 11):**

$$ \left. \frac{\partial E_{l}(X, C_{0})}{\partial X} \right|_{X = X_{dl}} = 0 . $$
(11)

- **Second-best (equity-maximizing) investment threshold $X_{s}$ (eq. 10):**

$$ \left. \frac{\partial E_{l}(X, C_{0})}{\partial X} \right|_{X = X_{s}} = \left. \frac{\partial E_{h}(X, C)}{\partial X} \right|_{X = X_{s}} + \left. \frac{\partial D_{h}(X, C_{s})}{\partial X} \right|_{X = X_{s}} . $$
(10)

- **First-best (firm-value-maximizing) investment threshold $X_{s}$ (eq. 14):**

$$ \left. \frac{\partial V_{l}(X, C_{0})}{\partial X} \right|_{X = X_{s}} = \left. \frac{\partial V_{h}(X, C)}{\partial X} \right|_{X = X_{s}} . $$
(14)

### Conditional Investment Probability and Passage Time (Appendix 1)

With $\lambda := -(\mu - \sigma^{2} / 2)$:

$$ \Pi_{s}(X) = \lim_{r \downarrow 0} \Sigma(X) = \frac{X^{2 \lambda / \sigma^{2}} - X_{dl}^{2 \lambda / \sigma^{2}}}{X_{s}^{2 \lambda / \sigma^{2}} - X_{dl}^{2 \lambda / \sigma^{2}}} . $$
(A12)

$$ \bar{T}_{s} = -\lim_{r \downarrow 0} \frac{\partial \Sigma(X)}{\partial r} . $$
(A17, second term)

---

## 4. Priority Rules and Joint Optimization (Sections 1.6 & 3)

| Priority Rule | Initial Debt Recovery $R_{0}(X_{dh})$ | Expansion Debt Recovery $R_{s}(X_{dh})$ |
| :--- | :--- | :--- |
| Equal priority (*pari passu*) | $\frac{C_{0}}{C} L_{h}(X_{dh})$ | $\frac{C_{s}}{C} L_{h}(X_{dh})$ |
| Me-first for time $0$ debt | $\min[L_{h}(X_{dh}), C_{0} / r]$ | $\{L_{h}(X_{dh}) - C_{0} / r\}^{+}$ |
| Me-first for time $T_{s}$ debt | $\{L_{h}(X_{dh}) - C_{s} / r\}^{+}$ | $\min[L_{h}(X_{dh}), C_{s} / r]$ |
| Normative optimal priority ($\beta_{0}^{*} \in [0, 1]$) | $\beta_{0}^{*} L_{h}(X_{dh})$ | $(1 - \beta_{0}^{*}) L_{h}(X_{dh})$ |

Capital and priority structure solve $C_{0}^{*} = \arg\max_{C_{0}} V_{l}(X_{0}, C_{0}, C_{s}^{*}; \beta_{0})$ (eq. 16) jointly with $C_{s}^{*} = \arg\max_{C_{s}} \{E_{h}(X_{s}, C) + D_{h}(X_{s}, C_{s}) + D_{l}(X_{s}, C_{0})\}$ (first-best financing, eq. 17) or without $D_{l}(X_{s}, C_{0})$ (second-best financing), and $\{C_{0}^{*}, \beta_{0}^{*}\} = \arg\max_{C_{0}, \beta_{0}} V_{l}$ (eq. 18).

---

## 5. Base-Case Benchmarks (Tables 1 & 3)

Base parameters: $X_{0} = 20, \Pi = 2.0, I_{s} = 200, \sigma = 25\%, \mu = 1\%, r = 6\%, \tau = 15\%, \alpha = 25\%$.

### Table 1 Summary (Equal Priority, pp. 760–761)

| Panel / Regime | $C_{0}^{*}$ | $X_{dl}$ | $X_{s}$ | $C_{s}^{*}$ | $X_{dh}$ | $V_{l}$ | $MLev$ | $CSP_{0}$ (bps) | $CSP_{s}$ (bps) | $AC$ (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| A (All-equity FB) | 20.09 | 6.98 | 24.12 | NA | 4.36 | 517.50 | 0.54 | 125.44 | NA | — |
| A (All-equity SB) | 16.86 | 5.93 | 29.17 | NA | 3.66 | 515.04 | 0.46 | 118.75 | NA | 0.48 |
| D1 (Debt-equity FB/FB) | 11.43 | 4.09 | 26.51 | 25.90 | 8.10 | 527.59 | 0.30 | 134.53 | 135.48 | — |
| D2 (Debt-equity SB/FB) | 13.90 | 4.87 | 23.80 | 19.62 | 7.27 | 525.93 | 0.35 | 147.10 | 135.48 | 0.32 |
| D3 (Debt-equity SB/SB) | 4.73 | 1.83 | 24.27 | 35.31 | 8.69 | 524.40 | 0.12 | 129.48 | 167.92 | 0.61 |

### Table 3 Summary (Alternative Priority Structures, pp. 772–773)

| Priority Structure | Regime | $\beta_{0}^{*}$ / $\gamma_{0}$ | $C_{0}^{*}$ | $X_{s}$ | $C_{s}^{*}$ | $V_{l}$ | $MLev$ | $AC$ (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Equal priority | SB/FB | $\beta_{0} = 0.42$ | 13.90 | 23.80 | 19.62 | 525.93 | 0.35 | 0.32 |
| Equal priority | SB/SB | $\beta_{0} = 0.12$ | 4.73 | 24.27 | 35.31 | 524.40 | 0.12 | 0.61 |
| Me-first time $0$ | SB/FB | $\gamma_{0} = 0.65$ | 8.54 | 28.20 | 31.17 | 526.63 | 0.25 | 0.15 |
| Me-first time $0$ | SB/SB | $\gamma_{0} = 1.00$ | 13.41 | 27.76 | 16.00 | 525.17 | 0.37 | 0.43 |
| Me-first time $T_{s}$ | SB/FB | $\gamma_{0} = 0.00$ | 2.24 | 23.21 | 30.46 | 523.47 | 0.06 | 0.81 |
| Me-first time $T_{s}$ | SB/SB | $\gamma_{0} = 0.00$ | 3.52 | 23.46 | 36.04 | 522.93 | 0.08 | 0.91 |
| Optimal priority | SB/FB | $\beta_{0}^{*} = 0.59$ | 11.22 | 26.40 | 25.97 | 527.51 | 0.31 | 0.03 |
| Optimal priority | SB/SB | $\beta_{0}^{*} = 0.57$ | 12.03 | 25.61 | 22.94 | 527.34 | 0.32 | 0.07 |

### Replication Diagnostic Notes

1. **Expected time to investment ($\bar{T}_{s}$ in Table 1):** The paper's Table 1 reports the raw derivative $-\lim_{r \to 0} \partial \Sigma(X_{0}) / \partial r$ (eq. A17, second term) directly as $\bar{T}_{s}$ (matching `1.77, 3.61, 3.76, 2.24, 3.99` to 2 decimal places), rather than dividing by $\Pi_{s}(X_{0})$.
2. **Table 3 Panel B (Me-first $t=0$, SB/SB) bimodality:** Under capped me-first recovery $R_{0} = \min(L_{h}(X_{dh}), C_{0}/r)$, $V_{l}(C_{0})$ has two regimes separated near $C_{0} \approx 10.5$. The paper's reported row ($\gamma_{0} = 1.00, C_{0} = 13.41, X_{s} = 27.76, C_{s} = 16.00, V_{l} = 525.17$) is the exact optimum on the $\beta_{0} = 1.00$ branch (where initial debt remains risky post-investment). On the lower-$C_{0}$ branch ($C_{0}^{*} = 8.54, C_{s}^{*} = 31.17$), $L_{h}(X_{dh}) = 219.7 > C_{0}/r = 142.3$ makes initial debt riskless post-investment ($\gamma_{0} = 0.65$), causing SB financing to coincide with FB financing at a strictly higher firm value ($V_{l} = 526.63$).
3. **Table 3 Panel C (Me-first $t=T_{s}$, SB/SB):** Evaluating the equilibrium at the paper's reported $C_{0} = 3.52$ reproduces all reported columns ($X_{s} = 23.46, C_{s} = 36.04, V_{l} = 522.93, MLev = 0.08$) to two decimal places; however, $V_{l}(C_{0})$ is unimodal and achieves a higher unconstrained global optimum at $C_{0}^{*} = 2.00$ ($X_{s} = 23.92, C_{s} = 35.38, V_{l} = 523.43, MLev = 0.05$).
