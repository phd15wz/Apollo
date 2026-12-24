# Credit Spreads, Optimal Capital Structure, and Implied Volatility with Endogenous Default and Jump Risk — Formula Reference

**Paper:** Nan Chen and S. G. Kou (2009), *"Credit Spreads, Optimal Capital Structure, and Implied Volatility with Endogenous Default and Jump Risk"*, *Mathematical Finance*, Vol. 19, No. 3 (July 2009), pp. 343–378.

**Scope:** Structured mathematical reference preserving exact printed equation numbers `(2.1)`–`(2.4)` and `(3.1)`–`(3.5)` (unnumbered displays are left unnumbered with exact theorem, lemma, or page citations).

---

## 1. Asset Dynamics, Debt Structure, and Default Payments (Section 2)

### 1.1 Double-Exponential Jump-Diffusion Asset Process (Section 2.1)

Under risk-neutral probability measure $P$, the firm's unlevered asset value $V_t$ follows:

$$\frac{dV_t}{V_{t-}} = (r - \delta)\,dt + \sigma\,dW_t + d\left(\sum_{i=1}^{N_t} (Z_i - 1)\right) - \lambda \xi\,dt$$
(2.1)

with solution $V_t = V_0 \exp\left\{\left(r - \delta - \frac{1}{2}\sigma^2 - \lambda\xi\right)t + \sigma W_t\right\}\prod_{i=1}^{N_t} Z_i$ *(printed with lowercase $v_t$ on p. 347)*, where $r$ is the constant risk-free rate, $\delta$ is the total payout rate to all investors, $\{N_t\}$ is a Poisson process with rate $\lambda$, and $Y_i := \ln(Z_i)$ are i.i.d. double-exponential random variables with density (unnumbered, p. 348):

$$f_Y(y) = p_u \eta_u e^{-\eta_u y}\mathbf{1}_{\{y \ge 0\}} + p_d \eta_d e^{\eta_d y}\mathbf{1}_{\{y < 0\}}, \qquad \eta_u > 1,\; \eta_d > 0,\; p_u + p_d = 1$$

and mean percentage jump size:

$$\xi = E[Z - 1] = E[e^Y - 1] = \frac{p_u \eta_u}{\eta_u - 1} + \frac{p_d \eta_d}{\eta_d + 1} - 1$$

### 1.2 Stationary Exponential Maturity Profile (Section 2.2)

Over $(t, t + dt)$, the firm continuously issues new debt with par value $p\,dt$, continuous coupon rate $\rho$, and exponential maturity density $\varphi(v) = m e^{-m v}$ (average maturity $1/m$). At any time $t$, par value maturing in $(s, s + ds)$ ($s \ge t$) is:

$$\left(\int_{-\infty}^t p \varphi(s - u)\,du\right) ds = \left(\int_{-\infty}^t p m e^{-m(s - u)}\,du\right) ds = p e^{-m(s - t)}\,ds, \qquad s \ge t$$
(2.2)

Total outstanding par value of debt is constant and equal to $P \equiv p / m$. Corporate tax rate on coupon payments is $\kappa$.

### 1.3 Default Timing and Fractional-Treasury Recovery (Section 2.3)

Default occurs at the first-passage time $\tau = \inf\{t \ge 0 : V_t \le V_B\}$. Reorganization destroys a fraction $(1 - \alpha)$ of $V_\tau$, leaving $\alpha V_\tau$ for bondholders (note $V_\tau \ne V_B$ due to jump overshoot). Under fractional-Treasury recovery (Jarrow & Turnbull 1995), a bond with unit face value, coupon rate $\rho$, and maturity $T > \tau$ receives upon default:

$$c\left\{e^{-r(T - \tau)} + \int_0^{T - \tau} \rho e^{-r s}\,ds\right\} = c\left\{\left(1 - \frac{\rho}{r}\right)e^{-r(T - \tau)} + \frac{\rho}{r}\right\}, \qquad 0 \le c \le 1$$
(2.3)

Matching aggregate default payoffs across all outstanding maturities to $\alpha V_\tau$ gives $c = \frac{m + r}{m + \rho}\frac{\alpha V_\tau}{P}$. Ensuring $0 \le c \le 1$ requires:

$$\frac{m + r}{m + \rho}\,\frac{\alpha V_B}{P} \le 1$$
(2.4)

### 1.4 Security Values and Lemma 2.1 (Sections 2.4–2.5)

Let $B(V; V_B, T)$ be the time-0 price of a unit-par bond maturing at $T$, $v(V; V_B) = V + E\left[\int_0^\tau \kappa \rho P e^{-r t}\,dt\right] - (1 - \alpha)E[V_\tau e^{-r\tau}]$ the total firm value, $D(V; V_B) = P\int_0^\infty m e^{-m T} B(V; V_B, T)\,dT$ total debt value, and $S(V; V_B) = v(V; V_B) - D(V; V_B)$ total equity value.

Define the Lévy exponent $G(x)$ and characteristic equation for $\beta > 0$ (unnumbered, p. 351):

$$G(x) := -\left(r - \delta - \frac{1}{2}\sigma^2 - \lambda\xi\right)x + \frac{1}{2}\sigma^2 x^2 + \lambda\left(\frac{p_d \eta_d}{\eta_d - x} + \frac{p_u \eta_u}{\eta_u + x} - 1\right) = r + \beta$$

By Lemma 2.1 of Kou & Wang (2003), for real $\beta \ge 0$ (with $\lambda > 0, p_u > 0, p_d > 0$) this quartic has four real roots $\gamma_{1,\beta}, \gamma_{2,\beta}, -\gamma_{3,\beta}, -\gamma_{4,\beta}$ satisfying $0 < \gamma_{1,\beta} < \eta_d < \gamma_{2,\beta} < \infty$ and $0 < \gamma_{3,\beta} < \eta_u < \gamma_{4,\beta} < \infty$.

**Lemma 2.1 (pp. 351–352, unnumbered):** Define the weights:

$$c_{1,\beta} = \frac{\eta_d - \gamma_{1,\beta}}{\gamma_{2,\beta} - \gamma_{1,\beta}}\,\frac{\gamma_{2,\beta} + 1}{\eta_d + 1}, \qquad c_{2,\beta} = \frac{\gamma_{2,\beta} - \eta_d}{\gamma_{2,\beta} - \gamma_{1,\beta}}\,\frac{\gamma_{1,\beta} + 1}{\eta_d + 1}$$

$$d_{1,\beta} = \frac{\eta_d - \gamma_{1,\beta}}{\gamma_{2,\beta} - \gamma_{1,\beta}}\,\frac{\gamma_{2,\beta}}{\eta_d}, \qquad d_{2,\beta} = \frac{\gamma_{2,\beta} - \eta_d}{\gamma_{2,\beta} - \gamma_{1,\beta}}\,\frac{\gamma_{1,\beta}}{\eta_d}$$

Note that $c_{1,\beta} + c_{2,\beta} = 1$ and $d_{1,\beta} + d_{2,\beta} = 1$. In the pure Brownian limit $\lambda \to 0$, $c_{1,\beta} = d_{1,\beta} = 1$ and $c_{2,\beta} = d_{2,\beta} = 0$.

Total debt value, bond-price Laplace transform, and total firm value are:

$$D(V; V_B) = \frac{P(\rho + m)}{r + m}\left\{1 - d_{1,m}\left(\frac{V_B}{V}\right)^{\gamma_{1,m}} - d_{2,m}\left(\frac{V_B}{V}\right)^{\gamma_{2,m}}\right\} + \alpha V_B\left\{c_{1,m}\left(\frac{V_B}{V}\right)^{\gamma_{1,m}} + c_{2,m}\left(\frac{V_B}{V}\right)^{\gamma_{2,m}}\right\}$$

$$\int_0^{+\infty} e^{-\beta T} B(V; V_B, T)\,dT = \frac{\rho + \beta}{\beta(r + \beta)}\left\{1 - d_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} - d_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right\} + \frac{\alpha(m + r)}{P(m + \rho)}\frac{\rho + \beta}{\beta(r + \beta)} V\left\{c_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}+1} + c_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}+1}\right\}$$

