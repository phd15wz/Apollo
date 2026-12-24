# Dangl & Zechner (2021) — Debt Maturity and the Dynamics of Leverage

Replication study of **Thomas Dangl and Josef Zechner (2021)**, *"Debt Maturity and the Dynamics of Leverage,"* *The Review of Financial Studies*, Vol. 34, No. 12 (December 2021), pp. 5796–5840. DOI: `10.1093/rfs/hhaa148`.

## Overview

Dangl & Zechner (2021) endogenize both **debt maturity ($T = 1/m$)** and **dynamic rollover rates ($\delta(y) \in [0, m]$)** in a continuous-time trade-off model with proportional rollover transaction costs ($k_i$), discrete upward recapitalization costs ($k_r$), and bond covenants preventing dilution prior to repurchase. Unlike Leland & Toft (1996) (forced full rollover) or DeMarzo & He (2021) (zero issuance costs, maturity irrelevance), sufficiently short debt ($T < T^{\text{crit}}$) serves as a **commitment device for voluntary deleveraging in bad states**—creating an interior optimal maturity ($T^* \approx 4.26\text{ yr}$ in the base case) and increasing initial debt capacity as maturity shortens.

No co-author replication code is publicly archived (submitted June 2016, prior to *RFS* mandatory code submission). An official Internet Appendix is hosted under Supplementary Data on the OUP article page.

## Layout

- `scripts/dangl_zechner_2021.py` — Zero-dependency Python stdlib implementation using normalized endpoint-centered power-law basis functions (exact conditioning at short maturities), simultaneous damped Newton solvers for full-rollover (`4×4`), 3-region (`m / interior / m`, `6×6`), and 4-region (`m / interior / m / 0`, `7×7`) Markov-perfect equilibria, critical-maturity finder, optimal leverage/maturity sweep, and scaled Monte Carlo simulation.
- `papers/` *(gitignored)* — Source PDF, structured LaTeX formula reference (`dangl-zechner-2021-formulas.md`), and section Markdown conversion (`00`–`07`).

## Verification Summary (`python scripts/dangl_zechner_2021.py`)

- **Figure 2 Critical Maturities ($T^{\text{crit}}$, tolerance `±0.10y`):**
  - Base ($\tau_c = 30.6\%, g = 34.39\%$): **`23.86y`** (paper: `23.86y`, diff `-0.00y`).
  - Graham ($\tau_c = 25.9\%, g = 34.39\%$): **`33.38y`** (paper: `33.40y`, diff `-0.02y`).
  - Low BC ($\tau_c = 30.6\%, g = 25\%$): **`15.49y`** (paper: `15.49y`, diff `-0.00y`).
  - Low BC ($\tau_c = 25.9\%, g = 25\%$): **`21.53y`** (paper: `21.53y`, diff `-0.00y`).
  - High BC ($\tau_c = 30.6\%, g = 45\%$): **`37.16y`** (paper: `37.16y`, diff `-0.00y`).
  - High BC ($\tau_c = 25.9\%, g = 45\%$): **`53.07y`** (paper: `53.07y`, diff `+0.00y`).
- **Figure 1 Rollover Schedules, HJB Residuals & Eq. (17) Check:**
  - $T = 30\text{ yr}$: full rollover ($\delta = m$) in all bad states (`1/y_acute = 33.51%`, `1/y_high = 22.52%`, `1/y_low = 137.20%`).
  - $T = 10\text{ yr}$: `y_low=0.834 < y1=1.118 < y2=1.365 < y_acute=2.103 < y_high=3.527`; nonmonotonic $\delta/m$ (`1.000` near default → `0.059` → `0.444` → `1.000` at $\acute y$); max HJB residuals `6.94e-18` (equity) and `2.78e-17` (debt); Eq. (17) finite-difference max error `7.86e-09`.
