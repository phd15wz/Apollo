# Kogan & Papanikolaou (2014) — Formula Reference & Benchmark Specification

**Citation:** Kogan, Leonid, and Dimitris Papanikolaou (2014). *"Growth Opportunities, Technology Shocks, and Asset Prices."* *The Journal of Finance*, 69(2), 675–718.

---

## 1. Benchmark & Replication Target List (Workflow v1.0)

Before implementing `scripts/kogan_papanikolaou_2014.py`, this study targets the following equations, parameters, Panel B (Model) benchmark tables, and numerical tolerances:

### Target Equations
- **Assets in Place & Productivity Processes:** Eqs. `(1)`–`(4)` (project output $y_{fjt}$, CIR firm/project shocks $\varepsilon_{ft}, u_{jt}$, GBM aggregate disembodied shock $x_t$).
- **Project Arrival & IST Shocks:** Eqs. `(5)`–`(8)` (2-state Markov arrival rate $\tilde{\lambda}_{ft} \in \{\lambda_H, \lambda_L\}$, normalization $E[\tilde{\lambda}_{ft}]=1$, GBM investment-specific technology shock $z_t$).
- **SDF & Valuation:** Eqs. `(9)`–`(21)` and Appendix B `(A1)`–`(A12)` (pricing kernel $\pi_t$, closed-form project value $A(\varepsilon, u)$, optimal investment $K^*$, $VAP_{ft}$, $PVGO_{ft}$, discount rate $\rho$, constant $C$, and linear ODEs for $G_1(\varepsilon), G_2(\varepsilon)$).
- **Risk Premia & Investment Sector:** Eqs. `(22)`–`(27)` and `(A13)`–`(A15)` ($\beta_{ft}^z$, expected excess return Proposition 3, investment firm value $V_{It} = \Gamma x_t z_t^{\alpha/(1-\alpha)}$, IMC portfolio return $R_t^I - R_t^C$, and $\beta_{ft}^{imc} = \beta_{0t}^{-1}(PVGO_{ft}/V_{ft})$).
- **Empirical Proxies & GMM:** Eqs. `(28)`–`(36)` (investment-to-consumption ratio $\ln(I_t/C_t)$, weekly IMC beta regression `(32)`, cross-sectional $\lambda_f$ distribution `(33)`, investment response regression `(34)`, and linear SDF GMM `(35)`–`(36)`).

### Calibrated Parameters (Table II, p. 690)
| Parameter | Symbol | Value |
| :--- | :---: | :---: |
| Mean growth rate of disembodied technology shock | $\mu_x$ | 0.010 |
| Volatility of disembodied technology shock | $\sigma_x$ | 0.130 |
| Mean growth rate of IST shock | $\mu_z$ | 0.005 |
| Volatility of IST shock | $\sigma_z$ | 0.035 |
| Persistence of firm-specific shock | $\theta_\varepsilon$ | 0.35 |
| Volatility of firm-specific shock | $\sigma_\varepsilon$ | 0.20 |
| Persistence of project-specific shock | $\theta_u$ | 0.50 |
| Volatility of project-specific shock | $\sigma_u$ | 1.50 |
| Project depreciation / expiration rate | $\delta$ | 0.10 |
| Arrival rate parameter 1 & 2 | $\mu_\lambda, \sigma_\lambda$ | 2.00, 2.00 |
| Transition rates into high / low growth state | $\mu_H, \mu_L$ | 0.075, 0.160 |
| Project arrival rate in high-growth state | $\lambda_H$ | 2.35 |
| Risk-free rate | $r$ | 0.025 |
| Price of risk of disembodied shock | $\gamma_x$ | 0.69 |
| Price of risk of IST shock | $\gamma_z$ | $-0.35$ |
| Project-level returns-to-scale parameter | $\alpha$ | 0.85 |
| Profit margin of investment sector | $\phi$ | 0.07 |

