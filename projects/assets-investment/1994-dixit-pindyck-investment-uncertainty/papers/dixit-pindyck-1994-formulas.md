# Dixit & Pindyck (1994) — Formula & Replication Reference

Reference notes for **Avinash K. Dixit and Robert S. Pindyck (1994)**, *Investment under Uncertainty*, Princeton University Press (ISBN `0-691-03410-9`).

---

## Replication Target List

| Module | Chapter / Section | Key Equations | Printed Tables / Figures / Examples | Parameters | Verification Tolerance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Discrete Waiting & Rate Uncertainty | Ch. 2, Sec. 1 & 4 | (1)–(3), (18)–(20) | Two-period widget example (pp. 28–29); interest-rate uncertainty (pp. 49–50) | Widget: $I=1600, r=0.10, P_0=200, P_1 \in \{100, 300\}$; Rate: $I=2000, r_0=0.10, r_1 \in \{0.05, 0.15\}, P=200$ | Exact integer rounding (±\$1) |
| Basic McDonald–Siegel | Ch. 5, Sec. 2–4 | (13)–(16), (24) | Base case (p. 153); Figs. 5.3–5.6 | $I=1, r=\delta=0.04, \sigma=0.2$ | `1e-12` (exact analytical) & ODE residual `< 1e-12` |
| Mean-Reverting Investment | Ch. 5, Sec. 5.A | (27)–(35) | Figs. 5.11–5.17 ($\eta=0$ benchmark $V^*=1.39$) | $I=1, r=0.04, \mu=0.08, \sigma=0.2, \bar V \in \{0.5,1.0,1.5\}, \eta \in \{0.05,0.1,0.5\}$ | Kummer ODE residual `< 1e-10`; $\eta \to 0$ matches $V^*=1.39$ within `0.01` |
| Mixed GBM–Poisson Jump | Ch. 5, Sec. 5.B | (36)–(40) | **Table 5.1** (p. 173); Fig. 5.18 ($\phi \in \{0, 0.4, 1\}$) | $I=1, \phi=1, r=\delta=0.04, \sigma=0.2, \lambda \in \{0,0.05,0.1,0.2,0.3,0.5,1.0\}$ | `±0.01` on $\beta_1, V^*$ and `±0.002` on $A$ (flagging printed typo at $\lambda=0.3$) |
| Operating Cost & Suspension | Ch. 6, Sec. 2 | (12)–(17) | Figs. 6.1–6.7 (pp. 189–195) | $r=0.04, C=10, I=100, \delta \in \{0.04, 0.08\}, \sigma \in \{0,0.2,0.4\}$ | `±0.1` vs. printed figure labels ($23.8, 34.9, 29.2, 14.0$) |
| Price & Cost Uncertainty | Ch. 6, Sec. 5 | (28) | Homogeneous reduction $p=P/I$ (pp. 207–209) | Two correlated GBMs $(\alpha_P,\sigma_P,\delta_P,\alpha_I,\sigma_I,\delta_I,\rho)$ | PDE residual `< 1e-10`; collapses to Ch. 5 when $\sigma_I=0$ |
| Entry–Exit Hysteresis | Ch. 7, Sec. 1 | (9)–(16) | Copper example (pp. 224–226, Fig. 7.2) | $I=2.0, E=0.2, C=0.80, \mu=0.06, \delta=0.04, r=0.04, \sigma \in \{0,0.2,0.4\}$ | `±0.02` vs. text (\$0.88/\$0.79, \$1.35/\$0.55, width ~\$1.30) |
| Mothballing, Reactivation & Scrapping | Ch. 7, Sec. 2 | (17)–(25) | **Table 7.1** (p. 236); oil tanker example (pp. 238–239, Fig. 7.8) | Table 7.1: $r=\delta=0.05, \sigma=0.2, C=1, I=2, E=0, M \in \{0.01,0.05\}$; Tanker: $I=40, E_M=0.2, E_S=-3.4, R=0.79, M=0.515, C=4.4, r=\delta=0.05, \sigma=0.15$ | `±0.002` on all 4 thresholds & $\bar R$ in Table 7.1; `±0.1` on tanker $P_H \approx 9.5, \bar R \approx 2.7$ |
| Competitive Industry Equilibrium | Ch. 8, Sec. 2 | (2)–(3), (9)–(11) | **Table 8.1** (p. 261) | $r=0.05, \alpha \in \{0, 0.03\}, \sigma \in \{0, 0.2, 0.4\}$ | `±0.01` on $\beta_1$ and `±0.002` on $\bar P / I$ |
| Sequential Multi-Stage | Ch. 10, Sec. 1 | (3)–(21) | Fig. 10.1 (pp. 326–327) | $I_1=I_2=50, C=10, r=\delta=0.04, \sigma=0.2$ | Exact match to Ch. 6 single-stage at $I=I_1+I_2$ |
| Time-to-Build PDE (Majd–Pindyck) | Ch. 10, Sec. 2 & App. | (22)–(31), (57)–(66) | **Table 10.1** (p. 333), **Table 10.2** (p. 334), $K^*=5.65$ (p. 335) | $K=6, k=1, r=0.02, \delta \in \{0.02,0.06,0.12\}, \sigma \in \{0.10,0.20,0.40\}$, $\Delta K=0.25, \Delta X=0.15$ | `±0.05` on Table 10.1 $F(V,K)$ & exact $K^*$; base-case $V^*(6) \approx 10.55$ vs. coarse-grid `11.02` (`~0.53` gap) |
| Cost Uncertainty & Learning | Ch. 10, Sec. 4 | (45)–(56) | **Table 10.4** (p. 350); analytical $\gamma=0, r=0$ (eq. 55) | $V=10, k=2, r=0.05, \phi=0, \nu \in [0,1], \gamma \in [0,0.5]$ | `±0.05` on Table 10.4 $K^*$ (analytical check `< 1e-12`; $\gamma>0$ `~0.55%` offset consistent with finite $K_{\min}$ cutoff) |
| Incremental Capacity & Marginal $q$ | Ch. 11, Sec. 1 | (6)–(15) | Cobb–Douglas long-run growth (pp. 373) | $H(K)=K^\theta, 0<\theta<1$; $\alpha > \sigma^2/2$ | Value-matching/smooth-pasting & formula identity `< 1e-12` |
| Offshore Oil Reserve (PSS) | Ch. 12, Sec. 1 | (1)–(10) | **Table 12.2** (p. 402); Gulf of Mexico example (p. 403) | $\delta=0.04, r=0.0125, \sigma_v \in \{0.142, 0.25\}, T \in \{5,10,15\}, V/D \in [0.80,1.15]$ | CN vs. CRR `< 2e-4`; `±0.003` vs. printed Table 12.2 (`+0.0005` to `+0.0029`) |

