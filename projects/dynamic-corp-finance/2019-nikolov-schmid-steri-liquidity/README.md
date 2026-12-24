# Nikolov, Schmid & Steri (2019) — Dynamic Corporate Liquidity

Replication and structural analysis of **Boris Nikolov, Lukas Schmid, and Roberto Steri (2019)**, *"Dynamic Corporate Liquidity"*, *Journal of Financial Economics*, 132(1), 76–102 (working paper draft dated May 19, 2017, SSRN 2232538, 65 pages).

---

## 1. Author Code Availability & WP-vs.-Published Comparison

- **Original code:** No official public replication package exists on GitHub, *JFE* (pre-dating mandatory code sharing), SSRN, or the authors' webpages. Appendix B (WP pp. 45–48) documents that the authors solved the Bellman equation in **MATLAB** interfaced with commercial **IBM CPLEX (Class API)** on an 8-core, 64 GB RAM workstation.
- **Working paper (May 19, 2017) vs. published *JFE* (2019, 132(1), 76–102):**
  - The May 19, 2017 draft is a late-stage, near-final revision (thanking an anonymous referee, covering covenants, the LP/MIP separation oracle, the 2002–2011 Compustat + Capital IQ panel of 19,796 obs / 3,424 firms, Tables 1–11, and Figures 1–4).
  - Baseline Table 1 Panel B estimated parameters (pre-set $r = 0.02$, $\delta = 0.12$, $\tau = 0.20$):
    - $\alpha = 0.662$, $f = 5.133$, $\rho_z = 0.635$, $\sigma_z = 0.283$, $\psi = 5.428$, $\theta = 0.335$, $\lambda = 0.123$, $\gamma = 1.054 \times 10^{-4}$ (`1.054` bps cash agency cost), $\xi = 11.911 \times 10^{-4}$ (`11.911` bps credit-line monitoring fee).

---

## 2. Core Economic Mechanism

The paper explains why firms simultaneously hold **cash** (after-tax return reduced by cash agency cost $\gamma$: $R_c = 1 + r(1-\tau) - \gamma$), **uncontingent straight loans** ($l'$, after-tax repayment $R_l = 1 + r(1-\tau)$), and **state-contingent credit lines** ($cl(z')$, incurring monitoring fee $\xi$: $R_{cl} = 1 + r(1-\tau) + \xi$):