*(Implied $\lambda_L$ from Eq. `(7)`: $1 = \lambda_L + \frac{0.075}{0.235}(2.35 - \lambda_L) \implies \lambda_L = \frac{1 - (0.075/0.235)\times 2.35}{1 - 0.075/0.235} = 0.3671875$. Paper simulation design, p. 690: weekly $dt = 1/52$, 1,000 samples $\times$ 2,500 firms $\times$ 100 years, discarding the first 50 years; Table III "IQR" denotes the 80th–20th interquintile range.)*

### Target Benchmark Tables (Model / Panel B) & Tolerances
| Target | Key Printed Model Values | Tolerance / Criterion |
| :--- | :--- | :--- |
| **Exact ODE & Closed-Form Identities** | Eqs. `(11)`, `(13)`, `(17)`–`(20)`, `(23)`, `(25)`, `(27)` | ODE residual `< 1e-8`; Proposition 3 & Eq. `(27)` exact to `< 1e-10`; $\rho > 0$ |
| **Table I Panel B** | $R^{imc}$: $\mu = -3.9\%$, $\sigma = 11.5\%$, $\alpha = -5.6\%$, $\beta^{mkt} = 0.319$; $R^{hml}$: $\mu = 2.9\%$, $\sigma = 6.1\%$, $\alpha = 3.9\%$, $\beta^{mkt} = -0.203$; $\text{corr}(R^{imc}, R^{hml}) = -0.978$ | Within Monte Carlo sampling bands (mean returns & alphas within $\pm 1.5$ pp, vols within $\pm 1.5$ pp, correlation `< -0.80`) |
| **Table III (Model)** | Market excess return `0.056` (`[0.037, 0.127]`), Market vol `0.164` (`[0.122, 0.215]`), IMC mean `-0.039` (`[-0.091, -0.012]`), IMC vol `0.115` (`[0.089, 0.157]`), Rel. mkt cap $I/C$ `0.140` (`[0.088, 0.197]`), Investment rate med `0.121` (`[0.074, 0.251]`), CF/K med `0.249` (`[0.186, 0.283]`), Tobin's $Q$ med `1.988` (`[1.268, 2.627]`), IMC beta med `0.731` (`[0.456, 1.074]`), Rel. size med `0.701` (`[0.679, 0.721]`), $\text{corr}(Q, \text{size}) = -0.369$ (`[-0.446, -0.325]`) | Simulated values inside the paper's printed `[5%, 95%]` model bands |
| **Table IV Panel B** | Deciles sorted on $\beta^{imc}$: $I/K$ rises `7.0%` → `14.0%`, Tobin's $Q$ rises `1.05` → `3.30`, $k/K$ falls `18.2%` → `1.7%`, $m/M$ falls `14.3%` → `3.9%` | Monotone sorting across deciles; Lo/Hi endpoints within $\pm 2.5$ pp ($I/K$) and $\pm 0.5$ ($Q$) |
| **Table VII Panel B** | $\beta^{imc}$ deciles: $E(R)-r_f$ falls `7.52%` → `3.97%` (`Hi−Lo = -3.55%`), $\beta^{mkt}$ rises `0.83` → `1.19` (`+0.36`), CAPM $\alpha$ falls `2.71%` → `-2.99%` (`-5.70%`) | `Hi−Lo` return and CAPM $\alpha$ within $\pm 1.5$ pp; monotone $\beta^{mkt}$ |
| **Table VIII Panel B** | `BE/ME` deciles: $E(R)-r_f$ rises `3.62%` → `7.90%` (`Hi−Lo = +4.28%`), $\beta^{mkt}$ falls `1.19` → `0.84` (`-0.34`), CAPM $\alpha$ rises `-3.35%` → `2.98%` (`+6.34%`) | `Hi−Lo` return and CAPM $\alpha$ within $\pm 1.5$ pp; decreasing $\beta^{mkt}$ |
| **Table IX & X Panel B (GMM)** | Negative price of IST risk ($\Delta z^I$: `-0.40` / `-0.43`, $\Delta ic$: `-0.65` / `-0.70`, $R^{imc}$: `-0.87` / `-0.92`); CAPM SSQE `0.30%` / `0.36%` drops to `~0.00%`–`0.01%` with IST factor | Negative estimated IST risk prices; sharp SSQE reduction vs. CAPM |
| **Table XII Panel B** | Post-formation profitability $E_t/B_{t-1}$ mean-reverts (SG/LG decline, SV/LV rise) while growth earnings $E_t/E_t^m$ outgrow value earnings | Exact qualitative pattern matching Fama–French (1995) |

