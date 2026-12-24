# Peters & Taylor (2017) — Formula Reference & Replication Target List

**Working paper audited:** Ryan H. Peters and Lucian A. Taylor, *"Intangible Capital and the Investment-$q$ Relation"*, The Wharton School, University of Pennsylvania, February 21, 2016 (SSRN 2405231).  
**Published version:** *Journal of Financial Economics*, Vol. 123, No. 2 (2017), pp. 251–272.  
**Note:** All equations, tables, and page references below correspond to the attached February 21, 2016 working-paper PDF (pp. 1–56).

---

## 1. Replication Target List (Pre-Coding Spec)

| Component | Target Equations / Tables | Key Parameters / Tolerances |
| :--- | :--- | :--- |
| Two-capital neoclassical model | Eqs. (1)–(8), Appendix A (18)–(23) | Predictions 1–5 exact analytical identities (`< 1e-10`) |
| Intangible capital PIM & SG&A screen | Eq. (11), Appendix B.1–B.2 | $\lambda = 0.30$, $\delta_{SG\&A} = 0.20$, $\delta_{R\&D} = 0.15$ (default), pre-IPO log growth $g_{R\&D} = 0.348$, $g_{SG\&A} = 0.333$, median founding-to-IPO age = 8 yrs |
| Empirical proxies | Eqs. (9)–(10), (12)–(15) | $q^{tot}, q^*, \iota^{phy}, \iota^{int}, \iota^{tot}, \iota^*, c^*, c^{tot}$ (default $\kappa = 0.30$) |
| Prediction 3 & 4 panel regressions | Eqs. (16)–(17), Tables 2–3 | Synthetic panel verifying unbiased 3rd-order cumulant slopes ($\hat{\beta}^{phy} \approx 1/\gamma^{phy}$, $\hat{\beta}^{int} \approx 1/\gamma^{int}$, $\hat{\beta}^{tot} \approx 1/\gamma^{phy} + 1/\gamma^{int}$), downward bias of standard $(\iota^*, q^*)$ regression, and $\rho^2, \tau^2$ |
| Prediction 5 steady-state mix identity | Eq. (8), Table 4 Panel A | Exact $\lim_{t\to\infty} K^{int}/K^{tot} = \gamma^{phy}/(\gamma^{phy}+\gamma^{int}) = \beta^{int}/(\beta^{int}+\beta^{phy})$ |
| Macro identity conversion | Footnote 14, Table 7 | $q^{tot} = q^* A$, $\iota^{phy} = \iota^* A$, $\iota^{tot} = \iota^{phy}/B$, $\iota^{int} = \iota^{tot} - \iota^{phy}$ |
| Compustat non-targets | Raw Tables 1–9 empirical regressions | Excluded (proprietary Compustat/BEA/Ritter panels); published Table 1–9 values are stored as reference benchmarks |

---

## 2. Theoretical Model (Section 2 & Appendix A)

Total capital stock: $K^{tot}_{it} = K^{phy}_{it} + K^{int}_{it}$.

Firm value maximization (Eq. 1):

$$ V_{it} = \max_{I^{phy}_{i,t+s}, I^{int}_{i,t+s}} \int_0^\infty E_t\left[\Pi\left(K^{tot}_{i,t+s}, \varepsilon_{i,t+s}\right) - c^{phy}_i\left(I^{phy}_{i,t+s}, K^{tot}_{i,t+s}, p^{phy}_{i,t+s}\right) - c^{int}_i\left(I^{int}_{i,t+s}, K^{tot}_{i,t+s}, p^{int}_{i,t+s}\right)\right] e^{-rs}\,ds $$
(1)

Capital accumulation (Eq. 2), with common depreciation rate $\delta$:

$$ dK^m = (I^m - \delta K^m)\,dt, \qquad m = phy,\, int $$
(2)

Quadratic adjustment-cost function (Eq. 3), with $\gamma^m_i > 0$:

$$ c^m_i(I^m, K^{tot}, p^m) = p^m I^m + K^{tot}\left[\zeta^m_i \frac{I^m}{K^{tot}} + \frac{\gamma^m_i}{2}\left(\frac{I^m}{K^{tot}}\right)^2\right], \qquad m = phy,\, int $$
(3)

