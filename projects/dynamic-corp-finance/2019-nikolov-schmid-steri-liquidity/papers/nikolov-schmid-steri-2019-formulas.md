# Nikolov, Schmid & Steri (2019) — Formula Reference & Benchmark Specification

**Published Citation:** Boris Nikolov, Lukas Schmid, and Roberto Steri (2019), *"Dynamic Corporate Liquidity,"* *Journal of Financial Economics*, Vol. 132, Issue 1, pp. 76–102.  
**Source PDF Audited:** Working Paper version dated **May 19, 2017** (SSRN 2232538, 65 pages).

---

## 0. Author Code Availability & Working-Paper vs. JFE (2019) Comparison

- **Original code:** Not publicly hosted on GitHub or the JFE website. Appendix B (p. 47) documents that the authors solved the model in MATLAB interfaced with commercial **IBM CPLEX** (Class API) via linear programming + a mixed-integer separation oracle (`nz = 7, nk = 21, nw = 17`, 500 points for continuous controls; ~2 minutes per solve on an 8-core / 64 GB workstation).
- **Working paper (May 19, 2017) vs. Published JFE (2019):**
  - The May 2017 draft is a late-stage near-final revision (acknowledges an anonymous referee) and aligns closely with the published JFE (2019) paper in all core elements: discrete-time dynamic model with state-contingent credit lines vs. uncontingent cash and risk-free loans, collateral constraint (`\theta \approx 1/3`), net-worth and Debt/EBITDA covenants, LP/MIP solution method, 2002–2011 Compustat + Capital IQ panel (`19,796` firm-years, `3,424` firms), and qualitative/quantitative findings (small/constrained firms rely on cash; large/unconstrained firms rely on credit lines; covenants bind mainly in distress).
  - Any minor editorial/table differences in the final JFE typeset copy cannot be checked without the publisher PDF; all benchmark numbers below come verbatim from the May 19, 2017 working paper.

---

## 1. Replication Target List (Pre-Coding Contract)

Before implementing `scripts/nikolov_schmid_steri_2019.py`:

- **Target Equations:** Eqs. `(1)`–`(14)`, unnumbered FOCs (pp. 17–18), Appendix A recursive problem, Appendix B LP/oracle formulation `(A1)`–`(A13)`, Appendix C SMM asymptotic variance `(A14)`.
- **Solution Method in Pure Python Stdlib:** Because IBM CPLEX is not installed, we exploit the exact concave decoupling of the state-contingent credit-line FOC (p. 17): for any candidate shadow value of current net worth `\lambda_w \in [1, 1+\lambda]` and choice `(k', l', c')`, optimal `cl(z')` solves a 1D piecewise-linear marginal-value condition independently for each future state `z'`, reducing the `n_{cl}^{n_z}` curse of dimensionality to `O(n_z)` with exact continuous `cl(z') \in [0, cl^L]`.
- **Fixed Parameters (§3.3, p. 22):** `r = 0.02` (approx. 2002–2011 average 1-year Treasury; exact value not printed in §3.3 prose—note sensitivity), `\delta = 0.12`, `\tau = 0.20`.
- **Table 1 Panel B Baseline SMM Estimates (p. 50):** `\alpha = 0.662`, `f = 5.133`, `\rho_z = 0.635`, `\sigma_z = 0.283`, `\psi = 5.428`, `\theta = 0.335`, `\lambda = 0.123`, `\gamma = 1.054 \times 10^{-4}` (`1.054` bps), `\xi = 11.911 \times 10^{-4}` (`11.911` bps).
- **Target Benchmarks & Verification Checks:**
  1. Bellman convergence (`sup-norm < 1e-4`), value-function monotonicity and weak concavity in `w`, and exact FOC / collateral-constraint satisfaction.
  2. Co-existence of cash and debt (`E[c/(k+c)] > 0` and `E[l/(k+c)] > 0` simultaneously).
  3. **Figure 2 persistence tilt (`\rho_z \in \{0.0, 0.3, 0.6\}`):** Flat credit-line draw shares across future states when `\rho_z = 0`, tilting strongly toward high states when current `z` is high and low states when current `z` is low as `\rho_z` rises.
  4. **Table 4 comparative-statics signs (`\pm 5\%` in `\theta, \gamma, \xi`):** Higher `\theta` lowers cash, raises undrawn credit, raises value; higher `\gamma` lowers cash and value; higher `\xi` lowers cash, raises undrawn credit, lowers value.
  5. **Table 5 growth-phase value of contingent liquidity:** Initializing at `0.10 k^*`, restricted credit-line limit (`\theta` or cap reduced) raises constrained-period frequency and lowers early-growth equity value and capital accumulation.
  6. **Table 9 covenants (Eqs. 12–13, `t_w = 0.7`, `t_{CF} = 4.0`):** Covenant violations concentrate in low net-worth and low profitability states (distress) and freeze further credit-line draws.
  7. **Table 11 time-series correlation signs:** `corr(\Delta \text{Drawn}, \text{Inv}) > 0`, `corr(\Delta \text{Cash}, \text{Inv}) < 0`, `corr(\Delta \text{Cash}, \text{EqIss}) > 0`, `corr(\text{OpInc}, \text{Inv}) > 0`, `corr(\text{OpInc}, \text{EqIss}) < 0`.