---

## 2. Section II — The Model

### A.1. Assets in Place

Flow output of project $j$ owned by firm $f$ at time $t$ ($\alpha \in (0,1)$, projects expire independently at rate $\delta$):

$$y_{fjt} = \varepsilon_{ft} u_{jt} x_t K_j^{\alpha}$$
(1)

Productivity dynamics (independent standard Brownian motions $dB_{ft}, dB_{jt}, dB_{xt}$):

$$d\varepsilon_{ft} = -\theta_\varepsilon(\varepsilon_{ft} - 1)\,dt + \sigma_\varepsilon\sqrt{\varepsilon_{ft}}\,dB_{ft}$$
(2)

$$du_{jt} = -\theta_u(u_{jt} - 1)\,dt + \sigma_u\sqrt{u_{jt}}\,dB_{jt}$$
(3)

$$dx_t = \mu_x x_t\,dt + \sigma_x x_t\,dB_{xt}$$
(4)

### A.2. Investment and IST Shocks

Firm-specific Poisson project arrival rate $\lambda_{ft}$ driven by a 2-state continuous-time Markov chain $\tilde{\lambda}_{ft} \in \{\lambda_H, \lambda_L\}$ ($\lambda_H > \lambda_L$):

$$\lambda_{ft} = \lambda_f \cdot \tilde{\lambda}_{ft}$$
(5)

$$P = \begin{pmatrix} 1 - \mu_L\,dt & \mu_L\,dt \\ \mu_H\,dt & 1 - \mu_H\,dt \end{pmatrix}$$
(6)

Normalization $E[\tilde{\lambda}_{ft}] = 1$:

$$1 = \lambda_L + \frac{\mu_H}{\mu_H + \mu_L}(\lambda_H - \lambda_L)$$
(7)

Embodied investment-specific technology (IST) shock $z_t$ (investment cost for capital $K_j$ is $z_t^{-1} x_t K_j$, with $dB_{zt} \cdot dB_{xt} = 0$):

$$dz_t = \mu_z z_t\,dt + \sigma_z z_t\,dB_{zt}$$
(8)

### A.3. Valuation

Stochastic discount factor $\pi_t$:

$$\frac{d\pi_t}{\pi_t} = -r\,dt - \gamma_x\,dB_{xt} - \gamma_z\,dB_{zt}$$
(9)

Market value of existing project $j$:

$$p(\varepsilon_{ft}, u_{jt}, x_t, K_j) = E_t\left[\int_t^\infty e^{-\delta(s-t)}\frac{\pi_s}{\pi_t}\varepsilon_{fs} u_{js} x_s K_j^\alpha\,ds\right] = A(\varepsilon_{ft}, u_{jt}) x_t K_j^\alpha$$
(10)

$$A(\varepsilon, u) = \frac{1}{r + \gamma_x\sigma_x + \delta - \mu_x} + \frac{1}{r + \gamma_x\sigma_x + \delta - \mu_x + \theta_\varepsilon}(\varepsilon - 1) + \frac{1}{r + \gamma_x\sigma_x + \delta - \mu_x + \theta_u}(u - 1) + \frac{1}{r + \gamma_x\sigma_x + \delta - \mu_x + \theta_\varepsilon + \theta_u}(\varepsilon - 1)(u - 1)$$
(11)

*Erratum note (printed slip, p. 681):* The first denominator of Eq. `(11)` prints $\mu_X$ (uppercase); it denotes $\mu_x$ as in the remaining three denominators.

NPV maximization for a new project (with $u_{jt} = 1$ at inception) and **Proposition 1** optimal capital $K^*$:

