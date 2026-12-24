# Crouzet & Eberly (2021 WP / 2023 JF) — Formula Reference & Benchmark Targets

**Citation:** Nicolas Crouzet and Janice C. Eberly, *"Rents and Intangible Capital: A Q+ Framework,"* NBER Working Paper No. 28988 (July 2021); published in *The Journal of Finance*, Vol. 78, No. 4 (August 2023), pp. 1873–1916 (DOI: `10.1111/jofi.13231`).

**Source Scope:** The Markdown conversion (`00`–`07`) and all Table 1–2 numerical benchmarks target the **July 2021 NBER WP 28988** PDF (`Crouzet & Eberly (WP, 2021).pdf`). The published August 2023 *JF* PDF (`Qplus_published.pdf` on Crouzet's Kellogg page) is available for future alignment if desired; no official public replication code is posted on the authors' pages, NBER, GitHub, Dataverse, or openICPSR.

---

## 1. Replication Target List (Benchmark Contract)

- **Equations to replicate:** `(1)`–`(17)`, Footnote 33 quadratic counterfactual for fixed-rents intangible ratio $\hat{S}$, Cobb–Douglas intangible share $\eta = \frac{S R_2}{R_1 + S R_2}$, value-added rent share $s = (1 - s_L)(1 - 1/\mu)$, and value-added markup $\tilde{\mu} = 1/(1 - s)$.
- **Primary numerical benchmarks:**
  - **Table 1 (p. 45):** All 8 subperiod columns (NFCB 1947–1965, 1966–1984, 1985–2000, 2001–2017; Compustat R&D 1985–2000, 2001–2017; Compustat R&D + org. cap. 1985–2000, 2001–2017) with $(\gamma_1, \gamma_2) = (3, 12)$.
  - **Table 2 (p. 46):** All 10 sectoral columns (Consumer, Services, High-tech, Healthcare, Manufacturing × 1985–2000 and 2001–2017; Intangibles = R&D) with $(\gamma_1, \gamma_2) = (3, 12)$.
  - **Section 3.3–3.4 & Section 5 analytical checks:** Adjustment-cost sensitivity $(\gamma_1, \gamma_2) \in \{(0,0), (3,12), (8,18)\}$, Footnote 33 fixed-rents counterfactual ($\hat{S}/(1+\hat{S}) \approx 30\%$ in 2015 vs. $14\%$ observed), Result 3 (regime-switching growth $\nu(g_t)$), Result 4 ($\mu = 1 + (\mu_S/\zeta - 1)/\alpha$), Result 5 (heterogeneous $\mu_n$ user-cost-weighted average identity), and Results 6–7 (collateral constraint & equity financing friction $f'(d)$).
- **Numerical tolerances:**
  - Exact algebraic identities (Lemma 1, Result 2, Eqs. 13–16 closure, Footnote 33 quadratic root, Results 4–5 identities): `< 1e-10`.
  - Table 1 & Table 2 implied moments computed from printed subperiod-average inputs vs. printed subperiod-average rolling-window outputs (subject to Jensen's inequality across 7-year centered windows): explicitly reported cell-by-cell (`<= 0.10` on $Q_1 - q_1$, `<= 0.03` on $R_1, R_2, \eta$, `<= 0.05` on $\mu$).

---

## 2. Core Model Equations (Section 2)

### 2.1 Firm Problem & Assumptions (p. 7)

$$V_t^c(\mathbf{K}_t) = \max_{\mathbf{K}_{t+1}} \; \Pi_t(K_t) - \tilde{\Phi}_t(\mathbf{K}_t, \mathbf{K}_{t+1}) + \mathbb{E}_t\left[M_{t,t+1} V_{t+1}^c(\mathbf{K}_{t+1})\right], \qquad K_t = F_t(\mathbf{K}_t) \tag{1}$$

- **Assumption 1:** $F_t(\mathbf{K}_t)$ is homogeneous of degree 1.
- **Assumption 2:** $\Pi_t(K_t)$ is increasing, concave, and homogeneous of degree $1/\mu \le 1$ (where $\mu \ge 1$ indexes rents; $\mu = 1$ means no rents).
- **Assumption 3:** $\tilde{\Phi}_t(\mathbf{K}_t, \mathbf{K}_{t+1}) = \sum_{n=1}^N \Phi_{n,t}\left(\frac{K_{n,t+1}}{K_{n,t}}\right) K_{n,t}$, with each $\Phi_{n,t}$ strictly increasing and convex.

### 2.2 Lemma 1 & Result 1 — General Investment Gap Decomposition (pp. 8–9)

$$V_t^e = \mathbb{E}_t\left[M_{t,t+1} V_{t+1}^c\right], \qquad q_{n,t} \equiv \frac{\partial V_t^e}{\partial K_{n,t+1}}, \qquad \Pi_{n,t} \equiv \frac{\partial \Pi_t}{\partial K_t}\frac{\partial K_t}{\partial K_{n,t}} \tag{2}$$

$$V_t^e = \sum_{n=1}^N q_{n,t} K_{n,t+1} + (\mu - 1)\sum_{n=1}^N \sum_{k \ge 1} \mathbb{E}_t\left[M_{t,t+k} \Pi_{n,t+k} K_{n,t+k}\right] \tag{3}$$

$$(\mu - 1)\Pi_{K,t+k} = \frac{\Pi_{t+k}}{K_{t+k}} - \Pi_{K,t+k} \tag{4}$$

$$(\mu - 1)\Pi_{n,t+k} = \left(\frac{\Pi_{t+k}}{K_{t+k}} - \Pi_{K,t+k}\right)\frac{\partial F_{t+k}}{\partial K_{n,t+k}} \tag{5}$$

*Erratum (p. 8, Eq. 5): The 2021 WP prints $K_{n,t+k}$ in the first denominator instead of aggregate capital $K_{t+k}$; corrected above.*

Defining $Q_{n,t} = V_t^e / K_{n,t+1}$, $1 + g_{n,t+1,t+k} \equiv K_{n,t+k}/K_{n,t+1}$, and $S_{m,n,t+1} \equiv K_{m,t+1}/K_{n,t+1}$:

$$Q_{n,t} - q_{n,t} = (\mu - 1)\sum_{k \ge 1}\mathbb{E}_t\left[M_{t,t+k}\Pi_{n,t+k}(1 + g_{n,t+1,t+k})\right] + \sum_{m \ne n} S_{m,n,t+1} q_{m,t} + (\mu - 1)\sum_{m \ne n} S_{m,n,t+1}\sum_{k \ge 1}\mathbb{E}_t\left[M_{t,t+k}\Pi_{m,t+k}(1 + g_{m,t+1,t+k})\right] \tag{6–8}$$

### 2.3 Result 2 — Balanced Growth ($N = 2$, p. 10)

With $\Phi_n(1) = \delta_n$, $\Phi_n'(1) = 1$, $\Phi_n''(1) = \gamma_n \ge 0$, $M_{t,t+1} = (1+r)^{-1}$, $A_{t+1}/A_t = 1 + g$, $g < r$:

$$Q_1 - q_1 = \frac{\mu - 1}{r - g} R_1 + S q_2 + \frac{\mu - 1}{r - g} R_2 S, \qquad R_n \equiv (r - g)\Phi_n'(1 + g) + \Phi_n(1 + g) \tag{9}$$

Neglecting $o(g)$ terms (for quadratic adjustment costs $\Phi_n(1+g) = g + \delta_n + \frac{\gamma_n}{2}g^2$, $\Phi_n'(1+g) = 1 + \gamma_n g$):

$$R_n = r + \delta_n + \gamma_n r g + o(g), \qquad q_n = \Phi_n'(1+g) = 1 + \gamma_n g$$

### 2.4 Extensions — Results 3 to 7 (pp. 12–14)

- **Result 3 (Uncertainty / regime-switching growth, Eq. 10):**

$$Q_{1,t} - q_{1,t} = \frac{\mu - 1}{r - \nu(g_t)}(r + \delta_1) + S + \frac{\mu - 1}{r - \nu(g_t)}(r + \delta_2)S \tag{10}$$

- **Result 4 (Markups vs. returns to scale):**

$$\mu \equiv 1 + \frac{\mu_S / \zeta - 1}{\alpha}, \qquad \frac{\text{Total rents}}{\text{Operating surplus}} = \frac{\mu - 1}{\mu}$$

- **Result 5 (Heterogeneous rents $\mu_n$, Eqs. 11–12):**

$$\tilde{\Pi}_t(\mathbf{K}_t) = \sum_{n=1}^N \mu_n \tilde{\Pi}_{n,t} K_{n,t} \tag{11}$$

$$Q_1 - q_1 = \frac{\mu_1 - 1}{r - g} R_1 + S q_2 + \frac{\mu_2 - 1}{r - g} R_2 S \tag{12}$$

- **Result 6 (Collateral constraint $B_{t+1} \le \theta K_{1,t+1}$):** Enterprise investment gap $Q_{n,t} - q_{n,t}$ is unchanged with $q_{1,t} \equiv q_{1,t}^{(E)} + \lambda_t \theta$.
- **Result 7 (Equity financing frictions $K_t f(d_t)$):** Same decomposition as Result 1 with $M_{t,t+k}$ replaced by $f'(d_{t+k}) M_{t,t+k}$.

---

## 3. Balanced-Growth Empirical Identification (Section 3.1, pp. 15–16)

Given observables $\{ROA_1, i_1, i_2, S, Q_1, g\}$ and calibrated $(\gamma_1, \gamma_2)$:

$$Q_1 - q_1 = \frac{\mu - 1}{r - g} R_1 + q_2 S + \frac{\mu - 1}{r - g} R_2 S \tag{13}$$

$$\mu = \frac{ROA_1}{R_1 + S R_2} \tag{14}$$

$$R_n = r - g + i_n + \gamma_n r g, \qquad n = 1, 2 \tag{15}$$

$$r - g = \frac{ROA_1 - (i_1 + S i_2)}{Q_1} - \frac{\gamma_1 + S \gamma_2}{Q_1} g^2 \tag{16}$$

- **Cobb–Douglas intangible share (fn. 25):** $\eta = \frac{S R_2}{R_1 + S R_2}$.
- **Rents as fraction of value added & markup (p. 19, Table 1):** $s = (1 - s_L)(1 - 1/\mu)$, $\tilde{\mu} = 1/(1 - s)$.
- **Footnote 33 fixed-rents counterfactual ($\hat{S}$):** Smallest positive root of $A \hat{S}^2 + B \hat{S} + C = 0$ holding $\mu = \mu^{(1985)}$ fixed:

$$A = i_2 + \gamma_2 g(i_2 + g + \gamma_2 g^2)$$

$$B = i_1 + i_2 - ROA_1 - Q_1 i_2 + \gamma_1 g(i_2 + g) + \gamma_2 g(i_1 + g - Q_1 g - ROA_1) + 2\gamma_1\gamma_2 g^3$$

$$C = \frac{ROA_1 Q_1}{\mu^{(1985)}} + i_1 - ROA_1 - Q_1 i_1 + \gamma_1 g(i_1 + g + \gamma_1 g^2 - ROA_1 - Q_1 g)$$

*Erratum (p. 21, fn. 33): NBER WP 28988 prints $\gamma_2 g$ instead of $\gamma_2 g^2$ inside $A$, and $i_2$ instead of $i_1$ inside the $\gamma_2 g(\cdots)$ term of $B$; $C$ is exact. Corrected above (the printed typos shift the NFCB 2001–2017 root $\hat{S}$ from `0.2535` to `0.2990`).*

- **Subsector regression (Section 4.4, Eq. 17):**

$$\mu_{s,t} = \alpha_s + \beta \eta_{s,t} + \epsilon_{s,t} \tag{17}$$

---

## 4. Documented Printed Errata in NBER WP 28988 (July 2021)

1. **p. 8, Eq. (5):** First denominator prints $K_{n,t+k}$ instead of aggregate capital $K_{t+k}$.
2. **p. 21, Footnote 33:** Quadratic coefficient $A$ prints $\gamma_2 g$ instead of $\gamma_2 g^2$, and $B$ prints $i_2$ instead of $i_1$ inside $\gamma_2 g(\cdots)$ ($C$ is exact); the typos shift NFCB 2001–2017 $\hat{S}$ from `0.2535` to `0.2990`.
3. **p. 26, Section 4.3:** Prints *"for 41% half of the total investment gap"* (spurious word *"half"*).
4. **p. 30, Section 4.4:** Swaps symbols in prose (*"rents parameter $\eta$ and intangible intensity $\mu$"*; $\mu$ is rents and $\eta$ is intangible share).
5. **p. 36, Section 5.6:** Prints *"homogeneous of degree $\mu$"* instead of $1/\mu$.
6. **p. 36, Section 5.7:** States *"Along the balanced growth path, it must be that $d_t < 0$, so $f'(d_t) < 1$"*, contradicting p. 14 fn. 15 ($d_t = d > 0$ on the BGP, where $f'(d_t) < 1$).
7. **p. 45, Table 1:** NFCB 2001–2017 decomposition shares sum to `109%` (`71+14+24` vs. exact `61.2/14.2/24.6`), and Compustat R&D+OC printed $Q_1 - q_1$ (`0.859` / `1.446`) disagrees with $Q_1 - (1 + 3g)$ (`0.686` / `1.105`).
8. **p. 47, Table 3 caption:** References *"subsectors described in Tables 1 and 2"* (subsector NAICS definitions are in the Appendix).
9. **p. 52, Figure 5 caption:** Copy-pasted from Figure 3 (*"change in the intangible share in production, $\eta$"*), whereas Figure 5 plots rents as a fraction of value added.
