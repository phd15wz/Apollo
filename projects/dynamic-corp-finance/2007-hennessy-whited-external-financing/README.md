# Hennessy & Whited (2007) — How Costly Is External Financing?

Replication study of **Christopher A. Hennessy and Toni M. Whited (2007)**, *"How Costly Is External Financing? Evidence from a Structural Estimation,"* *The Journal of Finance*, Vol. 62, No. 4, pp. 1705–1745.

## Overview

Hennessy & Whited (2007) formulate a discrete-time dynamic corporate finance model with a single endogenous state variable (revised net worth $\tilde{w}$), simultaneous investment ($k'$) and one-period net debt/cash ($b'$) choice, kinked corporate taxation ($\tau_c^+ = 40\%, \tau_c^- = 20\%$), personal interest taxation ($\tau_i = 29\%$), progressive shareholder distribution taxation ($\tau_d(x) = \bar{\tau}_d(1 - e^{-\phi x})$), linear-quadratic external equity flotation costs ($\Lambda(x) = \lambda_0 + \lambda_1 x + \lambda_2 x^2$), and endogenous default with deadweight bankruptcy costs $\xi(1 - \delta)k'$. They estimate the eight structural parameters $(\alpha, \lambda_0, \lambda_1, \lambda_2, \xi, \phi, \sigma_\varepsilon, \rho)$ via Simulated Method of Moments (SMM) on 1988–2001 Compustat panels.

## Files