State diffusion (Eq. 4), where $y_{it} = [\varepsilon_{it},\, p^{phy}_{it},\, p^{int}_{it}]^{'}$:

$$ dy_{it} = \mu(y_{it})\,dt + \Sigma(y_{it})\,dB_{it} $$
(4)

**Prediction 1 — Marginal $q$ equals average total $q$ (Eq. 5):**

$$ \frac{\partial V_{it}}{\partial K^{phy}_{it}} = \frac{\partial V_{it}}{\partial K^{int}_{it}} = \frac{\partial V_{it}}{\partial K^{tot}_{it}} = \frac{V_{it}}{K^{tot}_{it}} \equiv q^{tot}\left(\varepsilon_{it}, p^{phy}_{it}, p^{int}_{it}\right) $$
(5)

**Prediction 2 — Optimal investment rates (Eqs. 6–7):**

$$ \iota^{phy}_{it} = \frac{I^{phy}_{it}}{K^{tot}_{it}} = \frac{1}{\gamma^{phy}_i}\left(q^{tot}_{it} - \zeta^{phy}_i - p^{phy}_{it}\right) $$
(6)

$$ \iota^{int}_{it} = \frac{I^{int}_{it}}{K^{tot}_{it}} = \frac{1}{\gamma^{int}_i}\left(q^{tot}_{it} - \zeta^{int}_i - p^{int}_{it}\right) $$
(7)

**Prediction 3:** In OLS panel regressions with firm and time fixed effects (absorbing $-\zeta^m_i - p^m_{it}$), the slope on $q^{tot}$ is $1/\gamma^{phy}$ for $\iota^{phy}$, $1/\gamma^{int}$ for $\iota^{int}$, and $1/\gamma^{phy} + 1/\gamma^{int}$ for $\iota^{tot}$. Cash flow has zero slope.

**Prediction 4:** Regressing $\iota^*_{it} = I^{phy}_{it}/K^{phy}_{it}$ on $q^*_{it} = V_{it}/K^{phy}_{it}$ with firm and time fixed effects yields a downward-biased estimate of $1/\gamma^{phy}$ and lower $R^2$ (Appendix A, Eq. 21):

$$ \iota^*_{it} = \frac{I^{phy}_{it}}{K^{phy}_{it}} = \frac{1}{\gamma^{phy}}\left(q^*_{it} - \frac{K^{tot}_{it}}{K^{phy}_{it}}\left(\zeta^{phy}_i + p^{phy}_{it}\right)\right) $$
(21)

With $\omega_{it} = K^{tot}_{it}/K^{phy}_{it}$ evolving via (Eq. 22):

$$ \frac{d\omega_{it}}{\omega_{it}} = \left[\iota^{phy}_{it}(1 - \omega_{it}) + \iota^{int}_{it}\right] dt $$
(22)

**Prediction 5 — Steady-state intangible intensity (Eq. 8 & Eq. 23):** When $\zeta^{phy}_i = \zeta^{int}_i$ and $p^{phy}_{it} = p^{int}_{it}$:

$$ \bar{\omega} = \frac{\iota^{int}_{it} + \iota^{phy}_{it}}{\iota^{phy}_{it}} = \frac{\gamma^{phy} + \gamma^{int}}{\gamma^{int}} \implies \lim_{t\to\infty}\frac{K^{int}_{it}}{K^{tot}_{it}} = \frac{\gamma^{phy}}{\gamma^{phy} + \gamma^{int}} = \frac{\beta^{int}}{\beta^{int} + \beta^{phy}} $$
(8)

---

## 3. Empirical Measurement (Section 3 & Appendix B)

Total $q$ and standard $q$ (Eqs. 9–10):

$$ q^{tot}_{it} = \frac{V_{it}}{K^{phy}_{it} + K^{int}_{it}}, \qquad q^*_{it} = \frac{V_{it}}{K^{phy}_{it}} $$
(9–10)

- Market value of capital: $V = \text{prcc\_f} \times \text{csho} + \text{dltt} + \text{dlc} - \text{act}$.
- Physical capital replacement cost: $K^{phy} = \text{ppegt}$ (gross PP&E).
- Intangible capital replacement cost: $K^{int} = K^{int,ext} + G^{R\&D} + G^{SG\&A}$, where $K^{int,ext} = \text{intan}$ (0 if missing; goodwill included in main specification).

Perpetual-inventory method (Eq. 11):

$$ G_{it} = (1 - \delta_{R\&D}) G_{i,t-1} + R\&D_{it} $$
(11)

- Default BEA depreciation rate: $\delta_{R\&D} = 15\%$ (industry rates from Li 2012 span 10% pharma to 40% computers/peripherals).
- Organization capital: same recursion with investment flow $\lambda \times SG\&A_{it}$ ($\lambda = 0.30$) and $\delta_{SG\&A} = 20\%$.

**Appendix B.1 SG&A isolation screen:**

$$ SG\&A = \text{xsga} - \text{xrd} - \text{rdip} $$

When `xrd > xsga` and `xrd < cogs` (or `xsga` is missing), use `xsga` without adjustment (0 if missing). Missing `xsga`, `xrd`, and `rdip` are set to 0 (except interpolated when total assets are missing, used only for stock accumulation).

**Appendix B.2 Initial capital stock $G_{i0}$:**
- Pre-IPO average annual log change: `0.348` for R&D, `0.333` for SG&A.
- Founding year from Jay Ritter's dataset; if missing, $\min(\text{first Compustat year},\, \text{IPO year} - 8)$.
- Backcast spending from founding to first Compustat record at the pre-IPO rate (or age-since-IPO averages if pre-1950 IPO missing), then accumulate via Eq. (11) starting from 0.

Investment rates (Eqs. 12–13):

$$ \iota^{phy}_{it} = \frac{I^{phy}_{it}}{K^{tot}_{i,t-1}}, \qquad \iota^{int}_{it} = \frac{I^{int}_{it}}{K^{tot}_{i,t-1}}, \qquad \iota^{tot}_{it} = \iota^{phy}_{it} + \iota^{int}_{it}, \qquad \iota^*_{it} = \frac{I^{phy}_{it}}{K^{phy}_{i,t-1}} $$
(12–13)

Cash-flow rates (Eqs. 14–15), with marginal tax rate $\kappa$ (Graham 1996, else 0.30):

$$ c^*_{it} = \frac{IB_{it} + DP_{it}}{K^{phy}_{i,t-1}}, \qquad c^{tot}_{it} = \frac{IB_{it} + DP_{it} + I^{int}_{it}(1 - \kappa)}{K^{phy}_{i,t-1} + K^{int}_{i,t-1}} $$
(14–15)

Errors-in-variables model for Erickson–Jiang–Whited (2014) 3rd-order cumulant estimator (Eqs. 16–17):

$$ \iota_{it} = a_i + q_{it}\beta + z_{it}\alpha + u_{it}, \qquad p_{it} = \gamma + q_{it} + \varepsilon_{it} $$
(16–17)

---

## 4. Key Printed Errata / Draft Slips Noted (PDF Page Numbers `1–56`)

1. **Eq. (3) (PDF p. 8):** Writes `where \gamma_i > 0` without the superscript `m` ($\gamma^m_i > 0$).
2. **Section 4.1 (PDF p. 19):** Typo `Fazarri` (should be `Fazzari`, as on PDF p. 6 and in References).
3. **Section 5 (PDF p. 26):** Prose writes early period as `(1972–1995)` while Table 6 (PDF p. 53) uses `1975–1995`.
4. **Section 7.2 (PDF p. 33):** Typo `go though` (should be `go through`).
5. **Section 7.3 (PDF p. 34) & Table 9 (PDF p. 56):** `Kadyrzhanov` (missing trailing `a`; `Kadyrzhanova` elsewhere); Table 9 caption repeats `use use`.
6. **Table 6 (PDF p. 53):** Prints column labels `Early (8% intan.)` and `Late (33% intan.)` — copy-paste slips from Table 4's Q1/Q2 labels relative to Table 1's full-sample mean intangible intensity of `43%`.
7. **Section 2.2 (PDF p. 11) & PDF pp. 16–17:** Spells `Papanikoloau` instead of `Papanikolaou`.
8. **Appendix A (PDF p. 37):** Unnumbered value-function integral omits `e^{-rs}\,ds`.
9. **References (PDF pp. 41–43):** `Bloom, Sadun & Van Reenen (2010)` prints `105137` (`105–137`); `Bloom & Van Reenen (2007)` prints `13511408` (`1351–1408`); `Gilchrist & Himmelberg (1995)` prints `541572` (`541–572`); `Eisfeldt & Papanikolaou (2013)` prints volume `58` (actual *JF* 2013 volume is `68`).