$$v(V; V_B) = V + \frac{P \kappa \rho}{r}\left\{1 - d_{1,0}\left(\frac{V_B}{V}\right)^{\gamma_{1,0}} - d_{2,0}\left(\frac{V_B}{V}\right)^{\gamma_{2,0}}\right\} - (1 - \alpha) V_B\left\{c_{1,0}\left(\frac{V_B}{V}\right)^{\gamma_{1,0}} + c_{2,0}\left(\frac{V_B}{V}\right)^{\gamma_{2,0}}\right\}$$

with equity $S(V; V_B) = v(V; V_B) - D(V; V_B)$.

---

## 2. Optimal Capital Structure & Smooth Pasting (Section 3.1 & Appendix B)

### 2.1 Two-Stage Optimization Problem

**Stage 1 (Equity holders choose $V_B$ given $P$):**

$$\max_{V_B} S(V; V_B)$$
(3.1)

subject to the limited liability constraint:

$$S(V'; V_B) \ge 0, \qquad \text{for all } V' \ge V_B \ge 0$$
(3.2)

**Stage 2 (Firm chooses $P$ at $t = 0$ anticipating $V_B^*(P)$):**

$$\max_{P} v\bigl(V; V_B^*(P)\bigr)$$
(3.3)

### 2.2 Theorem 3.1 (p. 354, unnumbered)

Define:

$$\epsilon := \frac{\frac{\rho + m}{r + m}(d_{1,m}\gamma_{1,m} + d_{2,m}\gamma_{2,m}) - \frac{\kappa \rho}{r}(d_{1,0}\gamma_{1,0} + d_{2,0}\gamma_{2,0})}{(1 - \alpha)(c_{1,0}\gamma_{1,0} + c_{2,0}\gamma_{2,0}) + \alpha(c_{1,m}\gamma_{1,m} + c_{2,m}\gamma_{2,m}) + 1}$$

- **(a) First-stage solution:** If $\epsilon P < V$, the optimal endogenous default barrier solving (3.1)–(3.2) is $V_B^* = \epsilon P$, which uniquely satisfies the smooth-pasting condition $\left.\frac{\partial S(V; V_B^*)}{\partial V}\right|_{V = V_B^*} = 0$ and local convexity $\left.\frac{\partial^2 S(V; V_B)}{\partial V^2}\right|_{V = V_B} \ge 0$ (Remark B.1, p. 373). Otherwise $\tau_B = 0$.
- **(b) Second-stage solution:** Substituting $V_B^* = \epsilon P$ yields (Appendix B, p. 372):

$$v(V; \epsilon P) = V\left\{1 + \frac{\kappa \rho}{r}\left(\frac{P}{V}\right) - B_3\left(\frac{P}{V}\right)^{\gamma_{1,0}+1} - C_3\left(\frac{P}{V}\right)^{\gamma_{2,0}+1}\right\}$$

where $B_3 := (1 - \alpha) c_{1,0} \epsilon^{\gamma_{1,0}+1} + \frac{\kappa \rho}{r} d_{1,0} \epsilon^{\gamma_{1,0}} > 0$ and $C_3 := (1 - \alpha) c_{2,0} \epsilon^{\gamma_{2,0}+1} + \frac{\kappa \rho}{r} d_{2,0} \epsilon^{\gamma_{2,0}} > 0$. Thus $v(V; \epsilon P)$ is concave (in fact strictly concave, since $B_3, C_3 > 0$ and $\gamma_{1,0}+1, \gamma_{2,0}+1 > 1$) in $P \in (0, V / \epsilon)$ and has a unique optimal debt level $P^*$.

**Remark 3.1 (Bound verifying eq. 2.4):**

$$0 < \epsilon < \frac{\frac{\rho + m}{r + m}(d_{1,m}\gamma_{1,m} + d_{2,m}\gamma_{2,m})}{\alpha(c_{1,m}\gamma_{1,m} + c_{2,m}\gamma_{2,m} + 1)} < \frac{1}{\alpha}\frac{\rho + m}{r + m}$$
(3.4)

---

## 3. Credit Spreads, Implied Volatility, and Default Swaps (Sections 3.2–3.5)

### 3.1 Bond Yield and Short-Maturity Credit Spread Limit (Section 3.2)

For a bond with continuous coupon $\rho$ and maturity $T$, yield to maturity $\nu(T)$ satisfies (unnumbered, p. 356):

$$B(V; V_B, T) = e^{-\nu(T) T} + \frac{\rho}{\nu(T)}\left(1 - e^{-\nu(T) T}\right)$$

with credit spread $\nu(T) - r$.

**Theorem 3.2 (p. 356, unnumbered):**

$$\lim_{T \to 0} \nu(T) - r = \lambda p_d \left(\frac{V_B}{V}\right)^{\eta_d}\left[1 - \frac{\alpha V_B}{P}\,\frac{m + r}{m + \rho}\,\frac{\eta_d}{\eta_d + 1}\right]$$

which is strictly positive whenever downside jump risk is present ($\lambda p_d > 0$). To first order, the default intensity is $h_t = \lambda p_d (V_B / V_t)^{\eta_d}$.

**Total Asset Variance (fn. 10, p. 357):** $\sigma_{\text{total}}^2 = \sigma^2 + \sigma_{\text{jump}}^2$, where for $\eta_u > 2$:

$$\sigma_{\text{jump}}^2 = \lambda\left\{\left[\frac{p_u \eta_u}{\eta_u - 2} + \frac{p_d \eta_d}{\eta_d + 2}\right] - \left[\frac{p_u \eta_u}{\eta_u - 1} + \frac{p_d \eta_d}{\eta_d + 1}\right]^2\right\}$$

### 3.2 Equity Call Options and Implied Volatility (Section 3.3)

The price of a European call option on the whole equity with strike $K$ and maturity $T$ (expiring worthless if default occurs before $T$) is:

$$e^{-r T} E\bigl[\max(S(V_T) - K, 0)\cdot \mathbf{1}_{\{\tau > T\}}\bigr]$$
(3.5)

Implied volatility is inverted via Black–Scholes using the average equity dividend yield $d = r + \ln(S_0 / E[S_T]) / T$ (fn. 12, p. 360).

### 3.3 Credit Default Swaps (CDS) and Equity Default Swaps (EDS) (Section 3.5)

**Proposition 3.1 (CDS spread $s$ for maturity $t < T$ on a $T$-year bond, pp. 364–365, unnumbered):**

$$s = r\,\frac{\left(1 - \frac{\rho}{r}\right)e^{-r(T - t)} A_5(t) + \frac{\rho}{r} A_3(t) - \frac{m + r}{m + \rho}\left(\frac{\alpha}{P}\right)\left\{\left(1 - \frac{\rho}{r}\right)e^{-r(T - t)} A_2(t) + \frac{\rho}{r} A_4(t)\right\}}{1 - A_3(t) - A_1(t)}$$

where the Laplace transforms of $A_1(t)$–$A_5(t)$ are:

$$\mathcal{L}[A_1(t)](\beta) = \frac{1}{r + \beta}\left\{1 - \left[d_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} + d_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right]\right\}$$

