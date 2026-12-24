# Chen (2010) — Macroeconomic Conditions and the Puzzles of Credit Spreads and Capital Structure

**Citation:** Chen, Hui (2010). *"Macroeconomic Conditions and the Puzzles of Credit Spreads and Capital Structure."* *The Journal of Finance*, 65(6), 2171–2212.

---

## Overview & Economic Mechanism

Chen (2010) embeds a dynamic trade-off capital structure model (building on Goldstein, Ju, and Leland 2001) inside a continuous-time Bansal–Yaron (2004) long-run risk economy with Duffie–Epstein (1992) recursive preferences and a 9-state continuous-time Markov chain governing aggregate expected growth $\theta_m(s_t)$ and economic uncertainty $\sigma_m(s_t)$.

The model addresses the **credit spread puzzle** and the **under-leverage puzzle** simultaneously through three reinforcing countercyclical comovements:
1. **Countercyclical risk prices:** With $\gamma = 7.5 > 1/\psi = 2/3$, bad macro shocks raise marginal utility both via Brownian volatility ($\eta(s_t) = \gamma\sigma_m(s_t)$) and via discrete regime-switch jumps ($\kappa(i,j) = (\delta - \gamma)\log(h(j)/h(i))$), amplifying risk-neutral transition intensities into recessions ($\tilde{\lambda}_{jk} = e^{\kappa(j,k)}\lambda_{jk}$).
2. **Countercyclical endogenous default boundaries:** Lower expected growth and higher discount rates in recessions reduce equity's continuation value, causing equity holders to default at higher cash-flow levels in bad states (even though the asset-value default boundary is procyclical because unlevered valuation multiples $v(s_t)$ fall sharply).
3. **Countercyclical default losses:** Firm recovery rates $\alpha(s_t)$ fall in low-growth, high-uncertainty states (Shleifer–Vishny fire-sale channel), concentrating deadweight losses in states where marginal utility is highest and deterring firms from taking high leverage ex ante.

---

## Model & Implementation Summary

- **Script:** [`scripts/chen_2010.py`](scripts/chen_2010.py) (zero-dependency Python stdlib).
- **Stage 1 — No Business Cycle Risks ($n=1$, Table IV & footnote 8):** Exact closed-form dynamic capital structure with upward restructuring, smooth-pasting default boundary, and 10-year shadow par coupon bond spreads (both no-reset Black–Cox and reset-barrier IMEX PDE).
- **Stage 2 — 9-State Markov Chain & Recursive-Preference SDF (Table A.I, Table I, Figure 3):** Nonlinear Newton solver for Eq. `(A4)` ($h(i)$ to `< 1e-16` residual), real/nominal risk-free rates, jump-risk premia $\exp(\kappa(i,j))$, unlevered valuation multiples $\mathbf{v}$, and default-free consol prices $\mathbf{b}$.
- **Stage 3 — Full 9-State Jobert–Rogers (2006) Solver (Proposition 2, Tables V & VI):**
  - Shifted QR eigensolver for the $2k \times 2k$ quadratic eigenvalue problems (up to $18 \times 18$, real distinct eigenvalues).
  - Normalized-basis $2n^2 \times 2n^2$ ($162 \times 162$) linear boundary system with single LU factorization across all $3+n$ right-hand sides, exact smooth pasting (`max residual < 1e-6`), optimal coupon search, and free per-state refinement of the 9 restructuring boundaries $X_U(1\dots 9)$.
  - Coupled 9-state 1D IMEX PDE for 10-year physical default probabilities, restructuring frequencies, conditional debt recovery rates, and risk-neutral 10-year shadow par credit spreads.

---

## Key Replication Results