---

## 2. Core Model Equations (Section 2 & Appendix A)

### Technology & Capital Accumulation

$$ \pi(k_{it}, z_{it}) = (1 - \tau)\left(z_{it} k_{it}^{\alpha} - f\right) \tag{1} $$

$$ k_{it+1} = k_{it}(1 - \delta) + i_{it} \tag{2} $$

$$ \Psi(k_{it+1}, k_{it}) \equiv \frac{1}{2}\psi\left(\frac{i_{it}}{k_{it}}\right)^{2} k_{it} \tag{3} $$

### Credit Line Restoration, Collateral Constraint & Net Worth

$$ cl_{it-1}^{R}(z_{it-1}) = (1 + r) cl_{it-1}(z_{it-1}) - \mathbb{E}_{t-1}\left[cl_{it}(z_{it})\right] \tag{4} $$

$$ (1 + r(1 - \tau)) l_{it+1} + (1 + r(1 - \tau) + \xi) cl_{it+1}(z_{it+1}) \le \theta(1 - \delta) k_{it+1}, \quad \forall z_{it+1} \tag{5} $$

Credit line limit:

$$ cl_{it+1}^{L} \equiv \frac{\theta(1 - \delta) k_{it+1} - (1 + r(1 - \tau)) l_{it+1}}{1 + r(1 - \tau) + \xi} $$

Beginning-of-period net worth:

$$ w_{it} \equiv \pi(k_{it}, z_{it}) + (1 - \delta(1 - \tau)) k_{it} + (1 + r(1 - \tau) - \gamma) c_{it} - (1 + r(1 - \tau)) l_{it} - (1 + r(1 - \tau) + \xi) cl_{it}(z_{it}) \tag{6} $$

### Budget Constraints, Equity Flotation Costs & Bellman Equation

$$ e_{it} = w_{it} + l_{it+1} + \mathbb{E}_{t}\left[cl_{it+1}(z_{it+1})\right] - c_{it+1} - k_{it+1} - \Psi(k_{it}, k_{it+1}) \tag{7} $$

*(Printed erratum on p. 13 Eq. (7) and p. 14 Eq. (10a): prints `cl_{it}(z_{it+1})` instead of `cl_{it+1}(z_{it+1})`; p. 14 Eq. (10b) prints `+\tau\delta k_{it}` and `cl_{it-1}(z_{it-1})` instead of `+\tau\delta k_{it+1}` and `cl_{it+1}(z_{it+1})`—corrected in Appendix A p. 44 and Eq. (A13) p. 46.)*

$$ \Lambda(e_{it}) = (\lambda |e_{it}|)\mathbf{1}_{\{e_{it} < 0\}} \tag{8} $$

$$ d_{it} = e_{it} - (\lambda |e_{it}|)\mathbf{1}_{\{e_{it} < 0\}} \tag{9} $$

$$ w_{it} + \mathbb{E}_{t}\left[cl_{it+1}(z_{it+1})\right] + l_{it+1} = e_{it} + k_{it+1} + \Psi(k_{it}, k_{it+1}) + c_{it+1} \tag{10a} $$

