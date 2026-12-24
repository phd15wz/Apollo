# Schwartz & Moon (2000) — Formula Reference & Benchmark Targets

**Citation:** Eduardo S. Schwartz and Mark Moon (2000), "Rational Pricing of Internet Companies," *Financial Analysts Journal*, Vol. 56, No. 3 (May/June 2000), pp. 62–75.

---

## 1. Target Replication List (Step 3 Contract)

- **Equations to replicate:** Eqs. (1)–(20), focusing on the risk-adjusted discrete-time system Eqs. (17)–(20), cash-flow and loss carry-forward dynamics Eqs. (6)–(9), risk-neutral valuation Eq. (10) with $10\times$ EBITDA terminal value, and firm/equity volatility Eq. (16).
- **Benchmark tables & figures:**
  - **Exhibit 2 (p. 69):** All 21 base parameters for Amazon.com as of December 31, 1999.
  - **Table 4 (p. 71):** All 20 rows (5th–95th percentiles in 5-percentile steps plus Mean) at 1, 3, 5, 7, and 10 years forward (closed-form lognormal benchmark).
  - **Table 2 (p. 69):** Yearly bankruptcy probabilities for Years 1–25 (0.0% in Years 1–4, starts at 3.9% in Year 5, peaks at 9.0% in Year 6, ends by Year 18, total 27.9%).
  - **Table 3 (p. 70):** Base firm value (\$5,457M) and sensitivity of firm value, Monte Carlo standard error, and bankruptcy probability across all 15 parameter perturbations.
  - **Share valuation & volatility (pp. 70–73, Figs. 7–8):** Base share value (\$12.42/share), annualized firm/equity volatility (106%/year), and $\eta_0$ sweep through $\eta_0 = 0.06$ (182% printed volatility).
- **Verification tolerances & status criteria:**
  - **Table 4 (all 20 rows × 5 horizons, closed-form under $\mathbb{Q}$, $t = 1, \dots, Q$):** Within **1.0%** on every cell.
  - **Table 2 bankruptcy probability:** Total bankruptcy probability within **$\pm 1.5$ pp** of 27.9%; Years 1–4 $\le 0.1\%$; peak in Year 6; Years 19–25 sum $< 0.25\%$.
  - **Table 3 relative sensitivities & bankruptcy probabilities:** Relative value changes within **$\pm 1.5$ pp** for the 14 non-horizon perturbations (and explicitly audited for `T = 26`, which depends on the terminal-value multiple convention: `+4.7%` under $10\times$ quarterly EBITDA vs. `+3.4%` under $10\times$ annual EBITDA vs. `+2.99%` printed); all 15 bankruptcy probabilities within **$\pm 1.5$ pp**.
  - **Eq. (16) annualized firm & equity volatility:** Both within **$\pm 5.0$ pp** of 106%/year.
  - **Base levels (\$5,457M firm value; \$12.42/share):** Checked explicitly against the printed values ($\pm 5\%$ target) and reported in the verification scorecard as an **open discrepancy** (see Section 6 ablation audit).

---

## 2. Continuous-Time Model (pp. 62–64)

### True ($\mathbb{P}$-Measure) Dynamics

Instantaneous rate of revenues $R_t$ and expected revenue growth rate $\mu_t$:

$$ \frac{dR_t}{R_t} = \mu_t \, dt + \sigma_t \, dz_1 \qquad (1) $$

$$ d\mu_t = \kappa(\bar{\mu} - \mu_t) \, dt + \eta_t \, dz_2 \qquad (2) $$

Half-life of deviations in $\mu_t$ is $\ln(2)/\kappa$. Deterministic convergence of revenue volatility $\sigma_t$ to $\bar{\sigma}$ and growth-rate volatility $\eta_t$ to $0$:

$$ d\sigma_t = \kappa_1(\bar{\sigma} - \sigma_t) \, dt \qquad (3) $$

$$ d\eta_t = -\kappa_2 \eta_t \, dt \qquad (4) $$

