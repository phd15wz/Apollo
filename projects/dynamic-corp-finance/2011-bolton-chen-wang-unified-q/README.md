# Bolton, Chen, and Wang (2011) — Unified Theory of Tobin's $q$, Investment, Financing, and Risk Management

Replication of Patrick Bolton, Hui Chen, and Neng Wang (2011), *"A Unified Theory of Tobin's $q$, Corporate Investment, Financing, and Risk Management"*, *The Journal of Finance*, Vol. 66, No. 5, pp. 1545–1578.

---

## Layout

```text
2011-bolton-chen-wang-unified-q/
├── README.md
├── papers/    # Source PDF, formula reference, and paraphrased section notes (gitignored)
│   ├── Bolton, Chen and Wang (JF, 2011).pdf
│   ├── bolton-chen-wang-2011-formulas.md
│   ├── 00-front-matter.md ... 06-conclusion-and-references.md
│   └── Bolton-Chen-Wang-Unified-q-2011.md
└── scripts/
    └── bolton_chen_wang_2011.py
```

---

## Methodology & Implementation

- **Homogeneity reduction:** Firm value $P(K, W) = K \cdot p(w)$ in the cash–capital ratio $w = W / K$ reduces the 2D HJB to a 1D nonlinear free-boundary ODE (eq. 13) with optimal investment $i(w) = \frac{1}{\theta}\bigl(\frac{p(w)}{p'(w)} - w - 1\bigr)$ (eq. 14).
- **Backward RK4 shooting + bisection:** At any trial payout boundary $\overline{w}$, smooth pasting $p'(\overline{w}) = 1$ (eq. 16) and super-contact $p''(\overline{w}) = 0$ (eq. 17) yield a quadratic for $p(\overline{w}) - \overline{w}$. The ODE is integrated backward via RK4 and $\overline{w}$ is bisected to match the lower boundary:
  - **Case I (Liquidation):** $p(0) = l$ (eq. 18).
  - **Case II (Refinancing):** $p(0) = p(m) - \phi - (1 + \gamma) m$ and $p'(m) = 1 + \gamma$ (eqs. 19–20).
  - **Section V (Credit Line):** Extends the domain to $[-c, \overline{w}]$ with borrowing spread $\alpha$ for $w < 0$ (eq. 31) and $C^1$ continuity at $w = 0$.
  - **Section IV (Dynamic Hedging):** Solves the HJB (eq. 28) with margin constraint $|\psi W| \le \pi \kappa W$ (eqs. 25, 29–30).
- **Stationary distribution (Section III.D):** Computed in closed form under the physical drift $\hat{\mu} = \mu + \eta \rho \sigma$ with reflection at $\overline{w}$ and reinjection $0 \to m$.

---

## Verification

Run the zero-dependency Python stdlib suite from the repository root:

```bash
python projects/dynamic-corp-finance/2011-bolton-chen-wang-unified-q/scripts/bolton_chen_wang_2011.py
```

All **25 checks** against the paper's printed benchmarks pass:
- **First best:** $i^{FB} = 0.1512$ (paper `0.151`), $q^{FB} = 1.2267$ (paper `1.23`).
- **Case I (liquidation):** $\overline{w} = 0.2218$ (`0.22`), $i(\overline{w}) = 0.1055$ (`0.106`), $p'(0) = 30.37$ (`~30`).
- **Case II (refinancing, $\phi = 1\%$):** $\overline{w} = 0.1926$ (`0.19`), $m = 0.0626$ (`0.06`), $p'(0) = 1.6900$ (`1.69`), $i(0) = -0.2138$ (`-0.214`); ($\phi = 0$): $\overline{w} = 0.1382$ (`0.14`), $m = 0$.
- **Table II (stationary moments, $\phi = 1\%$):** Means/medians/stds for $i, p', q_a, q_m$ match to 3 decimals ($w$ mean `0.155` vs `0.159`).
- **Section V (credit line, $c = 20\%$):** $\overline{w} = 0.0831$ (`0.08`), $c + m = 0.1010$ (`0.10`), $p'(0) = 1.0120$ (`1.01`), $i(0) = 0.1165$ (`0.117`), $i(-c) = -0.0789$ (`-0.079`).
- **Section IV (costly margin hedging):** $w_- = 0.0673$ (`0.07`), $w_+ = 0.1148$ (`0.11`).
