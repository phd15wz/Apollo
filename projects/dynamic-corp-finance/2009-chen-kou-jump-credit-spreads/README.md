# Chen and Kou (2009) — Credit Spreads, Optimal Capital Structure, and Implied Volatility with Endogenous Default and Jump Risk

Replication of Nan Chen and S. G. Kou (2009), *"Credit Spreads, Optimal Capital Structure, and Implied Volatility with Endogenous Default and Jump Risk"*, *Mathematical Finance*, Vol. 19, No. 3 (July 2009), pp. 343–378.

---

## Layout

```text
2009-chen-kou-jump-credit-spreads/
├── README.md
├── papers/    # Source PDF, formula reference, and paraphrased section notes (gitignored)
│   ├── Chen_Kou_2009_Credit Spread.pdf
│   ├── chen-kou-2009-formulas.md
│   ├── 00-front-matter.md ... 05-appendices-and-references.md
│   └── Chen-Kou-Credit-Spreads-2009.md
└── scripts/
    └── chen_kou_2009.py
```

---

## Methodology & Implementation

- **Double-exponential jump-diffusion & stationary debt (Section 2, Lemma 2.1):** Asset value $V_t$ follows eq. (2.1) with Poisson jump rate $\lambda$ and two-sided exponential log-jumps ($p_u, \eta_u, p_d, \eta_d$). Solving $G(x) = r + \beta$ yields exact positive roots $0 < \gamma_{1,\beta} < \eta_d < \gamma_{2,\beta}$ (real bisection for static claims; companion-matrix complex eigenvalues for Laplace inversion) and closed-form debt $D(V; V_B)$, firm value $v(V; V_B)$, equity $S(V; V_B)$, and bond Laplace transform $\hat{B}(\beta)$.
- **Endogenous default & optimal capital structure (Section 3.1, Theorem 3.1 & Appendix B):** Solves the two-stage problem (3.1)–(3.3): optimal default barrier $V_B^* = \epsilon P$ satisfies smooth pasting $\partial S/\partial V|_{V_B^*} = 0$, local convexity $\partial^2 S/\partial V^2|_{V_B^*} \ge 0$ (Remark B.1), and the recovery bound (2.4)/(3.4); optimal debt $P^*$ uniquely maximizes the concave firm value $v(V; \epsilon P)$.
- **Credit spreads & short-maturity limit (Section 3.2, Theorem 3.2):** Inverts the bond-price Laplace transform via the Abate–Whitt (1992) Euler algorithm, solves for yield $\nu(T)$ and spread $\nu(T) - r$, and verifies convergence to the strictly positive short-maturity limit $\lambda p_d (V_B/V)^{\eta_d}[1 - \frac{\alpha V_B}{P}\frac{m+r}{m+\rho}\frac{\eta_d}{\eta_d+1}]$ as $T \to 0$.
- **Equity options, CDS & EDS (Sections 3.3–3.5, Propositions 3.1–3.2):** Prices European equity calls (eq. 3.5) and Black–Scholes implied volatility smiles via Monte Carlo with the average dividend yield $d = r + \ln(S_0/E[S_T])/T$ (fn. 12), and prices CDS and EDS spreads via Euler Laplace inversion of $A_1(t)$–$A_5(t)$ and equity trigger $V^* = S^{-1}(S^*)$.

---

## Verification

Run the zero-dependency Python stdlib suite from the repository root:

```bash
python projects/dynamic-corp-finance/2009-chen-kou-jump-credit-spreads/scripts/chen_kou_2009.py
```

All verification checks pass against the paper's theorems, Table 3.2, and Figures 3.1–3.6:
- **Table 3.2 (all 192 entries / 144 distinct cells):** Pure Brownian and Case B match printed $P^*/V_0$ within `0.0278` pp (Brownian `< 0.005` pp). Under Table 3.1's printed Case C $p_u = 0.25$, max difference is `0.2124` pp; setting $p_u = 0.50$ reproduces all 72 Case C entries within **`0.0050` pp** (documented published-table erratum).
- **Theorem 3.1 & Remark B.1 ($P = 30$, $\sigma = 0.2, 0.3, 0.4$):** Smooth pasting ($|\partial S/\partial V| \le 1.6 \times 10^{-6}$), local convexity ($\partial^2 S/\partial V^2 > 0$), and bound (2.4) verified; printed barriers `21.6947, 19.5422, 17.3502` match Case C (`21.6949, 19.5423, 17.3503`).
- **Theorem 3.2 & Figures 3.1, 3.2, 3.5, 3.6:** Short-maturity spreads at $T = 0.01$ yr match the Theorem 3.2 limit within `< 5` bp; short-maturity credit spread decreases in $\sigma$ (`42.09 -> 36.99 -> 32.47` bp at $T = 0.25$ yr); Figure 3.1 Row 1 ($p_d = 0.75$) reproduces upward, humped, and downward curves (`34.8 / 312.8 / 1251.1` bp at $T \to 0$); Figure 3.2 ($\lambda = 0.26$, $\sigma_{\text{total}} = 40\%$) reproduces the upward speculative curve (`135.3 -> 181.7` bp at 1y–14y).
- **Propositions 3.1–3.2 & Section 3.3:** Case B ($P = 30$, 5y) yields bond spread `86.93` bp, CDS `87.58` bp, EDS ($S^* = 30\% S_0, w = 0.5$) `282.17` bp ($V^* = 47.62$); MC smoke check ($4,000$ paths, $T = 0.25$ yr) reproduces the two-sided implied volatility smile (`0.458 > 0.327 < 0.414`).
