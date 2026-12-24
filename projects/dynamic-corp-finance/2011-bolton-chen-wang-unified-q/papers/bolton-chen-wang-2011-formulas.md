# Bolton, Chen, and Wang (2011) - Formula Reference

Notation and equation numbers follow Patrick Bolton, Hui Chen, and Neng Wang, "A Unified Theory of Tobin's q, Corporate Investment, Financing, and Risk Management," *The Journal of Finance* 66(5), 1545-1578. The equations were checked against text extracted from the local PDF. This file is an original summary, not a transcription.

---

## 1. Technology and Frictions (Section I)

Capital, productivity, and operating profit:

$$ dK_t = (I_t - \delta K_t)\,dt , $$
(1)

$$ dA_t = \mu\,dt + \sigma\,dZ_t , $$
(2)

$$ dY_t = K_t\,dA_t - I_t\,dt - G(I_t, K_t)\,dt , \qquad G(I, K) = g(i) K , \quad g(i) = \frac{\theta i^2}{2} , \quad i = I / K . $$
(3)–(4)

Liquidation value $L_t = l K_t$. Equity issuance costs a fixed amount $\phi K$ plus a proportional cost $\gamma$. Cash earns $r - \lambda$ and evolves as

$$ dW_t = dY_t + (r - \lambda) W_t\,dt + dH_t - dU_t , $$
(5)

where $H$ is cumulative external financing and $U$ is cumulative payout. Under the physical measure the mean productivity is $\hat\mu = \mu + \eta \rho \sigma$.

---

## 2. First-Best Benchmark (Section I.C)

$$ i^{FB} = r + \delta - \sqrt{(r + \delta)^2 - 2 \bigl(\mu - (r + \delta)\bigr) / \theta} , \qquad q^{FB} = 1 + \theta i^{FB} . $$
(7)–(8)

Baseline values: $i^{FB} = 15.1\%$ and $q^{FB} = 1.23$.

---

## 3. Solution (Section II)

With $P(K, W) = K\,p(w)$ and $w = W / K$, the HJB equation in the internal financing region reduces to

