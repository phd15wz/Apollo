# Dixit & Pindyck (1994) — Investment under Uncertainty

Replication study of **Avinash K. Dixit and Robert S. Pindyck (1994)**, *Investment under Uncertainty*, Princeton University Press (ISBN `0-691-03410-9`).

## Overview

*Investment under Uncertainty* is the foundational real-options treatise establishing how **irreversibility, ongoing uncertainty, and timing flexibility** break textbook NPV and Marshallian investment rules. Its continuous-time tools—fundamental quadratics, smooth pasting, hysteresis bands, compound time-to-build options, technical vs. input-cost learning, and dynamic competitive equilibrium—underpin both capital-allocation models in `assets-investment/` (including the macro/Fed-rate interest-rate uncertainty mechanism introduced in Chapter 2) and corporate-valuation models in `dynamic-corp-finance/`.

## Layout

- `scripts/dixit_pindyck_1994.py` — Zero-dependency Python stdlib implementation covering Chapters 2, 5, 6, 7, 8, 10, 11, and 12 with adaptive bracketing, overflow-free ratio parameterizations, Kummer confluent hypergeometric series, Thomas tridiagonal ODE solver, explicit Majd–Pindyck PDE solver (with CFL sub-stepping and exact tangency free boundary), and Crank–Nicolson Rannacher PSOR American call solver.
- `papers/` — Structured LaTeX formula reference (`dixit-pindyck-1994-formulas.md`); source PDF kept local/gitignored.

## Verification Summary (`python scripts/dixit_pindyck_1994.py`)

All checks pass (exit code `0`):

- **Ch. 2 (Discrete Waiting & Interest-Rate Uncertainty):**
  - Widget example (Eqs. 1–3): `NPV_now = 600`, `NPV_wait = 772.73` (printed `773`), flexibility value `172.73` (`173`), indifference cost `I_bar = 1980`.
  - Interest-rate uncertainty (Eqs. 18–20): certainty `NPV = 200`, `E[V_1] = 2866.67` (`2867`), `NPV_now = 806.06` (`806`), `NPV_wait = 1000.00`.
- **Ch. 5 (Basic McDonald–Siegel, Mean Reversion & Poisson Jumps):**
  - Base case ($I=1, r=\delta=0.04, \sigma=0.2$): `beta_1 = 2.0`, `V* = 2.0`, `A = 0.25`, ODE residual `6.94e-18`.
  - Mean reversion (Eqs. 27–35): $\eta = 0$ limit `V* = 1.3904` (printed `1.39`); Kummer ODE residuals `5.7e-17` to `1.8e-15`.
  - Table 5.1 (GBM + Poisson jump, $\phi=1$): exact match on `beta_1`, `V*`, and `A` for $\lambda \in \{0, 0.1, 0.2\}$ and on `beta_1, V*` for $\lambda \in \{0.3, 0.5, 1.0\}$ (see printed errata below).
- **Ch. 6 (Temporary Suspension & Two-Factor Price/Cost Uncertainty):**
  - Figs. 6.3–6.5 ($r=0.04, C=10, I=100$): `P* = 14.00` ($\sigma=0$), `23.80` ($\sigma=0.2, \delta=0.04$), `34.97` ($\sigma=0.4, \delta=0.04$, fig. `34.9`), `29.17` ($\sigma=0.2, \delta=0.08$, fig. `29.2`); boundary residuals `≤ 1.3e-10`.
  - Eq. (28) two-factor homogeneous reduction collapses to Ch. 5 limit `p* = 0.08` (`err = 1.39e-17`).
- **Ch. 7 (Entry–Exit Hysteresis & Mothballing / Scrapping):**
  - Copper example (pp. 224–225): $\sigma=0$ gives `0.880 / 0.792`; $\sigma=0.2$ gives `1.336 / 0.545` (text ~\$1.35 / \$0.55, residual `4.6e-13`); $\sigma=0.4$ width `1.325` (~\$1.30).
  - Table 7.1 (all 4 thresholds + critical $\bar{R}$, 34/34 checks): no-mothball `P_H = 1.59768` (`1.5977`), `P_L = 0.71351` (`0.7135`); `M=0.01` `R_bar = 1.76340` (`1.7634`); `M=0.05` `R_bar = 1.03071` (`1.0307`); all 8-equation residuals `≤ 1.9e-12`.
  - Oil tanker example (pp. 238–239): `P_H =` \$9.59M (~\$9.5M), `R_bar =` \$2.69M (~\$2.7M).
