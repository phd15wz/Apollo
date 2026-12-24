# Nikolov & Whited (2014) — Agency Conflicts and Cash: Estimates from a Dynamic Model

**Citation:** Boris Nikolov and Toni M. Whited (2014), "Agency Conflicts and Cash: Estimates from a Dynamic Model," *The Journal of Finance*, Vol. 69, No. 5, pp. 1883–1921.

---

## Core Economic Ideas

- **Dynamic agency & cash holdings:** Extends a standard neoclassical dynamic investment and precautionary-cash model with three managerial agency frictions: (1) limited managerial equity ownership ($\beta \in (0, 1)$), (2) linear profit-sharing / size-based bonus compensation ($\alpha \in (0, 1)$), and (3) private-benefit resource diversion / tunneling ($s$) out of both operating profits and the stock of cash.
- **Cash Euler wedge (Eqs. 9–10):** Because the manager can divert liquid cash at rate $s$ without sharing that private benefit proportionally to $\beta$, tunneling reduces the manager's effective carrying cost of cash by $s(1+r)/\beta$ ($\approx 20.0\text{ bps/yr}$ under Full estimates) against the interest tax drag $r\tau$ ($22.0\text{ bps/yr}$), leaving a net carrying cost of only $\approx 1.98\text{ bps/yr}$.
- **Empirical identification (SMM & stacked influence functions):** Estimates 8 structural parameters ($\phi, \sigma_v, \rho, \theta, a, \delta, s, \alpha$) via Simulated Method of Moments across 16 real, financial, valuation, and compensation moments (1992–2008 Compustat/ExecuComp panel; $r = 0.011$, $\tau = 0.20$, $\beta = 0.051$), and introduces a cross-model Wald test via Erickson & Whited (2002) stacked influence functions (Appendix A.2, Eqs. A1–A4).
- **Headline counterfactuals (Table VIII):** Cash holdings are highly elastic to tunneling $s$ ($\pm 33\text{–}35\%$ for a $\pm 5\%$ shift in $\hat{s}$) with modest value loss ($\approx 3.2\text{–}3.3\%$), whereas profit-sharing $\alpha$ drives larger firm-value loss ($\approx 4.5\text{–}4.7\%$) via real investment distortion with much smaller cash sensitivity.

---

## Layout

- `scripts/nikolov_whited_2014.py` — Zero-dependency Python stdlib implementation of Eqs. (1)–(10) and Appendix A.1–A.2: Tauchen (1986) log-AR(1) discretization, sub-grid Bellman VFI with Howard improvement and bilinear interpolation (`n_k = 15`, `n_c = 7` on `[0, k*]`, `n_e = 7`, `n_sub = 5`, `vfi_tol = 1e-7`), continuous-state panel simulation with within-firm variances (Appendix A.2.3), Table IV / Table VIII comparisons, and Appendix A.2 SMM recovery with synthetic-covariance sandwich SEs and cross-model Wald sanity check.
- `papers/` *(gitignored)* — Source PDF, approved full-text paraphrased Markdown conversions (`00`–`06` and combined), and `nikolov-whited-2014-formulas.md`.

---

## Verification Summary & Replication Caveats

Run `python scripts/nikolov_whited_2014.py` (exits with code `0`, `u_err ~ 8.1e-8`, `v_err ~ 9.9e-8`):

### Part A — Verified Benchmarks (Passed)
- **Analytical identities:** Log-shock support $[-1.495, +1.495]$ matches Figure 1 (`[-1.49, +1.49]`); Eq. (7) agency capital bound $\bar{k} > k^*$; cash Euler wedge Eq. (9) (`1.01938`) > Eq. (10) (`1.01748`).
- **Real, valuation, and second-moment Table IV benchmarks (No Agency / Full):**
  - Average investment $I/k$: `0.1271 / 0.1322` (Table IV: `0.127 / 0.131`).
  - Within-firm variance of investment: `0.0047 / 0.0027` (Table IV: `0.006 / 0.003`).
  - Serial correlation of investment: `0.4608 / 0.5771` (Table IV: `0.428 / 0.549`).
  - Serial correlation of cash: `0.9185 / 0.9583` (Table IV: `0.918 / 0.936`); Full within-firm variance of cash: `0.0030` (`0.004`).
  - Average profits (`0.1471` vs. `0.148`), serial correlation of profits (`0.611 / 0.724` vs. `0.626 / 0.707`), within-firm variance of Tobin's $q$ (`0.0227 / 0.0256` vs. `0.019 / 0.016`), and Full average bonus (`0.1105` vs. `0.111`).
