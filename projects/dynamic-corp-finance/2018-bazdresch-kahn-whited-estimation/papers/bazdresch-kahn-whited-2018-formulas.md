# Bazdresch, Kahn, and Whited (2018) — Formula & Benchmark Reference

**Citation:** Santiago Bazdresch, R. Jay Kahn, and Toni M. Whited (2018), "Estimating and Testing Dynamic Corporate Finance Models," *The Review of Financial Studies*, 31(1), 322–361.

---

## 0. Replication Target List & Verification Contract

Before running `scripts/bazdresch_kahn_whited_2018.py`, we commit to the following scope, assumptions, benchmarks, and numerical tolerances:

- **Equations to replicate:**
  - Streamlined CRS dynamic trade-off Bellman equation and constraints: `(3)`, `(4)`, `(5)`, `(7)`, `(8)`, `(10)`, `(11)`, `(12)`
  - Optimal policy characterization & Figure 1 diagnostics: `(13)`, `(14)`, `(15)`
  - Empirical Policy Function (EPF) observable transformation & 2nd-order polynomial OLS approximation: `(16)`–`(20)`
  - Indirect inference / SMM objective & firm-clustered optimal weight matrix via stacked influence functions: `(21)`–`(23)`
  - External validity specification test (delta-method influence function & Wald statistic): `(24)`–`(25)`
  - Asymptotic covariance matrices & overidentification $J$-tests (arbitrary and optimal weight matrices): `(A1)`–`(A5)`
  - Misspecified debt-issuance-cost extension ($c \min(p' - p, p')$ for $p' > \max(p, 0)$, §4.2)
- **Official calibration & numerical setup (from the authors' GitHub repository `J-Kahn/estimating-dynamic-corporate`):**
  - The printed paper states $r < 1/\beta - 1$ (p. 327) and writes $\tau$ in eq. `(11)` without printing numerical values for $(r, \tau, \beta)$, state grids, or shock discretization.
  - Cross-checking the authors' C++ source code (`C/mc_sim.cpp` L45–54, `C/model_crs.cpp` L16–17, L97–118, L155–208, `C/tauchen.cpp`) reveals the exact specification used to generate Table 2 and the Monte Carlo tables:
    - Fixed constants: $r_f = 0.02$, $\tau_c = 0.10$, and $\beta = \frac{1}{1 + (1 + \tau_c)\,r_f} = \frac{1}{1.022} \approx 0.978474$ (yielding a 20 bps/year net tax advantage of debt, $\beta(1 + r_f) = 0.99804$).
    - Flow equation in code (`C/model_crs.cpp` L161–177): $e^* = z - (1 + r_f)p + p'(1 - \delta + i) - i - \frac{\gamma}{2}i^2$ — **no** $(1 - \tau)$ factor on $z$ or $r_f$ (tax advantage enters through $\beta$).
    - Discretization & grids: Tauchen (1986) with `tauch_sds = 2` ($\pm 2$ unconditional SDs, $n_z = 15$); leverage state grid $p \in [-\xi, +\xi]$ ($n_p = 24$), leverage choice grid $p' \in [-\xi, +\xi]$ ($n_{p'} = 64$), and discrete investment grid $i \in [-6\delta, +9\delta]$ with step $\delta/4$ ($n_k = 61$, `delp = 4`).
    - Note on continuous vs. discrete $i$: at the Table 2 EPF parameters and $\beta = 1/1.022$, the continuous-$i$ CRS Bellman operator is on the knife-edge of explosive growth ($\rho(\beta(1-\delta+i)P) > 1$), whereas the authors' discrete $k$-grid (`delp = 4`) contracts cleanly to $\max \pi \approx 5.37$. Our script implements an exact $O(1)$ grid-snapping solver over the 61-point $k$-grid.