$$\mathcal{L}[A_2(t)](\beta) = \frac{V_B}{r + \beta}\left\{c_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} + c_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right\}$$

$$\mathcal{L}[A_3(t)](\beta) = \frac{1}{\beta}\left\{d_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} + d_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right\}$$

$$\mathcal{L}[A_4(t)](\beta) = \frac{V_B}{\beta}\left\{c_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} + c_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right\}$$

$$\mathcal{L}[A_5(t)](\beta) = \frac{1}{r + \beta}\left\{d_{1,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{1,\beta}} + d_{2,\beta}\left(\frac{V_B}{V}\right)^{\gamma_{2,\beta}}\right\}$$

*(Printed erratum note, p. 365: the line following the transforms prints $c_{1,\beta}, c_{1,\beta}$ instead of $c_{1,\beta}, c_{2,\beta}$.)*

**Proposition 3.2 (EDS spread $\tilde{s}$ for notional $N$, recovery-loss fraction $w$, expiry $t$, and equity trigger $S^* = S(V^*; V_B)$, p. 367, unnumbered):**

$$\tilde{s} = r w N \cdot \frac{E\left[e^{-r\varsigma}\mathbf{1}_{\{\varsigma \le t\}}\right]}{1 - E\left[e^{-r\varsigma}\mathbf{1}_{\{\varsigma \le t\}}\right] - e^{-r t} P[\varsigma > t]}, \qquad \varsigma = \inf\{u \ge 0 : V_u \le V^*\}$$

