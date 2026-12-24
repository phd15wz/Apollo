# Crouzet & Eberly (2021 WP / 2023 JF) — Rents and Intangible Capital: A Q+ Framework

Replication and study of **Nicolas Crouzet and Janice C. Eberly**, *"Rents and Intangible Capital: A Q+ Framework,"* NBER Working Paper No. 28988 (July 2021); published in *The Journal of Finance*, Vol. 78, No. 4 (August 2023), pp. 1873–1916 (DOI: `10.1111/jofi.13231`).

> **Source Scope & Code Availability:** The Markdown conversion (`papers/00`–`07`) and all Table 1–2 numerical benchmarks target the **July 2021 NBER WP 28988** PDF. The published August 2023 *JF* PDF (`Qplus_published.pdf` on Crouzet's Kellogg page) is noted for future alignment if desired. No official public replication code is posted on the authors' pages, NBER, GitHub, Dataverse, or openICPSR.

---

## 1. Overview & Role in Apollo

Crouzet & Eberly extend neoclassical $Q$-theory (Hayashi 1982; Abel & Eberly 1994) to allow **both economic rents ($\mu \ge 1$) and multiple capital types ($N \ge 2$: physical + intangible capital)** simultaneously. Their main result decomposes the physical "investment gap" $Q_1 - q_1$ into **three distinct terms**:

$$Q_1 - q_1 = \frac{\mu - 1}{r - g} R_1 + q_2 S + \frac{\mu - 1}{r - g} R_2 S$$

1. **Rents attributable to physical capital** (Lindenberg & Ross 1981 effect);
2. **Omitted intangible capital** (Crouzet & Eberly 2019 direct effect);
3. **Rents attributable to intangible capital** (the **interaction term** — quantitatively 25%–41% of the post-2000 investment gap in NFCB / Healthcare / High-tech).

For Apollo's equity-valuation engine, this directly complements **Peters & Taylor (2017)** and **Kogan & Papanikolaou (2014)**: it provides a closed-form mapping from observable $\{i_1, i_2, S, ROA_1, Q_1, g\}$ to implied user costs $(R_1, R_2)$, intangible production share $\eta$, rents curvature $\mu$, and value-added markups $\tilde{\mu}$.

---

## 2. Repository Layout

```text
2023-crouzet-eberly-q-plus/
├── README.md                              # Overview, verified benchmarks, and corrected WP errata
├── scripts/
│   └── crouzet_eberly_2023.py             # Zero-dependency Python stdlib replication & verification
└── papers/                                # Gitignored: WP PDF, formula sheet, and converted Markdown (00-07)
```

---

## 3. Verification Summary

Run the zero-dependency Python stdlib suite from the repository root:

```bash
python projects/dynamic-corp-finance/2023-crouzet-eberly-q-plus/scripts/crouzet_eberly_2023.py
```

All verification checks pass (`exit 0`):

- **Exact algebraic closure (Eqs. 13–16):** Three-term decomposition sums to $Q_1 - q_1$ to `< 1e-12` across all 18 columns of Tables 1 and 2.
- **Table 1 (8 columns, NFCB & Compustat) & Table 2 (10 columns, 5 Compustat sectors, R&D):**
  - Under **printed Eq. (15)** ($\gamma_n r g$): Table 1 max diffs are `eta = 0.0041`, `R1/R2 = 0.0085`, `mu = 0.0420`; Table 2 max diff on `R1/R2` is `0.0825` (driven by high-growth `Services 1985–2000`, $g = 0.082$).
  - Under **Result 2 exact $i_n$** ($R_n = (r - g)(1 + \gamma_n g) + i_n$, when observed $i_n = \Phi_n(1+g)$ already includes adjustment costs): Table 1 max diffs are `eta = 0.0048`, `R1/R2 = 0.0145`, `mu = 0.0474`; Table 2 max diffs drop sharply to **`eta = 0.0087`**, **`R1/R2 = 0.0195`**, **`mu = 0.0459`**.
- **Adjustment-cost sensitivity (NFCB 2001–2017, $(\gamma_1, \gamma_2) \in \{(0,0), (3,12), (8,18)\}$):** Implied rents strictly fall as adjustment costs rise (`mu = 1.280 -> 1.249 -> 1.214`), while the combined intangible share rises (`36.2% -> 38.8% -> 40.2%`), matching Section 5.2.
- **Footnote 33 fixed-rents counterfactual:** Exact quadratic root closes `mu` to `< 1e-10`; holding $\mu$ fixed at its `1985–2000` subperiod level (`1.1536`) lifts implied `K2 / (K1 + K2)` from `14.1%` observed (`S = 0.164`) to `20.2%` (`S_hat = 0.253`) on subperiod-average inputs (comparable in direction to the WP's `2015` endpoint `~30%`).
- **Analytical extensions (Results 3, 4, 5, 7):** Exact reduction of Result 3 (Eq. 10) to Result 2 at $\nu(g) = g$ (`< 1e-12`), Result 4 markup–RTS mapping (`< 1e-12`), Result 5 user-cost-weighted $\mu$ invariance (`< 1e-12`), and Result 7 equity-friction rents amplification (`85.8% -> 90.1%` at $f'(d) = 0.80$).

---

## 4. Printed Errata Corrected (NBER WP 28988, July 2021)

The following five printed typos from the July 2021 NBER Working Paper were corrected in our converted Markdown files (`papers/`) and formula sheet, and marked with italicized erratum notes:

| # | Location | Printed in NBER WP 28988 | Corrected |
| :--- | :--- | :--- | :--- |
| **E1** | p. 8, Eq. (5) | First denominator prints $K_{n,t+k}$ | Aggregate capital $K_{t+k}$ (matching Eq. 4) |
| **E2** | p. 26, §4.3 | *"for 41% half of the total investment gap"* | *"for 41% of the total investment gap"* (spurious word *"half"*) |
| **E3** | p. 30, §4.4 | *"rents parameter $\eta$ and intangible intensity $\mu$"* | *"rents parameter $\mu$ and intangible intensity $\eta$"* (swapped symbols) |
| **E4** | p. 36, §5.7 | *"Along the balanced growth path, it must be that $d_t < 0$, so $f'(d_t) < 1$"* | $d_t > 0$ (matching p. 14, fn. 15) |
| **E5** | p. 52, Fig. 5 caption | Copy-pasted from Fig. 3 (*"change in the intangible share in production, $\eta$"*) | Cumulative change in rents as a fraction of value added |

### Additional Printed Slips & Quantitative Anomalies Flagged

| # | Location | Observation |
| :--- | :--- | :--- |
| **F1** | p. 45, Table 1 (`NFCB 2001–2017`) | Printed decomposition shares sum to `71% + 14% + 24% = 109%`; exact Eq. (13) gives **`61.2% / 14.2% / 24.6%`** (`100.0%`), matching the p. 20 prose (`61%` / `15%` / `25%`). Caption column ranges ("columns 3 to 5", "6 and 7", "8 and 9") are also off by one column. |
| **F2** | p. 45, Table 1 (`Compustat R&D + org. cap.`) | Printed `Q1 - q1` values are `0.859` (`1985–2000`) and `1.446` (`2001–2017`), whereas `Q1 = 1.764 / 2.177` and `q1 = 1 + 3g = 1.078 / 1.072` imply exact `Q1 - q1 = 0.686 / 1.105`. Printed `% intangibles` (`41%` in `2001–2017`) matches `q2 * S / 1.105 = 44%`, not `q2 * S / 1.446 = 34%`. |
| **F3** | p. 15 Eq. (15) vs. p. 46 Table 2 | At high growth (`Services 1985–2000`, $g = 0.082$), printed Eq. (15) (`gamma * r * g`) gives `R2 = 0.392` vs. printed `0.310`, whereas Result 2's exact-$i_n$ form `R_n = (r - g)(1 + gamma_n * g) + i_n` gives `0.329` (reducing max Table 2 `R1/R2` diff from `0.0825` to `0.0195`). |
| **F4** | p. 21, Footnote 33 | Quadratic coefficient $A$ prints $\gamma_2 g(\iota_2 + g + \gamma_2 g)$ instead of $\gamma_2 g^2$, and $B$ prints $\gamma_2 g(\iota_2 + g - Q_1 g - ROA_1)$ using $\iota_2$ instead of $\iota_1$. (`crouzet_eberly_2023.py` derives the exact quadratic directly from Eqs. 14–16.) |
| **F5** | Minor prose/caption slips (all marked inline in `papers/`) | Stray subscript $n$ (p. 8) & $j$ in $Q_{n,j,t}$ (p. 9); missing tilde on $\Pi_t$ (p. 13); $i_n$ vs. $\iota_n$ notation shift; p. 21 "share $R_2$" (should be $S$); p. 24 vs. Table 1 slight sample-average drift; p. 26 "four sectors" (Fig. 5 has five); p. 27–28 "1985" vs. Fig. 6 "1980" & "Freepont McMoRan"; p. 32 "user costs" vs. adjustment costs & typo "user cots"; p. 36 "degree $\mu$" (should be $1/\mu$); p. 37 §5.7 internal physical-rents sign reversal; Table 3 caption omitting "Appendix"; Fig. 3 duplicated phrase & wrong panel (b) legend; Fig. 6 caption top/bottom vs. left/right layout. |

---

## 5. Note on Published Version & Author Code

The authors' Kellogg page and the NBER data appendix (`http://www.nber.org/data-appendix/w28988`) host only PDFs (published 2023 *JF* paper, slides, and Internet Appendix) with no public replication code; Wiley's paywalled Supporting Information drawer (`10.1111/jofi.13231`) has not been inspected. This replication is self-contained from the July 2021 WP PDF without Compustat or Wiley archives; if official replication code is obtained later, `F1`–`F3` should be audited directly against the authors' source scripts.