- **Ch. 8 (Competitive Industry Equilibrium, Table 8.1):**
  - Exact match on all 6 rows for $\beta_1$ (`err ≤ 4.6e-3`) and $\bar{P}/I$ (`err ≤ 1.7e-4`).
- **Ch. 10 (Sequential Investment, Majd–Pindyck Time-to-Build & Cost Uncertainty):**
  - Two-stage Stage-1 matches Ch. 6 `I = 100` to `0.00e+00`.
  - Majd–Pindyck (Tables 10.1 & 10.2): `K* = 5.654` (`5.65`); `F(42.52, 6) = 24.004` vs. exact commitment floor `24.012`; `V*(s=0.1, d=0.06) = 9.025` (`9.03`); `V*(s=0.2, d=0.06) = 10.486` at $\Delta X=0.05$ (converging near `10.55` vs. printed coarse-grid `11.02`, a `-0.53` gap); `V*(s=0.2, d=0.12) = 12.807` (`12.81`).
  - Pindyck (1993) cost uncertainty (Table 10.4): exact closed-form `r=0, gamma=0` check (`11.25000`); `gamma=0` rows match to `4.2e-5`–`9.0e-3`; `gamma > 0` rows sit `~0.55%` below printed (`0.013`–`0.045`), consistent with an unadjusted $F(K_{\min}) = V$ cutoff near $K_{\min} \approx e^{-3} \approx 0.05$ in the original solution (see note below).
- **Ch. 11 (Incremental Capacity Expansion & Marginal $q$):**
  - Exact threshold identity `marginal q == beta_1 / (beta_1 - 1)` (`err = 0.00e+00`) and Cobb–Douglas long-run capital growth rate (`err = 6.94e-18`).
- **Ch. 12 (Offshore Oil Reserve, Table 12.2):**
  - Crank–Nicolson Rannacher PSOR cross-checks against CRR(500) binomial American call within `1.8e-5`–`7.2e-5` and against printed Siegel–Smith–Paddock (1987) entries within `±0.003` (`+0.00053` to `+0.00290`) across all 8 test points.

## Printed Errata & Numerical Notes

- **p. 173, Table 5.1:** Row $\lambda = 0.05$ prints $\beta_1 = 2.70$ (exact `2.6795`, yielding $V^* = 1.595, A = 0.170$ vs. printed `1.59, 0.169`). Rows $\lambda = 0.3, 0.5, 1.0$ print $A = 0.009, 0.007, 0.005$ — decimal-shift typos for `0.0888, 0.0706, 0.0509`.
- **p. 233, Eq. (24):** First term prints $(D_2 - A_2)$; should be $(D_1 - A_1)$ (consistent with Eq. 25 below it).
- **pp. 333–334, Tables 10.1–10.2:** Coarse explicit grid ($\Delta K = 0.25, \Delta X = 0.15$) places Table 10.1 `F(42.52, K=6) = 23.70` below the exact irrevocable commitment floor `24.012`, shifts the base-case trigger ($\sigma = 0.20, \delta = 0.06$) to `11.02` vs. the refined exact-tangency PDE limit `~10.55` (`10.486` at $\Delta X = 0.05$, a `-0.53` gap), and via Appendix Eq. (66)'s slope tolerance overshoots `V*` to `121.51` at $\sigma = 0.40, \delta = 0.02$ (exact-tangency PDE gives `27.11`, below the perpetual instantaneous McDonald–Siegel trigger `37.16` because the construction pause option lowers the start threshold).
- **p. 350, Table 10.4:** For $\gamma > 0$, independent 10,000-step backward RK4 matched to the 9-term $K \to 0$ Taylor expansion confirms `K* = 4.91952` at $(\nu = 0, \gamma = 0.2)$, whereas printed `4.9463` corresponds to $F(0) \approx 10.059$ — matching the upward shift $(1 + rV/k)K_{\min} \approx 0.06$ from imposing unadjusted $F(K_{\min}) = V$ at a finite lower log-grid cutoff $K_{\min} \approx e^{-3} \approx 0.05$.
- **pp. 353–356, Ch. 10 Appendix Eqs. (61), (64)–(66):** Eqs. (61), (65), (66) write $\nu$ in place of $\beta_1$; Eq. (64) prints index $j$ on the RHS where the explicit step requires $j - 1$.
- **p. 372, Ch. 11 Cobb–Douglas labor equation:** Extra leading factor of $\delta$ printed inside the second parenthesis numerator; from Eq. (15) the numerator multiplying $\kappa$ is $\rho - \alpha/(1-\nu) - \frac{1}{2}\sigma^2\nu/(1-\nu)^2$.
