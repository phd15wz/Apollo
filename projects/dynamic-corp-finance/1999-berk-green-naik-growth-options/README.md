# Berk, Green, and Naik (1999) — Optimal Investment, Growth Options, and Security Returns

Replication of **Berk, Jonathan B., Richard C. Green, and Vasant Naik (1999)**, *"Optimal Investment, Growth Options, and Security Returns,"* *The Journal of Finance*, 54(5), 1553–1607.

---

## Core Ideas

- **Endogenous risk dynamics via asset turnover:** A firm holds *assets in place* (projects that randomly expire with survival probability $\pi$) and *growth options* (take-it-or-leave-it future investment opportunities arriving each period with i.i.d. systematic risk $\beta_j$). Accepting a low-$\beta$ project raises firm value $P(t)$ while lowering average systematic risk $\beta(t)$ and subsequent expected returns; losing a low-$\beta$ project has the opposite effect.
- **Growth options as a portfolio of bond options:** Under a discrete-time Vasicek (1977) short-rate process, Jamshidian's (1989) decomposition prices each future investment option (conditional on $\beta_s$) as a portfolio of European calls on pure discount bonds, yielding closed-form firm values and conditional expected returns.
- **Structural roles of Book-to-Market and Market Value:** Eliminating the unobservable state variable $\beta(t)$ expresses $E_t[1 + R_{t+1}]$ directly in terms of $b(t)/P(t)$ (existing-asset systematic risk relative to scale) and $1/P(t)$ (growth-option weight relative to assets in place). Even with zero growth options, $b(t)/P(t)$ remains a determinant of expected returns.
- **Unified stylized facts:** Under the Table I monthly calibration, the model simultaneously generates positive time-series predictability from $b/P$, a negative multivariate relation between interest rates and risk premia, Fama–French (1992) cross-sectional patterns for $\beta$, $\log P$, and $\log(b/P)$, short-horizon contrarian profits, and intermediate-horizon momentum profits.

---

## Files

- `scripts/berk_green_naik_1999.py` — Zero-dependency Python (stdlib only) implementation of:
  - Discrete-time Vasicek recursions and algebraic identities (Appendix B, eqs. B1–B3, Lemmas B.3–B.4, B.9).
  - Exact bond-option pricing and one-step expectations for constant $I$ (eqs. 28–30, 37–39; Lemma B.5) and stochastic investment scale $I(t)$ (Appendix A, Propositions A.2–A.3; Lemmas B.6–B.10).
  - Simpson-accelerated growth-option integrator and 4-point cubic interpolation grid (cross-checked against brute-force $400 \times 950$ double sums to `< 1e-5` relative error).
  - Conditional expected-return identities (eqs. 40–45), Figure 1 constant-$\beta$ error surface, Table II–III 50-firm $\times$ 20,000-month simulation, and representative Table IV Fama–MacBeth + Figure 6 momentum/contrarian diagnostics.
- `papers/` — Formula reference (`berk-green-naik-1999-formulas.md`) and bibliography (`10-references.md`); source PDF kept local/gitignored.

---

## Key Verification Highlights

Run the self-verification suite (~20s, stdlib only):

```bash
python scripts/berk_green_naik_1999.py
```

| Benchmark | Paper Target | Script Result | Notes |
| :--- | :---: | :---: | :--- |
| Table I $\rho_{zr}$ / $12(r_\infty - \bar{r})$ / half-life | $-0.175$ / $\sim 2.4\%$ / $\sim 5\frac{2}{3}$ yrs | $-0.1750$ / $2.400\%$ / $5.75$ yrs | Exact |
| Vasicek Lemmas B.3, B.4, B.9 & fn. 13 $\sigma_z$-invariance | Exact | `< 1e-12` | Exact |
| Bond options $J$ (eq. 28), $J_e$ (eq. 37, incl. $n=1$) | Exact | `< 1e-12` vs. smooth quadrature | Exact |
| Expected-return identities (eqs. 40, 41, 42, 44, 45) | Exact | `< 1e-12` | Exact |
| Appendix C $J^*[\bar{r}], J_e^*[\bar{r}]$ quadrature & interp. | `< 0.01%` | `5.4e-6` (quad), `3.3e-6` (interp) | Exceeds App. C spec |
| Table II Portfolio $E[R]$ / Realized $R$ (monthly mean) | $1.25\%$ / $1.28\%$ | $1.24\%$ / $1.29\%$ | 50 firms, 20,000 mo. |
| Table II Annualized Realized $R$ (mean / std) | $16.43\%$ / $16.35\%$ | $16.39\%$ / $15.44\%$ | 50 firms, 20,000 mo. |
| Table II Predictability $R^2$ | $2.38\%$ | $2.52\%$ | 50 firms, 20,000 mo. |
| Table III $E_t[R_{t+1}]$ on $(b/P, r)$ $R^2$ / excess $r$-slope | $0.9992$ / $-0.1399$ | $0.9990$ / $-0.1154$ | All 7 signs match |
| Table III $\operatorname{corr}(r, b/P)$ / $\operatorname{corr}(z_t/z_{t-1}, R_t)$ | $0.72$ / $-0.38$ | $0.70$ / $-0.38$ | Match |

---

## Paper Errata & Notation Notes

1. **Eqs. (25)–(26) (p. 1563):** The printed second line of eq. (25) and eq. (26) omit $\pi^k$ inside $\sum_{k=1}^\infty$; it is correctly restored in eq. (31) and Appendix A (eqs. A9, A12, A22, A23).
2. **Eq. (34) (p. 1565):** Written as shorthand $J_e^*[r(t)] \equiv E_t\{J^*[r(t+1)]\}$, whereas Appendix A (eqs. A21, A23) shows $I e^{\bar{C}} J_e^*[r(t)] = E_t[V^*(t+1) + \max[V_{t+1}(t+1) - I, 0]]$, which includes the $s = t + 1$ option payoff expiring at $t + 1$.
3. **Text below eq. (45) (p. 1569):** Prints $K \equiv I E_t\{\max[e^{\bar{C}-\beta_s}[1/(e^{-r} - 1)] - 1, 0]\}$; the bracketed perpetuity factor should be $D(r) = \pi e^{-r} / (1 - \pi e^{-r})$ (positive for $r > 0$), with which eq. (45) holds identically.
4. **Table II annual short-bond std (p. 1574):** Printed as `2.37%`, whereas the calibrated Vasicek process ($\sigma_r = 0.002$, $\kappa = 0.95$) implies a 12-month compounded standard deviation of $\approx 7.3\%\text{–}7.4\%$ (likely a digit slip for `7.37%` or an i.i.d. $\sqrt{12}$ scaling).
5. **Eq. (A23) (p. 1594):** The scan prints `J_e[r(t), s - t, k, \beta_s]` (or a faint $r_{\beta_s}^*$); across eqs. (35)–(37), (A22), Proposition A.3 (eq. A24), and eq. (A25), the formal 4th argument of $J_e[\cdot]$ is the critical short rate $r_{\beta_s}^*$ (which is a one-to-one function of $\beta_s$ via eq. 21).
6. **Proposition A.3 text (p. 1594):** States "setting $\beta_{zi} = \beta_{zr} = 0$" recovers the constant-$I$ case; it should read $\beta_{zi} = \beta_{ri} = 0$ (since $\beta_{zr}$ remains nonzero in eq. 37).
7. **Appendix cross-references:** Page 1596 below eq. (B3) cites "equation (B5)" instead of Lemma B.3 / eq. (5); page 1604 below eq. (B51) cites "equation (B52)" twice instead of eq. (B51).