Instantaneous correlation between revenue shocks and expected-growth shocks:

$$ dz_1 \, dz_2 = \rho \, dt \qquad (5) $$

### Cash Flows, Costs, Loss Carry-Forward, and Cash Balance

Net after-tax rate of cash flow $Y_t$ (with corporate tax rate $\tau_c$, paid only when loss carry-forward $L_t = 0$; interest earned on cash $r X_t$ is added to pre-tax income):

$$ Y_t = (R_t - \text{Cost}_t)(1 - \tau_c) \qquad (6) $$

$$ \text{Cost}_t = \text{COGS}_t + \text{Other expenses}_t = \alpha R_t + (F + \beta R_t) = (\alpha + \beta) R_t + F \qquad (7) $$

Loss carry-forward dynamics $L_t$:

$$ dL_t = -Y_t \, dt \quad \text{if } L_t > 0 \qquad (8\text{a}) $$

$$ dL_t = \max(-Y_t \, dt, \, 0) \quad \text{if } L_t = 0 \qquad (8\text{b}) $$

Cash balance dynamics $X_t$ (bankruptcy is triggered at the first hitting time $X_t \le 0$):

$$ dX_t = Y_t \, dt \qquad (9) $$

### Risk-Neutral Valuation & Volatility

Firm value at $t = 0$ under the equivalent martingale measure $\mathbb{Q}$ (liquidation form; in implementation, a terminal value of $10\times$ EBITDA is added at horizon $T$):

$$ V_0 = \mathbb{E}_Q\!\left(X_T e^{-rT}\right) \qquad (10) $$

Risk-adjusted ($\mathbb{Q}$-measure) dynamics with constant market prices of risk $\lambda_1$ and $\lambda_2$:

$$ \frac{dR_t}{R_t} = (\mu_t - \lambda_1 \sigma_t) \, dt + \sigma_t \, dz_1^* \qquad (11) $$

$$ d\mu_t = \left[\kappa(\bar{\mu} - \mu_t) - \lambda_2 \eta_t\right] dt + \eta_t \, dz_2^* \qquad (12) $$

$$ dz_1^* \, dz_2^* = \rho \, dt \qquad (13) $$

Firm value as a function of state variables and Itô's lemma:

$$ V \equiv V(R, \mu, L, X, t) \qquad (14) $$

$$ dV = V_R \, dR + V_\mu \, d\mu + V_L \, dL + V_X \, dX + V_t \, dt + \frac{1}{2} V_{RR} \, dR^2 + \frac{1}{2} V_{\mu\mu} \, d\mu^2 + V_{R\mu} \, dR \, d\mu \qquad (15) $$

Instantaneous variance of firm value (same formula with equity value $E$ replacing $V$ gives equity volatility):

$$ \sigma_V^2 = \frac{1}{dt}\operatorname{var}\!\left(\frac{dV}{V}\right) = \left(\frac{V_R}{V}\sigma R\right)^2 + \left(\frac{V_\mu}{V}\eta\right)^2 + 2\frac{V_R V_\mu}{V^2} R \sigma \eta \rho \qquad (16) $$

---

## 3. Discrete-Time Simulation System (p. 64)

With quarterly time increment $\Delta t = 1$ quarter ($T = 25$ years $= 100$ quarters) and correlated standard normals $(\varepsilon_1, \varepsilon_2)$ with $\operatorname{corr}(\varepsilon_1, \varepsilon_2) = \rho$:

$$ R_{t+\Delta t} = R_t \exp\!\left\{\left(\mu_t - \lambda_1 \sigma_t - \frac{\sigma_t^2}{2}\right)\Delta t + \sigma_t \sqrt{\Delta t}\,\varepsilon_1\right\} \qquad (17) $$

