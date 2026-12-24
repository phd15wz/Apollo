# An EBIT-Based Model of Dynamic Capital Structure — Formula Reference

Structured mathematical reference aligned with the notation and equation numbering of Robert Goldstein, Nengjiu Ju, and Hayne Leland (2001), *The Journal of Business*, Vol. 74, No. 4 (October 2001), pp. 483–512.

---

## 1. EBIT-Claim State Variable and Taxes (Section II)

The firm's pre-tax payout flow $\delta_{t}$ (EBIT claim) follows a log-normal diffusion under the risk-neutral measure $\mathbb{Q}$ with constant after-tax risk-free rate $r > 0$ and volatility $\sigma > 0$:

$$ \frac{d\delta}{\delta} = \mu \, dt + \sigma \, dz^{Q}, \qquad V(t) = \mathbb{E}_{t}^{Q} \left[ \int_{t}^{\infty} \delta_{s} e^{-r s} \, ds \right] = \frac{\delta_{t}}{r - \mu}, $$
(2)

so $V$ follows the same risk-neutral dynamics $dV / V = \mu \, dt + \sigma \, dz^{Q}$ (eq. 3) with total return $(dV + \delta \, dt) / V = r \, dt + \sigma \, dz^{Q}$ (eq. 4).

Tax rates are $\tau_{c}$ (corporate), $\tau_{d}$ (effective dividends), and $\tau_{i}$ (personal interest), with effective equity/government split:

$$ 1 - \tau_{\text{eff}} := (1 - \tau_{c})(1 - \tau_{d}) . $$

For a permanently unlevered firm (eqs. 5–6): $E = (1 - \tau_{\text{eff}}) V_{0}$ and $G = \tau_{\text{eff}} V_{0}$.

Any time-independent claim $F(V)$ with flow $P$ satisfies the ODE $\frac{1}{2}\sigma^{2} V^{2} F_{VV} + \mu V F_{V} - r F + P = 0$ (eq. 8), whose homogeneous solution is $F_{GS}(V) = A_{1} V^{-y} + A_{2} V^{-x}$ (eq. 10), where:

$$ x = \frac{1}{\sigma^{2}} \left[ \left(\mu - \frac{\sigma^{2}}{2}\right) + \sqrt{\left(\mu - \frac{\sigma^{2}}{2}\right)^{2} + 2 r \sigma^{2}} \right] > 0, \qquad y = \frac{1}{\sigma^{2}} \left[ \left(\mu - \frac{\sigma^{2}}{2}\right) - \sqrt{\left(\mu - \frac{\sigma^{2}}{2}\right)^{2} + 2 r \sigma^{2}} \right] < 0. $$

---

## 2. Static Capital Structure Model (Section II & Appendix A)

Let $p_{B}(V) = (V / V_{B})^{-x}$ (eq. 14). With proportional bankruptcy cost $\alpha \in [0, 1]$ and debt issuance cost fraction $q \in [0, 1)$:

### 2.1 Full Tax-Loss Offset (eqs. 16–40)

- **Solvency and default partitions (eqs. 16, 18, 26):**
  $$ V_{\text{solv}}(V) = V - V_{B} p_{B}(V), \qquad V_{\text{int}}(V) = \frac{C}{r} [1 - p_{B}(V)], \qquad V_{\text{def}}(V) = V_{B} p_{B}(V). $$

- **Claimant values (eqs. 19–21, 27–29):**
  $$ E(V) = (1 - \tau_{\text{eff}}) (V_{\text{solv}}(V) - V_{\text{int}}(V)), $$
  $$ D(V) = (1 - \tau_{i}) V_{\text{int}}(V) + (1 - \alpha)(1 - \tau_{\text{eff}}) V_{\text{def}}(V), $$
  $$ G(V) = \tau_{\text{eff}} (V_{\text{solv}}(V) - V_{\text{int}}(V)) + \tau_{i} V_{\text{int}}(V) + (1 - \alpha) \tau_{\text{eff}} V_{\text{def}}(V), \qquad BC(V) = \alpha V_{\text{def}}(V). $$