$$ w_{it+1}(z_{it+1}) = \pi(k_{it+1}, z_{it+1}) + (1 - \delta(1 - \tau)) k_{it+1} - (1 + r(1 - \tau)) l_{it+1} + (1 + r(1 - \tau) - \gamma) c_{it+1} - (1 + r(1 - \tau) + \xi) cl_{it+1}(z_{it+1}), \quad \forall z_{it+1} \tag{10b} $$

$$ V(w_{it}, k_{it}, z_{it}) \equiv \max_{k_{it+1},\, l_{it+1},\, cl_{it+1}(z_{it+1}),\, c_{it+1}} \left\{ d_{it} + \frac{1}{1 + r} \mathbb{E}_{t}\left[V(w_{it+1}, k_{it+1}, z_{it+1})\right] \right\} \tag{11} $$

subject to `(2)`, `(5)`, `(10a)`, `(10b)`, and non-negativity `l_{it+1} \ge 0`, `c_{it+1} \ge 0`, `cl_{it+1}(z_{it+1}) \ge 0`.

### Financial Covenants (§2.1, p. 15)

Net worth covenant:

$$ \frac{w_{it}}{k_{it}} \ge t_w \tag{12} $$

Debt-to-cash-flow (Debt/EBITDA) covenant:

$$ \frac{k_{it} - w_{it}}{(1 - \tau) z_{it} \left(\frac{k_{it}}{1 - \delta}\right)^{\alpha} - f} \le t_{CF} \tag{13} $$

Freeze on covenant violation:

$$ (1 + r) cl(z_{it}) \ge cl(z_{it+1}), \quad \forall z_{it+1} $$

### First-Order Conditions (§2.2, pp. 16–18)

With `V_w(w_{it}, k_{it}, z_{it}) = \lambda_w` and multipliers `\lambda_w(z_{it+1}), \lambda_c(z_{it+1})` scaled by `Q_z(z_{it}, z_{it+1}) / (1 + r(1 - \tau))`:

$$ 1 - \lambda_w = \Lambda'(d_{it}) \tag{14} $$

Cash FOC:

$$ \mathbb{E}_{t}\left[\frac{1 + r(1 - \tau) - \gamma}{1 + r(1 - \tau)} \lambda_w(z_{it+1})\right] + \lambda_{c+} = \lambda_w $$

Credit-line FOC (state-by-state):

$$ \lambda_w = \frac{1 + r(1 - \tau) + \xi}{1 + r(1 - \tau)}\left(\lambda_w(z_{it+1}) + \lambda_c(z_{it+1})\right) $$

Uncontingent loan FOC:

$$ \lambda_w = \mathbb{E}_{t}\left[\lambda_w(z_{it+1}) + \lambda_c(z_{it+1})\right] $$

Investment Euler equation (with `M_{t,t+1}^w \equiv \lambda_w(z_{it+1}) / \lambda_w`):

$$ \mathbb{E}_{t}\left[M_{t,t+1}^w\left(\frac{-\partial\Psi(k_{it+1}, k_{it+2})/\partial k_{it+1}}{1 + r} + \frac{\pi_k(k_{it+1}, z_{it+1}) + (1 - (1 - \tau)\delta)}{1 + r(1 - \tau)} + \frac{\lambda_c(z_{it+1})\theta(1 - \delta)}{\lambda_w(z_{it+1})(1 + r(1 - \tau))}\right)\right] = 1 + \frac{\partial\Psi(k_{it}, k_{it+1})}{\partial k_{it+1}} $$

*(Printed erratum on p. 18: missing closing parenthesis in `(1 - (1 - \tau)\delta` and sign of `-\partial\Psi/\partial k_{it+1}`.)*

---

## 3. Linear Programming & Separation Oracle (Appendix B, pp. 45–46)

$$ \min_{v_{k,w,z}} \sum_{k=1}^{n_k} \sum_{w=1}^{n_w} \sum_{z=1}^{n_z} v_{k,w,z} \tag{A1} $$