$$ \mu_{t+\Delta t} = e^{-\kappa \Delta t}\mu_t + \left(1 - e^{-\kappa \Delta t}\right)\left(\bar{\mu} - \frac{\lambda_2 \eta_t}{\kappa}\right) + \sqrt{\frac{1 - e^{-2\kappa \Delta t}}{2\kappa}}\,\eta_t \sqrt{\Delta t}\,\varepsilon_2 \qquad (18) $$

*Erratum note on Eq. (18): The factor $\sqrt{\Delta t}$ in the diffusion term is analytically redundant because $\frac{1 - e^{-2\kappa \Delta t}}{2\kappa}$ is already the exact variance of the Ornstein–Uhlenbeck transition over $\Delta t$. Since $\Delta t = 1$ quarter in the quarterly parameterization, $\sqrt{\Delta t} = 1$ and the typo has zero numerical impact.*

Integrating Eqs. (3)–(4) from initial values $(\sigma_0, \eta_0)$:

$$ \sigma_t = \sigma_0 e^{-\kappa_1 t} + \bar{\sigma}\left(1 - e^{-\kappa_1 t}\right) \qquad (19) $$

$$ \eta_t = \eta_0 e^{-\kappa_2 t} \qquad (20) $$

*Implementation note (verified against all 100 cells of Table 4 within 0.7%):* Evaluating $(\sigma_t, \eta_t)$ at step indices $t = 1, 2, \dots, 100$ (end-of-quarter decay) and updating $R_t$ using $\mu_{t-1}$ before updating $\mu_t$ reproduces every horizon and quantile of Table 4 under $\mathbb{Q}$.

---

## 4. Base Parameters — Exhibit 2 (Amazon.com, Dec. 31, 1999)

| Parameter | Notation | Base Value |
| :--- | :---: | :--- |
| Initial revenue | $R_0$ | \$356 million/quarter |
| Initial loss carry-forward | $L_0$ | \$559 million |
| Initial cash balance available | $X_0$ | \$906 million |
| Initial expected rate of growth in revenues | $\mu_0$ | $0.11$/quarter |
| Initial volatility of revenues | $\sigma_0$ | $0.10$/quarter |
| Initial volatility of expected growth rate | $\eta_0$ | $0.03$/quarter |
| Correlation between revenue and growth shocks | $\rho$ | $0.0$ |
| Long-term rate of growth in revenues | $\bar{\mu}$ | $0.015$/quarter ($6\%$/year) |
| Long-term volatility of revenue growth | $\bar{\sigma}$ | $0.05$/quarter ($10\%$/year) |
| Corporate tax rate | $\tau_c$ | $0.35$ |
| Risk-free interest rate | $r$ | $0.05$/year |
| Speed of adjustment for growth rate | $\kappa$ | $0.07$/quarter (half-life $\approx 10$ qtrs) |
| Speed of adjustment for revenue volatility | $\kappa_1$ | $0.07$/quarter |
| Speed of adjustment for growth-rate volatility | $\kappa_2$ | $0.07$/quarter |
| COGS as a fraction of revenues | $\alpha$ | $0.75$ |
| Fixed component of other expenses | $F$ | \$75 million/quarter |
| Variable component of other expenses | $\beta$ | $0.19$ |
| Market price of risk for revenue factor | $\lambda_1$ | $0.01$/quarter |
| Market price of risk for growth-rate factor | $\lambda_2$ | $0.0$/quarter |
| Estimation horizon | $T$ | $25$ years ($100$ quarters) |
| Discrete time increment | $\Delta t$ | $1$ quarter |

**Capital structure for share valuation (p. 72):**
- Basic shares outstanding: $339$ million.
- Convertible bond: \$1,250 million face value, $4.75\%$ coupon, matures February 2009, convertible into $16$ million shares.
- Senior discount note: \$265 million face value, matures May 2008.
- Employee stock options: $76$ million options outstanding ($60$ million with average strike below \$7.50).
- Market closing price (Dec. 31, 1999): \$76.125/share; reported base model share value: \$12.42/share; reported base equity volatility: $106\%$/year.

---

## 5. Published Benchmark Tables & Notes

