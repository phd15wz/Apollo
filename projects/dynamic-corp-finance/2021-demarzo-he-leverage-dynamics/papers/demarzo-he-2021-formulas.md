# Leverage Dynamics without Commitment — Formula Reference

**Paper:** Peter M. DeMarzo and Zhiguo He (2021), *"Leverage Dynamics without Commitment"*, *The Journal of Finance*, Vol. 76, No. 3 (June 2021), pp. 1195–1250.

**Scope:** Structured mathematical reference covering the general model (Section I, Propositions 1–3), closed-form lognormal diffusion and jump-diffusion Markov Perfect Equilibria (Section II, Propositions 4–7), positive recovery with pari passu debt (Proposition 8), debt dynamics, maturity indifference, welfare, and credit spreads (Section III, Propositions 9–10), endogenous investment and debt overhang (Section IV, Proposition 11 & Appendix D), and baseline parameterizations (Figures 2–6).

---

## 1. General Model (Section I)

### 1.1 Cash Flows, Debt, and Taxes

Operating earnings before interest and taxes (EBIT) $Y_t$ follow a Markov jump-diffusion:

$$
dY_t = \mu(Y_t)\,dt + \sigma(Y_t)\,dZ_t + \zeta(Y_{t-})\,dN_t
$$
(1)

where $Z_t$ is a standard Brownian motion and $N_t$ is a Poisson counting process with intensity $\lambda(Y_t)$. The riskless discount rate is $r > 0$.

Outstanding debt face value $F_t$ pays continuous coupon $c > 0$ per unit face value and amortizes exponentially at rate $\xi > 0$ (average maturity $1 / \xi$). With cumulative net issuance $\Gamma_t$:

$$
dF_t = d\Gamma_t - \xi F_t\,dt
$$
(2)

Corporate tax payments per unit time are $\pi(Y_t - c F_t)$, where $\pi(\cdot)$ is increasing and weakly convex. Over time interval $dt$, net cash flows to equity holders are:

$$
\Bigl(Y_t - \pi(Y_t - c F_t) - (c + \xi) F_t\Bigr)\,dt + p_t\,d\Gamma_t
$$
(3)

### 1.2 Smooth Equilibrium and Security Valuation

**Proposition 1 (Leverage Ratchet and Price Impact):** In any MPE in $(Y, F)$, the firm never repurchases debt ($\Gamma_t$ is monotonically increasing). The equity value function $V(Y, F)$ is convex and decreasing in $F$, with $p(Y, F) \in -\partial_F V(Y, F)$:

$$
V(Y, F') \ge V(Y, F) + p(Y, F)(F - F') = V(Y, F) - p(Y, F)(F' - F)
$$
(4)

Hence the debt price is decreasing in $F$.

In a smooth MPE, debt issuance is absolutely continuous (unnumbered Definition, p. 1205):

$$
d\Gamma_t = G_t\,dt
$$

Given debt policy $G$, equity value $V(Y, F)$ and debt price per unit face value $p(Y, F)$ satisfy:

$$
V(Y, F) = \max_{\tau_b, G} \, \mathbb{E}_t \left[ \int_t^{\tau_b} e^{-r(s - t)} \left( Y_s - \pi(Y_s - c F_s) - (c + \xi) F_s + G_s p_s \right) ds \,\middle|\, Y_t = Y, F_t = F \right]
$$
(5)

$$
p(Y, F) = \mathbb{E}_t \left[ \int_t^{\tau_b} e^{-(r + \xi)(s - t)} (c + \xi)\, ds \,\middle|\, Y_t = Y, F_t = F \right]
$$
(6)

with zero recovery on default at stopping time $\tau_b$ in the baseline model.

### 1.3 Optimality and Equilibrium Issuance

For equity holders to adjust debt smoothly at any interior state $(Y, F)$, the linear coefficient on $G$ in the HJB must vanish—the marginal revenue from issuing debt equals the marginal cost of diluting existing equity:

$$
p(Y, F) = -V_F(Y, F)
$$
(8)

Under eq. (8), equity holders receive zero net surplus at the margin from debt issuance ($p\,d\Gamma + V_F\,d\Gamma = 0$).

**Proposition 2 (No-Trade Valuation Equivalence):** Along any equilibrium path of smooth MPE, equity value $V(Y, F)$ equals the no-trade equity value $V^0(Y, F)$ obtained when $G \equiv 0$, solving the Hamilton-Jacobi-Bellman (HJB) equation:

$$
r V(Y, F) = Y - (c + \xi) F - \pi(Y - c F) + \mu(Y) V_Y + \frac{1}{2}\sigma(Y)^2 V_{YY} - \xi F V_F + \lambda(Y)\left[ V(Y + \zeta(Y), F) - V(Y, F) \right]
$$
(9)

with boundary conditions at the endogenous default boundary $Y_b(F)$: $V(Y_b(F), F) = 0$ (value matching) and $V_Y(Y_b(F), F) = 0$ (smooth pasting).

The debt price $p(Y, F)$ satisfies the corresponding HJB equation:

$$
(r + \xi) p(Y, F) = c + \xi + \mu(Y) p_Y + \frac{1}{2}\sigma(Y)^2 p_{YY} + (G^*(Y, F) - \xi F) p_F + \lambda(Y)\left[ p(Y + \zeta(Y), F) - p(Y, F) \right]
$$
(10)

Differentiating eq. (9) with respect to $F$, applying $p = -V_F$ from eq. (8), and equating to eq. (10) yields the equilibrium issuance rate:

**Proposition 3 (Equilibrium Issuance Rate):** The equilibrium rate of debt issuance $G^*(Y, F)$ satisfies:

$$
-G^*(Y, F)\, p_F(Y, F) = \pi'(Y - c F)\, c
$$
(13)

or equivalently:

$$
G^*(Y, F) = \frac{\pi'(Y - c F)\, c}{-p_F(Y, F)} = \frac{\pi'(Y - c F)\, c}{V_{FF}(Y, F)}
$$
(12)

That is, the marginal dilution cost of issuing debt per unit time ($-G^* p_F$) equals the marginal tax shield generated per unit of debt ($\pi'(Y - c F) c$).

---

## 2. Lognormal Diffusion and Jump-Diffusion Solution (Section II)

### 2.1 Scale-Invariant Specification

Assume geometric Brownian motion for EBIT with $r > \mu$ and linear corporate taxes at rate $\bar{\pi} > 0$:

$$
dY_t = \mu Y_t\,dt + \sigma Y_t\,dZ_t
$$
(16)

$$
\pi(Y_t - c F_t) = \bar{\pi}(Y_t - c F_t)
$$
(17)

Define the scaled cash flow (interest/principal coverage ratio) $y_t$ and scale-invariant value functions:

$$
y_t \equiv \frac{Y_t}{F_t}
$$
(18)

$$
V(Y, F) = v(y)\,F, \qquad p(Y, F) = p(y), \qquad g_t \equiv \frac{G_t}{F_t}
$$
(19)

Under eqs. (16)–(19), scaled cash flow $y_t$ evolves as:

$$
\frac{dy_t}{y_t} = (\mu + \xi - g_t)\,dt + \sigma\,dZ_t
$$
(21)

Partial derivatives transform as:

$$
V_Y(Y, F) = v'(y), \qquad V_F(Y, F) = v(y) - y v'(y), \qquad F V_{YY}(Y, F) = v''(y)
$$
(22)

### 2.2 No-Default Benchmarks and Exact MPE (Propositions 4–6)

Substituting eq. (22) into the no-trade HJB eq. (9) gives the scaled no-trade ODE:

$$
(r + \xi)\,v(y) = (y - c - \xi) - \bar{\pi}(y - c) + (\mu + \xi)\,y v'(y) + \frac{1}{2}\sigma^2 y^2 v''(y)
$$
(23)

The no-default scaled equity value is:

$$
\bar{v}(y) \equiv \frac{1 - \bar{\pi}}{r - \mu}\,y + \frac{\bar{\pi} c}{r + \xi} - \frac{c + \xi}{r + \xi} \equiv \phi y - \rho
$$
(24)

where $\phi \equiv \frac{1 - \bar{\pi}}{r - \mu}$ is the unlevered firm valuation multiple and $\rho \equiv \frac{c(1 - \bar{\pi}) + \xi}{r + \xi}$ is the after-tax present value of a riskless unit of debt (defined in eq. (24) and the sentence immediately following it).

**Proposition 4 (Equity Value and Default Boundary):** Define the positive characteristic root $\gamma > 0$:

$$
\gamma \equiv \frac{\left(\mu + \xi - \frac{1}{2}\sigma^2\right) + \sqrt{\left(\mu + \xi - \frac{1}{2}\sigma^2\right)^2 + 2\sigma^2(r + \xi)}}{\sigma^2} > 0
$$
(25)

In the unique smooth MPE in $y$, scaled equity value $v(y)$ and optimal default boundary $y_b$ are:

$$
v(y) = \phi y - \rho - \left(\frac{y}{y_b}\right)^{-\gamma} (\phi y_b - \rho), \qquad y_b = \frac{\gamma}{1 + \gamma}\,\frac{\rho}{\phi}
$$
(26)

From the no-trade stopping representation, equity value satisfies:

$$
v(y) = \bar{v}(y) + \mathbb{E}^0\left[e^{-(r + \xi)\tau_b}\right]\left(0 - \bar{v}(y_b)\right)
$$
(27)

where $\mathbb{E}^0$ denotes the expectation under $g \equiv 0$, $v(y_b) = 0$ (value matching), and $v'(y_b) = 0$ (smooth pasting). Since $\phi y_b - \rho = -\frac{\rho}{1+\gamma}$, eq. (26) also simplifies to $v(y) = \phi y - \rho + \frac{\rho}{1+\gamma}\left(\frac{y}{y_b}\right)^{-\gamma}$.

**Proposition 5 (Debt Price and Equilibrium Issuance):** For $y \ge y_b$, the unit debt price $p(y)$ and equilibrium issuance rate $g^*(y)$ are:

$$
p(y) = \rho\left[1 - \left(\frac{y}{y_b}\right)^{-\gamma}\right]
$$
(28)

$$
g^*(y) = \frac{G^*(Y, F)}{F} = \frac{\bar{\pi} c}{-F p_F(Y, F)} = \frac{\bar{\pi} c}{y p'(y)} = \frac{\bar{\pi} c}{y^2 v''(y)} = \frac{\bar{\pi} c}{\rho \gamma}\left(\frac{y}{y_b}\right)^\gamma
$$
(29)

**Proposition 6 (No-Trade Debt Value):** The debt price $p^0(y)$ in a hypothetical firm with no further debt issuance ($g \equiv 0$) satisfies:

$$
p^0(y) = p(y) + \frac{\bar{\pi} c}{r + \xi}\left[1 - \left(\frac{y}{y_b}\right)^{-\gamma}\right] = \frac{c + \xi}{r + \xi}\left[1 - \left(\frac{y}{y_b}\right)^{-\gamma}\right]
$$
(30)

That is, the total tax shield of debt is completely dissipated in the smooth MPE through anticipated future issuance ($p^0(y) > p(y)$), leaving $p(y)$ equal to the after-tax riskless value scaled by $(1 - (y/y_b)^{-\gamma})$.

**Total Enterprise Value (TEV) Multiple:**

$$
\frac{V(Y, F) + p(Y, F) F}{Y} = \frac{v(y) + p(y)}{y} = v'(y) = \phi\left[1 - \left(\frac{y}{y_b}\right)^{-\gamma - 1}\right]
$$
(31)

which is strictly below the unlevered multiple $\phi$ for all finite $y \ge y_b$.

### 2.3 Upward Cash-Flow Jumps (Proposition 7)

Suppose EBIT follows a jump-diffusion with upward jumps ($\theta > 1$) at constant intensity $\lambda > 0$:

$$
dY_t = \hat{\mu} Y_t\,dt + \sigma Y_t\,dZ_t + (\theta - 1) Y_{t-}\,dN_t
$$
(32)

with total expected EBIT growth rate $\mu \equiv \hat{\mu} + \lambda(\theta - 1) < r$.

**Proposition 7:** Under jump-diffusion eq. (32), eqs. (26)–(31) remain exact with $\phi = \frac{1 - \bar{\pi}}{r - \mu}$, where $\gamma > 0$ is the unique positive root of the characteristic equation:

$$
W(\gamma) \equiv \lambda \theta^{-\gamma} + \frac{1}{2}\sigma^2\gamma^2 - \left(\mu - \lambda(\theta - 1) + \xi - \frac{1}{2}\sigma^2\right)\gamma - (r + \xi + \lambda) = 0
$$
(35)

Because $W(0) = -(r + \xi) < 0$, $W''(\gamma) > 0$ for $\gamma > 0$, and $\lim_{\gamma \to \infty} W(\gamma) = +\infty$, eq. (35) admits a unique positive root $\gamma > 0$.

### 2.4 Positive Recovery with Pari Passu Debt (Proposition 8)

Consider liquidation/restructuring regimes $j \in J$ where upon restructuring at $y$, creditors recover $\beta_j \rho F$ and shareholders retain residual value $\max(\alpha_j \phi Y - \beta_j \rho F, 0)$ (with baseline bankruptcy $j = 0$ having $\alpha_0 = \beta_0 = 0$).

**Proposition 8 (Positive Recovery MPE):** Define the recovery distortion factor:

$$
\Lambda_J \equiv \max_{j \in J} \frac{(1 - \beta_j)^{\gamma + 1}}{(1 - \alpha_j)^\gamma} \ge 1
$$
(37)

Let $j^* \in J$ attain the maximum. Then equity value, default/restructuring cutoff $y_b^J$, debt price, and issuance rate are:

$$
v^J(y) = \phi y - \rho - \Lambda_J \left(\frac{y}{y_b}\right)^{-\gamma}(\phi y_b - \rho), \qquad y_b^J = \frac{1 - \beta_{j^*}}{1 - \alpha_{j^*}}\, y_b \ge y_b
$$
(38)

$$
p^J(y) = \rho\left[1 - \Lambda_J \left(\frac{y}{y_b}\right)^{-\gamma}\right], \qquad g^{*,J}(y) = \frac{\bar{\pi} c}{\Lambda_J \rho \gamma}\left(\frac{y}{y_b}\right)^\gamma
$$
(39)

---

## 3. Debt Dynamics, Maturity Indifference, Welfare, and Credit Spreads (Section III)

### 3.1 Target Leverage and Path-Dependent Debt Dynamics (Proposition 9)

The target scaled cash flow $y_\xi^*$ equates new debt issuance to exponential debt amortization:

$$
g^*(y_\xi^*) \equiv \xi
$$
(40)

Combining eqs. (39) and (40) gives the explicit target coverage and debt-to-earnings ratio (unnumbered):

$$
y_\xi^* = y_b \left(\frac{\xi \Lambda_J \rho \gamma}{\bar{\pi} c}\right)^{1/\gamma}, \qquad f_\xi^* \equiv \frac{1}{y_\xi^*}
$$

**Proposition 9 (Debt Evolution):** Along any non-default path ($Y_s / F_s > y_b$ for $s \in [0, t]$) from initial debt $F_0 \ge 0$, debt face value $F_t$ satisfies:

$$
F_t = \left[ F_0^\gamma e^{-\gamma \xi t} + \gamma \xi \int_0^t e^{\gamma \xi (s - t)} \left(f_\xi^* Y_s\right)^\gamma \, ds \right]^{1/\gamma}
$$
(41)

with first-order discrete-time update:

$$
F_{t + dt}^\gamma = \left(f_\xi^* Y_t\right)^\gamma (\gamma \xi\, dt) + F_t^\gamma (1 - \gamma \xi\, dt)
$$
(42)

For an initially unlevered firm ($F_0 = 0$), eq. (41) specializes to:

$$
F_t = f_\xi^* \left( \gamma \xi \int_0^t e^{\gamma \xi (s - t)} Y_s^\gamma\, ds \right)^{1/\gamma}
$$
(43)

and the corresponding target market leverage ratio at $y_\xi^*$ (unnumbered) is $L_\xi^* \equiv \frac{p(y_\xi^*)}{v(y_\xi^*) + p(y_\xi^*)}$.

### 3.2 Maturity Indifference and Welfare (Proposition 10 & Footnote 48)

**Proposition 10 (Maturity Indifference):** In a no-commitment equilibrium with smooth debt issuance, the firm's current equity value is independent of the maturity $\xi'$ of new debt. In particular, at $F_0 = 0$, $\lim_{F_0 \to 0^+}\left[V(Y_0, F_0) + p(Y_0, F_0) F_0\right] = \phi Y_0$ for any maturity $\xi$, whereas under a constrained initial borrowing fraction $d \equiv \frac{p(Y_0 / F) F}{\phi Y_0} = \frac{p(y_0)}{\phi y_0} > 0$, shorter debt maturity lowers price impact, raises debt capacity, and raises TEV toward $\phi Y_0$.

Expected discounted bankruptcy costs as a fraction of current unlevered firm value, $BC(y)$, satisfy (unnumbered, Section III.C.2, p. 1227):

$$
BC(y) = \frac{1}{\phi Y_0}\mathbb{E}\left[e^{-r\tau_b} \phi Y_{\tau_b} \,\middle|\, Y_0 = y F_0, F_0\right] = \frac{y_b}{y}\mathbb{E}\left[\exp\left(\int_0^{\tau_b}(g(y_t) - \xi - r)\,dt\right)\,\middle|\, y_0 = y\right]
$$

As described in footnote 48 (p. 1227), defining $H(y) \equiv y\, BC(y)$ yields the linear ODE (unnumbered):

$$
(r + \xi - g^*(y)) H(y) = (\mu + \xi - g^*(y)) y H'(y) + \frac{1}{2}\sigma^2 y^2 H''(y)
$$

or equivalently in terms of $BC(y)$ directly (unnumbered):

$$
\frac{1}{2}\sigma^2 y^2 BC''(y) + (\mu + \xi - g^*(y) + \sigma^2) y BC'(y) + (\mu - r) BC(y) = 0
$$

with $BC(y_b) = 1$ and $\lim_{y \to \infty} BC(y) = k \in (0, 1)$.

*Note on Figure 5 and $d = 0$:* Under the endogenous issuance policy $g^*(y) = \frac{\bar{\pi} c}{\rho \gamma}(y / y_b)^\gamma$, $g^*(y)$ grows without bound as $y \to \infty$, pulling $y_t$ rapidly back toward the interior target $y_\xi^*$. Consequently, solving the footnote 48 ODE with $BC(y_b) = 1$ yields a strictly positive zero-leverage limit $BC(\infty) = \lim_{y \to \infty} BC(y) > 0$. By Proposition 10 ($TEV = \phi Y$ as $F_0 \to 0^+$), these strictly positive expected bankruptcy costs are exactly offset at $d = 0$ by the expected present value of future debt tax shields.

### 3.3 Credit Spreads and Zero-Leverage Limit (Section III.D.1)

The instantaneous credit spread $\delta(y)$ over the riskless rate $r$ is:

$$
\delta(y) \equiv \frac{c + \xi(1 - p(y))}{p(y)} - r
$$
(44)

Even as current leverage vanishes ($y \to \infty$, $p(y) \to \rho$), the no-commitment credit spread converges to a strictly positive limit equal to the tax-shield rate (whereas under commitment $\delta^0(y) \to 0$):

$$
\lim_{y \to \infty} \delta(y) = \frac{c + \xi(1 - \rho)}{\rho} - r = \frac{\bar{\pi} c}{\rho} > 0
$$
(45)

---

## 4. Endogenous Investment and Debt Overhang (Section IV & Appendix D)

### 4.1 Model Setup

Suppose management chooses drift/investment rate $i_t \in [\mu_0, \mu]$ with $dY_t = i_t Y_t\,dt + \sigma Y_t\,dZ_t$. Cutting investment from $\mu$ to $\mu_0$ saves capital expenditure $\kappa (\mu - i_t) Y_t\,dt$ in free cash flow, where $\kappa < \phi \equiv \frac{1 - \bar{\pi}}{r - \mu}$ so full investment ($i_t = \mu$) is always first-best efficient.

### 4.2 Two-Region Closed-Form Equilibrium (Proposition 11 & Appendix D)

**Proposition 11 (Underinvestment):** There exists an endogenous investment threshold $y_i^{\text{inv}}$ above the baseline default cutoff ($y_b^{\text{inv}} < y_b < y_i^{\text{inv}}$) such that:
- **Investment region ($y \ge y_i^{\text{inv}}$):** $i^*(y) = \mu$, $v'(y) \ge \kappa$, and:

$$
v^I(y) = \phi y - \rho - \Lambda_I \left(\frac{y}{y_b}\right)^{-\gamma} (\phi y_b - \rho)
$$
(46)

with $\Lambda_I > 1$.
- **No-investment / debt-overhang region ($y_b^{\text{inv}} \le y < y_i^{\text{inv}}$):** $i^*(y) = \mu_0$, $v'(y) < \kappa$, and (all remaining Appendix D equations are unnumbered in print, pp. 1247–1248):

$$
v^{NI}(y) = \phi_d y - \rho + A_d y^{-\gamma_d} + B_d y^{\eta_d}
$$

where:

$$
\phi_d \equiv \frac{1 - \bar{\pi} + \kappa(\mu - \mu_0)}{r}
$$

$$
\gamma_d \equiv \frac{\left(\mu_0 + \xi - \frac{1}{2}\sigma^2\right) + \sqrt{\left(\mu_0 + \xi - \frac{1}{2}\sigma^2\right)^2 + 2\sigma^2(r + \xi)}}{\sigma^2} > 0
$$

$$
\eta_d \equiv \gamma_d + 1 - \frac{2\xi}{\sigma^2} > 1
$$

In Appendix D (p. 1247), the five unknowns $\{\Lambda_I, A_d, B_d, y_i^{\text{inv}}, y_b^{\text{inv}}\}$ are determined by five conditions: value matching and first-derivative pasting at the investment cutoff ($v^I(y_i^{\text{inv}}) = v^{NI}(y_i^{\text{inv}})$ and $(v^I)'(y_i^{\text{inv}}) = (v^{NI})'(y_i^{\text{inv}}) = \kappa$) together with default boundary conditions ($v^{NI}(y_b^{\text{inv}}) = (v^{NI})'(y_b^{\text{inv}}) = 0$). Continuity of $v''(y_i^{\text{inv}})$ follows automatically from matching the investment and no-investment HJB equations at $v' = \kappa$ rather than acting as an independent pasting condition. Solving this system reduces $y_b^{\text{inv}}$ to the unidimensional nonlinear equation (p. 1247):

$$
\left[ \frac{\left(\rho \gamma_d - \phi_d y_b^{\text{inv}}(1 + \gamma_d)\right) \left(y_b^{\text{inv}}\right)^{-\eta_d}}{(1 + \gamma_d)(\phi - \phi_d) + \left(\frac{\gamma_d}{\gamma} - 1\right)(\phi - \kappa)} \right]^{\frac{1}{1 - \eta_d}} = \left[ \frac{\left(\rho \eta_d - \phi_d y_b^{\text{inv}}(\eta_d - 1)\right) \left(y_b^{\text{inv}}\right)^{\gamma_d}}{(\eta_d - 1)(\phi - \phi_d) + \left(\frac{\eta_d}{\gamma} + 1\right)(\phi - \kappa)} \right]^{\frac{1}{1 + \gamma_d}}
$$

Given the root $y_b^{\text{inv}}$, the remaining four unknowns follow in closed form (p. 1248):

$$
y_i^{\text{inv}} = \left[ \frac{\left(\rho \eta_d - \phi_d y_b^{\text{inv}}(\eta_d - 1)\right) \left(y_b^{\text{inv}}\right)^{\gamma_d}}{(\eta_d - 1)(\phi - \phi_d) + \left(\frac{\eta_d}{\gamma} + 1\right)(\phi - \kappa)} \right]^{\frac{1}{1 + \gamma_d}}
$$

$$
\Lambda_I = \left(1 - \frac{\kappa}{\phi}\right)\left(\frac{y_i^{\text{inv}}}{y_b}\right)^{1 + \gamma}
$$

$$
A_d = -\frac{\phi_d y_b^{\text{inv}}(\eta_d - 1) - \rho \eta_d}{\gamma_d + \eta_d} \left(y_b^{\text{inv}}\right)^{\gamma_d}, \qquad B_d = -\frac{\phi_d y_b^{\text{inv}}(1 + \gamma_d) - \rho \gamma_d}{\gamma_d + \eta_d} \left(y_b^{\text{inv}}\right)^{-\eta_d}
$$

In the investment region ($y \ge y_i^{\text{inv}}$), debt value and issuance follow $p^I(y) = \rho\left[1 - \Lambda_I (y/y_b)^{-\gamma}\right]$ and $g^*(y) = \frac{\bar{\pi} c}{\Lambda_I \rho \gamma}(y/y_b)^\gamma$, while in the debt-overhang region ($y_b^{\text{inv}} \le y < y_i^{\text{inv}}$), $p^{NI}(y) = -(v^{NI}(y) - y (v^{NI})'(y))$ and $g^*(y) = \frac{\bar{\pi} c}{y^2 (v^{NI})''(y)}$.

---

## 5. Paper Parameter Sets (Figures 2–6)

| Figure | $r$ | $\mu$ | $\sigma$ | $\bar{\pi}$ | $c$ | $\xi$ | Extra Parameters |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Fig. 2 (Top)** | $5\%$ | $2\%$ | $\{15\%, 25\%, 40\%, 60\%\}$ | $30\%$ | $r/(1-\bar{\pi})$ | $20\%$ (5 yr) | $\rho = 1$, $\lambda = 0$ |
| **Fig. 2 (Bottom) & Fig. 3** | $5\%$ | $2\%$ | $40\%$ | $30\%$ | $r/(1-\bar{\pi})$ | $\{5\%, 10\%, 20\%, 50\%\}$ | Maturities $20, 10, 5, 2$ yr |
| **Fig. 4** | $5\%$ | $2\%$ | $40\%$ | $30\%$ | $r/(1-\bar{\pi})$ | $\{5\%, 10\%, 20\%, 50\%, 100\%\}$ | Maturities $20, 10, 5, 2, 1$ yr |
| **Fig. 5** | $5\%$ | $2\%$ | $\{25\%, 40\%\}$ | $30\%$ | $r/(1-\bar{\pi})$ | varied ($1/\xi \in [0.5, 20]$ yr) | $d = p(y)/(\phi y) \in \{0, 0.4\}$ |
| **Fig. 6** | $5\%$ | $2\%$ | $10\%$ | $30\%$ | $r/(1-\bar{\pi})$ | $1\%$ | $\mu_0 = 0$, $\kappa = 22$ |
