# Hackbarth & Mauer (2012) — Optimal Priority Structure, Capital Structure, and Investment

Replication and reference study of **Dirk Hackbarth and David C. Mauer**, *"Optimal Priority Structure, Capital Structure, and Investment,"* *The Review of Financial Studies*, Vol. 25, No. 3 (March 2012), pp. 747–796.

This study extends the single-stage trade-off framework (Leland 1994) to a **two-stage growth-option setting** with endogenous investment timing ($T_s$), multiple perpetual debt issues ($C_0$ at $t=0$ and $C_s$ at $T_s$), and **contractual debt priority rules** in post-investment default.

---

## 1. Core Economic & Mathematical Architecture

1. **Two-stage diffusion & valuation (Sections 1.1, 1.3–1.4, Appendix 1):** Pre-tax EBIT $X_t$ follows geometric Brownian motion with drift $\mu$ and volatility $\sigma$. Before exercise ($X_{dl} < X < X_s$), claims are priced via two-sided Arrow–Debreu hitting claims $\Delta(X)$ (default at $X_{dl}$ before $X_s$) and $\Sigma(X)$ (investment at $X_s$ before $X_{dl}$). Exercising the growth option at cost $I_s$ permanently scales EBIT from $X$ to $\Pi X$ ($\Pi > 1$).
2. **Simultaneous investment and financing conflicts (Section 1.5, Table 1):**
   - **All-equity financed growth option (Myers 1977 underinvestment):** Equityholders pay $I_s$ while risky initial debt shares the upside, delaying exercise ($X_s = 29.17$ vs. FB $24.12$) and lowering optimal leverage ($0.46$ vs. $0.54$).
   - **Debt–equity financed growth option (*overinvestment*):** Issuing expansion debt $C_s$ at $T_s$ under equal priority dilutes initial debt $C_0$, inducing equityholders to accelerate exercise ($X_s = 23.80$ in SB/FB, $24.27$ in SB/SB vs. FB $26.51$) and causing initial leverage to collapse when the firm cannot commit to first-best financing ($MLev = 0.12$ in D3).
3. **Priority structure as a dynamic contract (Sections 1.6, 3.1–3.3, Tables 3–5):**
   - **Equal priority (*pari passu*):** $\beta_0 = C_0 / (C_0 + C_s)$.
   - **Me-first for time-$0$ debt:** $R_0 = \min[L_h(X_{dh}), C_0 / r]$, shifting incentives from overinvestment toward underinvestment.
   - **Me-first for time-$T_s$ debt:** $R_s = \min[L_h(X_{dh}), C_s / r]$, maximizing $T_s$ debt capacity at the cost of severe time-$0$ dilution.
   - **Normative optimal priority ($\beta_0^* \in [0, 1]$):** Jointly optimizing $(C_0^*, C_s^*, \beta_0^*)$ yields an interior priority split ($\beta_0^* \approx 0.57\text{--}0.59$) that balances over- and underinvestment and reduces agency costs to $0.03\%\text{--}0.07\%$.
   - **Issuance frictions (Section 1.2, Table 5):** Unconstrained firms with few growth opportunities prefer senior initial debt (me-first $t=0$), whereas financially constrained firms preserve junior capacity (equal priority or me-first $t=T_s$).

---

## 2. Repository Layout & Usage

```text
2012-hackbarth-mauer-priority-investment/
├── README.md                      # Study overview and replication summary (tracked)
├── scripts/
│   └── hackbarth_mauer_2012.py    # Zero-dependency Python replication & verification suite (tracked)
└── papers/                        # Local PDF, formula reference, & converted Markdown notes (gitignored; backed up privately)
```

### Run the Replication Suite

From the repository root (Python 3.10+, standard library only):

```bash
python projects/dynamic-corp-finance/2012-hackbarth-mauer-priority-investment/scripts/hackbarth_mauer_2012.py
```

---

## 3. Verified Replication Benchmarks

Base-case parameters: $X_0 = 20$, $\Pi = 2.0$, $I_s = 200$, $\sigma = 25\%$, $\mu = 1\%$, $r = 6\%$, $\tau = 15\%$, $\alpha = 25\%$.

| Benchmark | Paper (Hackbarth & Mauer 2012) | Replicated (`hackbarth_mauer_2012.py`) |
| :--- | :---: | :---: |
| **Table 1 Panel A (FB):** $C_0^*$, $X_{dl}$, $X_s$, $V_l$, $MLev$, $\bar{T}_s$ | 20.09, 6.98, 24.12, 517.50, 0.54, 1.77 | 20.09, 6.98, 24.12, 517.50, 0.54, 1.77 |
| **Table 1 Panel A (SB):** $C_0^*$, $X_{dl}$, $X_s$, $V_l$, $MLev$, $\bar{T}_s$ | 16.86, 5.93, 29.17, 515.04, 0.46, 3.61 | 16.86, 5.93, 29.17, 515.04, 0.46, 3.61 |
| **Table 1 Panel D1 (FB/FB):** $C_0^*$, $C_s^*$, $X_s$, $V_l$, $CSP_s$ | 11.43, 25.90, 26.51, 527.59, 135.48 | 11.43, 25.90, 26.51, 527.59, 135.48 |
| **Table 1 Panel D2 (SB/FB):** $C_0^*$, $C_s^*$, $X_s$, $V_l$, $AC$ | 13.90, 19.62, 23.80, 525.93, 0.32% | 13.90, 19.62, 23.80, 525.93, 0.32% |
| **Table 1 Panel D3 (SB/SB):** $C_0^*$, $C_s^*$, $X_s$, $V_l$, $AC$ | 4.73, 35.31, 24.27, 524.40, 0.61% | 4.73, 35.31, 24.27, 524.40, 0.61% |
| **Table 3 Panel B (Me-first $t=0$ SB/FB):** $\gamma_0$, $C_0^*$, $X_s$, $V_l$ | 0.65, 8.54, 28.20, 526.63 | 0.65, 8.54, 28.20, 526.63 |
| **Table 3 Panel B (Me-first $t=0$ SB/SB, $\beta_0=1$):** $\gamma_0$, $C_0^*$, $V_l$ | 1.00, 13.41, 525.17 | 1.00, 13.41, 525.17 (capped global: 8.54, 526.63) |
| **Table 3 Panel C (Me-first $t=T_s$ SB/FB):** $\gamma_0$, $C_0^*$, $V_l$ | 0.00, 2.24, 523.47 | 0.00, 2.24, 523.47 |
| **Table 3 Panel C (Me-first $t=T_s$ SB/SB):** $C_0^*$, $X_s$, $V_l$ | 3.52, 23.46, 522.93 | At $C_0=3.52$: 23.46, 522.93 (Table 5B global: 2.00, 523.43) |
| **Table 3 Panel D (Optimal SB/FB):** $\beta_0^*$, $C_0^*$, $C_s^*$, $V_l$ | 0.59, 11.22, 25.97, 527.51 | 0.59, 11.22, 25.97, 527.51 |
| **Table 3 Panel D (Optimal SB/SB):** $\beta_0^*$, $C_0^*$, $C_s^*$, $V_l$ | 0.57, 12.03, 22.94, 527.34 | 0.57, 12.02, 22.95, 527.34 |
