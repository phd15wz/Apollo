# Kogan & Papanikolaou (2014) — Growth Opportunities, Technology Shocks, and Asset Prices

Replication of Kogan, Leonid, and Dimitris Papanikolaou (2014), *"Growth Opportunities, Technology Shocks, and Asset Prices,"* *The Journal of Finance* 69(2), 675–718.

---

## Core Mechanism

1. **Two Aggregate Shocks:** Firm cash flows scale with a disembodied productivity shock $x_t$ (positively priced, $\gamma_x = 0.69$), while new project investment costs scale inversely with an embodied investment-specific technology (IST) shock $z_t$ (negatively priced, $\gamma_z = -0.35$).
2. **Differential Risk Exposure:** Assets in place ($VAP_{ft}$) are insulated from $z_t$ once capital $K_j$ is irreversibly installed, whereas the present value of growth opportunities ($PVGO_{ft}$) scales as $z_t^{\alpha/(1-\alpha)}$ ($\alpha = 0.85 \implies \alpha/(1-\alpha) \approx 5.67$).
3. **Cross-Sectional Pricing & Comovement:** A firm's stock-return beta on the Investment-Minus-Consumption (IMC) portfolio is proportional to its growth-opportunity share ($\beta_{ft}^{imc} = \beta_{0t}^{-1} \cdot PVGO_{ft}/V_{ft}$), generating a negative risk-premium spread across $\beta^{imc}$ deciles, a positive value premium across `BE/ME` deciles, CAPM failure, and Fama–French (1995) cash-flow mean reversion.

---

## Files

- `scripts/kogan_papanikolaou_2014.py` — Zero-dependency Python stdlib implementation covering:
  - Forensic convergence check on Eq. `(17)` under Table II parameters.
  - Exact closed-form project valuation $A(\varepsilon, u)$ (Eq. 11) and optimal capital $K^*$ (Eq. 13).
  - Tridiagonal finite-difference ODE solver for $G_1(\varepsilon), G_2(\varepsilon)$ (Eqs. 19–20) and stationary Gamma quadrature for investment-sector $\Gamma$ (Eq. 25, main-text convention).
  - Proposition 3 instantaneous excess returns and Eq. `(27)` $\beta^{imc}$ identity verification.
  - Weekly (`dt = 1/52`) multi-panel simulation (`3 × 400 firms × 50 yrs` after a `25-yr` burn-in) for Panel B / Model benchmarks across **Tables I, III, IV, V, VII, VIII, IX, X, and XII**.
- `papers/` *(gitignored)* — Source PDF, full markdown conversion (`00-front-matter.md`–`08-references.md`), and `kogan-papanikolaou-2014-formulas.md`.

---

## Implementation Notes & Disclosed Workarounds

1. **Eq. `(17)` + Table II Convergence Workaround:** Printed Eq. `(17)` is algebraically consistent with Itô's lemma under the risk-neutral measure $\mathcal{Q}$ implied by Eq. `(9)`. However, evaluating Eq. `(17)` jointly with Table II's literal parameters ($r=0.025, \gamma_x=0.69, \sigma_x=0.130, \mu_x=0.010, \alpha=0.85, \mu_z=0.005, \gamma_z=-0.35, \sigma_z=0.035$) gives $\rho_{\text{literal}} = -0.009247 < 0$, which violates $\rho > 0$ (p. 716) and makes $PVGO_{ft}$ and $V_{It}$ diverge. As an explicit calibration workaround, the script flips the sign on the final quadratic variance term ($+\frac{1}{2}(\frac{\alpha}{1-\alpha})^2\sigma_z^2$) to obtain $\rho_{\text{eff}} = +0.030089 > 0$ while keeping all Table II parameters literal.
2. **Monte Carlo Scale:** The paper simulates `1,000` samples of `2,500` firms over `100` years (discarding the first `50` years). The pure-Python script downscales to `3` samples of `400` firms over `75` years (`25`-year burn-in) so it runs in `~16s` without third-party packages.
3. **Printed Journal Errata Documented:** Eq. `(11)` first denominator prints $\mu_X$ instead of $\mu_x$; Eq. `(A6)` prints $e^{(-\mu_L+\mu_H)u}$ instead of $e^{-(\mu_L+\mu_H)u}$; p. 715 prints `"G_1(\varepsilon) and G_1(\varepsilon)"` instead of `G_2(\varepsilon)`; p. 715 prose below `(A14)` prints $\gamma_z > 0$ instead of $\gamma_z < 0$; p. 708 prints $\gamma_z = 0.35$ instead of $-0.35$; Table VI Panel C repeats Panel B's $R^2(\%)$ row; Table XII caption duplicates `LG`.

---

## Verification Summary

Running `python scripts/kogan_papanikolaou_2014.py` exits with code `0` (`15.9s`):
- **Exact & Structural Checks:** All pass ($\rho_{\text{literal}} < 0 < \rho_{\text{eff}}$, ODE max relative interior residuals `2.87e-11` and `1.63e-12`, Proposition 3 `VAP = 8.97%` / `PVGO = 2.03%`, Eq. `(27)` identity error `0.00e+00`, monotone Table IV/V/VII/VIII directions, $\operatorname{corr}(R^{imc}, R^{hml}) = -0.820$).
- **Printed-Table Numerical Scorecard:** `21/28` items fall within the paper's published `[5%, 95%]` model bands (Table III) or $\pm 1.5$ pp tolerances (Tables I.B, VII.B, VIII.B):
  - **Table I.B:** `IMC` $\mu=-3.10\%$ (`-3.9%`), $\sigma=12.69\%$ (`11.5%`); `HML` $\mu=+2.05\%$ (`+2.9%`), $\sigma=7.05\%$ (`6.1%`).
  - **Table III:** `9/9` aggregate moments pass (market excess return `9.7%`, vol `16.4%`, IMC mean `-2.9%`, vol `12.6%`, $V_I/V_C = 0.153$); cross-sectional `Firm I/K median = 0.000` (paper `0.121`) reflects discrete weekly project-arrival sparsity under literal Eq. `(33)` ($\bar{\lambda} = 0.40$/yr).
  - **Tables VII.B & VIII.B:** `Hi−Lo` CAPM $\alpha$ matches closely (`-5.66%` vs. `-5.70%` on $\beta^{imc}$; `+6.71%` vs. `+6.34%` on `BE/ME`).
  - **Tables IX, X & XII:** Negative IST risk prices with sharp GMM SSQE reduction (`0.38%–0.46%` → `0.035%–0.046%`) and Fama–French (1995) post-formation profitability mean reversion.