| Benchmark | Metric | Model | Paper |
| :--- | :--- | :---: | :---: |
| **Table IV ($n=1$, $\eta=0.30$)** | Market Leverage / Static Leverage (fn. 8) | `49.2%` / `60.2%` | `50.1%` / `59.6%` |
| | Interest Coverage / Net Tax Benefit / Eq. SR | `1.37` / `11.4%` / `0.18` | `1.3` / `11.9%` / `0.19` |
| | 10-yr Spread, no-reset ($\eta=0.15, 0.30, 0.50$) | `40.2 / 64.2 / 113.3` bps | `37.4 / 57.0 / 101.1` bps |
| **Table V Panel A (Benchmark Mean)** | Market Leverage / Interest Coverage / Eq. SR | `39.2%` / `2.2` / `0.19` | `37.4%` / `2.2` / `0.19` |
| | 10-yr Restr. Freq / Net Tax Benefit / CS10 | `0.54` / `5.8%` / `126.5` bps | `0.48` / `6.2%` / `104.5` bps |
| **Table V Panel B (Constant $\alpha$ Mean)** | Market Leverage / Interest Coverage / Net Tax Ben. | `56.5%` / `1.3` / `11.4%` | `53.6%` / `1.3` / `11.4%` |
| **Table VI Panel A (Jump-Risk Only Mean)** | Market Leverage / Interest Coverage / Eq. SR / CS10 | `34.5%` / `1.3` / `0.10` / `93.9` bps | `32.9%` / `1.0` / `0.09` / `65.0` bps |
| **Table VI Panel B (High Corr. / Aaa Mean)** | Market Leverage / Interest Coverage / Net Tax Ben. | `39.9%` / `2.4` / `5.7%` | `37.0%` / `2.5` / `5.8%` |

---

## Paper Errata & Calibration Notes

### Printed Errata Identified
1. **Table III Panel B (p. 2192):** Prints $\alpha(s_t) = 0.59 - 10.12\theta_m(s_t) - 139.05\theta_m^2(s_t) + 5.90\sigma_m(s_t)$, which violates the monotonicity constraint on p. 2191 and contradicts Figure 3 Panel D. Flipping the signs on $a_1$ and $a_3$ to $+10.12\theta_m$ and $-5.90\sigma_m$ reproduces Figure 3 Panel D ($\alpha(1)=0.647$, $\alpha(5)=0.568$, $\alpha(9)=0.204$).
2. **Eq. `(A18)` (p. 2206):** Prints summation upper limit $2(n-k+1)$; since $|\mathcal{I}_{n+k}| = n-k$, the correct limit is $2(n-k)$ (giving $2n^2$ total coefficients, matching p. 2208).
3. **Eq. `(A37)` (p. 2209):** Prints $(\mathbf{r}^n - \tilde{\boldsymbol{\Lambda}})^{-1}_{[\mathcal{I}_k, \mathcal{I}_k]}$; the dimensionally consistent block is $[\mathcal{I}_{n+k}, \mathcal{I}_{n+k}]$, matching Eq. `(A27)`.

### Calibration Caveats
- **Unpublished $9 \times 9$ generator $\boldsymbol{\Lambda}$:** Table A.I reports all 9 states $(\sigma_m, \theta_m)$, but the $9 \times 9$ generator matrix $\boldsymbol{\Lambda}$ is only in the Internet Appendix. `chen_2010.py` constructs a quarterly Jarrow–Lando–Turnbull (1997) generator ($\Delta = 0.25$ yr) matching Bansal–Yaron (2004) continuous-time persistence rates and $\pi_5 = 0.54$. This explains the residual level differences in Table I ($E(r_f)=2.02\%$ vs. $1.47\%$, $E(r_m-r_f)=5.13\%$ vs. $6.71\%$) and Tables V–VI while preserving all structural mechanisms.
- **10-year shadow bond spreads:** Both no-reset Black–Cox and reset-barrier IMEX PDE spreads are reported; residual differences relative to printed Table IV–VI spreads reflect Chen's unpublished simulation/monitoring convention for the shadow 10-year bond.

---

## Usage

```bash
python scripts/chen_2010.py
```