- `scripts/hennessy_whited_2007.py` — Zero-dependency Python stdlib implementation of:
  - Kinked corporate tax (Eq. 1), progressive distribution tax (Eqs. 3–5), and linear-quadratic equity flotation costs (Assumption 4, Eqs. 33–34).
  - Tauchen (1986) Markov discretization of $\ln(z') = \rho\ln(z) + \varepsilon'$ (Eq. 32).
  - Nested Bellman value-function iteration with Howard policy improvement (Eqs. 6–13), endogenous default schedule $\underline{w}(z') = V^{-1}(0, z')$ (Eqs. 14–16), and exact discrete-state equilibrium bond yield $\tilde{r}(k', b', z)$ (Eqs. 17–20).
  - Artificial-panel simulator for Tables I & IV moments and Eq. (35) elasticities (Table VII).
  - Appendix B SMM estimator (bounded Nelder–Mead with common random numbers, finite-difference Jacobian standard errors, and Hansen $\chi^2$ overidentification test).
- `papers/` *(gitignored; backed up privately)* — Source PDF, structured LaTeX formula reference, approved Markdown conversion, and cross-review logs (`REVIEW_BY_GROK.md`, `REVIEW_BY_AG.md`).

## Running the Verification Suite

```bash
python projects/dynamic-corp-finance/2007-hennessy-whited-external-financing/scripts/hennessy_whited_2007.py
```

### Part A — Verified Exact Analytical, Equilibrium & SMM Benchmarks
- **Underwriting fee schedule in gross proceeds (Eq. 34, per \$1M):** Exact match to all six published figures — Full Sample (`\$83,409.7` / `\$616.0` vs. `\$83,410` / `\$616`), Small Firms (`\$107,142.9` / `\$569.4` vs. `\$107,143` / `\$569`), Large Firms (`\$50,332.4` / `\$342.6` vs. `\$50,332` / `\$343`).
- **Overidentifying restrictions $\chi^2(4)$ $p$-values (Appendix B):** Exact match to Tables I–III (`0.0909`, `0.0567`, `0.1284` vs. `0.091`, `0.057`, `0.128`).
- **Dynamic equilibrium properties (Propositions 1–6):** VFI converges cleanly (`sup-norm < 1e-4`), $V(\tilde{w}, z)$ is strictly increasing in $\tilde{w}$ and nondecreasing in $z$, $\underline{w}(z') < 0$ is nonincreasing in $z'$, and equilibrium risky-debt spreads strictly increase in bankruptcy cost $\xi$ (e.g., `0.0286 -> 0.0454` as $\xi$ rises from `0.05` to `0.25`).
- **Elasticities (Eq. 35, $\pm 50\%$):** Raising $\lambda_1$ reduces equity issuance/assets (`-1.2515`) and issuance frequency (`-1.1429`); raising $\sigma_\varepsilon$ raises income-shock volatility (`+0.7524`) and investment variance (`+0.2998`).
- **SMM Monte Carlo recovery (Appendix B):** Starting from `(0.56, 0.16)`, the SMM engine recovers `alpha = 0.6267` (true `0.6270`, SE `0.0019`) and `sigma_eps = 0.1180` (true `0.1180`, SE `0.0011`), with $J = 0.0373$ ($\text{df} = 2, p = 0.9815$).

### Part B — Documented Literal-Model vs. Published-Table Replication Gap
Strict analytical and numerical cross-checks (including the exact Section III.A `15 z × 31 k × 15 b` grid on `[-(1-\tau_c^+)\bar{k}^\alpha/r, +(1-\tau_c^+)\bar{k}^\alpha/r]` and a `15 -> 60` interpolated $z$ simulation) establish that the **literal printed Eqs. (1)–(20) and Section III.A parameters** ($r = 0.025, \tau_i = 0.29, \tau_c^+ = 0.40, \tau_c^- = 0.20, \delta = 0.15$) do not reproduce the simulated financing moments of Tables I and IV:
1. **Strict lower bound on $V(0, z=1)$:** Even a suboptimal deterministic all-equity policy ($b' \equiv 0$, $k^* = 28.56$) paying full flotation costs $\Lambda(k^*)$ and distribution taxes $T^d(\text{CF})$ yields $V_{\text{all-equity}}(0, z=1) = 91.38$. With optimal tax shields and shock convexity, $V(0, z=1) \approx 113$, forcing $-\underline{w}(z') \approx 110\text{--}125$ via Eq. (14).
2. **Interior risk-free debt optimum (`default = 0`, `negative debt = 0`):** Because Eq. (18) awards full going-concern value $-\underline{w}(z')$ to the bank in default, one-period debt remains risk-free up to $\sim 4.5 k^*$ (`b_rf ≈ 145` at $k^* = 31.8$), while the corporate tax kink ($\tau_c^- = 0.20 < \tau_i = 0.29$) bends the Bellman objective downward at a unique interior risk-free optimum $b^* \approx 42$ ($\tilde{r} = 0.0250$). Unused risk-free debt capacity eliminates precautionary cash hoarding (`freq_neg_debt = 0.0000` vs. `0.3258`) and keeps default probability at `0.0000` (`avg_net_debt/A = 0.62–0.75` vs. `0.1104`).
3. **Unconstrained Large-Firm Tobin's $q$ (Table IV):** Under $z k^\alpha$ and Section III.A parameters, deterministic frictionless steady-state $q = \frac{(1-\tau_c^+)(1-\alpha)\delta}{\alpha r(1-\tau_i)} + \frac{1}{\alpha}$ is strictly decreasing in $\alpha$: it gives `3.689` for Small Firms ($\alpha = 0.693$, matching Table IV's `3.724`) and `5.450` for Large Firms ($\alpha = 0.577$, contradicting Table IV's `1.913`).

Because the original 2007 Fortran code is not publicly archived, this replication remains strictly faithful to the published equations rather than introducing undocumented modifications.

## Printed Errata Noted
- **p. 1726 (Eq. 34):** Text states the slope is evaluated at $p_0 = 0$; the published figures (`\$83,410`/`\$616`, `\$107,143`/`\$569`, `\$50,332`/`\$343`) match evaluation at zero net proceeds $p_0 - c_0 = 0$.
- **Tables I–III, V, VI captions:** State bankruptcy costs equal $\xi$ times capital stock, whereas Assumption 5 and Eq. (18) define deadweight bankruptcy costs as $\xi(1 - \delta)k'$.
- **p. 1729:** Lists external equity cost parameters as $(\lambda_1, \lambda_2, \lambda_3)$ instead of $(\lambda_0, \lambda_1, \lambda_2)$.
- **p. 1730 (Table V caption):** Erroneously includes sentences defining the KZ, WW, and Cleary indexes.
- **pp. 1735 & 1743:** Minor citation/item slips (`Rauh (2004)` vs. `2006` in References; `Whited and Wu (2005)` vs. `2006`; `deferred taxes (item 7)` where Item 7 is gross capital stock on p. 1742).