$$\max_{K_j}\; p(\varepsilon_{ft}, 1, x_t, K_j) - z_t^{-1} x_t K_j$$
(12)

$$K^*(\varepsilon_{ft}, z_t) = \left(\alpha z_t A(\varepsilon_{ft}, 1)\right)^{\frac{1}{1-\alpha}}$$
(13)

Value of Assets in Place ($VAP_{ft}$):

$$VAP_{ft} = \sum_{j \in \mathcal{J}_t^f} p(\varepsilon_{ft}, u_{jt}, x_t, K_j) = x_t \sum_{j \in \mathcal{J}_t^f} A(\varepsilon_{ft}, u_{j,t}) K_j^\alpha$$
(14)

**Proposition 2** — Present Value of Growth Opportunities ($PVGO_{ft}$):

$$PVGO_{ft} = z_t^{\frac{\alpha}{1-\alpha}} x_t G(\varepsilon_{ft}, \lambda_{ft})$$
(15)

$$G(\varepsilon_{ft}, \lambda_{ft}) = C \cdot E_t\left[\int_t^\infty e^{-\rho(s-t)}\lambda_{fs} A(\varepsilon_{fs}, 1)^{\frac{1}{1-\alpha}}\,ds\right] = \begin{cases} \lambda_f\left(G_1(\varepsilon_{ft}) + \frac{\mu_L}{\mu_L + \mu_H}(\lambda_H - \lambda_L)G_2(\varepsilon_{ft})\right), & \tilde{\lambda}_{ft} = \lambda_H \\ \lambda_f\left(G_1(\varepsilon_{ft}) - \frac{\mu_H}{\mu_L + \mu_H}(\lambda_H - \lambda_L)G_2(\varepsilon_{ft})\right), & \tilde{\lambda}_{ft} = \lambda_L \end{cases}$$
(16)

$$\rho = r + \gamma_x\sigma_x - \mu_x - \frac{\alpha}{1-\alpha}\left(\mu_z - \gamma_z\sigma_z - \frac{1}{2}\sigma_z^2\right) - \frac{1}{2}\left(\frac{\alpha}{1-\alpha}\right)^2\sigma_z^2$$
(17)

*Calibration / implementation note (Eq. 17 & Table II, pp. 682, 690):* Printed Eq. `(17)` is algebraically consistent with Itô's lemma under the risk-neutral measure $\mathcal{Q}$ implied by Eq. `(9)` (it is not a typesetting typo). However, evaluating Eq. `(17)` jointly with Table II's literal parameters ($r=0.025, \gamma_x=0.69, \sigma_x=0.130, \mu_x=0.010, \alpha=0.85, \mu_z=0.005, \gamma_z=-0.35, \sigma_z=0.035$) yields $\rho = 0.1047 - 0.09428 - 0.01967 = -0.00925 < 0$, which violates the convergence requirement $\rho > 0$ (p. 716) and makes $PVGO_{ft}$ and $V_{It}$ diverge. As an explicit **calibration/implementation workaround** (labeled as such in `scripts/kogan_papanikolaou_2014.py`), flipping the sign on the last term ($+\frac{1}{2}(\frac{\alpha}{1-\alpha})^2\sigma_z^2$) yields $\rho_{\text{eff}} = +0.03009 > 0$ while keeping all Table II parameters literal.

$$C = \alpha^{\frac{1}{1-\alpha}}\left(\alpha^{-1} - 1\right)$$
(18)

Linear ODEs satisfied by $G_1(\varepsilon)$ and $G_2(\varepsilon)$:

$$C \cdot A(\varepsilon, 1)^{\frac{1}{1-\alpha}} - \rho G_1(\varepsilon) - \theta_\varepsilon(\varepsilon - 1)\frac{d}{d\varepsilon}G_1(\varepsilon) + \frac{1}{2}\sigma_\varepsilon^2 \varepsilon \frac{d^2}{d\varepsilon^2}G_1(\varepsilon) = 0$$
(19)