- **Optimal default and coupon for constant $\delta/V$ (eqs. 32–35):**
  $$ V_{B}^{*} = \lambda \frac{C^{*}}{r}, \qquad \lambda := \frac{x}{x + 1}, \qquad C^{*} = V_{0} \left( \frac{r}{\lambda} \right) \left[ \left( \frac{1}{1 + x} \right) \left( \frac{A}{A + B} \right) \right]^{1 / x}, $$
  where $A = (1 - q)(1 - \tau_{i}) - (1 - \tau_{\text{eff}})$ and $B = \lambda (1 - \tau_{\text{eff}}) [1 - (1 - q)(1 - \alpha)]$.

- **Pre-issuance equity and tax advantage to debt (eqs. 36–40):**
  $$ E(V_{0-}) = (1 - q) D[V_{0}, C^{*}, V_{B}(C^{*})] + E[V_{0}, C^{*}, V_{B}(C^{*})] = V_{0} [(1 - \tau_{\text{eff}}) + A Q], \qquad Q := \left[ \left( \frac{A}{A + B} \right) \left( \frac{1}{1 + x} \right) \right]^{1 / x}. $$
  *(Erratum note: eq. (38) in the printed paper writes $x / (1 + x)$ inside $Q$, whereas substituting eq. (35) into eq. (34) yields $1 / (1 + x)$.)*

### 2.2 Coupon-Dependent Payout and Partial Tax-Shield Loss (eqs. 42, 45–46, A5–A13)

Total payout ratio depends on coupon $C$ (eq. 42 / A1):

$$ \frac{\delta}{V} = 0.035 + 0.65 \frac{C}{V_{0}}, \qquad \mu = r - \frac{\delta}{V_{0}} . $$
(42)

Below $V_{*} = 17 C$, equity retains fraction $\varepsilon \in [0, 1]$ of the tax shield ($K := 1 - \tau_{\text{eff}}$, $H := 1 - \varepsilon \tau_{\text{eff}}$):

$$ E(V) = \begin{cases} A_{2} V^{-x} + K \left( V - \frac{C}{r} \right), & V > V_{*}, \\ B_{1} V^{-y} + B_{2} V^{-x} + \left( K V - H \frac{C}{r} \right), & V \le V_{*}, \end{cases} $$
(A5)

with:

$$ B_{1} = \frac{x (H - K) C V_{*}^{y}}{r (x - y)}, \qquad B_{2} = \left( \frac{H C}{r} - K V_{B} \right) V_{B}^{x} - B_{1} \frac{V_{B}^{x}}{V_{B}^{y}}, \qquad A_{2} = B_{2} + \frac{y B_{1} V_{*}^{x}}{x V_{*}^{y}}, $$
(A9–A11)

and $V_{B}$ solves smooth pasting $E_{V}(V_{B}) = 0$:

$$ K - \left( y B_{1} V_{B}^{-y} + x B_{2} V_{B}^{-x} \right) / V_{B} = 0 . $$
(A13)

---

## 3. Dynamic Upward Restructuring Model (Section III & Appendix A)

At $V = V_{U} = \gamma V_{0}$ ($\gamma > 1$), the firm calls outstanding debt at par and resets $(C, V_{B}, V_{U})$ upward by scale factor $\gamma$.

- **Two-barrier Arrow–Debreu hitting claims (eqs. 52–54):** With $\Sigma := V_{B}^{-y} V_{U}^{-x} - V_{U}^{-y} V_{B}^{-x}$:

$$ p_{U}(V) = \frac{-V_{B}^{-x} V^{-y} + V_{B}^{-y} V^{-x}}{\Sigma}, \qquad p_{B}(V) = \frac{V_{U}^{-x} V^{-y} - V_{U}^{-y} V^{-x}}{\Sigma}. $$
(52, 54)