---

## Chapter 2 — Simple Discrete-Time Examples

### 1. Two-Period Widget Factory (pp. 28–29)

A factory costs \$1,600 to build, produces 1 widget/year forever, current price is \$200, discount rate is $r = 10\%$, and next year's price rises to \$300 (prob. 0.5) or falls to \$100 (prob. 0.5) and stays there.

Invest now (Eq. 1):
$$\mathrm{NPV}_{\text{now}} = -I + \sum_{t=0}^{\infty} \frac{P_0}{(1+r)^t} = -1600 + 2200 = 600$$

Wait one year and invest only if $P_1 = 300$ (Eq. 2):
$$\mathrm{NPV}_{\text{wait}} = 0.5 \left[ \frac{-I}{1+r} + \sum_{t=1}^{\infty} \frac{P_H}{(1+r)^t} \right] = \frac{850}{1.1} \approx 773$$

Value of flexibility (waiting option) is $\mathrm{NPV}_{\text{wait}} - \mathrm{NPV}_{\text{now}} \approx 173$. The indifference cost $\bar{I}$ that equates waiting with an inflexible now-or-never project at \$1,600 (Eq. 3):
$$0.5 \left[ \frac{-\bar{I}}{1.1} + \sum_{t=1}^{\infty} \frac{300}{(1.1)^t} \right] = 600 \implies \bar{I} = 1980$$

### 2. Uncertainty over Interest Rates (pp. 49–50)

Fixed price $P = 200$, investment cost $I = 2000$, current rate $r_0 = 0.10$. Next year the perpetual rate becomes $r_H = 0.15$ (prob. 0.5) or $r_L = 0.05$ (prob. 0.5).

