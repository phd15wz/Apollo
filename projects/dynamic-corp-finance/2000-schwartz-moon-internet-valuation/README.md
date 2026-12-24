# Schwartz & Moon (2000) — Rational Pricing of Internet Companies

**Citation:** Eduardo S. Schwartz and Mark Moon (2000), "Rational Pricing of Internet Companies," *Financial Analysts Journal*, Vol. 56, No. 3 (May/June 2000), pp. 62–75.

## Overview

This study replicates the continuous-time / discrete-time real-options model of Schwartz and Moon (2000) applied to Amazon.com as of December 31, 1999. Revenues follow a geometric Brownian motion whose expected growth rate $\mu_t$ mean-reverts stochastically to a long-term industry rate $\bar{\mu}$, while revenue volatility $\sigma_t$ and growth-rate volatility $\eta_t$ decay deterministically. Path-dependent loss carry-forwards $L_t$ and cash balances $X_t$ (with cash-exhaustion bankruptcy at $X_t \le 0$) are valued under the risk-neutral measure $\mathbb{Q}$ by Monte Carlo simulation.

## Layout

- `scripts/schwartz_moon_2000.py` — Zero-dependency Python stdlib implementation of Eqs. (6)–(10) and (16)–(20), closed-form Table 4 revenue distributions, synchronized CRN + antithetic Monte Carlo valuation, Table 2 yearly bankruptcy profile, 8-variant level ablation audit, Table 3 sensitivities, Eq. (16) volatility, and $\eta_0$ sweep (Figures 7–8).
- `papers/` — Formula & benchmark reference (`schwartz-moon-2000-formulas.md`); source PDF kept local/gitignored.

## Usage

```bash
python projects/dynamic-corp-finance/2000-schwartz-moon-internet-valuation/scripts/schwartz_moon_2000.py
```

## Verification Scorecard (20,000 Antithetic CRN Paths)

| Benchmark | Printed Target | Observed | Status |
| :--- | :--- | :--- | :--- |
| Table 4 (all 100 cells, 5th–95th + Mean across Y1/3/5/7/10) | max err < 1.0% | `0.66%` (closed-form $\mathbb{Q}$) | **PASS** |
| Table 2 yearly bankruptcy schedule | 27.9% ± 1.5 pp, Y6 peak | `28.16%`, Y6 peak (`27.93%` at 60k paths) | **PASS** |
| Eq. (16) annualized equity volatility | 106% ± 5.0 pp | `106.46%` (firm `106.38%`) | **PASS** |
| Table 3 (14 non-$T$ relative value changes) | diff < 1.5 pp | max diff `0.47 pp` | **PASS** |
| Table 3 (all 15 bankruptcy probabilities) | diff < 1.5 pp | max diff `0.25 pp` | **PASS** |
| Figures 7–8 ($\eta_0$ sweep to $0.06$) | monotone; ~182% @ 0.06 | monotone; `180.9%` @ 0.06 | **PASS** |
| Base firm value (\$5,457M) | \$5,457M ± 5% | `\$7,791.1M` (cash alone `\$6,083.9M`) | **OPEN_DISCREPANCY** |
| Base share value (\$12.42) | \$12.42 ± 5% | `\$18.05` | **OPEN_DISCREPANCY** |
| Table 3 ($T = 26$ relative change, $10\times$ qtr EBITDA) | +2.99% ± 1.5 pp | diff `1.72 pp` (depends on TV multiple) | **OPEN_DISCREPANCY** |

## Key Findings & Open Discrepancy

1. **Exact dynamics match:** Evaluating $(\sigma_t, \eta_t)$ at end-of-quarter steps $t = 1, \dots, 100$ and updating $R_t$ before $\mu_t$ under $\mathbb{Q}$ reproduces all 100 cells of Table 4 within 0.66%, Table 2's yearly default profile, Eq. (16)'s 106% volatility, and 14/15 relative value changes plus all 15 bankruptcy probabilities of Table 3.
2. **Open discrepancy on base valuation level (\$5,457M / \$12.42):** Under Exhibit 2 parameters, discounted terminal cash alone ($\mathbb{E}_Q[X_T e^{-rT}] \approx \$6{,}080\text{M}$) already exceeds the printed \$5,457M total firm value, so no non-negative terminal multiple can close the gap. Eight text-consistent ablations (0×/10×qtr/10×ann terminal multiples, no interest, untaxed interest, start-of-quarter revenue or volatility, $\mu$ updated before $R$) all fail to reach \$5,457M while preserving Table 2's 27.9% bankruptcy rate.
3. **Printed errata documented:** Redundant $\sqrt{\Delta t}$ in Eq. (18) (harmless at $\Delta t = 1$); Exhibit 2 third-column header copy-paste; factor-of-10 prose typos on p. 69 (`30% → 33%` and `70% → 77%` vs. `0.03 → 0.033` and `0.07 → 0.077`); p. 71 `"countries of the world"` for `"states of the world"`; and the anomalous `%` sign / `14` entry in Table 3's "Standard Deviation" column.