- **Period-0 claims (eqs. 57–61):**
  $$ V_{\text{solv}}^{0}(V) = V - p_{U}(V) V_{U} - p_{B}(V) V_{B}, \qquad V_{\text{int}}^{0}(V) = \frac{C}{r} [1 - p_{U}(V) - p_{B}(V)], \qquad V_{\text{def}}^{0}(V) = p_{B}(V) V_{B}, $$
  $$ d^{0}(V) = (1 - \tau_{i}) V_{\text{int}}^{0}(V) + (1 - \alpha)(1 - \tau_{\text{eff}}) V_{\text{def}}^{0}(V). $$
  (61)

- **Period-0 equity claim $e^{0}(V)$ with partial tax-shield loss ($V_{B} < V_{*} < V_{U}$, eqs. A14–A22):**
  Let $c_{1} = V_{B}^{-y}, c_{2} = V_{B}^{-x}, c_{3} = V_{U}^{-y}, c_{4} = V_{U}^{-x}, c_{5} = V_{*}^{-y}, c_{6} = V_{*}^{-x}$, $\Sigma = c_{1} c_{4} - c_{2} c_{3}$:

$$ e^{0}(V) = \begin{cases} A_{1} V^{-y} + A_{2} V^{-x} + K \left( V - \frac{C}{r} \right), & V > V_{*}, \\ B_{1} V^{-y} + B_{2} V^{-x} + \left( K V - H \frac{C}{r} \right), & V < V_{*}, \end{cases} $$
(A14)

  with:
  $$ B_{1} = \frac{(H C / r - K V_{B}) c_{4}}{\Sigma} + \frac{K (V_{U} - C / r) c_{2}}{\Sigma} + \frac{(K - H) C / r \cdot c_{2} (x c_{3} / c_{5} - y c_{4} / c_{6})}{(x - y) \Sigma}, $$
  (A19)
  $$ B_{2} = \frac{H C / r - K V_{B}}{c_{2}} - B_{1} \frac{c_{1}}{c_{2}}, \qquad A_{1} = B_{1} - \frac{x (K - H) C / r}{(y - x) c_{5}}, \qquad A_{2} = B_{2} - \frac{y (K - H) C / r}{(x - y) c_{6}}. $$
  (A20–A22)

- **Dynamic debt, pre-issuance equity, and post-issuance equity (eqs. 68, 71–72):**

$$ D^{0}(V_{0}) = \frac{d^{0}(V_{0})}{1 - p_{U}(V_{0})}, \qquad E(V_{0-}) = \frac{e^{0}(V_{0}) + d^{0}(V_{0}) - q D^{0}(V_{0})}{1 - \gamma p_{U}(V_{0})}, $$
(68, 71)

$$ E(V) = \gamma p_{U}(V) E(V_{0-}) + e^{0}(V) - p_{U}(V) D^{0}(V_{0}), \qquad \left. \frac{\partial E(V)}{\partial V} \right|_{V = V_{B}} = 0. $$
(72, B4)

---

## 4. Benchmark Tables (Tables 1 and 2, pp. 498, 506)

Base parameters: $V_{0} = 100$, $\tau_{c} = 0.35$, $\tau_{i} = 0.35$, $\tau_{d} = 0.20$, $r = 0.045$, $\sigma = 0.25$, $\alpha = 0.05$, $\varepsilon = 0.5$, $q = 0.01$, $V_{*} = 17 C$, $\delta / V = 0.035 + 0.65 (C / V_{0})$.