Certainty benchmark ($r \equiv 0.10$, Eq. 18):
$$\mathrm{NPV}_{\text{cert}} = -2000 + \sum_{t=0}^{\infty} \frac{200}{(1.1)^t} = 200$$

Under rate uncertainty, $V_1(0.15) = \sum_{t=0}^{\infty} 200/(1.15)^t \approx 1533$ and $V_1(0.05) = \sum_{t=0}^{\infty} 200/(1.05)^t = 4200$, so $\mathbb{E}[V_1] \approx 2867$ (Jensen's inequality convexity). Investing now (Eq. 19) vs. waiting (Eq. 20):
$$\mathrm{NPV}_{\text{now}} = -2000 + 200 + \frac{\mathbb{E}[V_1]}{1.1} \approx 806$$
$$\mathrm{NPV}_{\text{wait}} = 0.5 \left[ \frac{-2000}{1.1} + \frac{1}{1.1} \sum_{t=0}^{\infty} \frac{200}{(1.05)^t} \right] = 1000$$

Mean-preserving interest-rate volatility raises the expected project value via convexity, yet creates a positive option value of waiting that can dominate and defer investment.

---

## Chapter 5 — Investment Opportunities and Investment Timing

### 1. Basic McDonald–Siegel Model (pp. 142–157)

Project value follows GBM $dV = \alpha V\,dt + \sigma V\,dz$ with risk-adjusted expected return $\mu = r + \phi \rho_{vm}\sigma$ and payout/shortfall rate $\delta = \mu - \alpha > 0$. The Bellman / contingent-claims ODE is:
$$\frac{1}{2}\sigma^2 V^2 F''(V) + (r - \delta) V F'(V) - r F(V) = 0$$

With $F(0)=0$, value-matching $F(V^*)=V^*-I$, and smooth-pasting $F'(V^*)=1$, the solution (Eqs. 13–15, 24) is:
$$F(V) = A V^{\beta_1}, \qquad V^* = \frac{\beta_1}{\beta_1 - 1} I, \qquad A = \frac{V^* - I}{(V^*)^{\beta_1}} = \frac{(\beta_1 - 1)^{\beta_1 - 1}}{\beta_1^{\beta_1} I^{\beta_1 - 1}}$$

where $\beta_1 > 1$ and $\beta_2 < 0$ are the roots of the fundamental quadratic (Eq. 16):
$$\mathcal{Q}(\beta) \equiv \frac{1}{2}\sigma^2 \beta(\beta - 1) + (r - \delta)\beta - r = 0$$
$$\beta_1 = \frac{1}{2} - \frac{r - \delta}{\sigma^2} + \sqrt{\left(\frac{r - \delta}{\sigma^2} - \frac{1}{2}\right)^2 + \frac{2r}{\sigma^2}}, \qquad \beta_2 = \frac{1}{2} - \frac{r - \delta}{\sigma^2} - \sqrt{\left(\frac{r - \delta}{\sigma^2} - \frac{1}{2}\right)^2 + \frac{2r}{\sigma^2}}$$

(In the dynamic-programming formulation without spanning, the subjective discount rate $\rho$ replaces $r$.) For base parameters $I=1, r=\delta=0.04, \sigma=0.2$: $\beta_1 = 2$, $V^* = 2$, and $A = 1/4$.

### 2. Mean-Reverting Project Value (pp. 162–167)

$V$ follows geometric mean reversion $dV = \eta(\bar{V} - V) V\,dt + \sigma V\,dz$, giving return shortfall $\delta(V) = \mu - \eta(\bar{V} - V)$ (Eq. 27) and ODE (Eq. 28):
$$\frac{1}{2}\sigma^2 V^2 F''(V) + [r - \mu + \eta(\bar{V} - V)] V F'(V) - r F(V) = 0$$

Setting $F(V) = A V^\theta h(V)$ and $x = 2\eta V / \sigma^2$ yields Kummer's confluent hypergeometric equation (Eqs. 31, 33–35):
$$\theta = \frac{1}{2} + \frac{\mu - r - \eta \bar{V}}{\sigma^2} + \sqrt{\left(\frac{r - \mu + \eta \bar{V}}{\sigma^2} - \frac{1}{2}\right)^2 + \frac{2r}{\sigma^2}}, \qquad b = 2\theta + \frac{2(r - \mu + \eta \bar{V})}{\sigma^2}$$
$$H(x; \theta, b) = 1 + \frac{\theta}{b} x + \frac{\theta(\theta+1)}{b(b+1)} \frac{x^2}{2!} + \cdots, \qquad F(V) = A V^\theta H\!\left(\frac{2\eta}{\sigma^2} V; \theta, b\right)$$

Value-matching and smooth-pasting eliminate $A$ to determine $V^*$ numerically:
$$V^* F'(V^*) - F(V^*) = I \iff \frac{V^*}{V^* - I} = \theta + \frac{x^* H_x(x^*; \theta, b)}{H(x^*; \theta, b)}$$

### 3. Combined GBM and Poisson Jump Process (pp. 167–173)

Let $dV = \alpha V\,dt + \sigma V\,dz - V\,dq$, where $dq$ is a Poisson increment with arrival rate $\lambda$ that drops $V$ by fixed fraction $\phi \in [0, 1]$ (Eq. 36). Expected time to first jump is $\mathbb{E}[T] = 1/\lambda$ (Eq. 37). Replacing $\alpha = r - \delta$ yields (Eqs. 39–40):
$$\frac{1}{2}\sigma^2 V^2 F''(V) + (r - \delta) V F'(V) - (r + \lambda) F(V) + \lambda F((1-\phi)V) = 0$$
$$\frac{1}{2}\sigma^2 \beta(\beta - 1) + (r - \delta)\beta - (r + \lambda) + \lambda(1 - \phi)^\beta = 0$$

When $\phi = 1$ (total loss upon jump), this reduces to the fundamental quadratic with $r$ replaced by $r + \lambda$ in the constant term (fn. 16).

*Printed erratum note (Table 5.1, p. 173): For $\lambda = 0.05$, the exact positive root is $\beta_1 = 2.6795$ (printed `2.70`, which yields the printed $V^* = 1.59$ and $A = 0.169$, vs. exact `1.595` and `0.170`). For $\lambda = 0.3, 0.5, 1.0$, Table 5.1 prints $A = 0.009, 0.007, 0.005$, whereas $A = (V^* - 1)/(V^*)^{\beta_1}$ evaluates to $0.0888, 0.0706, 0.0509$ (decimal-shift typos).*

---

## Chapter 6 — The Value of a Project and Operating Decisions

### 1. Operating Costs and Temporary Suspension (pp. 188–195)

Output price follows $dP = \alpha P\,dt + \sigma P\,dz$ with risk-adjusted shortfall $\delta = \mu - \alpha$. A firm produces one unit when $P > C$ (earning $P - C$) and suspends costlessly when $P < C$. The value of the project $V(P)$ satisfies $C^1$ continuity across $P = C$ (Eqs. 12–14):
$$V(P) = \begin{cases} K_1 P^{\beta_1}, & P < C, \\ B_2 P^{\beta_2} + P/\delta - C/r, & P > C, \end{cases}$$
$$K_1 = \frac{C^{1-\beta_1}}{\beta_1 - \beta_2}\left(\frac{\beta_2}{r} - \frac{\beta_2 - 1}{\delta}\right), \qquad B_2 = \frac{C^{1-\beta_2}}{\beta_1 - \beta_2}\left(\frac{\beta_1}{r} - \frac{\beta_1 - 1}{\delta}\right)$$

The option to invest $F(P) = A_1 P^{\beta_1}$ meets $V(P) - I$ smoothly at $P^* > C$ (Eqs. 15–17):
$$(\beta_1 - \beta_2) B_2 (P^*)^{\beta_2} + (\beta_1 - 1) \frac{P^*}{\delta} - \beta_1 \left(\frac{C}{r} + I\right) = 0$$
$$A_1 = \frac{\beta_2 B_2}{\beta_1} (P^*)^{\beta_2 - \beta_1} + \frac{1}{\delta \beta_1} (P^*)^{1 - \beta_1}$$

Printed Figure 6.3–6.5 benchmarks ($r = 0.04, C = 10, I = 100$): $\sigma = 0, \delta = 0.04 \implies P^* = 14.0$; $\sigma = 0.2, \delta = 0.04 \implies P^* = 23.8$; $\sigma = 0.4, \delta = 0.04 \implies P^* = 34.9$; $\sigma = 0.2, \delta = 0.08 \implies P^* = 29.2$.

### 2. Two-Factor Price and Cost Uncertainty (pp. 207–209)

Let $dP/P = \alpha_P\,dt + \sigma_P\,dz_P$ and $dI/I = \alpha_I\,dt + \sigma_I\,dz_I$ with correlation $\rho$. The option value $F(P, I)$ satisfies the PDE (Eq. 28):
$$\frac{1}{2}\left(\sigma_P^2 P^2 F_{PP} + 2\rho\sigma_P\sigma_I P I F_{PI} + \sigma_I^2 I^2 F_{II}\right) + (r - \delta_P) P F_P + (r - \delta_I) I F_I - r F = 0$$

By linear homogeneity $F(P, I) = I f(p)$ with $p = P/I$, this reduces to a 1D ODE with effective variance $\sigma^2 = \sigma_P^2 - 2\rho\sigma_P\sigma_I + \sigma_I^2$, discount rate $\delta_I$, and effective shortfall $\delta_P - \delta_I$:
$$\frac{1}{2}\sigma^2 p^2 f''(p) + (\delta_I - \delta_P) p f'(p) - \delta_I f(p) = 0$$

yielding $f(p) = A p^{\beta_1}$ and $p^* = \frac{\beta_1}{\beta_1 - 1} \delta_P$, where $\frac{1}{2}\sigma^2 \beta(\beta-1) + (\delta_I - \delta_P)\beta - \delta_I = 0$.

---

## Chapter 7 — Entry, Exit, Lay-Up, and Scrapping

### 1. Combined Entry and Exit Hysteresis (pp. 218–226)

An idle firm has value $V_0(P) = A_1 P^{\beta_1}$ on $(0, P_H)$ and pays $I$ to enter at $P_H$. An active firm earns flow $P - C$, has value $V_1(P) = B_2 P^{\beta_2} + P/\delta - C/r$ on $(P_L, \infty)$, and pays $E$ to exit at $P_L$. Defining $G(P) = V_1(P) - V_0(P) = -A_1 P^{\beta_1} + B_2 P^{\beta_2} + P/\delta - C/r$, value matching and smooth pasting (Eqs. 9–12, 14–15) require:
$$G(P_H) = I, \qquad G'(P_H) = 0, \qquad G(P_L) = -E, \qquad G'(P_L) = 0$$

Near $I, E \to 0$, hysteresis expands as the cube-root law (Eq. 16):
$$\log(P_H / P_L) = k (I + E)^{1/3}$$

For the copper example (pp. 224–225, unit-normalized per lb from a 10M lb/yr facility): $I = 2.0$, $E = 0.2$, $C = 0.80$, $\mu = 0.06$, $\delta = 0.04$, $r = 0.04$. Deterministic ($\sigma = 0$): $P_H = C + rI = \$0.88$, $P_L = C - rE = \$0.79$. At $\sigma = 0.2$: $P_H \approx \$1.35$, $P_L \approx \$0.55$. At $\sigma = 0.4$: $P_H - P_L \approx \$1.30$.

### 2. Lay-Up (Mothballing), Reactivation, and Scrapping (pp. 230–239)

Adding a mothballed state $m$ with flow maintenance cost $M < C$, lay-up cost $E_M$, reactivation cost $R < I$, and scrapping cost $E_S$ (with $E = E_M + E_S$):
$$V_0(P) = A_1 P^{\beta_1}, \qquad V_1(P) = B_2 P^{\beta_2} + \frac{P}{\delta} - \frac{C}{r}, \qquad V_m(P) = D_1 P^{\beta_1} + D_2 P^{\beta_2} - \frac{M}{r}$$

The eight value-matching and smooth-pasting conditions decouple into two 4×4 blocks (Eqs. 18–25):
- Reactivation/mothballing block $(P_R, P_M)$ matches the entry–exit problem with $(R, E_M, C - M)$, determining $D_1$, $(B_2 - D_2)$, $P_R = H(R, E_M, C-M)$, and $P_M = L(R, E_M, C-M)$.
- Entry/scrapping block $(P_H, P_S)$ solves for $(A_1, B_2, D_2, P_H, P_S)$ using the known differences $D_1$ and $B_2 - D_2$:
$$-A_1 P_H^{\beta_1} + B_2 P_H^{\beta_2} + \frac{P_H}{\delta} - \frac{C}{r} = I, \qquad -\beta_1 A_1 P_H^{\beta_1 - 1} + \beta_2 B_2 P_H^{\beta_2 - 1} + \frac{1}{\delta} = 0$$
$$(D_1 - A_1) P_S^{\beta_1} + D_2 P_S^{\beta_2} - \frac{M}{r} = -E_S, \qquad \beta_1 (D_1 - A_1) P_S^{\beta_1 - 1} + \beta_2 D_2 P_S^{\beta_2 - 1} = 0$$

*Printed erratum note (p. 233, Eq. 24): The first coefficient is printed as $(D_2 - A_2)$; it should be $(D_1 - A_1)$, matching Eq. (25) directly below it.*

Mothballing is optimal only when $P_M > P_S$; at $R = \bar{R}$, $P_M = P_S = P_L$ and the model collapses to entry–exit hysteresis.

---

## Chapter 8 — Dynamic Equilibrium in a Competitive Industry

With industry inverse demand $P = Y D(Q)$ and aggregate GBM shock $dY = \alpha Y\,dt + \sigma Y\,dz$ (Eqs. 2–3), free entry imposes a reflecting upper barrier $\bar{P}$ on the equilibrium price. In equilibrium, an idle firm's option value vanishes ($A = 0$, $f(P) \equiv 0$), yet its entry threshold coincides with that of a unit-sized monopolist (Eq. 9, Table 8.1, p. 261):
$$\frac{\bar{P}}{I} = \frac{\beta_1}{\beta_1 - 1} \delta$$

where $\delta = r - \alpha$ under risk neutrality ($r = 0.05$). Higher $\sigma$ lowers $\beta_1$ and raises the required return $\bar{P}/I$ even with zero waiting option value, because future entry truncates upside price realizations.

---

## Chapter 10 — Sequential Investment & Time to Build

### 1. Discrete Multi-Stage Project (pp. 324–327)

With instantaneous completion across $N$ stages of costs $I_1, \dots, I_N$, backward induction yields $P_j^* > P_{j+1}^*$, so stage $j$ has the same closed-form equation as Chapter 6 using remaining cumulative cost $\sum_{l=j}^{N} I_l$ (Eqs. 11–12, 20–21).

### 2. Continuous Investment & Time to Build (Majd–Pindyck, pp. 329–335 & App. pp. 353–356)

A project yields $V$ upon completion ($dV = \alpha V\,dt + \sigma V\,dz$, $\delta = \mu - \alpha$), requires remaining outlay $K$ ($dK = -I\,dt$), and allows investment at rate $0 \le I \le k$. The option value $F(V, K)$ satisfies (Eq. 24):
$$\frac{1}{2}\sigma^2 V^2 F_{VV} + (r - \delta) V F_V - r F - I F_K - I = 0$$

Bang-bang optimal control sets $I = k$ for $V \ge V^*(K)$ and $I = 0$ for $V < V^*(K)$. Boundary conditions (Eqs. 25–29):
$$F(V, 0) = V, \qquad F(0, K) = 0, \qquad \lim_{V\to\infty} F_V(V, K) = e^{-\delta K / k}, \qquad F(V^*, K) = \frac{V^*}{\beta_1} F_V(V^*, K)$$

Substituting $X = \log V$ and $F(V, K) = e^{-r K / k} G(X, K)$ removes the discount factor (Eqs. 57–61):
$$\frac{1}{2}\sigma^2 G_{XX} + \left(r - \delta - \frac{1}{2}\sigma^2\right) G_X - k G_K - k e^{r K / k} = 0$$

Using explicit finite differences with grid steps $\Delta X, \Delta K$ (Eqs. 62–66):
$$p^+ = \frac{\Delta K}{2k\Delta X}\left(\frac{\sigma^2}{\Delta X} + r - \delta - \frac{1}{2}\sigma^2\right), \qquad p^0 = 1 - \frac{\sigma^2 \Delta K}{k (\Delta X)^2}, \qquad p^- = \frac{\Delta K}{2k\Delta X}\left(\frac{\sigma^2}{\Delta X} - r + \delta + \frac{1}{2}\sigma^2\right)$$
$$n_{j-1} = \Delta K e^{r(j-1)\Delta K / k}, \qquad G_{i,j} = p^+ G_{i+1,j-1} + p^0 G_{i,j-1} + p^- G_{i-1,j-1} - n_{j-1}$$

At the free boundary, $G_{i^*, j} = G_{i^*+1, j} / (\beta_1 \Delta X + 1)$ (note: *printed erratum in Appendix Eqs. 61, 65, 66 writes $\nu$ in place of $\beta_1$; Eq. 64 also prints $j$ on the RHS where the explicit step requires $j-1$*).

*Printed numerical-grid note (Tables 10.1 & 10.2, pp. 333–334): At $V = 42.52, K = 6$, the exact irrevocable commitment floor $V e^{-\delta K/k} - K^* = 24.012$ exceeds printed Table 10.1 (`23.70`) by `0.31` due to the book's coarse $\Delta K = 0.25, \Delta X = 0.15$ explicit grid and Appendix Eq. (66) tolerance. For the base case ($\sigma = 0.20, \delta = 0.06$), refined exact-tangency PDE grids yield $V^*(K=6) = 10.49$ ($\Delta X = 0.05$), converging near `10.55` vs. the book's coarse-grid `11.02` (`~0.53` gap). Similarly, at $\sigma = 0.40, \delta = 0.02$, the coarse Appendix Eq. (66) stopping test overshoots to printed `121.51`, whereas the exact-tangency PDE gives $V^* \approx 27.11$ (below the perpetual instantaneous McDonald–Siegel trigger `37.16` because the option to pause during construction lowers the start threshold).*

Table 10.2 auxiliary quantities (Eqs. 30–31):
$$V^{**} = V^* e^{-\delta K / k}, \qquad K^* = \int_0^{K/k} k e^{-r\tau}\,d\tau = \frac{k}{r}\left(1 - e^{-r K / k}\right)$$

### 3. Cost Uncertainty and Learning (Pindyck 1993, pp. 347–351)

Expected remaining cost follows $dK = -I\,dt + \nu (I K)^{1/2}\,dz + \gamma K\,dw$ (Eq. 45), combining technical uncertainty $\nu$ (resolved only by investing) and input-cost uncertainty $\gamma$ (external). The ODE (Eq. 48) is:
$$\frac{1}{2}\nu^2 I K F''(K) + \frac{1}{2}\gamma^2 K^2 F''(K) - I F'(K) - \phi_x \gamma K F'(K) - I = r F(K)$$

For $K > K^*$ ($I = 0$), $F(K) = A K^{\beta_2}$ where $\beta_2 < 0$ solves $\frac{1}{2}\gamma^2 \beta(\beta - 1) - \phi_x \gamma \beta - r = 0$ (Eq. 53). On $K \le K^*$ ($I = k$), the log-transform $y = \log K, f(y) = F(e^y)$ eliminates the singularity at $K = 0$ (fn. 11, p. 349):
$$f''(y) - f'(y) - \frac{2(k e^{-y} + \phi_x \gamma) f'(y)}{\nu^2 k e^{-y} + \gamma^2} = \frac{2k + 2r f(y)}{\nu^2 k e^{-y} + \gamma^2}$$

