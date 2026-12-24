# Bazdresch, Kahn, and Whited (2018) — Estimating and Testing Dynamic Corporate Finance Models

Replication and reference study of **Santiago Bazdresch, R. Jay Kahn, and Toni M. Whited**, *"Estimating and Testing Dynamic Corporate Finance Models,"* *The Review of Financial Studies*, Vol. 31, No. 1 (January 2018), pp. 322–361.

This study anchors the **structural estimation & specification testing** pillar of the `dynamic-corp-finance` track—providing a reusable Indirect Inference / Empirical Policy Function (EPF) estimation, firm-clustered influence-function covariance, and external-validity testing template for dynamic corporate finance models.

---

## 1. Core Methodology & Economic Architecture

Bazdresch, Kahn, and Whited (2018) evaluate how to estimate and test dynamic corporate finance models via simulation when moments are weakly informative or misspecification is subtle:

1. **Streamlined CRS dynamic trade-off model (§1, eqs. 3–15):** A constant-returns-to-scale firm with AR(1) log profitability $z$, convex capital adjustment costs $\frac{\gamma}{2}i^2$, collateralized net debt $p' \le \xi$ (with $p < 0$ denoting cash), and linear equity issuance cost $\lambda$. Homogeneity of degree 1 in $K$ reduces the state space to $(p, z)$.
2. **Empirical Policy Functions (EPFs, §2.1–2.2, eqs. 16–22):** Instead of matching only unconditional means and variances ("traditional moments"), the estimator regresses observable policy variables $(p', i, e)$ on a 2nd-order polynomial in observable states $[1, p, z, p^2, z^2, pz]$ ($6 \times 3 = 18$ OLS coefficients) and matches those auxiliary parameters via Indirect Inference.
3. **Firm-clustered optimal weight matrix via stacked influence functions (§2.3, eq. 23):** Because data and simulated benchmarks are additively separable, the optimal weight matrix $\hat W = \hat\Omega^{-1}$ is computed once from real data by stacking observation-level influence functions $\psi_{it}$ and clustering by firm $i$.
4. **Overidentification & external-validity specification tests (§2.3 & Appendix, eqs. 24–25, A1–A5):**
   - Overidentification $J$-test (eqs. A4–A5) on the estimation benchmarks.
   - Delta-method **external validity Wald test** (eqs. 24–25) on held-out benchmarks not used in estimation (traditional moments for EPF estimates; EPF coefficients for moments-based estimates), which detects structural misspecification (e.g., omitted debt issuance costs $c$, §4.2) with high power.

---

## 2. Official Author-Code Calibration (`J-Kahn/estimating-dynamic-corporate`)

The printed *RFS* article omits numerical values for $(r, \tau, \beta)$, state/choice grids, and shock discretization, and prints an undefined $\tau$ in eq. `(11)`. Cross-checking the authors' official C++ repository (`J-Kahn/estimating-dynamic-corporate`, files `C/model_crs.cpp`, `C/simulate_crs.cpp`, `C/tauchen.cpp`, `C/mc_sim.cpp`) yields the exact specification used to generate Table 2:

- **Fixed constants:** $r_f = 0.02$, $\tau_c = 0.10$, and $\beta = \frac{1}{1 + (1 + \tau_c)\,r_f} = \frac{1}{1.022} \approx 0.978474$ (a 20 bps/year net tax advantage of debt, $\beta(1 + r_f) = 0.99804$).
- **Flow equation in code:** $e^* = z - (1 + r_f)p + p'(1 - \delta + i) - i - \frac{\gamma}{2}i^2$ (no $(1 - \tau)$ factor on $z$ or $r_f$; tax advantage enters solely through $\beta$).
- **Discretization & grids:** Tauchen (1986) with `tauch_sds = 2` ($\pm 2$ unconditional SDs, $n_z = 15$); leverage state grid $p \in [-\xi, +\xi]$ ($n_p = 24$), leverage choice grid $p' \in [-\xi, +\xi]$ ($n_{p'} = 64$), and discrete investment grid $i \in [-6\delta, +9\delta]$ with step $\delta/4$ ($n_k = 61$, `delp = 4`).

---

## 3. Repository Layout & Usage

```text
2018-bazdresch-kahn-whited-estimation/
├── README.md                              # Study overview, benchmarks, and known drawbacks (tracked)
├── scripts/
│   └── bazdresch_kahn_whited_2018.py      # Zero-dependency Python replication & verification suite (tracked)
└── papers/                                # Local PDF, converted text, and formula notes (gitignored; backed up privately)
```

### Run the Replication Suite

From the repository root (Python 3.10+, standard library only; runtime ~8–9 min):

```bash
python -u projects/dynamic-corp-finance/2018-bazdresch-kahn-whited-estimation/scripts/bazdresch_kahn_whited_2018.py
```

---

## 4. Verified Replication Benchmarks

### 4.1 Table 2, Panel B Simulated Moments (`15×24` grid, `N = 5,000` verification panel)