$$ r p(w) = \bigl(i(w) - \delta\bigr)\bigl(p(w) - w p'(w)\bigr) + \bigl((r - \lambda) w + \mu - i(w) - g(i(w))\bigr) p'(w) + \frac{\sigma^2}{2} p''(w) , $$
(13)

with the first-order condition for investment

$$ 1 + \theta i = \frac{P_K}{P_W} \quad\Longrightarrow\quad i(w) = \frac{1}{\theta} \left( \frac{p(w)}{p'(w)} - w - 1 \right) . $$
(10), (14)

The cash-capital ratio evolves as

$$ dw_t = (r - \lambda) w_t\,dt - \bigl(i(w_t) + g(i(w_t))\bigr)\,dt + (\mu\,dt + \sigma\,dZ_t) - w_t\bigl(i(w_t) - \delta\bigr)\,dt . $$
(12)

### 3.1 Boundary Conditions

Payout boundary $\bar w$ (smooth pasting and super-contact):

$$ p(w) = p(\bar w) + (w - \bar w) \ (w > \bar w) , \qquad p'(\bar w) = 1 , \qquad p''(\bar w) = 0 . $$
(15)–(17)

Liquidation (Case I):

$$ p(0) = l . $$
(18)

Refinancing (Case II), with issuance of $mK$ at $w = 0$:

$$ p(0) = p(m) - \phi - (1 + \gamma) m , \qquad p'(m) = 1 + \gamma . $$
(19)–(20)

### 3.2 Shooting Identity (derived from (13), (16), (17))

Set $q = p(\bar w) - \bar w$. At $\bar w$, equation (13) with $p' = 1$ and $p'' = 0$ reduces to a quadratic:

$$ \frac{(q - 1)^2}{2 \theta} - (r + \delta) q + (\mu - \lambda \bar w) = 0 . $$

The root used is the smaller one, $q = B - \sqrt{B^2 - 1 - 2\theta(\mu - \lambda \bar w)}$ with $B = 1 + \theta(r + \delta)$. For a trial $\bar w$, equation (13) is integrated backward and $\bar w$ is adjusted until the lower boundary condition holds.

### 3.3 Investment-Cash Sensitivity and q (eqs. 21-23)

$$ i'(w) = -\frac{1}{\theta} \frac{p(w) p''(w)}{p'(w)^2} , \qquad q_a(w) = p(w) - w , \qquad q_m(w) = p(w) - w p'(w) = q_a(w) - \bigl(p'(w) - 1\bigr) w . $$
(21)–(23)

---

## 4. Stationary Distribution (Section III.D)

Under the physical measure, $w$ has drift $\mu_w(w) = (r - \lambda) w - i - g(i) + \hat\mu - w(i - \delta)$ and constant volatility $\sigma$. Let $\Phi(w) = \exp\bigl(-\int_0^w 2 \mu_w(s)/\sigma^2\,ds\bigr)$. The density $f$ has zero flux on $(m, \bar w)$ and constant flux on $(0, m)$, with $f(0) = 0$ and reinjection at $m$:

$$ f(w) \propto \frac{\int_0^{\min(w, m)} \Phi(s)\,ds}{\Phi(w)} . $$

If $m = 0$ (no fixed cost) the density is $f(w) \propto 1 / \Phi(w)$ on $(0, \bar w)$.

---

## 5. Dynamic Hedging (Section IV)

Futures price $dF_t = \sigma_m F_t\,dB_t$ with $\text{corr}(Z, B) = \rho$. With hedge ratio $\psi$ (futures notional as a fraction of cash), margin fraction $\kappa$, margin requirement $\pi$, and margin cost $\epsilon$:

$$ |\psi_t W_t| \le \pi \kappa_t W_t , \qquad \kappa = \min\{ |\psi| / \pi , 1 \} . $$
(25), (29)

$$ r P = \max_{I, \psi, \kappa} \ (I - \delta K) P_K + \bigl((r - \lambda) W + \mu K - I - G - \epsilon \kappa W\bigr) P_W + \tfrac{1}{2} \bigl(\sigma^2 K^2 + \psi^2 \sigma_m^2 W^2 + 2 \rho \sigma_m \sigma \psi W K\bigr) P_{WW} . $$
(28)

Frictionless hedging ($\pi = \infty$):

$$ \psi^*(w) = -\frac{\rho \sigma}{w \sigma_m} , $$
(27)

and the firm behaves as in the baseline model with volatility $\sigma \sqrt{1 - \rho^2}$.

With margin requirements, the interior hedge ratio is

$$ \psi^*(w) = \frac{1}{w} \left( -\frac{\rho \sigma}{\sigma_m} - \frac{\epsilon}{\pi} \frac{p'(w)}{p''(w)} \frac{1}{\sigma_m^2} \right) , $$
(30)

capped at $\psi = -\pi$ for $w \le w_-$ (maximum hedging) and equal to zero for $w \ge w_+$ (zero hedging). The extracted text prints the market volatility in (30) as $\sigma_s$ while Table I defines $\sigma_m$; the derivation from the first-order condition of (28) confirms $\sigma_m$.

---

## 6. Credit Line (Section V)

With credit limit $cK$ and spread $\alpha$ over $r$, when the line is the marginal source of funds ($w < 0$):

$$ r p(w) = \bigl(i(w) - \delta\bigr)\bigl(p(w) - w p'(w)\bigr) + \bigl((r + \alpha) w + \mu - i(w) - g(i(w))\bigr) p'(w) + \frac{\sigma^2}{2} p''(w) . $$
(31)

For $w > 0$, equation (13) applies. The boundary conditions are

$$ p(-c) = p(m) - \phi - (1 + \gamma)(m + c) , \qquad p'(m) = 1 + \gamma , \qquad p'(\bar w) = 1 , \qquad p''(\bar w) = 0 , $$

with $p$ and $p'$ continuous at $w = 0$.

---

## 7. Parameters and Benchmarks Printed in the Paper

### Table I (benchmark parameters)

| Parameter | Value | Parameter | Value |
| :--- | :---: | :--- | :---: |
| $r$ | 6% | $\gamma$ | 6% |
| $\delta$ | 10.07% | $\phi$ | 1% |
| $\mu$ | 18% | $\eta$ | 0.3 |
| $\sigma$ | 9% | $\rho$ | 0.8 |
| $\theta$ | 1.5 | $\pi$ | 5 |
| $\lambda$ | 1% | $\epsilon$ | 0.5% |
| $l$ | 0.9 | $\sigma_m$ | 20% |
| | | $c$ / $\alpha$ | 20% / 1.5% |

### Reported solution values

| Case | Quantity | Paper |
| :--- | :--- | :---: |
| First best | $i^{FB}$, $q^{FB}$ | 15.1%, 1.23 |
| Case I (liquidation) | $\bar w$, $i(\bar w)$, $p'(0)$ | 0.22, 10.6%, about 30 |
| Case II ($\phi = 1\%$) | $\bar w$, $m$, $i(\bar w)$, $p'(0)$, $i(0)$ | 0.19, 0.06, 11%, 1.69, -21.4% |
| Case II ($\phi = 0$) | $\bar w$, $m$ | 0.14, 0 |
| Credit line ($c = 20\%$) | $\bar w$, $c + m$, $p'(0)$, $i(0)$, $i(-c)$ | 0.08, 0.10, 1.01, 11.7%, -7.9% |
| Hedging (costly margin) | $w_-$, $w_+$ | 0.07, 0.11 |

### Table II (stationary moments, $\phi = 1\%$)

| Statistic | $w$ | $i(w)$ | $p'(w)$ | $q_a(w)$ | $q_m(w)$ | $i'(w)$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Mean | 0.159 | 0.104 | 1.006 | 1.164 | 1.163 | 0.169 |
| Median | 0.169 | 0.108 | 1.001 | 1.164 | 1.164 | 0.064 |
| Std. | 0.034 | 0.013 | 0.018 | 0.001 | 0.001 | 0.376 |
| Skewness | -1.289 | -6.866 | 9.333 | -8.353 | -3.853 | 8.468 |
| Kurtosis | 4.364 | 76.026 | 146.824 | 106.580 | 22.949 | 122.694 |
