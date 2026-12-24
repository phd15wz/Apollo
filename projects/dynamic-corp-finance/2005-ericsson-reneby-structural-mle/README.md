# Ericsson & Reneby (2005) — Estimating Structural Bond Pricing Models

Replication of **Jan Ericsson and Joel Reneby (2005)**, *"Estimating Structural Bond Pricing Models,"* *The Journal of Business*, Vol. 78, No. 2, pp. 707–735.

## Motivation & Role in Apollo

Structural corporate bond and equity models (Black–Scholes/Merton, Briys–de Varenne, Leland–Toft) price securities as contingent claims on an **unobservable** firm asset value $\omega_t$ with unobservable volatility $\sigma$. Ericsson & Reneby (2005) evaluate two estimation methods on simulated stock-price paths:

1. **Transformed-Data Maximum Likelihood (ML; Duan 1994, 2000):** Uses the exact inverse equity map $\omega_i = E^{-1}(E_i^{\text{obs}}, t_i; \sigma)$ and Jacobian $\left|\partial E_i / \partial \ln \omega_i\right|^{-1}$ to form the exact log-likelihood of observed equity prices, together with delta-method asymptotic standard errors for $(\hat{\sigma}, \hat{\omega}_n, \hat{B}, \hat{S})$.
2. **Volatility Restriction (VR; Ronn & Verma 1986; KMV):** Estimates constant historical equity volatility $\hat{\sigma}_E^{\text{VR}}$ and solves the two-equation system matching $E_n^{\text{obs}}$ and instantaneous equity volatility.

Because leverage changes over the estimation window, historical average equity volatility diverges from current equity volatility—causing VR to systematically **overpredict credit spreads on rising asset paths** and **underpredict on falling paths** (the *volatility restriction effect*), especially in Leland & Toft where equity volatility explodes near the endogenous default barrier. ML disentangles leverage from business risk, remains virtually unbiased, and achieves dramatically lower variance across all models and sample sizes.

## Repository Layout

```text
2005-ericsson-reneby-structural-mle/
├── README.md                          # Study overview, verification summary, and errata
├── papers/                            # Gitignored: source PDF, converted Markdown, formula sheet
└── scripts/
    └── ericsson_reneby_2005.py        # Zero-dependency stdlib Python replication & verification
```

## Implementation Highlights

- **Zero external dependencies** (pure Python standard library).
- Implements all three structural models in Ericsson & Reneby (2005):
  - **Black & Scholes (1973) / Merton (1974) (BSM)** — single zero-coupon bond, default at maturity.
  - **Briys & de Varenne (1997) (BV)** — stochastic Vasicek short rate, exogenous barrier $L_t = \delta N P(t, T)$, APR deviations $(f_1, f_2)$, and exact joint Gaussian $(r_t, \ln \omega_t)$ path simulation.
  - **Leland & Toft (1996) (LT)** — continuously rolled finite-maturity coupon debt, tax shields, bankruptcy costs, and endogenous default barrier $L$.
- **Profile log-likelihood reduction:** Concentrates out the market price of risk $\lambda$ in closed form for any candidate $\sigma$, reducing ML optimization to a fast 1D search, followed by a full $2 \times 2$ observed-information Hessian inverse for delta-method standard errors.
- **Warm-started safeguarded secant/Newton inversion** along each daily equity path.

## Verification Summary

Run the self-verifying suite:

```bash
python scripts/ericsson_reneby_2005.py              # fast verification (--n-paths 40)
python scripts/ericsson_reneby_2005.py --n-paths 500
```