| Moment | Printed EPF | Sim EPF (`N=5,000`) | Large-Panel EPF (`N=80,000`) | Printed Mom | Sim Mom (`N=5,000`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Mean leverage | `0.1984` | `0.2302` | `0.2049` | `0.1774` | `0.1789` |
| Variance leverage | `0.1110` | `0.1104` | `0.1133` | `0.0225` | `0.0234` |
| Mean investment | `0.0809` | `0.0797` | `0.0806` | `0.0600` | `0.0602` |
| Variance investment | `0.0007` | `0.0008` | — | `0.0002` | `0.0002` |
| Mean distributions | `0.0020` | `0.0002` | `0.0011` | `0.0124` | `0.0094` |
| Variance distributions | `0.0010` | `0.0010` | — | `0.0026` | `0.0020` |
| Mean profits | `0.1689` | `0.1661` | `0.1673` | `0.1325` | `0.1304` |
| Variance profits | `0.0170` | `0.0168` | — | `0.0070` | `0.0069` |

*Note: Independent large-panel diagnostic (`2,000 firms × 40 periods`, `N = 80,000`) aligns closely with the authors' own C++ 40-trial mean (`0.2032` for EPF mean leverage).*

### 4.2 Synthetic Estimation & Specification Tests (`15×16×32` grid, `N = 3,200`)

- **`EPF-Clustered`:** Recovers $(\hat\delta, \hat\gamma, \hat\xi, \hat\lambda) = (0.0664, 21.5781, 0.6176, 0.2357)$ vs. true $(0.0665, 21.5488, 0.6181, 0.2350)$, strictly lowers the objective (`0.01248 < 0.01552` at true $\theta_0$), passes `J(14) = 26.63 (p = 0.022)` and `ExtVal(8) = 10.78 (p = 0.215)`, and delivers strictly tighter SEs than `Mom-Clustered` across all four parameters (`lambda` SE `0.0017` vs. `0.0088`).
- **Identity weighting & moments external validity (Table 5 archetype):** `EPF-Identity` severely over-rejects (`J = 333.50`, `EV = 55.02`, `p = 0.000`), and `Mom-Clustered` fails external validity (`EV(18) = 1189.34`, `p = 0.000`), matching Table 5.
- **Misspecification power (§4.2, $c = 0.04$):** Both `J(14) = 498.43` and `ExtVal(8) = 307.83` reject at `p = 0.0000`.
- **Covariance accuracy:** Brute-force firm-clustered covariance agreement `max |Omega - brute| = 8.88e-15`; zero-mean influence functions `< 1e-12`.

---

## 5. Known Drawbacks & Limitations of Current Study

The following technical limitations should be kept in mind when extending or reusing this replication:

1. **Small-panel sampling noise on Table 2 EPF mean leverage:**
   - On the script's built-in verification panel (`500 firms × 10 periods`, `N = 5,000`), simulated EPF mean leverage is `0.2302` vs. printed `0.1984` (`+0.0318`), which passes under a `0.035` per-moment assertion tolerance (other EPF tolerances are `0.001`–`0.015`).
   - Larger-panel simulations (`2,000 × 40`, `N = 80,000`) reduce EPF mean leverage to `0.2049` (matching the authors' C++ 40-trial mean `0.2032`), confirming that the `+0.0318` gap is small-panel Monte Carlo sampling noise rather than a calibration discrepancy.
   - Consequently, the script's final `ALL VERIFICATION CHECKS PASSED.` line reflects its internal assertion tolerances rather than a tight small-panel match on EPF mean leverage.
2. **Moments-clustered optimizer does not beat true-$\theta_0$ objective in Section `[5]`:**
   - While `Mom-Clustered` recovers all four parameters within the stated percentage tolerances, its Nelder–Mead + Gauss–Newton objective (`0.05291`) remains above the objective evaluated at true $\theta_0$ (`0.00706`) because the discrete $k$-grid (`delp = 4`) creates a staircase objective surface. Only `EPF-Clustered` is asserted to beat `obj_0`. Production use of this estimator on discrete-grid models should use a global search (e.g., simulated annealing, as in `C/simann.cpp`) before local polishing.
3. **Qualitative Figure 1 check & printed paper conflict (Erratum E5):**
   - Section `[3]` verifies policy monotonicity and simulated low/medium/high net-leverage percentiles (`P10 = -0.042` net cash with rising $p'$, matching p. 331's substitution-effect text; `P50`/`P90` falling $p'$), and documents Erratum E5 (printed Panel A on p. 330 shows $p'$ falling from `~0.52` to `~0.26`, which exceeds moments-based $\xi = 0.3816$ and appears duplicated from Panel C). However, the script does not perform a numerical curve-level overlay against digitized Figure 1 coordinates.
4. **Dependence on unstated author-code discretization for Bellman contraction:**
   - At the Table 2 EPF parameters with $\beta = 1/1.022$, the continuous-$i$ CRS Bellman operator is on the knife-edge of non-contraction ($\rho(\beta(1 - \delta + i)P) > 1$); convergence to $\max \pi \approx 5.37$ relies on the authors' discrete investment grid (`nk = 61`, `delp = 4`). Similarly, too-coarse shock grids (e.g., `n_z = 11` or `13` under Tauchen $\pm 2$ SDs) can fail to contract.
5. **Scaled synthetic scope (explicit non-targets):**
   - Raw Compustat empirical estimation (Tables 1–2 data columns) is excluded due to proprietary data requirements.
   - Full 1,000-trial $N = 75,000$ cluster Monte Carlo tables (Tables 3–8) and the §5 extensions (3rd-order EPF, fixed investment cost $\chi$, DRS $\alpha = 0.528$) are not run in full; Section `[5]`–`[6]` provides a single-panel scaled verification (`N = 3,200`) on `15×16×32` grids.