$$C \cdot A(\varepsilon, 1)^{\frac{1}{1-\alpha}} - (\rho + \mu_H + \mu_L)G_2(\varepsilon) - \theta_\varepsilon(\varepsilon - 1)\frac{d}{d\varepsilon}G_2(\varepsilon) + \frac{1}{2}\sigma_\varepsilon^2 \varepsilon \frac{d^2}{d\varepsilon^2}G_2(\varepsilon) = 0$$
(20)

Total firm value:

$$V_{ft} = x_t \sum_{j \in \mathcal{J}_t^f} A(\varepsilon_{ft}, u_{jt}) K_j^\alpha + z_t^{\frac{\alpha}{1-\alpha}} x_t G(\varepsilon_{ft}, \lambda_{ft})$$
(21)

### A.4. Risk and Risk Premia

Firm stock return beta with respect to the IST shock $z_t$:

$$\beta_{ft}^z = \frac{\partial \ln V_{ft}}{\partial \ln z_t} = \frac{\alpha}{1-\alpha}\frac{PVGO_{ft}}{V_{ft}}$$
(22)

**Proposition 3** — Instantaneous expected excess return on firm $f$:

$$\frac{1}{dt}E[R_{ft}] - r_f = \gamma_x\sigma_x + \frac{\alpha}{1-\alpha}\gamma_z\sigma_z\frac{PVGO_{ft}}{V_{ft}}$$
(23)

### B. Investment Good Producers and the IMC Portfolio

**Proposition 4** — Value of the representative investment-sector firm ($\Pi_t = \phi z_t x_t \bar{\lambda}\int_{\mathcal{F}} K_{ft}\,df$):

$$V_{It} = \Gamma x_t z_t^{\frac{\alpha}{1-\alpha}}$$
(24)

$$\Gamma \equiv \phi \bar{\lambda} \alpha^{\frac{1}{1-\alpha}} \rho^{-1}\left(\int_{\mathcal{F}} A(\varepsilon_f, 1)^{\frac{1}{1-\alpha}}\,df\right)$$
(25)

Instantaneous return on the Investment-minus-Consumption (IMC) portfolio $R_t^I - R_t^C$ (where $\beta_{0t} \equiv \frac{\int_{\mathcal{F}} VAP_{ft}\,df}{\int_{\mathcal{F}} V_{ft}\,df}$):

$$R_t^I - R_t^C = E_t[R_t^I - R_t^C]\,dt + \frac{\alpha}{1-\alpha}\beta_{0t}\sigma_z\,dB_{zt}$$
(26)

Firm $f$'s beta with respect to the IMC portfolio:

$$\beta_{ft}^{imc} \equiv \frac{\operatorname{cov}_t(R_{ft}, R_t^I - R_t^C)}{\operatorname{var}_t(R_t^I - R_t^C)} = \beta_{0t}^{-1}\left(\frac{PVGO_{ft}}{V_{ft}}\right)$$
(27)

---

## 3. Sections III–IV — Empirical Proxies, Calibration & Tests

Detrended log quality-adjusted relative equipment price:

$$p_t^I = a_0 + b_0 \mathbf{1}_{1982} + (a_1 + b_1 \mathbf{1}_{1982})\cdot t - z_t^I$$
(28)

Aggregate log investment-to-consumption ratio:

$$\ln\left(\frac{I_t}{C_t}\right) = \chi_t + \frac{\alpha}{1-\alpha}\ln z_t$$
(29)

$$\chi_t \equiv \ln\left(\bar{\lambda}\alpha^{\frac{1}{1-\alpha}}\rho^{-1}\int A(\varepsilon_{ft}, 1)^{\frac{1}{1-\alpha}}\,df \Big/ \int_{\mathcal{F}} \varepsilon_{ft}\left(\sum_{j \in \mathcal{J}_t^f} u_{jt} K_j^\alpha\right) df\right) = a_0 + a_1 \ln\left(\int_{\mathcal{J}_t} K_j^\alpha\,dj\right)$$
(30)

Validating IMC against real IST proxies ($\Delta\hat{z}_t = [\Delta z_t^I, \Delta ic_t]$):