with Laplace transforms identical to $\mathcal{L}[A_1(t)](\beta)$ and $\mathcal{L}[A_3(t)](\beta)$ upon replacing $V_B$ by $V^*$.

---

## 4. Baseline Parameter Sets (Table 3.1 & Figures)

| Case / Table | $\sigma$ | $\kappa$ | $r$ | $\alpha$ | $\rho$ | $\delta$ | $V_0$ | $1/m$ | Jump Parameters |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Table 3.1 Base (Case A)** | $0.20$ | $35\%$ | $8\%$ | $0.50$ | $8.162\%$ | $6\%$ | $100$ | $5$ yr | $\lambda = 0$ (pure Brownian) |
| **Table 3.1 Case B** | $0.20$ | $35\%$ | $8\%$ | $0.50$ | $8.162\%$ | $6\%$ | $100$ | $5$ yr | $1/\eta_u = 1/3$, $1/\eta_d = 1/2$, $p_u = 0.5$, $\lambda = 0.2$ |
| **Table 3.1 Case C** | $0.20$ | $35\%$ | $8\%$ | $0.50$ | $8.162\%$ | $6\%$ | $100$ | $5$ yr | $1/\eta_u = 1/8$, $1/\eta_d = 1/6$, $p_u = 0.25$, $\lambda = 1$ |
| **Table 3.2** | $\{0.2, 0.4\}$ | $35\%$ | $8\%$ | $\{5\%, 25\%, 50\%\}$ | $8.162\%$ | $6\%$ | $100$ | $\{0.5, 1, 2, 5\}$ | Cases B & C with $\lambda \in \{0, 0.5, 1, 2\}$ |
| **Fig. 3.1 (Row 1 / Row 2)** | $0.10$ | $35\%$ | $8\%$ | $0.50$ | $1\%$ | $1\%$ | $100$ | $1/3$ / $0.25$ | Row 1: $\eta_u=3, \eta_d=2, p_u=0.75, \lambda=0.5$; Row 2: Case C, $\lambda=2$; $P \in \{10, 30, 60\}$ |
| **Fig. 3.2** | $0.40$ / $0.10$ | $35\%$ | $8\%$ | $0.50$ | $2\%$ | $6\%$ | $100$ | $5$ yr | $P/V = 50\%$, $\sigma_{\text{total}} = 40\%$, Case B ($\lambda = 0$ vs. $\lambda = 0.2062$) |
| **Fig. 3.6** | $\{0.2, 0.3, 0.4\}$ | $35\%$ | $8\%$ | $0.50$ | $8.162\%$ | $6\%$ | $100$ | $5$ yr | $P/V = 30\%$, $T_{\text{opt}} = 0.25$ yr; printed $V_B^* = 21.6947, 19.5422, 17.3502$ (note: these three numerical values correspond to Case C, $\lambda = 1$; Case B gives $22.1531, 19.6269, 17.3002$) |

