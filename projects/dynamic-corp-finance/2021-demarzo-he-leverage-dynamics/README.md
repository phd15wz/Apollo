# DeMarzo and He (2021) — Leverage Dynamics without Commitment

Replication of Peter M. DeMarzo and Zhiguo He (2021), *"Leverage Dynamics without Commitment"*, *The Journal of Finance*, Vol. 76, No. 3 (June 2021), pp. 1195–1250.

---

## Layout

```text
2021-demarzo-he-leverage-dynamics/
├── README.md
├── papers/    # Source PDF, formula reference, and paraphrased section notes (gitignored)
│   ├── DEMARZO-LeverageDynamicswithout-2021.pdf
│   ├── demarzo-he-2021-formulas.md
│   ├── 00-front-matter.md ... 06-appendix-and-references.md
│   └── DeMarzo-He-Leverage-Dynamics-2021.md
└── scripts/
    └── demarzo_he_2021.py
```

---

## Methodology & Implementation

- **No-trade equivalence & smooth MPE (Section I, Propositions 1–3):** Without commitment, the leverage ratchet rules out buybacks ($p(Y, F) \in -\partial_F V(Y, F)$, eq. 4) and smooth issuance satisfies $p = -V_F$ (eq. 8). Equity value equals the no-trade benchmark $V^0(Y, F)$ (eq. 9), and equilibrium issuance $G^*(Y, F) = \frac{\pi'(Y - c F) c}{-p_F(Y, F)} = \frac{\pi'(Y - c F) c}{V_{FF}(Y, F)}$ (eqs. 12–13) dissipates all marginal tax-shield gains.
- **Scale-invariant closed form (Section II, Propositions 4–8):** In $y = Y/F$, the scaled equity value $v(y)$, default boundary $y_b$, debt price $p(y)$, and issuance rate $g^*(y)$ admit exact power-law closed forms (eqs. 25–29), extending to upward EBIT jumps via bisection on $W(\gamma) = 0$ (eq. 35) and pari passu positive recovery regimes via $\Lambda_J$ (eqs. 37–39).
- **Path-dependent debt dynamics & welfare (Section III, Propositions 9–10):** Debt accumulates as a $\gamma$-weighted moving average of past earnings toward target $f_\xi^* = 1/y_\xi^*$ (eqs. 40–43) at adjustment speed $\gamma\xi$. Equity value at $F_0 = 0$ is invariant to maturity (Proposition 10), while expected bankruptcy costs $BC(y)$ are solved via an upwind finite-difference tridiagonal ODE solver (footnote 48, p. 1227), and zero-leverage credit spreads converge to $\lim_{y \to \infty} \delta(y) = \bar{\pi} c / \rho > 0$ (eq. 45).
- **Endogenous investment & debt overhang (Section IV, Proposition 11 & Appendix D):** Solves the unnumbered scalar nonlinear equation (p. 1247) and closed-form system (p. 1248) for $(\Lambda_I, A_d, B_d, y_i^{\text{inv}}, y_b^{\text{inv}})$ separating the full-investment regime ($y \ge y_i^{\text{inv}}$, eq. 46) from the distressed overhang regime ($y_b^{\text{inv}} \le y < y_i^{\text{inv}}$).

---

## Verification

Run the zero-dependency Python stdlib suite from the repository root:

```bash
python projects/dynamic-corp-finance/2021-demarzo-he-leverage-dynamics/scripts/demarzo_he_2021.py
```

All verification checks pass against the paper's equations and Figures 2–6:
- **Baseline diffusion ($\xi = 20\%, \sigma = 40\%, r = c(1-\bar{\pi}) = 5\%, \mu = 2\%, \bar{\pi} = 30\%$):** $\gamma = 2.847467$, $y_b = 0.031718$, $y_\xi^* = 0.100363$, zero-leverage spread limit $= 2.1429\%$; HJB ODE, $p = -V_F$, $p^0 - p$ tax-shield dissipation, and smooth pasting verified within $10^{-11}$.
- **Figure 3 target market leverage ($\sigma = 40\%$):** $59.53\%$ (20 yr), $42.07\%$ (10 yr), $41.59\%$ (5 yr), $53.30\%$ (2 yr).
- **Jumps & positive recovery:** Jump-diffusion ($\lambda = 0.10, \theta = 1.5, \sigma = 0.25$) yields $\gamma = 6.203684$, $y_b = 0.036908$; recovery ($\alpha = 0.50, \beta = 0.40$) yields $\Lambda_J = 1.008364$, $y_b^J = 0.038062$.
- **Proposition 9 debt path ($N = 2000$):** Discrete update (eq. 42) gives $F_T = 7.232757$ vs. integral (eq. 41) $7.232759$ (relative error $2.65 \times 10^{-7}$).
- **Figure 4 debt capacity ($\sigma = 40\%$):** Rises from $50.55\%$ (20 yr) to $81.44\%$ (1 yr); $TEV / (\phi Y)$ at $d = 40\%$ rises from $92.89\%$ (20 yr) to $100.00\%$ (1 yr).
- **Figure 5 bankruptcy costs ($\sigma = 25\%$):** Monotone finite-difference ODE gives $BC(d = 0)$ increasing from $27.77\%$ (20 yr) to $41.08\%$ (1 yr), with $BC(d = 40\%) > BC(d = 0)$.
- **Figure 6 / Appendix D ($\sigma = 10\%, \xi = 0.01, \mu_0 = 0, \kappa = 22$):** Exact $\gamma_d = 4.000000$, $\eta_d = 3.000000$, cutoffs $y_b^{\text{inv}} = 0.034859 < y_b = 0.037343 < y_i^{\text{inv}} = 0.058691$, and $\Lambda_I = 1.919015$, with value matching, $v'(y_i^{\text{inv}}) = \kappa$, and HJB-implied $v''$ continuity verified.