- **Figures 3, 4, 9 & fn. 27 (Optimal Maturity & Debt Capacity):**
  - Perpetual ($m = 10^{-5}$): $1/\acute y = 38.80\%$ (paper: `~39%`, tax advantage `4.31%`).
  - Base gross peak (Fig. 3 y-axis, $V/\text{Unlev} - 1$): **`T* = 4.26y`** (`m* = 0.2350`, paper: `~4.26y`), **`5.434%`** (paper: `~5.4%`), $1/\acute y = 65.25\%$ (paper: `~65%`).
  - Base net of $k_r$ (Eq. 21): `T* = 4.57y` (`m* = 0.2187`, `4.788%` net), $1/\acute y = 63.82\%$.
  - Peak debt capacity (Fig. 4): **`79.78%`** near $T = 1.50\text{ yr}$ (paper: `~80%` near `1.5y`).
  - Footnote 27 at $T = 4.26\text{ yr}$: 3-region (no `z0`) $1/\bar y = 35.15\%$ vs. 4-region (`z0` near $\bar y$) $1/\bar y = 34.58\%$, `dV = +0.11 bp` (paper prints `35.16%` / `34.59%`, `< 1 bp`, with labels swapped — see errata below).
  - Graham ($\tau_c = 25.9\%$, Fig. 9): gross peak **`T* = 6.17y`** (`m* = 0.1620`, `2.347%`; paper: `~6.25y`), net Eq. 21 `T* = 7.05y` (`m* = 0.1419`, `1.835%`).
- **Comparative Statics (Figures 5–9, Gross Tax Advantage):**
  - Fig. 5 ($g = 45\%$ vs. $34.39\%$): `T* = 4.35y (> 4.26y)`, `gross_adv = 5.500% (> 5.434%)`, `1/y_acute = 65.62%`.
  - Fig. 6 ($k_i = 0.4\%$ vs. $0.5\%$): `T* = 3.68y (< 4.26y)`, `gross_adv = 5.766% (> 5.434%)`, `1/y_acute = 68.00%`.
  - Fig. 7a ($\sigma = 20\%$ vs. $13\%$): `T* = 3.24y (< 4.26y)`, `gross_adv = 3.391% (< 5.434%)`, `1/y_acute = 48.80%`.
  - Fig. 7b ($\hat\mu = 0.5\%$ vs. $0.0\%$): `T* = 4.41y (> 4.26y)`, `gross_adv = 6.150% (> 5.434%)`, `1/y_acute = 65.92%`.
  - Fig. 9 ($\tau_c = 25.9\%$ vs. $30.6\%$): `T* = 6.17y (> 4.26y)`, `gross_adv = 2.347% (< 5.434%)`.
- **Footnote 26 (Scaled Monte Carlo, 600 firms × 100 yrs, weekly steps at $T = 4.26\text{ yr}$):** `9.05%` time in debt reduction (paper: `8.9%`), risk-neutral default `0.27%/yr` (paper: `0.3%/yr`) vs. perpetual `0.88%/yr` (paper: `1.3%/yr`).

## Printed Errata Noted
- **p. 5806, Eq. (6) underbrace:** `vaule in default` → `value in default`.
- **p. 5810, line 11:** `at its maximum, \delta^* = 0` → `\delta^* = m`.
- **p. 5819, line 15:** `25.8%` → `25.9%` (Graham MTR corporate tax rate).
- **p. 5821, fn. 27:** Swaps the two recapitalization leverage ratios — exact replication at $T^* = 4.26\text{ yr}$ yields `35.15%` *without* stopping rollover (3-region) vs. `34.58%` *with* $\delta = 0$ near $\bar y$ (4-region, $\Delta V = +0.11\text{ bp}$), because $\delta = 0$ adds $+m$ to the drift of $dy/y$ and delays recapitalization to a higher $\bar y$.
- **Fig. 3 / Fig. 9 vs. Eq. (21):** Figs. 3 and 9 plot the *gross* tax advantage $V/\text{Unlev} - 1$ (peaking at $T^* \approx 4.26\text{ yr}$ base, `6.17–6.25 yr` Graham), whereas Eq. (21) maximizes the *net* objective $V - k_r B$ (peaking at $T^* \approx 4.57\text{ yr}$ base, `7.05 yr` Graham).
