# Leland (1994) — Corporate Debt Value, Bond Covenants, and Optimal Capital Structure

Replication and reference study of **Hayne E. Leland**, *"Corporate Debt Value, Bond Covenants, and Optimal Capital Structure,"* *The Journal of Finance*, Vol. 49, No. 4 (September 1994), pp. 1213–1252.

This study serves as a **foundational benchmark and research archetype** for the `dynamic-corp-finance` track—both for its continuous-time modeling logic and for its clarity of academic exposition.

---

## 1. Core Economic & Mathematical Architecture

Leland (1994) unifies **risky debt pricing** and **optimal capital structure** in a single closed-form continuous-time framework by assuming asset value $V_t$ follows a constant-volatility diffusion and debt promises a perpetual coupon $C$.

1. **Time-independent valuation (Section I):** Setting $F_t = 0$ collapses the contingent-claims PDE to an Euler ODE whose general solution is $F(V) = A_0 + A_1 V + A_2 V^{-X}$ with structural exponent $X = 2r/\sigma^2$ (or eq. 34 with proportional payout $d > 0$). Every corporate claim—debt $D(V)$, bankruptcy costs $BC(V)$, tax shields $TB(V)$, total firm value $v(V)$, and equity $E(V)$—is priced from the same discounted first-passage factor $p_B = (V/V_B)^{-X}$.
2. **Unprotected debt & endogenous default (Sections II–III):** Without covenants, equityholders choose the default trigger $V_B$ to maximize equity subject to limited liability, pinned down by the **smooth-pasting** condition $E'(V_B) = 0$:
   $$ V_B = \frac{(1 - \tau) C}{r + 0.5\sigma^2}. $$
   Because $V_B$ responds endogenously to $(\sigma^2, r, \tau, C)$, distressed ("junk") debt exhibits counterintuitive sign reversals (higher volatility or risk-free rates can raise debt value by delaying default), and optimal leverage $L^* = D^*/v^*$ is solved in closed form.
3. **Protected debt & positive net-worth covenants (Sections IV–V):** Setting $V_B = D_0$ (a continuously monitored positive net-worth covenant, or rolled-over short-term credit) eliminates junk-bond sign reversals, lowers optimal leverage and firm value in the frictionless benchmark, and turns equity from a **convex** to a **concave** function of $V$.
4. **Calibration & extensions (Section VI, Appendix A):** The paper tests the baseline against U.S. historical norms and relaxes four assumptions sequentially—loss of tax shields below $V_T$ (VI.A), proportional cash payouts $d$ (VI.B), deviations from absolute priority $b$ (VI.C), and all four combined (VI.D)—bringing leverage, yield spreads, and equity volatility in line with empirical magnitudes.
5. **Agency & restructuring implications (Sections VII–VIII, Appendix B):**
   - **Asset substitution (Table IV):** Under unprotected debt, convex equity rewards increasing $\sigma$ at debtholders' expense; under protected debt, concave equity removes the risk-shifting incentive, which can make protected debt value-maximizing ex ante despite smaller tax shields.
   - **Debt overhang & repurchase externality:** Current debtholders resist marginal debt issuance (dilution), while current shareholders resist marginal debt repurchases financed by new equity (windfall quality gain to remaining bondholders)—motivating discrete debt renegotiation or convertible exchanges.

---

## 2. Why This Paper Is a Model for Our Future Research

- **Minimalism with maximum yield:** One deliberate modeling choice (infinite-maturity / time-independent claims) turns a numerical PDE problem into transparent closed-form equations where every comparative static can be proved and interpreted.
- **Sharp institutional contrast:** Comparing two clean boundary conditions (endogenous smooth-pasting $V_B$ vs. covenant $V_B = D_0$) directly generates testable distinctions between long-term bonds and rolled-over short-term credit, and between investment-grade and junk debt.
- **Disciplined confrontation with data:** Rather than hiding where the frictionless baseline overshoots empirical leverage (75% vs. <40%), Section VI diagnoses the gap transparently and isolates the incremental effect of each realistic friction.
- **Expository craft:** Compact comparative-static sign tables (Tables I–III), clean numerical base cases ($V = 100$), and self-contained dollar illustrations (Table IV, Section VIII) make every theoretical mechanism immediately verifiable.

---

## 3. Repository Layout & Usage

```text
1994-leland-capital-structure/
├── README.md                # Study overview and replication summary (tracked)
├── scripts/
│   └── leland_1994.py       # Zero-dependency Python replication & verification suite (tracked)
└── papers/                  # Local PDF & converted Markdown notes (gitignored; backed up privately)
```

### Run the Replication Suite

From the repository root (Python 3.10+, standard library only):

```bash
python projects/dynamic-corp-finance/1994-leland-capital-structure/scripts/leland_1994.py
```

---

## 4. Verified Replication Benchmarks

Base-case parameters: $V_0 = 100$, $\sigma = 20\%$, $r = 6\%$, $\tau = 35\%$, $\alpha = 50\%$.

| Benchmark | Paper (Leland 1994) | Replicated (`leland_1994.py`) |
| :--- | :---: | :---: |
| **Unprotected base:** $C^*$, $V_B^*$, $v^*$ | \$6.50, \$52.8, \$128.4 | \$6.50, \$52.82, \$128.44 |
| **Unprotected base:** $L^*$, spread, $\sigma_E$ | 75%, 75 bps, 57% | 75.0%, 75.3 bps, 57.3% |
| **Protected base:** $C^*$, $V_B^* = D_0^*$, $v^*$ | \$3.26, \$50.6, \$113.3 | \$3.26, \$50.61, \$113.29 |
| **Protected base:** $L^*$, spread, $\sigma_E$ | 45%, 45 bps, 34% | 44.7%, 44.7 bps, 33.8% |
| **Table IV ($\sigma=20/40/60\%$):** Unprotected $E$ | \$32.1 / \$45.9 / \$59.1 | \$32.2 / \$46.0 / \$59.2 |
| **Table IV ($\sigma=20/40/60\%$):** Protected $E$ | \$62.7 / \$55.5 / \$52.5 | \$62.7 / \$55.5 / \$52.5 |
| **Sec. VI.A ($V_T = 60 + 6C$):** $C^*$, $L^*$, spread | \$5.08, 65%, 61 bps | Verified within tolerance |
| **Sec. VI.B ($d = 0.0065C + 0.01$):** $L^*$, spread, $v^*$ | 64%, 124 bps, \$122.0 | Verified within tolerance |
| **Sec. VI.C ($b = 0.10$):** $L^*$, spread | 72%, 75 bps | Verified within tolerance |
| **Sec. VIII Repurchase ($V: 100 \to 90$):** $v$, orig. $E$ | \$114.93 → \$115.60; \$23.14 → \$19.77 | \$114.92 → \$115.60; \$23.14 → \$19.78 |