### Deterministic Benchmarks (Exact)
- **Table 1 quasi-debt ratios:** $D_{\text{rf}}/\omega_1 = 0.75$ and $1.00$ verified for BSM and LT.
- **LT credit-spread range (p. 718):** $104.0\text{ bps}$ (low-fin / low-bus) to $599.7\text{ bps}$ (high-fin / high-bus), matching *"104 to over 600 basis points"*.
- **LT barrier & equity-volatility schedule (Section V.C, p. 729):** $L = 686.55$ (paper: $687$); $\sigma_E = 94.6\%,\; 247.2\%,\; 437.4\%,\; 2{,}046.4\%$ at $\omega \in \{1000, 800, 750, 700\}$ (paper: $95\%,\; 246\%,\; 439\%,\; 2{,}046\%$).
- **BV structural identities:** Boundary recovery $B(L_t, t) = f_1 L_t$, risk-free limit $B(\infty, t) = N P(t, T)$, and BSM convergence ($\delta, \gamma \to 0$) verified to $< 10^{-5}$.
- **Jacobians & inverse-equity round-trips:** Verified to $< 10^{-8}$ across all three models.

### Monte Carlo Benchmarks (`--n-paths 40 --seed 2005`)
- **Table 3 (LT Volatility Restriction Effect):**
  - Asset risk ($\hat{\sigma} - \sigma$): ML mean $-0.17\%$, std $0.89\%$, mean SE $0.97\%$ (paper: $0.0\%, 1.0\%, 1.0\%$) vs. VR mean $+1.31\%$, std $3.83\%$ (paper: $+1.6\%, 3.9\%$).
  - Relative spreads: ML mean $-1.4\%$, std $15.2\%$ (paper: $+1\%, 17\%$) vs. VR mean $+50.5\%$, std $88.6\%$ (paper: $+53\%, 90\%$), with VR biased $+82.9\%$ on increasing paths and $-25.3\%$ on decreasing paths (paper: $+64\%$ / $-32\%$).
- **Table 4 (BSM Sample Size $n \in \{90, 250, 500, 750\}$):**
  - ML $\hat{\sigma}$ std (mean SE) declines monotonically: $3.78\%\,(3.30\%) \to 1.67\%\,(1.98\%) \to 1.55\%\,(1.40\%) \to 1.15\%\,(1.09\%)$ (paper: $3.3\% \to 1.9\% \to 1.2\% \to 1.0\%$), while VR std fails to converge ($3.4\%\text{--}5.0\%$).
- **BV Cross-Model Check:** ML dominates VR on both asset risk ($\text{std } 1.06\%$ vs. $2.38\%$) and spreads ($\text{std } 9.77\%$ vs. $18.42\%$).

## Printed Paper Errata Handled in Code

- **BSM Eq. (2) (p. 712):** Prints $\varphi(\mathrm{i}_1)$ and $e^{-t(T-t)}$ instead of $\Phi(d_1)$ and $e^{-r(T-t)}$.
- **LT Eq. (7) (p. 714):** Omits the $1/T$ factor on $(1 - k)L$ for an individual bond with $P = N/T$ and $c = C/T$.
- **LT Appendix (pp. 732–733):** $I(\omega)$ swaps $i(\omega, T)$ and $j(\omega, T)$ relative to Leland & Toft (1996); $i(\omega, s)$ and $J(\omega)$ write exponent $a$ for $y$; $L$ retains $P, a$ for $N, k$; $y$ writes $b$ for $\beta$.
- **BV Appendix (p. 732):** $B(0, T)$ omits the minus sign in $e^{-aT}$; $A(0, T)$ prints $[B(0, T) + T]$ instead of $[B(0, T) - T]$; Eq. (13) prints $\Delta t$ instead of $T$.
- **Discrete simulation (p. 718):** Constant-rate recursion prints $\ln \omega_2$ for $\ln \omega_i$; stochastic-rate equations print an extra $\gamma$ factor and duplicate the $(r_i - \bar{r})$ drift term.
- **Section IV.A BV prose example (p. 718):** Cites leverage $82\%$ with a $270\text{ bps}$ spread for BV HF/LB, which is incompatible with a 10-year zero-coupon bond having $D_{\text{rf}}/\omega_1 \le 1.00$ ($e^{-10 \times 0.0270} = 76.3\%$).