with $f(-\infty) = V$ and smooth-pasting $f'(y^*) = \beta_2 f(y^*)$, and free-boundary optimality $\frac{1}{2}\nu^2 K^* F''(K^*) - F'(K^*) - 1 = 0$ (Eq. 52). For the special case $\gamma = 0, r = 0$, Eq. (55) gives the exact closed form:
$$F(K) = V - K + \nu^2 \left(\frac{V}{2}\right)^{-2/\nu^2} \left(\frac{K}{\nu^2 + 2}\right)^{(\nu^2 + 2)/\nu^2}, \qquad K^* = \left(1 + \frac{1}{2}\nu^2\right) V$$

*Numerical note (Table 10.4, p. 350): For $\gamma > 0$, independent 10,000-step backward RK4 matched to the 9-term $K \to 0$ Taylor expansion confirms $K^* = 4.91952$ at $(\nu=0, \gamma=0.2)$ (`~0.55%` below printed `4.9463`), while printed `4.9463` matches $F(0) \approx 10.059$—consistent with imposing unadjusted $F(K_{\min}) = V$ at a finite lower log-grid cutoff $K_{\min} \approx e^{-3} \approx 0.05$ rather than incorporating the near-zero slope $-(1 + rV/k)$.*

---

## Chapter 11 — Incremental Investment and Capacity Choice