*Replication notes (published paper errata verified numerically):*
- **Table 3.2 (p. 355) — leverage definition:** Although titled *"Optimal Debt/Equity Ratio"*, the tabulated percentages correspond to the optimal par-debt-to-unlevered-asset ratio $P^* / V_0$ (matching the paper's `P/V` leverage convention in Figures 3.2–3.10).
- **Table 3.2 (p. 355) — Case C $p_u$ inconsistency:** Under Table 3.1's printed Case C parameter $p_u = 0.25$, the 72 Case C cells ($\lambda > 0$) differ from the printed table by up to $0.21$ percentage points. Setting $p_u = 0.50$ (keeping $\eta_u = 8, \eta_d = 6$ unchanged) reproduces **all 72 Case C cells within $0.005$ percentage points**, indicating Table 3.2's Case C block was computed with $p_u = 0.50$.
- **Printed $V_B^*$ on pp. 358 & 361:** The text cites Case B when printing $V_B^* = 21.6947, 19.5422, 17.3502$ for $\sigma = 0.2, 0.3, 0.4$ ($P = 30$), whereas Theorem 3.1 reproduces those exact values under **Case C** ($p_u = 0.25, \lambda = 1$: $21.6949, 19.5423, 17.3503$); Case B yields $22.1531, 19.6269, 17.3002$ and exhibits the same short-maturity credit-spread non-monotonicity in $\sigma$.
- **Figure 3.1 Row 1 caption (p. 357):** Prints $p_u = 0.75$, whereas the plotted curves (starting at $\approx 35, 313, 1251$ bps for $P = 10, 30, 60$) correspond to $p_d = 0.75$ ($p_u = 0.25$).
- **Figure 3.2 legend (p. 358):** Prints $\lambda = 0.2062, \sigma = 0.10$ alongside $\sigma_{\text{total}} = 40\%$. By footnote 10, $\lambda = 0.2062$ gives $\sigma_{\text{total}} = 0.359$ and spreads rising from $\approx 97$ bp ($T \to 0$) to $\approx 144$ bp ($14$ yr); matching $\sigma_{\text{total}} = 40\%$ requires $\lambda \approx 0.26$ (as in Figure 3.5), which gives spreads rising from $\approx 118$ bp to $\approx 182$ bp and matches the plotted curve ($\approx 120$ to $\approx 180$ bp).

---

## 5. Replication Target List & Verification Tolerances

| Target | Paper Reference | Benchmark / Condition | Tolerance |
| :--- | :--- | :--- | :--- |
| **Characteristic roots & weights** | Section 2.5, Lemma 2.1 | $G(\gamma_{i,\beta}) = r + \beta$, $c_{1,\beta}+c_{2,\beta}=1$, $d_{1,\beta}+d_{2,\beta}=1$ | $< 10^{-12}$ |
| **Table 3.2 (pure Brownian & Case B)** | Table 3.2 (p. 355), 120 entries | Optimal $P^*/V_0$ (%) across $\alpha, \lambda, 1/m, \sigma$ | $< 0.03$ pp (Brownian $< 0.005$ pp) |
| **Table 3.2 (Case C)** | Table 3.2 (p. 355), 72 $\lambda > 0$ entries | Printed $p_u = 0.25$ / table-consistent $p_u = 0.50$ | $< 0.22$ pp ($p_u=0.25$) / $< 0.006$ pp ($p_u=0.50$) |
| **Theorem 3.1 & Remark 3.1 / B.1** | pp. 354, 358, 361, 373 | $V_B^* = 21.6947, 19.5422, 17.3502$ (Case C, $P=30$); $\partial S/\partial V|_{V_B^*} = 0$; $\partial^2 S/\partial V^2|_{V_B^*} > 0$; eq. (2.4) $< 1$ | $|V_B^* - V_{B,\text{paper}}^*| < 10^{-3}$; $|\partial S/\partial V| < 10^{-3}$ |
| **Theorem 3.2 & Fig. 3.4 / 3.6** | pp. 356, 358–361 | Euler Laplace inversion at $T=0.01$ yr vs. $\lim_{T\to 0}(\nu(T)-r)$; short-maturity spread strictly decreasing in $\sigma$ | $< 5 \times 10^{-4}$ (5 bp) at $T=0.01$ yr |
| **Figure 3.1 (Row 1)** | p. 357 ($p_d = 0.75$) | Upward ($P=10$), humped ($P=30$), downward ($P=60$) term structures; $T\to 0$ limits $\approx 35, 313, 1251$ bp | Exact shape ordering |
| **Figure 3.2 & Fig. 3.5 / fn. 10** | pp. 357–358, 361 | $\sigma_{\text{total}} = 0.40$ at Case B ($\sigma=0.1, \lambda=0.26$) and Case C ($\sigma=0.2, \lambda=3.57$); upward speculative spread ($1$ yr to $14$ yr) | $|\sigma_{\text{total}} - 0.40| < 2 \times 10^{-3}$ |
| **Laplace consistency** | Lemma 2.1 (p. 352) | $D(V; V_B) = m P \hat{B}(m)$ | $< 10^{-10}$ |
| **CDS & EDS spreads** | Propositions 3.1–3.2 (pp. 364–367) | Positive spreads; CDS close to 5y bond spread; $V_B^* < V^* < V_0$ for $S^* = 30\% S_0$ | Structural & Brownian closed-form checks |
| **Equity call IV smile** | Section 3.3, eq. (3.5), fn. 12 | Two-sided Case B ($T=0.25$ yr) produces smile: $\text{IV}(-0.30) > \text{IV}(0) < \text{IV}(+0.25)$ | Qualitative smile check (MC smoke test) |