- **Benchmarks & verification checks:**
  1. **VFI convergence & grid stability:** `max |pi_new - pi_old| < 1e-7`, leverage constraint $-\xi \le p' \le \xi$ satisfied everywhere, and simulated leverage, investment, and profit moments stable across `15×24`, `15×41`, and `17×24` grids.
  2. **Table 2, Panel B reproduction:** Print and assert close numerical reproduction of **both** columns of Table 2, Panel B (EPF-based and Moments-based simulated moments) on the official `15×24` grid. (Note: on the `500×10` verification panel, EPF mean leverage is `0.2302` vs. printed `0.1984` due to small-panel sampling noise; on a larger `2,000×40` panel, the same code yields `0.2049`, matching the authors' C++ 40-trial mean `0.2032`.)
  3. **Figure 1 diagnostics:** Evaluate theoretical policy functions $(p', i, e)$ at the **simulated 10th, 50th, and 90th percentiles** of net leverage (p. 329) for **both** the Table 2 moments-based parameters (per p. 329 text, where P10 is net cash $p = -0.042$ and $p'$ rises with $z$, matching p. 331's substitution-effect description) and EPF-based parameters (P10 $p = -0.272$, P50 $p = +0.287$, P90 $p = +0.618$), documenting the printed Panel A / text conflict (Erratum E5).
  4. **Influence-function & clustered covariance check:** Zero-mean influence functions (`< 1e-10`) and exact agreement (`< 1e-10`) between `clustered_covariance()` and an independent brute-force firm-level outer-product sum.
  5. **Correctly specified estimation & test checks (Tables 3–5 archetype, scaled):** On a simulated panel from the Table 2 EPF DGP ($\mu = -2.0455$, $\rho = 0.8200$, $\sigma = 0.4497$, $\delta = 0.0665$, $\gamma = 21.5488$, $\xi = 0.6181$, $\lambda = 0.2350$) on the `15×24` grid:
     - Compare **clustered optimal** vs. **identity** weight matrices for both **EPF** and **moments-based** estimators.
     - Verify the clustered EPF optimizer genuinely minimizes its objective (`obj(theta_hat) <= obj(theta_0)`).
     - Verify parameter recovery within `< 10%` on $(\delta, \gamma, \xi)$ and `< 25%` on $\lambda$ for both clustered EPF and clustered moments, with tighter EPF SEs on $\gamma$, $\xi$, and $\lambda$.
     - Report and check the overidentification $J$-test (eq. A5) at $\hat\theta$ (`p > 0.01` under the null for clustered EPF) and the external validity Wald test (eq. 25), displaying Table 5 rejection rates alongside single-panel p-values.
  6. **Misspecification power (§4.2, Fig. 4):** Simulating data with debt issuance cost $c = 0.04$ while estimating the $c = 0$ model yields strong rejection (`p < 0.01`) on **both** the EPF overidentification $J$-test (eq. A5) and the external validity Wald test (eq. 25).
  7. **Firm-demeaning helper (§3.1):** Verify `demean_panel_restore_mean()` removes firm fixed effects while preserving grand means to `< 1e-12`.
- **Explicit non-targets:** Raw Compustat Tables 1–2 empirical estimation (requires proprietary Compustat data) and 1,000-trial $N = 75,000$ cluster Monte Carlo tables.

---

## 1. Streamlined Dynamic Trade-Off Model (§1)

### 1.1 Generic Dynamic Program
Let $\mathbf{y}$ denote endogenous state variables and $\mathbf{z}$ exogenous Markov state variables. Equity value $\Pi(\mathbf{y}, \mathbf{z})$ and policy function $G(\mathbf{y}, \mathbf{z})$ satisfy:

$$ \Pi(\mathbf{y}, \mathbf{z}) = \max_{\mathbf{y}'} \left\{ e(\mathbf{y}, \mathbf{y}', \mathbf{z}) + \beta \mathbb{E}\Pi(\mathbf{y}', \mathbf{z}') \right\} $$
(1)

$$ G(\mathbf{y}, \mathbf{z}) = \arg\max_{\mathbf{y}'} \left\{ e(\mathbf{y}, \mathbf{y}', \mathbf{z}) + \beta \mathbb{E}\Pi(\mathbf{y}', \mathbf{z}') \right\} $$
(2)

### 1.2 Constant-Returns-to-Scale (CRS) Trade-Off Specification
Operating income is $zK$, where the log profitability shock follows an AR(1) process:

$$ \ln(z') = \mu + \rho \ln(z) + \sigma \varepsilon', \quad \varepsilon' \sim \mathcal{N}(0, 1) $$
(3)

*Erratum/notation note: Eq. (3) writes $\mu$ as the AR(1) intercept, whereas the Table 2 caption (p. 341) defines $\mu$ as "the (log) mean of the productivity process." Under the unconditional log-mean convention (AR(1) intercept $(1 - \rho)\mu$), the continuous lognormal mean at the Table 2 EPF estimates ($\mu = -2.0455, \rho = 0.8200, \sigma = 0.4497$) is $\exp(\mu + \frac{1}{2}\sigma^2/(1-\rho^2)) = 0.1761$, close to Table 2 Panel B's simulated mean profits of `0.1689`.*

Capital accumulation and convex adjustment costs (with capital price normalized to 1) are:

$$ K' \equiv (1 - \delta)K + I $$
(4)

$$ c(I) = I + \gamma K \frac{1}{2} \left( \frac{I}{K} \right)^2 $$
(5)

Pre-issuance firm cash flow (with net debt $P$, where $P < 0$ denotes cash, and $r < 1/\beta - 1$ reflecting tax benefits of debt) is:

$$ E^*(K, P, K', P', z) = zK - c(I) + P' - P(1 + r) $$
(6)

*Erratum/notation note: Eq. (6) contains no explicit tax rate (absorbing tax effects into $r < 1/\beta - 1$), whereas eq. (11) below writes a corporate tax rate $\tau$ that is never introduced or defined in the paper.*

Debt is secured by a fraction $\xi \in [0, 1]$ of next-period capital:

$$ P' \le \xi K' $$
(7)

External equity issuance ($E^* < 0$) incurs a linear cost $\lambda > 0$:

$$ E^* \ge 0 \Rightarrow E = E^*, \qquad E^* < 0 \Rightarrow E = E^*(1 + \lambda) $$
(8)

Unscaled Bellman equation:

$$ \Pi(K, P, z) = \max_{K', P'} \left\{ E(K, P, K', P', z) + \beta \mathbb{E}\Pi(K', P', z') \right\} $$
(9)

### 1.3 CRS Scaling Reduction
Define scaled variables $p \equiv P/K$, $e \equiv E/K$, $i \equiv I/K$, and $\pi(p, z) \equiv \Pi(K, P, z)/K$. Dividing `(9)` by $K$ eliminates capital $K$ as a state variable:

$$ \pi(p, z) = \max_{p', i} \left\{ e(p, p', i, z) + \beta \mathbb{E}\pi(p', z')(1 - \delta + i) \right\} $$
(10)

subject to scaled cash flow and the collateral constraint (printed forms):

$$ e(p, p', i, z) = z(1 - \tau) - i - \frac{\gamma i^2}{2} - p\left(1 + r(1 - \tau)\right) + p'(1 - \delta + i) $$
(11)

$$ p \le \xi $$
(12)

*Erratum note: Eq. (11) writes $e(p, p', i, z)$ for pre-issuance cash flow (denoted $E^*$ in eqs. (6) and (8)) before applying the $(1+\lambda)$ issuance cost when negative, and introduces an undefined tax rate $\tau$. In the authors' official C++ code (`J-Kahn/estimating-dynamic-corporate`, `C/model_crs.cpp` L155–177 and `C/mc_sim.cpp` L48–54), neither $z$ nor $r_f$ is multiplied by $(1-\tau)$; instead $e^* = z - (1 + r_f)p + p'(1 - \delta + i) - i - \frac{\gamma}{2}i^2$ with $r_f = 0.02$, $\tau_c = 0.10$, and $\beta = 1 / (1 + (1 + \tau_c)\,r_f) = 1 / 1.022$. Eq. (12) prints $p \le \xi$; scaling eq. (7) ($P' \le \xi K'$) by $K'$ yields $p' \le \xi$ (and the code bounds $p' \in [-\xi, +\xi]$).*

### 1.4 First-Order Conditions (§1.1)
Let $\mathbb{I}_e = \mathbb{I}\{e^* < 0\}$ indicate equity issuance and $\eta \ge 0$ be the Lagrange multiplier on the collateral constraint `(12)`. Differentiating `(10)` with respect to $i$ and $p'$ yields:

$$ (1 + \mathbb{I}_e \lambda)(1 + \gamma i - p') = \beta \mathbb{E}\pi(p', z') $$
(13)

$$ 1 = -\beta \mathbb{E}\left( \pi_p(p', z') \right) $$
(14)

Using the envelope condition $-\pi_p(p, z) = (1 + r)(1 + \mathbb{I}_e \lambda) + \eta$ yields the debt Euler equation (printed form):

$$ 1 = \beta \mathbb{E}\left( (1 + r)(1 + \mathbb{I}_e \lambda') + \eta' \right) $$
(15)

*Erratum note: Eqs. (14)–(15) are written for a non-issuing current state ($\mathbb{I}_e = 0$); eq. (15) prints $(1 + \mathbb{I}_e \lambda')$ with the next-period prime on the constant $\lambda$ rather than on the indicator $\mathbb{I}_{e'}$.*

**Key economic intuition (Figure 1, pp. 329–331):**
- Investment $i(p, z)$ increases smoothly with $z$ (damped by convex adjustment cost $\gamma$).
- Net distributions $e(p, z)$ exhibit a flat/kinked inaction zone around $e = 0$ where equity issuance cost $\lambda$ makes the firm retain cash flow rather than issue or distribute.
- Next-period net debt $p'(p, z)$ is described in the text (p. 331) as rising with $z$ when current debt is low (**substitution effect**) and falling with $z$ when current debt is medium or high (**income effect**).

*Erratum note (Figure 1 conflict): Page 329 states Figure 1 uses the moments-based estimates (where $\xi = 0.3816$), and p. 331 states next-period net debt rises with $z$ when current debt is low. In the printed Figure 1 (p. 330), however, Panel A ("Low current debt/assets") appears nearly identical to Panel C ("High current debt/assets"), with next-period net debt falling from ~`0.52` to ~`0.26`—exceeding the moments-based collateral bound $\xi = 0.3816$.*

---

## 2. Empirical Policy Functions, Indirect Inference & Specification Tests (§2 & Appendix)

### 2.1 Empirical Policy Functions (EPFs)
Map potentially unobservable states $(\mathbf{y}, \mathbf{z})$ and controls $\mathbf{y}'$ into observable vectors $\mathbf{x} \in \mathbb{R}^M$ and $\mathbf{w} \in \mathbb{R}^P$:

$$ \mathbf{x} \equiv \mathbf{x}(\mathbf{y}, \mathbf{z}), \qquad \mathbf{w} \equiv \mathbf{w}(\mathbf{y}'), \qquad \mathbf{w} = H(\mathbf{x}) $$
(16)–(18)

For the CRS model, $\mathbf{x} = \{p, z\}$ and $\mathbf{w} = \{p', i, e\}$. For each policy element $n$, estimate a semiparametric series regression via OLS:

$$ w_{it}^n = H^n(\mathbf{x}_{it}) + u_{it}^n, \qquad \lim_{J \to \infty} \mathbb{E}\left( \sum_{j=1}^J b_j h_j(\mathbf{x}_{it}) - H(\mathbf{x}_{it}) \right)^2 = 0 $$
(19)–(20)

- **Baseline 2nd-order EPF:** $h(\mathbf{x}) = [1, p, z, p^2, z^2, p z]'$ (6 OLS coefficients per policy $\times 3$ policies $= 18$ benchmarks, yielding $18 - 7 = 11$ overidentifying degrees of freedom in Table 2).
- **3rd-order EPF (§5):** Adds $[p^3, p^2 z, p z^2, z^3]'$ (10 OLS coefficients per policy $\times 3 = 30$ benchmarks).

### 2.2 Indirect Inference Estimator
Given real panel observations $\mathbf{v}_{it} = (\mathbf{w}_{it}, \mathbf{x}_{it})$ ($i = 1, \dots, n$; $t = 1, \dots, T$) and $S$ simulated panels $\mathbf{v}_{it}^s(\theta)$, define the model error vector and minimum-distance estimator:

$$ g(\mathbf{v}_{it}, \theta) = \frac{1}{nT}\sum_{i=1}^n \sum_{t=1}^T \left[ m(\mathbf{v}_{it}) - S^{-1}\sum_{s=1}^S m(\mathbf{v}_{it}^s(\theta)) \right] $$
(21)

$$ \hat\theta = \arg\min_\theta g(\mathbf{v}_{it}, \theta)' \hat W_{nT} g(\mathbf{v}_{it}, \theta) $$
(22)

### 2.3 Clustered Optimal Weight Matrix via Stacked Influence Functions
Because data benchmarks and simulated benchmarks are additively separable, $\hat\Omega$ does **not** depend on $\theta$ and is estimated once from real data by stacking observation-level influence functions $\psi_{m(\mathbf{v}_{it})}$ and clustering by firm $i$:

$$ \hat\Omega = \frac{1}{nT}\sum_{i=1}^n \left( \sum_{t=1}^T \psi_{m(\mathbf{v}_{it})} \right) \left( \sum_{t=1}^T \psi_{m(\mathbf{v}_{it})} \right)' $$
(23)

Optimal weight matrix: $\hat W = \hat\Omega^{-1}$.
- For a sample mean $\bar x$, $\psi_{it} = x_{it} - \bar x$.
- For a sample variance $\hat\sigma_x^2$, $\psi_{it} = (x_{it} - \bar x)^2 - \hat\sigma_x^2$.
- For OLS EPF coefficients $\hat b = (X'X)^{-1}X'y$, $\psi_{it} = \left(\frac{1}{nT} X'X\right)^{-1} x_{it} \hat u_{it}$.

### 2.4 Asymptotic Variance & Overidentification Tests (Appendix)
Let $G \equiv \partial g(\mathbf{v}_{it}, \theta) / \partial \theta$. For an arbitrary positive definite weight matrix $\hat W$ and for the optimal weight matrix $\hat W = \hat\Omega^{-1}$:

$$ \operatorname{var}(\hat\theta) = \frac{1}{nT}\left(1 + \frac{1}{S}\right)(G'\hat W G)^{-1} G'\hat W \hat\Omega \hat W G (G'\hat W G)^{-1} $$
(A1)

$$ \operatorname{var}_{\text{opt}}(\hat\theta) = \frac{1}{nT}\left(1 + \frac{1}{S}\right)(G'\hat\Omega^{-1} G)^{-1} $$
(A2)

Variance of the model error vector $g(\mathbf{v}_{it}, \hat\theta)$ (printed form):

$$ \operatorname{var}(g(\mathbf{v}_{it}, \hat\theta)) = \frac{1}{nT}\left(1 + \frac{1}{S}\right)\left(I - G(G' W G)^{-1} G' W\right)\hat\Omega\left(I - G(G' W G)^{-1} G' W\right) $$
(A3)

*Erratum note: Eq. (A3) on p. 359 omits the transpose on the trailing factor; the symmetric sandwich covariance matrix requires $\left(I - G(G' W G)^{-1} G' W\right)'$ on the right (used in `bazdresch_kahn_whited_2018.py`).*

Overidentification $\chi^2$ test (with $\text{d.f.} = \dim(g) - \dim(\theta)$, where $+$ denotes Moore–Penrose pseudo-inverse):

$$ J_{\text{arb}} = \frac{nTS}{1 + S} g(\mathbf{v}_{it}, \hat\theta)' \operatorname{var}(g(\mathbf{v}_{it}, \hat\theta))^+ g(\mathbf{v}_{it}, \hat\theta) $$
(A4)

$$ J_{\text{opt}} = \frac{nTS}{1 + S} g(\mathbf{v}_{it}, \hat\theta)' \hat\Omega^{-1} g(\mathbf{v}_{it}, \hat\theta) $$
(A5)

### 2.5 External Validity Specification Test (§2.3)
For a vector of held-out benchmarks $m^*(\cdot)$ **not** used to estimate $\hat\theta$, test the null hypothesis:

$$ g^*(\mathbf{v}_{it}, \theta) = \mathbb{E}\left( m^*(\mathbf{v}_{it}) - S^{-1}\sum_{s=1}^S m^*(\mathbf{v}_{it}^s(\theta)) \right) = 0 $$
(24)

Let $\phi_{m,it}^*$ be the observation-level influence function of $m^*(\mathbf{v}_{it})$ and $\phi_{\theta,it} = -(G'\hat W G)^{-1} G'\hat W \phi_{m,it}$ be the observation-level influence function of $\hat\theta$. By the delta method, the unnumbered influence-function display on p. 337 is:

$$ \phi_{g,it}^* = \phi_{m,it}^* - \left( S^{-1}\sum_{s=1}^S \frac{\partial m^*(\mathbf{v}_{it}^s(\theta))}{\partial \theta} \right) \phi_{\theta,it} $$

With clustered covariance $\operatorname{avar}(g^*(\mathbf{v}_{it}, \hat\theta)) = \frac{1}{nT}\left(1 + \frac{1}{S}\right)\hat\Omega_g^*$ (where $\hat\Omega_g^* = \frac{1}{nT}\sum_i (\sum_t \phi_{g,it}^*)(\sum_t \phi_{g,it}^*)'$), the joint external validity Wald statistic ($\chi^2$ with $\text{d.f.} = \dim(g^*)$) is:

$$ W_{\text{EV}} = g^*(\mathbf{v}_{it}, \hat\theta)' \left(\operatorname{avar}(g^*(\mathbf{v}_{it}, \hat\theta))\right)^{-1} g^*(\mathbf{v}_{it}, \hat\theta) $$
(25)

*Erratum note: On p. 338, eq. (25) prints $(\operatorname{avar}(g^*(\mathbf{v}_{it}, \theta))^{-1}$ missing a closing parenthesis before $^{-1}$; p. 337 also writes $g^*(x_i, b)$ where the surrounding text concerns $g^*(v_{it}, \theta)$.*

---

## 3. Published Benchmarks & Misspecification Design

### 3.1 Compustat Estimates (Table 2, Panel A)
| Parameter | Symbol | Moments-Based (SE) | EPF-Based (SE) |
| :--- | :---: | :---: | :---: |
| Log shock mean | $\mu$ | $-2.2067$ (`0.0236`) | $-2.0455$ (`0.0019`) |
| Shock persistence | $\rho$ | $0.8349$ (`0.0003`) | $0.8200$ (`0.0013`) |
| Shock residual SD | $\sigma$ | $0.3594$ (`0.0211`) | $0.4497$ (`0.0012`) |
| Depreciation rate | $\delta$ | $0.0449$ (`0.0011`) | $0.0665$ (`0.0001`) |
| Adjustment cost | $\gamma$ | $29.9661$ (`2.6340`) | $21.5488$ (`0.2225`) |
| Collateral parameter | $\xi$ | $0.3816$ (`0.0038`) | $0.6181$ (`0.0043`) |
| Equity issuance cost | $\lambda$ | $0.1829$ (`1.2196`) | $0.2350$ (`0.0282`) |

### 3.2 Simulated Moments (Table 2, Panel B)
| Moment | Data | Moments-Based Sim ($t$-stat) | EPF-Based Sim ($t$-stat) |
| :--- | :---: | :---: | :---: |
| Mean leverage | `0.1886` | `0.1774` (`6.5603`) | `0.1984` (`-2.8716`) |
| Variance leverage | `0.0285` | `0.0225` (`33.6700`) | `0.1110` (`-68.6243`) |
| Mean investment | `0.0768` | `0.0600` (`60.6440`) | `0.0809` (`-6.0456`) |
| Variance investment | `0.0033` | `0.0002` (`67.1409`) | `0.0007` (`41.2507`) |
| Mean distributions | `0.0012` | `0.0124` (`-107.1251`) | `0.0020` (`-1.0780`) |
| Variance distributions | `0.0058` | `0.0026` (`86.1149`) | `0.0010` (`45.5955`) |
| Mean profits | `0.1421` | `0.1325` (`285.1138`) | `0.1689` (`-24.3985`) |
| Variance profits | `0.0081` | `0.0070` (`22.3168`) | `0.0170` (`-38.3895`) |

*Erratum note: Table 2's caption refers to "the next two pairs of columns" and "the two EPF-based estimations," though Panel B prints only one EPF-based pair.*

### 3.3 Key Monte Carlo Findings (Tables 3–8)
- **Unbiasedness & RMSE (Tables 3–4):** Both SMM and EPF are nearly unbiased in finite samples ($N = 75,000$ and $N = 1,000$). Clustered $\hat\Omega^{-1}$ dominates identity weighting in almost all bias and RMSE comparisons (exceptions: Table 3 moments-based $\xi$ bias `-0.189` vs. `-0.299`), and EPF dominates moments-based SMM across almost all clustered comparisons (minor exception under identity weighting in Table 4: $\lambda$ RMSE `6.878` for EPF vs. `6.414` for moments).
- **Specification test size (Table 5, nominal 5%):** Under clustered $\hat\Omega^{-1}$ at $N = 75,000$, EPF overidentification rejects `8.3%` and EPF external validity rejects `7.9%` (vs. `82.5%` and `66.8%` under identity weighting). Moments-based SMM fails external validity (`84.3%`) because means/variances omit covariance information captured by EPFs.
- **Misspecification power (§4.2, Fig. 4):** Adding proportional debt issuance cost $c \min(p' - p, p')$ when $p' > p$ and $p' > 0$ drives EPF overidentification power to `1.00` even at $c = 0.0025$, and external validity power to `0.70`–`0.90` for $c \in [0.02, 0.04]$.
- **Robustness (§5, Tables 6–8):** 3rd-order EPF lowers RMSE further; fixed investment adjustment costs $\chi \mathbb{I}(i \neq 0)$ ($\chi = 0.025$) and decreasing returns to scale $z K^\alpha$ ($\alpha = 0.528$) are still cleanly recovered by polynomial EPFs.

*Additional printed slips: Table 3's caption states "Both estimators use a clustered weight matrix" though identity and clustered columns are both shown; Table 7 labels the fixed adjustment cost $\theta$ instead of $\chi$; Table 8's caption states "1,000 Monte Carlo samples" and "We also omit investment adjustment costs," whereas p. 357 specifies 100 trials and Table 8 estimates $\gamma = 2.173$.*