- **Table VIII tunneling and joint counterfactual signs:** All 4 tunneling and joint rows match both Tobin's $q$ and cash-change signs (`-5% s`: `+3.96% / -30.06%` vs. `+3.30% / -33.15%`; `+5% s`: `-5.09% / +37.59%` vs. `-3.19% / +34.95%`; `-5% both`: `+4.39% / -21.02%` vs. `+8.22% / -34.95%`; `+5% both`: `-2.52% / +7.20%` vs. `-7.73% / +40.74%`, noting the smaller cash magnitude on `+5% both`).
- **Appendix A.2 SMM & Wald algebra:** Synthetic `No Agency` SMM recovers $\hat{\phi} = 0.0854$ (true `0.0900`, synthetic-$\omega_h$ SE `0.0084`) and $\hat{\theta} = 0.9154$ (true `0.9150`, SE `0.0007`); stacked influence-function Wald test (Eqs. A2–A4) returns `0.0` for identical models and strictly positive $\chi^2(1)$ statistics for shifted models.

### Part B — Documented Unreproduced Printed Benchmarks
Under smooth sub-grid VFI of the printed Eqs. (1)–(8) with Table III parameters, the following printed Table IV and Table VIII values are **not** reproduced and are explicitly flagged `DIVERGES` in the script output:
1. **Average cash $c/(k+c)$:** Simulated `0.0635` (No Agency vs. `0.121`), `0.1721` (Full on `15x7x7x5` vs. `0.133`), and similarly below Table IV for Tunneling (`0.0586` vs. `0.132`) and Profit Sharing (`0.0684` vs. `0.107`). Because Full net cash carrying cost is only `1.98 bps/yr`, Full average cash is sensitive to discretization (falling to `~0.105` on `20x9x9x5` and `~0.070–0.082` on paper-like `25x7..11x11x10`).
2. **Gross external finance $f/(k+c)$ and distributions $d/(k+c)$:** Net cash flow $E[(d - f(1-\phi))/(k+c)]$ matches Table IV (`0.0203` vs. `0.0160` in Full), yet firms rarely exhaust cash to pay $\phi = 4.3\%\text{–}9.0\%$, leaving gross $f/(k+c)$ near `0.0007–0.0009` (vs. `0.024–0.031` across Table IV) and gross $d/(k+c)$ near `0.019–0.021` (vs. `0.039–0.045`).
3. **Isolated $\pm 5\%$ $\alpha$ cash signs (Table VIII):** Because $V$ is flat in cash (p. 1914) and 5% of $\hat{\alpha}$ is only `0.000375`, both isolated $\alpha$ cash changes diverge in sign on the default grid (`+1.01%` vs. `-3.16%`; `-2.64%` vs. `+1.27%`).

### Implementation Limitations
- **Grid & simulation resolution:** To stay tractable in zero-dependency pure Python, the solver uses a coarser discretization (`15×7×7` with `5` intermediate sub-grid choices and discrete Markov shock transitions) than Appendix A.1 (`25×7×11` with `10` intermediate choices and a 120-point interpolated shock grid for simulation).
- **Clean-benchmark cash floor:** Under smooth sub-grid VFI at $\phi = 0.043$, the no-agency benchmark holding Full technology fixed ($\beta = 1, \alpha = s = 0$) holds `0.000` cash because interest tax drag ($r\tau = 22\text{ bps}$) exceeds $\phi \Pr(d^{*\prime} < 0)$ (unlike Figure 1's vanilla panel), so the Full-vs.-clean cash comparison is directional only.
- **Synthetic SMM/Wald covariance:** Both the SMM sandwich standard errors and the cross-model Wald check use a synthetic diagonal moment covariance $\omega_h = 0.01 I$ rather than an empirical or simulated panel covariance matrix.

### Paper Errata Noted
- **Eq. (8), p. 1890:** Prints $dq(\varepsilon, \varepsilon)$ instead of $dq(\varepsilon', \varepsilon)$.
- **Section I.E, p. 1891:** Prose states "the right side of (10) exceeds the right side of (9)" for $r > s$ and $\beta < \tau$; algebraically, the RHS of Eq. (9) exceeds Eq. (10).
- **Section I.F, p. 1892:** Prints investment ratio as $(k' - (1 - d)k)/k$ (`d` instead of $\delta$).
- **Section I.G, p. 1895:** Prose says increasing convex adjustment cost $a$ increases cash holdings, contradicting the next sentence and Figure 2.
- **Section III.A, p. 1898:** Prints $\sigma_\varepsilon$ where Eq. (1) and Tables III/V–VII use $\sigma_v$.
- **Table VI Panel B, p. 1910:** Labels the second subperiod `2000 to 2007` instead of `2000 to 2008`.