### Table 2: Base Yearly Bankruptcy Probabilities (p. 69)

| Year | 1–4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19–25 | **Total** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Prob.** | 0.0% | 3.9% | 9.0% | 6.2% | 3.5% | 2.0% | 1.1% | 0.7% | 0.5% | 0.3% | 0.2% | 0.2% | 0.1% | 0.1% | 0.1% | 0.0% | **27.9%** |

### Table 3: Sensitivity of Amazon's Value (p. 70)

| Parameter | Perturbed Value | Total Value (\$M) | Printed "Std. Dev." | Bankruptcy Prob. |
| :--- | :--- | :---: | :---: | :---: |
| Base case | — | \$5,457 | 34% *(see errata)* | 27.9% |
| $\mu_0$ | $0.121$/quarter | 6,558 | 39 | 22.8 |
| $\sigma_0$ | $0.11$/quarter | 5,446 | 34 | 28.7 |
| $\eta_0$ | $0.033$/quarter | 6,256 | 44 | 29.6 |
| $\rho$ | $0.01$ | 5,483 | 34 | 28.0 |
| $\bar{\mu}$ | $0.0165$/quarter | 6,064 | 14 *(see errata)* | 26.9 |
| $\bar{\sigma}$ | $0.055$/quarter | 5,437 | 34 | 28.5 |
| $\kappa$ | $0.077$/quarter | 4,282 | 24 | 29.9 |
| $\kappa_1$ | $0.077$/quarter | 5,461 | 33 | 27.8 |
| $\kappa_2$ | $0.077$/quarter | 5,134 | 30 | 27.2 |
| $\alpha$ | $0.76$ | 4,349 | 28 | 37.1 |
| $F$ | \$82.5M/quarter | 5,253 | 34 | 35.6 |
| $\beta$ | $0.20$ | 4,349 | 28 | 37.1 |
| $\lambda_1$ | $0.011$/quarter | 5,429 | 33 | 28.1 |
| $\lambda_2$ | $0.001$/quarter | 5,423 | 33 | 28.1 |
| $T$ | $26$ years | 5,620 | 35 | 28.2 |

### Table 4: Quarterly Revenue Distributions (\$ millions, p. 71)

| Percentile | Year 1 | Year 3 | Year 5 | Year 7 | Year 10 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 5 | \$370 | \$398 | \$379 | \$366 | \$374 |
| 10 | 399 | 476 | 495 | 511 | 547 |
| 15 | 421 | 538 | 597 | 641 | 715 |
| 20 | 438 | 593 | 692 | 766 | 879 |
| 25 | 453 | 643 | 782 | 893 | 1,051 |
| 30 | 468 | 693 | 873 | 1,024 | 1,234 |
| 35 | 482 | 743 | 967 | 1,161 | 1,427 |
| 40 | 495 | 794 | 1,066 | 1,311 | 1,648 |
| 45 | 508 | 846 | 1,172 | 1,472 | 1,887 |
| 50 | 522 | 899 | 1,286 | 1,651 | 2,158 |
| 55 | 535 | 956 | 1,411 | 1,850 | 2,468 |
| 60 | 550 | 1,019 | 1,550 | 2,078 | 2,827 |
| 65 | 565 | 1,088 | 1,709 | 2,346 | 3,265 |
| 70 | 581 | 1,166 | 1,893 | 2,661 | 3,775 |
| 75 | 600 | 1,257 | 2,114 | 3,053 | 4,431 |
| 80 | 621 | 1,365 | 2,388 | 3,559 | 5,300 |
| 85 | 646 | 1,503 | 2,770 | 4,254 | 6,510 |
| 90 | 681 | 1,700 | 3,337 | 5,332 | 8,521 |
| 95 | 735 | 2,030 | 4,363 | 7,444 | 12,448 |
| **Mean** | **\$533** | **\$1,017** | **\$1,692** | **\$2,507** | **\$3,810** |

### Endnotes (p. 74)