With profit flow $Y H(K)$ ($H' > 0, H'' < 0$), investment cost $\kappa$ per unit of capacity, and GBM demand $dY = \alpha Y\,dt + \sigma Y\,dz$ ($\delta = \rho - \alpha$ or $r - \alpha$ under spanning), each marginal unit of capital is valued independently (Eqs. 9–11, 14):
$$Y(K) = \frac{\beta_1}{\beta_1 - 1} \frac{\delta \kappa}{H'(K)}, \qquad b_1(K) = \left(\frac{\beta_1 - 1}{\kappa}\right)^{\beta_1 - 1} \left(\frac{H'(K)}{\beta_1 \delta}\right)^{\beta_1}, \qquad v(K, Y) = \frac{Y H'(K)}{\delta}$$

In the Cobb–Douglas case $H(K) = K^\theta$ ($0 < \theta < 1$), the convergence condition for total expansion option value is $\beta_1 > 1/(1 - \theta)$, and for $\alpha > \frac{1}{2}\sigma^2$ the long-run average growth rate of capital is (p. 373):
$$g_K = \frac{\alpha - \frac{1}{2}\sigma^2}{1 - \theta}$$

With optimal variable labor under Cobb–Douglas production $\pi(K, Y) = \max_L [Y K^\theta L^\nu - w L] = C Y^{1/(1-\nu)} K^{\theta/(1-\nu)}$ ($\theta + \nu < 1$), marginal profit is convex in $Y$ and the threshold satisfies (p. 372):
$$Y(K) = \left(\frac{\beta_1}{\beta_1 - 1/(1-\nu)}\right)^{1-\nu} \left(\frac{\kappa [\rho - \alpha/(1-\nu) - \frac{1}{2}\sigma^2 \nu/(1-\nu)^2]}{C\theta/(1-\nu)}\right)^{1-\nu} K^{1 - \theta - \nu}$$

*Printed erratum note (p. 372): The numerator inside the second parentheses prints an extra leading factor of $\delta$; from Eq. (15) and $\Pi_K$ directly above it, the factor multiplying $\kappa$ is $\rho - \alpha/(1-\nu) - \frac{1}{2}\sigma^2 \nu/(1-\nu)^2$ alone (without $\delta$).*

---

## Chapter 12 — Applications: Offshore Oil Reserve Valuation

In the Siegel, Smith, and Paddock (1987) / Paddock, Siegel, and Smith (1988) model (pp. 398–403), a developed reserve has value $V$ per barrel with payout/convenience yield $\delta = \omega(\Pi_t - V_t)/V_t \approx 0.04$ (Eq. 5). An undeveloped reserve with development cost $D$ and relinquishment expiration $T$ is a finite-horizon American call option satisfying (Eqs. 6–10):
$$\frac{1}{2}\sigma_v^2 V^2 F_{VV} + (r - \delta) V F_V - r F = -F_t$$
$$F(0, t) = 0, \qquad F(V, T) = \max(V - D, 0), \qquad F(V^*, t) = V^* - D, \qquad F_V(V^*, t) = 1$$

Because $F$ is homogeneous of degree 1 in $(V, D)$, Table 12.2 reports $F(V, 0) / D$ for $\delta = 0.04, r = 0.0125$, $\sigma_v \in \{0.142, 0.25\}$, $T \in \{5, 10, 15\}$, and $V/D \in \{0.80, \dots, 1.15\}$. With a 3-year development lag, the effective underlying value entering Table 12.2 is $V' = e^{-3\delta} V$ (e.g., $V = \$12 \implies V' = \$10.64$, $D = \$11.79 \implies V'/D = 0.90$, giving option value 0.05245 × \$1,179M = \$61.84M at $\sigma_v = 0.142$ and 0.14390 × \$1,179M = \$169.66M at $\sigma_v = 0.25$).

*Numerical note (Table 12.2, p. 402): High-resolution Crank–Nicolson PSOR and CRR(500) binomial American call values agree to `< 1e-4`, and lie `+0.0005` to `+0.0029` above Siegel, Smith, and Paddock (1987)'s printed Table 12.2 entries (verified within `±0.003`).*