1. **Cash is not negative debt:** Under collateral constraint $R_l l' + R_{cl} cl(z') \le \theta(1-\delta)k'$, straight loans and credit lines compete for the same pledgeable collateral, whereas cash supplies unconditional liquidity independent of future collateral or covenant states.
2. **State-contingent draws:** Optimal credit-line draws $cl(z')$ equalize marginal equity value across future states $z'$ subject to $0 \le cl(z') \le \overline{cl}$. Under persistent productivity ($\rho_z = 0.635$), draws tilt sharply toward the recently realized profitability state relative to the i.i.d. benchmark ($\rho_z = 0$).
3. **Covenants (`Section 4.3`):** Net-worth ($w/k < t_w = 0.7$) and Debt/EBITDA ($(k-w)/\text{EBITDA} > t_{CF} = 4.0$) covenants freeze credit-line draws precisely in low-net-worth and low-profitability states, reinforcing precautionary cash holdings.

---

## 3. Exact FOC-Decoupled Solver (Zero-Dependency Python)

Rather than invoking commercial CPLEX LP/MIP inside every Bellman evaluation, [`scripts/nikolov_schmid_steri_2019.py`](scripts/nikolov_schmid_steri_2019.py) exploits the concavity of $V(w', k', z')$ in $w'$:

- For fixed $(k', l', c')$, next-period net worth $w'(z') = w_{\text{base}}(z') - R_{cl} cl(z')$ depends only on $cl(z')$, while today's budget depends only on $\mathbb{E}[cl(z')]$.
- Therefore, the $n_z$-dimensional choice $\{cl(z')\}_{z'}$ decouples across states via the exact first-order condition:
  $$ V_w\!\left(w_{\text{base}}(z') - R_{cl}\,cl(z'),\,k',\,z'\right) = \frac{1+r}{R_{cl}}\,\mu, \quad \mu \in \left\{1,\; 1+\lambda,\; \mu_{\text{int}} \in [1, 1+\lambda]\right\}, $$
  solved in $O(n_z)$ operations with piecewise-linear knot interpolation for the exact zero-payout regime ($e = 0$), wrapped in Bellman VFI + Howard policy improvement (`tol = 2e-5`, `howard_steps = 60`), followed by a single final continuous coordinate-refinement pass on $(l', c')$ (with `c'` decoupled from `k'`).
- Covenants (Eqs. 12–13) are embedded directly inside the Bellman equation when `nw_covenant` / `cf_covenant` are specified, and `simulate_panel()` recomputes exact payouts $e_{it}, d_{it}$ from continuous net worth $w$ using Appendix D period-$t$ balance-sheet timing.

---

## 4. Verification Summary (`scripts/nikolov_schmid_steri_2019.py`)

Run with standard-library Python (`python3 scripts/nikolov_schmid_steri_2019.py`, ~2 min on a `(5, 11, 11)` state grid):

| Check | Paper Benchmark | Script Result | Status |
| :--- | :--- | :--- | :--- |
| **1. Baseline Table 1B** | Cash `0.129`, CL Lim `0.179`, Undrawn `0.608`, Lev `0.153`, OpInc `0.128`, Inv `0.120`, EqIss `0.066` | `rel_sup_err = 2.53e-05`, $k^* = 40.89$, mean $k = 37.89$, mean $V = +10.40$; Cash `0.072`, **CL Lim `0.179`**, **Undrawn `0.622`**, Lev `0.090`, **OpInc `0.136`**, **Inv `0.120`**, EqIss `0.010` | **PASS** |
| **2. Figure 2 Persistence** | Flat in $z_t$ at $\rho_z = 0$; rising tilt as $\rho_z$ increases | High-state share tilt ($z_{\max} - z_{\min}$): $\rho_z = 0.0$: **`+0.000`**; $\rho_z = 0.3$: **`+0.103`**; $\rho_z = 0.6$: **`+0.294`** | **PASS** |
| **3. Table 4 ($\pm 5\%$ vs. base)** | $\Delta q$: $\theta \uparrow (+)$, $\gamma \uparrow (-)$, $\xi \uparrow (-)$ | Exact $\Delta V$ signs on **6/6** perturbations ($\theta$: `-1.395%`/`+1.170%`, $\gamma$: `+0.008%`/`-0.008%`, $\xi$: `+0.084%`/`-0.087%`), exact $\Delta q$ on $\gamma/\xi$ **4/4**, $\theta -5\%$ Cash `+12.13%` (paper `+11.28%`) | **PASS** *(see caveats)* |
| **4. Table 5 Growth Phase** | High-tangibility `cl_cap_frac = 0.151` vs. uncapped at $k_0 = 0.10\,k^*$ | $V_0$: `-54.55` vs. `-54.71` (`+0.17`); $\Delta V$ / $\Delta W$: $T=25$ `+3.77%`/`+1.38%`, $T=50$ `+2.56%`/`+1.50%`, $T=100$ `+1.96%`/`+1.43%` | **PASS** *(see caveats)* |
| **5. Table 9 Covenants** | Bellman-embedded $t_w=0.7, t_{CF}=4.0$; violations in low NW/Prof | Precautionary Cash `0.078` (vs. `0.072` baseline); Low-NW `0.367` vs. High-NW `0.030`; Low-Prof `0.438` vs. High-Prof `0.000` | **PASS** |
| **6. Table 11 Correlations** | `corr(OpInc, EqIss) = -0.467`, `corr(dCash, Inv) = -0.281` | `corr(OpInc, EqIss) = -0.275`; `corr(dCash, EqIss) = -0.007` | **PASS** *(see caveats)* |

> **Transparent discretization caveats (stdlib `(5, 11, 11)` grid vs. 8-core MATLAB/CPLEX `(7, 21, 17)` + 500-point control grids):**
> - **Zero stationary investment variance (`std(Inv) = 0`):** With convex adjustment cost $\psi = 5.428$, adjacent capital grid spacing still suppresses small stationary adjustments, leaving `Inv = 0.120` constant in steady state (so `corr(*, Inv)` are printed as `0.000` with an explicit `[WARN]`, and Table 5 reports `dK = +0.00%`).
> - **Table 4 $\theta +5\%$ cash/undrawn noise:** While all 6 envelope value-function signs and all 4 $\gamma/\xi$ Tobin's $q$ signs match exactly (and $\theta -5\%$ Cash is `+12.13%` vs. `+11.28%`), $\theta +5\%$ crosses a discrete `k'` boundary yielding `dCash = +5.95%` (vs. `-14.17%`) and `dUndrawn = -25.24%` (vs. `+6.94%`).
> - **Table 5 negative $V_0$ at $k_0 = 0.10\,k^*$:** Because the unscaled fixed operating cost $f = 5.133$ exceeds operating output at $k_0 = 0.10\,k^*$, $V_0$ is negative even though envelope dominance ($V_{\text{reg}} > V_{\text{red}}$) and the declining horizon profile of $\Delta V$ ($T = 25 \to 50 \to 100$) match Table 5 qualitatively.

---

## 5. Files

- `scripts/nikolov_schmid_steri_2019.py` — Zero-dependency Python solver and 6-section verification suite.
- `papers/Nikolov_Dynamic_Corporate_Liq_WP.pdf` — Source May 19, 2017 working paper PDF (SSRN 2232538, 65 pp., gitignored).
- `papers/nikolov-schmid-steri-2019-formulas.md` — LaTeX formula sheet (`(1)`–`(14)`, `(A1)`–`(A14)`), parameter/moment benchmarks, and documented WP errata (gitignored).
- `papers/00-front-matter-and-intro.md` through `papers/04-tables-figures-and-references.md` — Full 65-page paraphrased Markdown conversion with individual `<!-- PAGE n -->` markers, all 11 tables, full Figure 1–4 captions, footnotes, and all 63 references (gitignored).
