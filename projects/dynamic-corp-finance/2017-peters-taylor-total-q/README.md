# Peters & Taylor (2017) — Intangible Capital and the Investment-$q$ Relation

Study and replication of **Ryan H. Peters and Lucian A. Taylor**, *"Intangible Capital and the Investment-$q$ Relation"*, February 21, 2016 Wharton working paper (SSRN 2405231; published in *Journal of Financial Economics*, Vol. 123, No. 2, 2017, pp. 251–272).

## Public Code & Data Notes
- **Official dataset:** Maintained by the authors on **WRDS** (*Peters and Taylor Total Q* database, merged via `gvkey`/`fyear`).
- **Open-source PIM implementation:** Standard Compustat implementations implementing Appendix B's `xsga - xrd - rdip` screen and perpetual-inventory method are available on GitHub (e.g., `michaelewens/Intangible-capital-stocks`).

## Layout
- `scripts/peters_taylor_2017.py` — Zero-dependency Python stdlib implementation of Appendix B.1–B.2 (`isolate_sga`, `estimate_initial_stock`, `accumulate_pim`), Eqs. (9)–(15) proxies (`q_tot`, `q*`, investment/cash-flow rates), Footnote 14 macro conversion, Prediction 5 steady-state mix, and closed-form Erickson–Jiang–Whited (2014) 3rd-order cumulant estimation.
- `papers/` *(gitignored)* — Formula sheet (`peters-taylor-2017-formulas.md`) and paraphrased Markdown conversion (`00-front-matter.md`–`08-figures-and-tables.md`).

## Verification (`python projects/dynamic-corp-finance/2017-peters-taylor-total-q/scripts/peters_taylor_2017.py`)
- **Appendix B.1 SG&A isolation & B.2 PIM:** All edge cases and `G0_RD` / `G0_FKS` / `G0_zero` checks passed.
- **Eqs. (9)–(15) proxies & Footnote 14 macro conversion:** Exact identity checks passed.
- **Prediction 5 steady-state intangible mix (Eq. 8 & Eq. 23):** Analytical `0.34579` vs. simulated `0.34579` (`diff = 2.73e-08`).
- **Synthetic panel (Predictions 3–4, two-way firm+year FEs & EJW 2014 3rd-order cumulants):** With positive $(\zeta^m_i + p^m_i + p^m_t)$ activating Prediction 4's omitted term, apples-to-apples checks confirm downward bias and lower $R^2$ on standard $(\iota^*, q^*)$: noiseless OLS (`0.0657, R²=0.789` vs. `0.0694, R²=0.807`), noisy OLS (`0.0506, R²=0.598` vs. `0.0520, R²=0.601`), and EJW cumulants (`0.0665` vs. `0.0676`). Unbiased recovery of `phy` (`0.0676` vs. `0.0700`), `int` (`0.0355` vs. `0.0370`), and `tot` (`0.1030` vs. `0.1070`), OLS attenuation (`0.0793`), and comovement drop (`0.766 -> 0.454`).
- **Non-targets:** Raw Compustat/BEA/Ritter empirical panel regressions (Tables 1–9 data columns) are excluded due to proprietary data; published values are transcribed as reference benchmarks in `papers/08-figures-and-tables.md`.