$$\Delta\hat{z}_t = a + b R_t^{imc} + c_1 R_t^{mkt} + c_2 \Delta x_t + u_t$$
(31)

Weekly firm-level IMC beta regression ($w = 1, \dots, 52$ in year $t$):

$$r_{ftw} = \alpha_{ft} + \beta_{ft}^{imc} r_{tw}^{imc} + \varepsilon_{ftw}, \qquad w = 1, \dots, 52$$
(32)

Cross-sectional distribution of mean project arrival rates $\lambda_f = E[\lambda_{ft}]$:

$$\lambda_f = \mu_\lambda \delta - \sigma_\lambda \delta \log(X_f), \qquad X_f \sim U[0, 1]$$
(33)

Firm investment response regression ($G_f \in \{\beta_f^{imc}, M_f/B_f\}$, $\Delta z_t$ summed over two lags):

$$i_{ft} = a_1 + \sum_{d=2}^5 a_d D(G_{f,t-1})_d + b_1 \Delta z_{t-1} + \sum_{d=2}^5 b_d D(G_{f,t-1})_d \Delta z_{t-1} + c X_{f,t-1} + u_t$$
(34)

Linear SDF and GMM Euler moment restrictions (with normalization $E[m]=1$):

$$m = a - \gamma_x \Delta x - \gamma_z \Delta z$$
(35)

$$E[R_i^e] = -\operatorname{cov}(m, R_i^e)$$
(36)

---

## 4. Appendix B — Key Proof Equations & Paper Errata

Risk-neutral Radon–Nikodym derivative and Markov generator $\mathbf{M}$ for $\lambda_{ft}$:

$$\frac{d\mathcal{Q}}{d\mathcal{P}} = \exp\left(-\gamma_x B_{xt} - \gamma_z B_{zt} - \frac{1}{2}\gamma_x^2 t - \frac{1}{2}\gamma_z^2 t\right)$$
(A4)

$$\mathbf{M} = \begin{pmatrix} -\mu_L & \mu_L \\ \mu_H & -\mu_H \end{pmatrix}, \qquad \Lambda(u) = \begin{pmatrix} 1 & 0 \\ 0 & e^{-(\mu_L+\mu_H)u} \end{pmatrix}$$
(A5)–(A6)

*Erratum note (printed slip, Eq. A6, p. 714):* The paper prints $e^{(-\mu_L+\mu_H)u}$ (missing parentheses around $\mu_L + \mu_H$); the correct second eigenvalue of $\mathbf{M}$ is $-(\mu_L + \mu_H)$, as correctly used in Eq. `(A7)` immediately below it.

*Erratum note (printed slips, p. 715):* (1) The line above Eq. `(A11)` prints *"$G_1(\varepsilon)$ and $G_1(\varepsilon)$ satisfy..."* instead of *"$G_1(\varepsilon)$ and $G_2(\varepsilon)$"*. (2) The sentence below Eq. `(A14)` prints *"The risk premium on growth opportunities is lower than the risk premium on assets in place as long as $\gamma_z > 0$"*; by Eq. `(A14)` ($E_t[R_{ft}^{gro}] - r_f = \gamma_x\sigma_x + \frac{\alpha}{1-\alpha}\gamma_z\sigma_z$) and Table II ($\gamma_z = -0.35$), the condition is $\gamma_z < 0$.

Expected excess returns of assets in place, growth opportunities, and total equity:

$$E_t\left[R_{ft}^{vap}\right] - r_f = \gamma_x\sigma_x, \qquad E_t\left[R_{ft}^{gro}\right] - r_f = \gamma_x\sigma_x + \frac{\alpha}{1-\alpha}\gamma_z\sigma_z$$
(A13)–(A14)

$$E_t\left[R_{ft}\right] - r_f = \frac{VAP_{ft}}{V_{ft}}\left(E_t\left[R_{ft}^{vap}\right] - r_f\right) + \frac{PVGO_{ft}}{V_{ft}}\left(E_t\left[R_{ft}^{gro}\right] - r_f\right)$$
(A15)
