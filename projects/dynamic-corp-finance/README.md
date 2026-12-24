# Dynamic Corporate Finance

Replications and structural studies in dynamic corporate finance aimed at building a unified, quantitative **equity valuation framework** for Apollo.

Rather than siloing papers into rigid academic categories, each study contributes reusable mathematical, numerical, or empirical building blocks toward decomposing corporate equity value:

$$ \text{Equity Value} = \text{DCF}(\text{Assets-in-Place}) + \text{Growth Options} + \text{Tax Shields} - \text{Distress \& Financing Costs} - \text{Debt}. $$

---

## Research Roadmap (v0 Draft)

### Core Dimensions
1. **Capital Structure** — Tax shields, bankruptcy costs, endogenous default, covenants, and agency conflicts.
2. **Growth Opportunities** — Real options, irreversible investment, and valuation of high-growth / manufacturing & technology firms.
3. **Discounted Free Cash Flows (DCF)** — Industry-standard FCFF/FCFE valuation anchored to ROIC, growth, and cost of capital.
4. **Structural Estimation** — Calibration, parameter inversion (implied asset value/volatility), SMM, and indirect inference on firm-level data.
5. **Cash Holdings, Liquidity & Financing Frictions** — Costly external financing, cash buffers, and impulse/barrier control.
6. **Dynamic Refinancing & Debt Maturity** — Finite-maturity rollover risk and dynamic capital structure adjustment.
7. **Macro Risk & Endogenous Cost of Capital** — Time-varying risk premia, regime switching, and dynamic equity betas.

### Phased Plan

| Phase | Focus | Key Building Blocks & Target Papers | Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Mathematical & Numerical Foundations | Smooth pasting, super-contact, impulse/barrier control, first-passage & ergodic distributions (Dixit, 1993). Promote shared ODE/PDE/root-finding solvers to `tools/` via the Rule of Two. | Completed |
| **Phase 1** | Capital Structure & Debt–Equity Valuation | Perpetual debt & endogenous default (Leland, 1994) → finite-maturity rollover debt (Leland & Toft, 1996) → EBIT-driven dynamic upward refinancing (Goldstein, Ju & Leland, 2001) → two-sided jump risk, non-zero short spreads, CDS/EDS & IV smiles (Chen & Kou, 2009) → endogenous maturity & bad-state deleveraging (Dangl & Zechner, 2021) → no-commitment smooth leverage dynamics & maturity irrelevance (DeMarzo & He, 2021). | Completed |
| **Phase 2** | Growth Options, Intangibles & High-Tech Valuation | Endogenous equity beta & growth-option investment (Berk, Green & Naik, 1999); stochastic revenue-growth & cash-burn valuation (Schwartz & Moon, 2000); priority spreading & growth-option overhang (Hackbarth & Mauer, 2012); IST shocks & two-factor growth pricing (Kogan & Papanikolaou, 2014); intangible capital Total $q$ (Peters & Taylor, 2017); $Q+$ rents vs. intangibles (Crouzet & Eberly, 2023). | Completed |
| **Phase 3** | DCF Benchmark & Liquidity / Financing Frictions | Unified cash-holding & financing frictions (Bolton, Chen & Wang, 2011), dynamic agency & cash (Nikolov & Whited, 2014), dynamic cash vs. credit lines & covenants (Nikolov, Schmid & Steri, 2019), and auditable industry DCF + structural APV bridge (promoted to `tools/corp_finance/`). | Completed |
| **Phase 4** | Structural Estimation & Macro Credit Risk | Parameter inversion via transformed-data MLE (Ericsson & Reneby, 2005), Simulated Method of Moments & Indirect Inference / EPFs (Hennessy & Whited, 2007; Nikolov & Whited, 2014; Bazdresch, Kahn & Whited, 2018), and 9-state regime-switching macro risk premia & credit spreads (Chen, 2010). | Completed |

---

## Study Layout Convention

Each study follows `<year-authors-short-name>/` (see [projects/README.md](../README.md) for the v1.0 replication workflow):

```text
projects/dynamic-corp-finance/<year-authors-short-name>/
├── README.md # Study overview, benchmarks, and caveats (optional for medium/low-value papers)
├── papers/   # Source PDFs, converted Markdown notes, and LaTeX formula sheets (gitignored)
└── scripts/  # English-only Python replication and verification scripts
```

---

## Studies