$$ v_{k,w,z} \ge d_{k,w,z,a} + \sum_{z'=1}^{n_z} Q(z'|z)\frac{1}{1 + r} v_{k'(a), w'(a), z'}, \quad \forall k, w, z, a \tag{A2} $$

Separation oracle objective:

$$ \max_{a=\{k', c', l', cl(z')\}} d_{k,w,z,a} - \Lambda(d_{k,w,z,a}) + \sum_{z'=1}^{n_z} Q(z'|z)\frac{1}{1 + r} v_{k'(a), w'(a), z'} - v_{k,w,z} \tag{A3} $$

subject to `(A4)` `cl(z') \ge 0`, `(A5)` `0 \le c' \le \bar{C}`, `(A6)` `l' \ge 0`, `(A7)` collateral constraint, `(A8)`–`(A12)` capital grid linearization `p(i_k)`, and `(A13)` next-period net worth `w(z')`.

---

## 4. SMM Asymptotic Covariance (Appendix C, p. 47)

$$ \text{avar}(\hat{\beta}) \equiv \left(1 + \frac{1}{S}\right)\left[\frac{\partial g_n(\beta)}{\partial \beta} W \frac{\partial g_n(\beta)}{\partial \beta'}\right]^{-1} \left[\frac{\partial g_n(\beta)}{\partial \beta} W \Omega W \frac{\partial g_n(\beta)}{\partial \beta'}\right] \left[\frac{\partial g_n(\beta)}{\partial \beta} W \frac{\partial g_n(\beta)}{\partial \beta'}\right]^{-1} \tag{A14} $$

---

## 5. Key Published Benchmarks (Working Paper Tables 1, 4, 5, 9, 11)

- **Table 1 Panel B (Full Sample):** `\alpha = 0.662 (0.080)`, `f = 5.133 (0.880)`, `\rho_z = 0.635 (0.203)`, `\sigma_z = 0.283 (0.035)`, `\psi = 5.428 (0.328)`, `\theta = 0.335 (0.110)`, `\lambda = 0.123 (0.006)`, `\gamma = 1.054 \text{ bps} (0.150)`, `\xi = 11.911 \text{ bps} (5.207)`.
- **Table 1 Panel A (Data / Model):** Cash `0.139 / 0.129`, CL limit `0.172 / 0.179`, Undrawn credit `0.868 / 0.608`, Leverage `0.171 / 0.153`, Operating income `0.138 / 0.128`, Investment `0.116 / 0.120`, Equity issuance `0.020 / 0.066`.
- **Table 4 Counterfactuals (Value loss / Cash diff / Undrawn diff):**
  - `-5% \theta`: `-1.54% / +11.28% / -4.61%`; `+5% \theta`: `+1.93% / -14.17% / +6.94%`
  - `-5% \gamma`: `+0.98% / +9.34% / +5.83%`; `+5% \gamma`: `-0.74% / -10.21% / -6.57%`
  - `-5% \xi`: `+0.43% / +4.65% / -7.91%`; `+5% \xi`: `-0.58% / -6.72% / +8.18%`
- **Table 5 Growth Phase (`T = 25 / 50 / 100`):** Equity value gain from regular vs. reduced CL availability: `+13.6% / +6.4% / +1.8%`; Capital gain: `+17.4% / +9.8% / +5.2%`; Equity issuance change: `-64.3% / -46.8% / -18.4%`.

---

## 6. Printed Errata in May 19, 2017 Working Paper

1. **p. 2:** *"roughly one third percent of their assets"* (meant *roughly one third of their assets*).
2. **p. 13 Eq. (7) & p. 14 Eq. (10a):** Prints `cl_{it}(z_{it+1})` instead of `cl_{it+1}(z_{it+1})`.
3. **p. 14 Eq. (10b):** Prints `+\tau\delta k_{it}` and `cl_{it-1}(z_{it-1})` instead of `+\tau\delta k_{it+1}` and `cl_{it+1}(z_{it+1})`.
4. **p. 16 Eq. (14):** Prints `\Lambda(d_{it})` (flotation cost function) instead of its derivative `\Lambda'(d_{it})`.
5. **p. 18 Investment FOC:** Missing closing parenthesis in `(1 - (1 - \tau)\delta`.
6. **p. 44 Appendix A:** Prints `+ - (1 + r(1 - \tau) + \xi) cl(z')` (double sign `+ -`).
7. **p. 46 below Eq. (A13):** Text says *"equations (A6) are collateral constraints"* (actually Eq. `(A7)`).
8. **p. 58 Table 9 caption:** Repeats `("Debt/EBITDA Cov. Only")` for the net-worth covenant violation description instead of `("NW Cov. Only")`.