*Metric definitions:* Coupon $= (C / V_{0}) \times 100$; $V_{B}$ level $= (V_{B} / V_{0}) \times 100$; Restructure level $= (V_{U} / V_{0}) \times 100$; Leverage $= [D_{0} / E(V_{0-})] \times 100$ *(Tables 1–2 report $D_{0} / E(V_{0-})$, whereas the printed footnotes write $D_{0}/(D_{0}+E_{0})$ without subtracting $q D_{0}$)*; Credit Spread $= \{(C / D_{0}) - [r / (1 - \tau_{i})]\} \times 10^{4}$ bps *(the paper footnote prints $\tau$ as a typo for $r$)*; Recovery Rate $= (D_{\text{def\_payoff}} / D_{0}) \times 100$; Tax Advantage $= \{[E(V_{0-}) - (1 - \tau_{\text{eff}}) V_{0}] / [(1 - \tau_{\text{eff}}) V_{0}]\} \times 100$.

### Table 1: Static Model (p. 498)

| Case | Optimal Coupon (%) | $V_{B}$ (%) | Optimal Leverage (%) | Credit Spread (bps) | Recovery Rate (%) | Tax Advantage (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Base | 2.52 | 29.4 | 49.8 | 221 | 52.9 | 6.3 |
| $\alpha = .03$ | 2.62 | 30.6 | 51.3 | 228 | 54.2 | 6.5 |
| $\alpha = .10$ | 2.29 | 26.9 | 46.3 | 207 | 49.6 | 5.7 |
| $\tau_{c} = .33$ | 2.42 | 28.1 | 47.8 | 205 | 53.2 | 5.1 |
| $\tau_{c} = .37$ | 2.60 | 30.6 | 51.6 | 237 | 52.5 | 7.5 |
| $\sigma = .23$ | 2.55 | 31.3 | 51.5 | 199 | 54.1 | 6.8 |
| $\sigma = .27$ | 2.48 | 27.7 | 48.1 | 245 | 51.6 | 5.9 |
| $r = .040$ | 2.46 | 30.2 | 52.2 | 235 | 51.6 | 6.6 |
| $r = .050$ | 2.56 | 28.65 | 47.6 | 207 | 54.0 | 6.0 |
| $\varepsilon = .3$ | 2.36 | 29.1 | 47.7 | 206 | 54.8 | 5.9 |
| $\varepsilon = .7$ | 2.80 | 30.4 | 53.5 | 250 | 50.6 | 6.9 |

### Table 2: Dynamic Upward-Restructuring Model (p. 506)

| Case | Optimal Coupon (%) | $V_{B}$ (%) | Restructure $V_{U}$ (%) | Optimal Leverage (%) | Credit Spread (bps) | Recovery Rate (%) | Tax Advantage (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Base | 1.85 | 21.78 | 169.74 | 37.14 | 193.55 | 51.43 | 8.31 |
| $\alpha = .03$ | 1.92 | 22.55 | 169.08 | 38.24 | 198.43 | 52.67 | 8.59 |
| $\alpha = .10$ | 1.70 | 20.05 | 171.30 | 34.63 | 182.72 | 48.39 | 7.69 |
| $\tau_{c} = .33$ | 1.80 | 21.07 | 176.30 | 36.07 | 180.38 | 51.97 | 6.76 |
| $\tau_{c} = .37$ | 1.89 | 22.38 | 164.48 | 38.04 | 205.87 | 50.81 | 9.97 |
| $\sigma = .23$ | 1.93 | 23.80 | 165.35 | 39.40 | 173.86 | 52.82 | 8.65 |
| $\sigma = .27$ | 1.78 | 19.95 | 174.08 | 35.04 | 214.13 | 50.07 | 8.00 |
| $r = .040$ | 1.75 | 21.59 | 170.61 | 37.84 | 202.11 | 49.75 | 8.98 |
| $r = .050$ | 1.94 | 21.78 | 168.91 | 36.28 | 183.69 | 52.92 | 7.74 |
| $\varepsilon = .3$ | 1.74 | 21.55 | 170.82 | 35.55 | 180.98 | 53.36 | 7.90 |
| $\varepsilon = .7$ | 2.06 | 22.50 | 168.19 | 39.93 | 216.01 | 49.10 | 9.01 |