| Folder | Citation | Status | Notes |
| :--- | :--- | :--- | :--- |
| `1993-dixit-smooth-pasting` | Dixit (1993), *The Art of Smooth Pasting*, Harwood Academic Publishers | Completed (v1) | Ch. 1–6 LaTeX formula reference and stdlib Python replication (fundamental quadratics, target zones, temporary suspension, menu costs, super-contact, OU power series, first-passage & stationary densities). |
| `1994-leland-capital-structure` | Leland (1994), *Journal of Finance* 49(4), 1213–1252 | Completed (v1) | Foundational research/writing archetype ([README](1994-leland-capital-structure/README.md)); endogenous default, protected vs. unprotected debt, Table IV asset substitution, Section VI variations (tax cutoff, net payouts, APR violations), and Section VIII debt repurchase externality. |
| `1996-leland-toft-debt-maturity` | Leland & Toft (1996), *Journal of Finance* 51(3), 987–1019 | Completed (v1) | Stationary finite-maturity rollover debt, endogenous default with tax cutoff ($V_T = C/\delta$), Table I & II credit-spread term structure and comparative statics, effective vs. Macaulay duration, physical default probabilities (eq. 15), and Section IV asset-substitution windows. |
| `1999-berk-green-naik-growth-options` | Berk, Green & Naik (1999), *Journal of Finance* 54(5), 1553–1607 | Completed (v1) | Endogenous systematic risk from asset turnover and growth options ([README](1999-berk-green-naik-growth-options/README.md)); discrete-time Vasicek & Jamshidian bond-option valuation (constant & stochastic $I$), state/observable expected-return decomposition ($b/P$, $1/P$), Table I–IV & Figure 1/6 replication. |
| `2000-schwartz-moon-internet-valuation` | Schwartz & Moon (2000), *Financial Analysts Journal* 56(3), 62–75 | Completed (v1) | High-growth stochastic revenue & mean-reverting growth-rate valuation for Amazon.com ([README](2000-schwartz-moon-internet-valuation/README.md)); closed-form Table 4 revenue distribution (all 100 cells <0.7%), Table 2 yearly bankruptcy profile, Eq. (16) volatility (106%), Table 3 sensitivities, $\eta_0$ sweep, and 8-variant ablation audit of the \$5,457M / \$12.42 level discrepancy. |
| `2001-goldstein-ju-leland-ebit` | Goldstein, Ju & Leland (2001), *Journal of Business* 74(4), 483–512 | Completed (v1) | EBIT-claim state space with personal/corporate taxes and coupon-dependent payouts, partial tax-shield loss ($V_* = 17C$, Appendix A), dynamic upward restructuring via scaling invariance, and full replication of Tables 1 (static) & 2 (dynamic). |
| `2005-ericsson-reneby-structural-mle` | Ericsson & Reneby (2005), *Journal of Business* 78(2), 707–735 | Completed (v1) | Transformed-data MLE (Duan 1994) vs. volatility restriction across BSM, Briys & de Varenne (1997), and Leland & Toft (1996) ([README](2005-ericsson-reneby-structural-mle/README.md)); profile log-likelihood, delta-method SEs, Table 1/3/4 benchmarks, and Appendix errata fixes. |
| `2007-hennessy-whited-external-financing` | Hennessy & Whited (2007), *Journal of Finance* 62(4), 1705–1745 | Completed (v1) | Discrete-time Bellman VFI with endogenous default, equilibrium risky-debt yields, and Appendix B SMM engine ([README](2007-hennessy-whited-external-financing/README.md)); exact Eq. (34) underwriting fees, $\chi^2(4)$ $p$-values, SMM Monte Carlo recovery, and documented forensic analysis of literal-model vs. Tables I & IV discrepancies. |
| `2009-chen-kou-jump-credit-spreads` | Chen & Kou (2009), *Mathematical Finance* 19(3), 343–378 | Completed (v1) | Double-exponential jump-diffusion with endogenous default ([README](2009-chen-kou-jump-credit-spreads/README.md)), full Table 3.2 replication (192 entries), Abate–Whitt Euler Laplace inversion for bond/CDS/EDS spreads, strictly positive short-maturity spread limits (Theorem 3.2), and MC equity-option implied volatility smiles. |
| `2010-chen-macro-credit-structure` | Chen (2010), *Journal of Finance* 65(6), 2171–2212 | Completed (v1) | 9-state Bansal–Yaron recursive-preference macro regime-switching dynamic capital structure ([README](2010-chen-macro-credit-structure/README.md)); exact $n=1$ benchmark (Table IV), Proposition 1 SDF (Table I), Jobert–Rogers (2006) $2n^2$ piecewise-ODE solver, countercyclical default losses, and Tables V–VI decomposition. |
| `2011-bolton-chen-wang-unified-q` | Bolton, Chen & Wang (2011), *Journal of Finance* 66(5), 1545–1578 | Completed (v1) | Cash–capital homogeneity reduction ([README](2011-bolton-chen-wang-unified-q/README.md)), RK4 shooting & bisection for liquidation/refinancing/credit-line regimes, dynamic hedging, stationary moments (Table II), and all 25 benchmark checks. |
| `2012-hackbarth-mauer-priority-investment` | Hackbarth & Mauer (2012), *Review of Financial Studies* 25(3), 747–796 | Completed (v1) | Pre-/post-investment claims with two-sided hitting probabilities ($\Delta(X), \Sigma(X)$), priority rules (equal, me-first, normative $\beta_0^*$), growth-option debt overhang, and replication of Tables 1 & 3 ([README](2012-hackbarth-mauer-priority-investment/README.md)). |
| `2014-kogan-papanikolaou-ist-growth` | Kogan & Papanikolaou (2014), *Journal of Finance* 69(2), 675–718 | Completed (v1) | Two-factor IST ($z_t$) vs. disembodied ($x_t$) growth-option model ([README](2014-kogan-papanikolaou-ist-growth/README.md)); closed-form project value, tridiagonal ODE solver for $G_1, G_2$, Gamma quadrature for $\Gamma$, weekly multi-panel simulation (Tables I, III–V, VII–X, XII), and disclosed $\rho_{\text{literal}} < 0$ calibration workaround. |
| `2014-nikolov-whited-agency-cash` | Nikolov & Whited (2014), *Journal of Finance* 69(5), 1883–1921 | Completed (v1) | Dynamic agency model of cash holdings ([README](2014-nikolov-whited-agency-cash/README.md)) with profit-sharing ($\alpha$), tunneling ($s$), and ownership ($\beta$); sub-grid Bellman VFI, within-firm moments, Table IV/VIII comparisons with explicit `MATCH`/`DIVERGES` diagnostics, and Appendix A.2 SMM + stacked influence-function Wald test. |
| `2017-peters-taylor-total-q` | Peters & Taylor (2017), *JFE* 123(2), 251–272 (2016 SSRN draft) | Completed (v1) | Two-capital intangible investment-$q$ model ([README](2017-peters-taylor-total-q/README.md)); Appendix B.1 `xsga - xrd - rdip` screen, B.2 pre-IPO PIM, Eqs. (9)–(15) Total $q$ proxies, Prediction 5 steady-state mix, and closed-form EJW (2014) 3rd-order cumulant estimator. |
| `2018-bazdresch-kahn-whited-estimation` | Bazdresch, Kahn & Whited (2018), *Review of Financial Studies* 31(1), 322–361 | Completed (v1) | Empirical Policy Functions (EPFs) & Indirect Inference ([README](2018-bazdresch-kahn-whited-estimation/README.md)); CRS trade-off model aligned to author C++ code, firm-clustered stacked influence-function covariance, Hansen $J$ & external-validity Wald tests, and Table 2/5 benchmarks. |
| `2019-nikolov-schmid-steri-liquidity` | Nikolov, Schmid & Steri (2019), *Journal of Financial Economics* 132(1), 76–102 | Completed (v1) | Dynamic corporate liquidity with cash, uncontingent debt, state-contingent credit lines & covenants ([README](2019-nikolov-schmid-steri-liquidity/README.md)); exact FOC-decoupled $O(n_z)$ credit-line solver replacing MATLAB/CPLEX, 5-part WP conversion, formula sheet, and Table 1B/4/5/9/11 + Figure 2 verification. |
| `2021-dangl-zechner-debt-maturity` | Dangl & Zechner (2021), *Review of Financial Studies* 34(12), 5796–5840 | Completed (v1) | Endogenous debt maturity & voluntary bad-state deleveraging ([README](2021-dangl-zechner-debt-maturity/README.md)); normalized-basis 3/4-region MPE solvers, all 6 Figure 2 $T^{\text{crit}}$ within `0.02y` (`23.86y`, `33.38y`, `15.49y`, `21.53y`, `37.16y`, `53.07y`), HJB residuals `~1e-17`, Eq. (17) FD check, Figs. 1/3–9, and fns. 26–27 verified. |
| `2021-demarzo-he-leverage-dynamics` | DeMarzo & He (2021), *Journal of Finance* 76(3), 1195–1250 | Completed (v1) | No-commitment smooth MPE & no-trade equivalence ([README](2021-demarzo-he-leverage-dynamics/README.md)), jump-diffusion & pari passu recovery extensions, path-dependent debt dynamics, maturity indifference, upwind ODE solver for $BC(y)$ (fn. 48), non-vanishing zero-leverage spreads, and Appendix D endogenous investment overhang. |
| `2023-crouzet-eberly-q-plus` | Crouzet & Eberly (2021 WP / 2023 *JF* 78(4), 1873–1916) | Completed (v1) | $Q+$ rents vs. intangible-capital decomposition ([README](2023-crouzet-eberly-q-plus/README.md)); 8 converted WP Markdown files (`00`–`07`), exact Eqs. (13)–(16) solver, Table 1–2 (18 columns) verification with `eq15_printed` vs. `result2_exact_i` forensic audit, Footnote 33 fixed-rents counterfactual, Results 3–7, and documented WP errata. |
| `tools/corp_finance` | Unified Valuation & Reporting Engine (Phases 0–4 Synthesis) | Promoted (v1) | Promoted under the Rule of Two after Oracle & Micron reuse ([README](../../tools/corp_finance/README.md)); auditable FCFF/FCFE + KP (2014) two-factor DCF, anti-double-counting APV bridge, and `AnalysisReportPayload v1.0` belief-space reporting stack (`U1`–`U16`, `V1`–`V15`). |
| `orcl-credit-equity-2026` | Oracle (`ORCL`) Credit & Equity Case Study (Dec 2026) | Completed (v1) | Live Grade A SEC 10-K/10-Q + FRED + Yahoo valuation of Oracle ([README](orcl-credit-equity-2026/README.md)); wires ER (2005) MLE, LT (1996), CK (2009), DH (2021) dilution, and KP (2014) two-factor DCF + APV bridge. |