1. Future research will introduce uncertainty into the cost function.
2. Stochastic interest rates could be incorporated into the framework.
3. For a discrete version similar to Equation 18, see Schwartz and Smith (1997).
4. Contemporaneous values of these variables to compute the correlation are hard to obtain.
5. Variable cost components play such a role in any method of analysis.
6. The initial value of revenues (and the expected rate of growth in revenues) was perturbed to obtain new values of the company and equity from which the partial derivatives in Eq. (16) were computed.
7. See Longstaff and Schwartz (1998) for details on selecting basis functions.

---

## 6. Paper Errata & Open Discrepancy Audit

1. *Eq. (18) diffusion term (p. 64):* Redundant $\sqrt{\Delta t}$ factor alongside $\sqrt{(1 - e^{-2\kappa\Delta t})/(2\kappa)}$; harmless at $\Delta t = 1$.
2. *Exhibit 2 header (p. 69):* Third column is mislabeled "Proposed Estimation Procedure" (copy-paste from Exhibit 1) instead of "Base Value".
3. *Prose factor-of-10 typos (p. 69, right column):* Text states $\eta_0$ rises from "30 percent to 33 percent" and $\kappa$ from "70 percent to 77 percent", whereas Exhibit 2 and Table 3 use $0.03 \to 0.033$ ($3\% \to 3.3\%$) and $0.07 \to 0.077$ ($7\% \to 7.7\%$).
4. *Prose typo (p. 71, top right):* Prints "countries of the world" for "states of the world".
5. *Table 3 "Standard Deviation" column (p. 70, unverified hypothesis):* The `%` symbol in `34%` appears only on the base row, and the remaining entries (`39, 44, 24, 28, ...`) scale with the firm value level (`34 / 5,457 = 0.0062`), consistent with Monte Carlo standard errors of the mean in \$ millions ($\text{SD}(V)/\sqrt{100{,}000}$), with `14` on the $\bar{\mu} = 0.0165$ row appearing anomalous. This remains an unverified interpretation because our simulated 100k-path SE is $\approx \$48\text{–}55\text{M}$ at the higher simulated level ($\approx \$7{,}780\text{M}$).
6. *Open discrepancy — Base firm value (\$5,457M) and share value (\$12.42):* Implementing Eqs. (6)–(10) and (17)–(20) with Exhibit 2 parameters reproduces all 100 cells of Table 4 within $0.7\%$, Table 2's yearly bankruptcy schedule ($27.9\%$ total in large samples), Eq. (16)'s annualized volatility ($106\%$ in large samples), and 14/15 relative value changes plus all 15 bankruptcy probabilities of Table 3. However, in large samples ($100{,}000\text{–}200{,}000$ paths):
   - Discounted cash alone, $\mathbb{E}_Q[X_T e^{-rT}]$, is $\approx \$6{,}080\text{M}$ (already above \$5,457M, so no non-negative terminal multiple can close the gap).
   - $\mathbb{E}_Q[(X_T + 10 \cdot \text{EBITDA}_{T,\text{qtr}})e^{-rT}] \approx \$7{,}780\text{M}$ (share value $\approx \$18.0$, `T = 26` change $+4.66\%$ vs. printed $+2.99\%$).
   - $\mathbb{E}_Q[(X_T + 10 \cdot 4 \cdot \text{EBITDA}_{T,\text{qtr}})e^{-rT}] \approx \$12{,}880\text{M}$ (`T = 26` change $+3.41\%$ vs. printed $+2.99\%$).
   - Text-consistent ablations tested in `scripts/schwartz_moon_2000.py` (no interest on cash, untaxed interest, start-of-quarter revenue, start-of-quarter volatilities, $\mu$ updated before $R$, and 0×/10×qtr/10×ann terminal multiples) all fail to reach \$5,457M while preserving Table 2's $27.9\%$ bankruptcy rate. The printed \$5,457M / \$12.42 levels are therefore reported as an **open discrepancy**.
