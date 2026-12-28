# Merton (1969) — Complete Formula Reference

**Citation:** Robert C. Merton (1969), *"Lifetime Portfolio Selection under Uncertainty: The Continuous-Time Case,"* *The Review of Economics and Statistics*, Vol. 51, No. 3 (Aug. 1969), pp. 247–257.  
**Stable URL:** https://www.jstor.org/stable/1926560

**Core contributions:** Formulates continuous-time lifetime consumption and portfolio selection as a stochastic Hamilton–Jacobi–Bellman (HJB) problem; proves closed-form mutual-fund separation and iso-elastic consumption rules under CRRA (both finite horizon with bequest and infinite horizon); derives the intertemporal Hicks–Slutsky substitution/income decomposition for expected return and variance shifts; extends to $m$ assets with general covariance matrix $\Omega$; and solves the CARA case with linear consumption and constant-dollar risky asset demand.

> **Notation convention:** Merton writes lowercase italic $a_i$, $a$, and $a_*$ for expected instantaneous rates of return (rather than $\alpha$ or $\mu$), $\mathring{W}$ for the expected instantaneous time derivative of wealth, $\delta \equiv 1 - \gamma$ for Pratt's coefficient of relative risk aversion, and $V(t) \equiv C^*(t)/W(t)$ for the optimal propensity to consume out of wealth. Every display equation below is kept on a single line.

---

## 1. Notation & Parameter Dictionary

| Symbol | Meaning |
| --- | --- |
| $W(t)$, $W_0$ | Total wealth at time $t$ and initial wealth $W(0) = W_0 > 0$ |
| $X_i(t)$ | Price per share of asset $i$ ($i = 1, \dots, m$) |
| $C(t)$ | Instantaneous consumption flow ($C(t) \ge 0$) |
| $w_i(t)$, $w(t)$ | Portfolio wealth fraction in asset $i$ ($\sum_{i=1}^m w_i(t) \equiv 1$); in two-asset model $w_1 = w$ risky, $w_2 = 1 - w$ risk-free |
| $g_i(t)h$ | Log price relative over step $h$: $\log[X_i(t_0 + h)/X_i(t_0)]$ |
| $a_i$, $a$, $r$ | Expected instantaneous return on asset $i$, single risky asset, and risk-free asset |
| $\sigma_i^2$, $\sigma^2$, $\sigma_{ij}$, $\Omega$ | Variance per unit time, covariance, and $n \times n$ covariance matrix of the $n = m - 1$ risky assets |
| $Z_i(t)$, $\Delta Y_i$, $dY_i$ | Standard normal increments and Brownian diffusion increments $\sigma_i Z_i(t)\sqrt{dt}$ |
| $\mathring{W}(t)$ | Expected instantaneous rate of change of wealth: $\lim_{h \to 0} E(t_0)[(W(t)-W(t_0))/h]$ |
| $\rho$ | Subjective rate of time preference (utility discount rate) |
| $U(C)$, $B[W(T), T]$ | Strictly concave instantaneous utility ($U' > 0, U'' < 0$) and terminal bequest valuation function |
| $I[W(t), t]$, $J[W(t)]$ | Optimal value function and current-value function $J \equiv e^{\rho t} I$ |
| $\phi(w, C; W, t)$ | Bellman maximand inside the HJB equation |
| $\gamma$, $\delta \equiv 1 - \gamma$ | CRRA utility exponent ($\gamma < 1, \gamma \ne 0$; $\gamma = 0$ is log utility) and Pratt relative risk aversion |
| $\epsilon$ | Bequest weight parameter in $B[W(T), T] = \epsilon^{1-\gamma} e^{-\rho T} [W(T)]^\gamma / \gamma$ ($\epsilon \ge 0$) |
| $b(t)$, $\mu$, $\nu$ | Time-varying CRRA value coefficient, $\mu \equiv \rho - \gamma[(a-r)^2/(2\sigma^2(1-\gamma)) + r]$, and $\nu \equiv \mu/(1-\gamma)$ |
| $V(t)$, $V^*$ | Optimal propensity to consume $C^*(t)/W(t)$ and its infinite-horizon value $V^* = \nu$ |
| $a_*$, $\sigma_*^2$ | Expected return and variance per unit time of the optimal portfolio |
| $\bar{t}$, $\tau$ | Peak expected wealth ("hump saving") time and $n$-fold consumption-propensity growth time |
| $E_1$, $E_2$, $e_1$, $e_2$, $k$ | Elasticities of $C^*$ with respect to $a_*$ and $\sigma_*^2$, normalized curves, and $k \equiv \sigma_*^2/(2a_*)$ |
| $\hat{r}$ | $n$-vector with every element equal to the risk-free rate $r$ |
| $\eta$, $p$, $q$ | CARA absolute risk aversion coefficient ($\eta > 0$) and trial value function constants |

---

## 2. Section II — Discrete-to-Continuous Budget Dynamics (pp. 247–248)

Discrete wealth transition from $t_0$ to $t \equiv t_0 + h$ with log price relative $g_i(t_0)h \equiv \log[X_i(t)/X_i(t_0)]$:

$$W(t) = \left[\sum_{i=1}^{m} w_i(t_0) \frac{X_i(t)}{X_i(t_0)}\right][W(t_0) - C(t_0)h] \tag{1}$$

$$W(t) - W(t_0) = \left[\sum_{i=1}^{m} w_i(t_0)(e^{g_i(t_0)h} - 1)\right][W(t_0) - C(t_0)h] - C(t_0)h \tag{2}$$

Log-price increment decomposition and normal diffusion term:

$$g_i(t)h = \left(a_i - \frac{\sigma_i^2}{2}\right)h + \Delta Y_i \tag{3}$$

$$Y_i(t) - Y_i(t_0) \equiv \Delta Y_i = \sigma_i Z_i(t)\sqrt{h} \tag{4}$$

Discrete wealth increment (corrected parenthesis placement; see Erratum `E1`):

$$W(t) - W(t_0) = \sum_{i=1}^{m} w_i(t_0)\left(e^{(a_i - \sigma_i^2/2)h + \Delta Y_i} - 1\right)[W(t_0) - C(t_0)h] - C(t_0)h \tag{5}$$

First and second conditional moments over step $h$:

$$E(t_0)[W(t) - W(t_0)] = \left\{\sum_{i=1}^{m} w_i(t_0) a_i W(t_0) - C(t_0)\right\}h + O(h^2) \tag{6}$$

$$E(t_0)\left[(W(t) - W(t_0))^2\right] = \sum_{i=1}^{m}\sum_{j=1}^{m} w_i(t_0) w_j(t_0) E(t_0)(\Delta Y_i \Delta Y_j) W^2(t_0) + O(h^2) \tag{7}$$

Continuous-time limit ($h \to dt$, Itô interpretation):

$$dY_i = \sigma_i Z_i(t)\sqrt{dt} \tag{4'}$$

$$dW = \left[\sum_{i=1}^{m} w_i(t) a_i W(t) - C(t)\right]dt + \sum_{i=1}^{m} w_i(t)\sigma_i Z_i(t) W(t)\sqrt{dt} \tag{5'}$$

Expected instantaneous rate of change of wealth:

$$E(t_0)\left[\frac{W(t) - W(t_0)}{h}\right] = \sum_{i=1}^{m} w_i(t_0) a_i [W(t_0) - C(t_0)h] - C(t_0) + O(h) \tag{8}$$

$$\mathring{W}(t_0) \equiv \lim_{h \to 0} E(t_0)\left[\frac{W(t) - W(t_0)}{h}\right] = \sum_{i=1}^{m} w_i(t_0) a_i W(t_0) - C(t_0) \tag{8'}$$

---

## 3. Section III — Two-Asset Model & HJB Optimality (pp. 248–250)

Set $m = 2$, $w_1(t) \equiv w(t)$ (risky asset: $a_1 = a$, $\sigma_1^2 = \sigma^2 > 0$), $w_2(t) = 1 - w(t)$ (risk-free asset: $a_2 = r$, $\sigma_2^2 = 0$).

### Two-Asset Budget Dynamics

$$W(t) - W(t_0) = \left[w(t_0)\left(e^{(a - \sigma^2/2)h + \Delta Y} - 1\right) + (1 - w(t_0))(e^{rh} - 1)\right][W(t_0) - C(t_0)h] - C(t_0)h \tag{9}$$

$$E(t_0)[W(t) - W(t_0)] = \left\{[w(t_0)(a - r) + r]W(t_0) - C(t_0)\right\}h + O(h^2) \tag{10}$$

$$E(t_0)\left[(W(t) - W(t_0))^2\right] = w^2(t_0)\sigma^2 W^2(t_0)h + O(h^2) \tag{11}$$

$$dW = [(w(t)(a - r) + r)W(t) - C(t)]dt + w(t)\sigma Z(t) W(t)\sqrt{dt} \tag{12}$$

$$\mathring{W}(t) = [w(t)(a - r) + r]W(t) - C(t) \tag{13}$$

### Dynamic Programming & HJB Equation

Lifetime objective (corrected upper limit $T$; see Erratum `E2`):

$$\max_{\{C, w\}} E\left\{\int_0^T e^{-\rho t} U[C(t)]\,dt + B[W(T), T]\right\} \tag{14}$$

subject to `(12)`, $C(t) \ge 0$, $W(t) > 0$, $W(0) = W_0 > 0$, $U'(C) > 0$, $U''(C) < 0$.

Optimal value function, terminal condition, and Bellman principle of optimality:

$$I[W(t), t] \equiv \max_{\{C(s), w(s)\}} E(t)\left[\int_t^T e^{-\rho s} U[C(s)]\,ds + B[W(T), T]\right] \tag{15}$$

$$I[W(T), T] = B[W(T), T] \tag{15'}$$

$$I[W(t_0), t_0] = \max_{\{C(s), w(s)\}} E(t_0)\left[\int_{t_0}^{t} e^{-\rho s} U[C(s)]\,ds + I[W(t), t]\right] \tag{16}$$

$$I(W_0, 0) = \max_{\{C(s), w(s)\}} E\left[\int_0^t e^{-\rho s} U[C(s)]\,ds + I[W(t), t]\right] \tag{14'}$$

Second-order Taylor expansion with $\bar{t} \in [t_0, t]$ (with missing $h$ factors restored; see Erratum `E3`):

$$I[W(t_0), t_0] = \max_{\{C, w\}} E(t_0)\left\{e^{-\rho\bar{t}} U[C(\bar{t})]h + I[W(t_0), t_0] + \frac{\partial I}{\partial t}h + \frac{\partial I}{\partial W}[W(t) - W(t_0)] + \frac{1}{2}\frac{\partial^2 I}{\partial W^2}[W(t) - W(t_0)]^2 + O(h^2)\right\} \tag{17}$$

Subtracting $I[W(t_0), t_0]$, substituting `(10)`–`(11)`, dividing by $h$, and letting $h \to 0$ gives the fundamental HJB PDE (with $I_t \equiv I[W(t), t]$):

$$0 = \max_{\{C(t), w(t)\}}\left[e^{-\rho t} U[C(t)] + \frac{\partial I_t}{\partial t} + \frac{\partial I_t}{\partial W}[(w(t)(a - r) + r)W(t) - C(t)] + \frac{1}{2}\frac{\partial^2 I_t}{\partial W^2}\sigma^2 w^2(t) W^2(t)\right] \tag{17'}$$

Defining $\phi(w, C; W, t)$ as the bracketed expression in `(17')`:

$$\max_{\{C, w\}} \phi(w, C; W, t) = 0 \tag{17''}$$

First-order and second-order optimality conditions (with $W$ factors retained and $e^{-\rho t}$ kept; see Erratum `E4`):

$$\phi_C[w^*, C^*; W, t] = 0 = e^{-\rho t} U'(C^*) - \frac{\partial I_t}{\partial W} \tag{18}$$

$$\phi_w[w^*, C^*; W, t] = 0 = (a - r)W\frac{\partial I_t}{\partial W} + \frac{\partial^2 I_t}{\partial W^2} w^* W^2 \sigma^2 \tag{19}$$

$$\phi_{CC} = e^{-\rho t} U''(C) < 0 \tag{20}$$

$$\phi_{ww} = W^2(t)\sigma^2 \frac{\partial^2 I_t}{\partial W^2} < 0 \tag{21}$$

**System `(*)`** (general coupled PDE–algebraic system with boundary condition `(15')`):

$$\begin{aligned} \text{(17''): } & \phi(w^*, C^*; W, t) = 0 \\ \text{(18): } & e^{-\rho t} U'(C^*) = \partial I_t/\partial W \\ \text{(19): } & w^* = -\frac{(a-r)(\partial I_t/\partial W)}{\sigma^2 W(\partial^2 I_t/\partial W^2)} \\ \text{(15'): } & I[W(T), T] = B[W(T), T] \end{aligned} \tag{*}$$

*(Single-line form of `(*)`):*

$$(*) \quad \phi(w^*, C^*; W, t) = 0, \quad e^{-\rho t} U'(C^*) = \frac{\partial I_t}{\partial W}, \quad w^* = -\frac{(a-r)(\partial I_t/\partial W)}{\sigma^2 W(\partial^2 I_t/\partial W^2)}, \quad I[W(T), T] = B[W(T), T]$$

---

## 4. Section IV — CRRA Finite-Horizon Closed Form (pp. 250–251)

Iso-elastic utility with Pratt relative risk aversion $\delta \equiv 1 - \gamma = -U''(C)C/U'(C) > 0$:

$$U(C) = \frac{C^\gamma}{\gamma} \quad (\gamma < 1, \gamma \ne 0), \qquad U(C) = \log C \quad (\gamma = 0)$$

Terminal bequest valuation ($0 \le \epsilon \ll 1$ for negligible bequest, arbitrary $\epsilon > 0$ generally):

$$I[W(T), T] = \frac{\epsilon^{1-\gamma}}{\gamma} e^{-\rho T} [W(T)]^\gamma$$

**System `(*')`** (substituting `(18)`–`(19)` into `(17'')`; corrected prefactor grouping; see Erratum `E5`):

$$(*') \quad 0 = \frac{1-\gamma}{\gamma}\left(\frac{\partial I_t}{\partial W}\right)^{\gamma/(\gamma-1)} e^{-\rho t/(1-\gamma)} + \frac{\partial I_t}{\partial t} + r W \frac{\partial I_t}{\partial W} - \frac{(a-r)^2}{2\sigma^2}\frac{(\partial I_t/\partial W)^2}{\partial^2 I_t/\partial W^2}, \qquad I[W(T), T] = \frac{\epsilon^{1-\gamma}}{\gamma} e^{-\rho T} [W(T)]^\gamma$$

Trial separable solution:

$$\bar{I}_t[W(t), t] = \frac{b(t)}{\gamma} e^{-\rho t} [W(t)]^\gamma \tag{22}$$

Substituting `(22)` into `(*')` yields the Bernoulli ODE and auxiliary constant $\mu$:

$$\dot{b}(t) = \mu b(t) - (1 - \gamma)[b(t)]^{-\gamma/(1-\gamma)}, \qquad b(T) = \epsilon^{1-\gamma}, \qquad \mu \equiv \rho - \gamma\left[\frac{(a - r)^2}{2\sigma^2(1 - \gamma)} + r\right] \tag{23}$$

Intermediate optimal controls:

$$C^*(t) = [b(t)]^{1/(\gamma - 1)} W(t) \tag{24}$$

$$w^*(t) = \frac{a - r}{\sigma^2(1 - \gamma)} \tag{25}$$

Closed-form solution to `(23)` with $\nu \equiv \mu/(1 - \gamma)$:

$$b(t) = \left\{\frac{1 + (\nu\epsilon - 1)e^{\nu(t - T)}}{\nu}\right\}^{1-\gamma} \tag{26}$$

Positivity/concavity sufficiency condition (along with Conditions A: $\bar{I}[W(t), t]$ be real (feasibility), B: $I_{WW} < 0$, C: $C^* \ge 0, W > 0$):

$$\frac{1 + (\nu\epsilon - 1)e^{\nu(t - T)}}{\nu} > 0 \quad \text{for all } 0 \le t \le T \tag{27}$$

Explicit optimal consumption and portfolio rules (including the $\nu = 0$ limit):

$$C^*(t) = \begin{cases} \left[\dfrac{\nu}{1 + (\nu\epsilon - 1)e^{\nu(t - T)}}\right]W(t), & \nu \ne 0 \\ \left[\dfrac{1}{T - t + \epsilon}\right]W(t), & \nu = 0 \end{cases} \tag{28}$$

$$w^*(t) = \frac{a - r}{\sigma^2(1 - \gamma)} \equiv w^* \tag{29}$$

Log-utility (Bernoulli) special case ($\gamma = 0$, $\delta = 1$, $\nu = \rho$, Footnote 6):

$$C^*(t) = \left[\frac{\rho}{1 + (\rho\epsilon - 1)e^{\rho(t - T)}}\right]W(t), \qquad w^*(t) = \frac{a - r}{\sigma^2}$$

---

## 5. Section V — Propensity to Consume & Hump Saving (pp. 251–252)

Define propensity to consume out of wealth $V(t) \equiv C^*(t)/W(t)$. For zero bequest ($\epsilon = 0$):

$$\dot{V}(t) = [V(t)]^2 e^{\nu(t - T)} > 0 \tag{30}$$

Generalized $n$-fold growth time $\tau$ solving $V(\tau) = n V(0)$ ($n > 1$):

$$\tau = \begin{cases} \dfrac{1}{\nu}\log\left[e^{\nu T}\left(1 - \dfrac{1}{n}\right) + \dfrac{1}{n}\right], & \nu \ne 0 \\ \dfrac{n - 1}{n}T, & \nu = 0 \end{cases} \tag{31}$$

Expected instantaneous wealth growth rate under the optimal portfolio ($a_* \equiv w^*(a-r) + r = \frac{(a-r)^2}{\sigma^2(1-\gamma)} + r$):

$$\frac{\mathring{W}(t)}{W(t)} = a_* - V(t) \tag{13'}$$

$$\frac{d}{dt}\left[\frac{\mathring{W}(t)}{W(t)}\right] = -\dot{V}(t) < 0 \tag{32}$$

"Hump saving" peak expected wealth time $\bar{t}$ satisfying $\mathring{W}(\bar{t}) = 0$ (exists in $(0, T)$ when $V(0) < a_*$, i.e. $\nu < a_*$ for large $T$):

$$\bar{t} = T + \frac{1}{\nu}\log\left[\frac{a_* - \nu}{a_*}\right] \tag{33}$$

**Figure 1 regimes** ($C^*(t)/W(t)$ vs. $t \in [0, T]$ for $\nu > 0$):
- $\epsilon = 0$: strictly increasing, convex, starts at $V(0) = \nu/(1 - e^{-\nu T}) > \nu$, diverges to $+\infty$ as $t \to T^-$.
- $0 < \epsilon < 1/\nu$: strictly increasing, convex, starts above $\nu$, reaches finite terminal value $V(T) = 1/\epsilon > \nu$.
- $\epsilon = 1/\nu$: flat constant line $V(t) = \nu$ for all $t \in [0, T]$.
- $\epsilon > 1/\nu$: strictly decreasing, starts below $\nu$, falls to terminal value $V(T) = 1/\epsilon < \nu$.

---

## 6. Section VI — Infinite Time Horizon (pp. 252–253)

Current-value transformation (time-homogeneous for $T \to \infty$):

$$J[W(t)] \equiv e^{\rho t} I[W(t), t] \tag{34}$$

Stationary HJB ODE:

$$0 = \max_{\{C, w\}}\left\{U(C) - \rho J(W) + J'(W)[(w(a - r) + r)W - C] + \frac{1}{2}J''(W)\sigma^2 w^2 W^2\right\} \tag{35}$$

CRRA reduced ODE and first-order conditions (*printed exponent $-\gamma/1-\gamma$ lacks parentheses around $1-\gamma$, equal to $\gamma/(\gamma-1)$*):

$$0 = \frac{1 - \gamma}{\gamma}[J'(W)]^{\gamma/(\gamma - 1)} - \rho J(W) + r W J'(W) - \frac{(a - r)^2}{2\sigma^2}\frac{[J'(W)]^2}{J''(W)} \tag{36}$$

$$U'(C^*) = [C^*]^{\gamma - 1} = J'(W) \tag{37}$$

$$w^* = -\frac{(a - r)J'(W)}{\sigma^2 W J''(W)} \tag{38}$$

Transversality condition:

$$\lim_{t \to \infty} E\left[e^{-\rho t} J[W(t)]\right] = 0 \tag{39}$$

Stationary optimal propensity to consume ($V^* = \nu$):

$$V^* \equiv \nu = \frac{\rho}{1 - \gamma} - \gamma\left[\frac{(a - r)^2}{2\sigma^2(1 - \gamma)^2} + \frac{r}{1 - \gamma}\right] > 0 \tag{40}$$

Printed sufficient condition on time preference $\rho$ (see Analytical Note `E8` below):

$$\rho > 0 \quad (\gamma \le 0), \qquad \rho > \gamma\left[\frac{(a - r)^2(2 - \gamma)}{2\sigma^2(1 - \gamma)} + r\right] \quad (0 < \gamma < 1) \tag{41}$$

Infinite-horizon optimal consumption and portfolio rules:

$$C_\infty^*(t) = \left\{\frac{\rho}{1 - \gamma} - \gamma\left[\frac{(a - r)^2}{2\sigma^2(1 - \gamma)^2} + \frac{r}{1 - \gamma}\right]\right\}W(t) \tag{42}$$

$$w_\infty^*(t) = \frac{a - r}{\sigma^2(1 - \gamma)} \tag{43}$$

---

## 7. Section VII — Mutual-Fund Separation & Hicks–Slutsky Decomposition (pp. 253–255)

Rewriting in terms of Pratt relative risk aversion $\delta \equiv 1 - \gamma$:

$$w^* = \frac{a - r}{\sigma^2 \delta} \tag{29'}$$

Optimal portfolio expected return and variance per unit time:

$$a_* = w^*(a - r) + r = \frac{(a - r)^2}{\sigma^2 \delta} + r \tag{44}$$

$$\sigma_*^2 = w^{*2}\sigma^2 = \frac{(a - r)^2}{\sigma^2 \delta^2} \tag{45}$$

Optimal consumption rule expressed directly in $(a_*, \sigma_*^2)$:

$$C^*(t) = \left[\frac{\rho}{\delta} + (\delta - 1)\left(\frac{a_*}{\delta} - \frac{\sigma_*^2}{2}\right)\right]W(t) = V W(t) \tag{46}$$

### Intertemporal Hicks–Slutsky Decomposition (holding $I_0[W_0] = \frac{b(0)}{1-\delta}W_0^{1-\delta}$ constant)

With $b(0) = V^{-\delta}$, total differentiation of $I_0[W_0]$ with respect to parameter $\theta$ gives:

$$\frac{1}{1 - \delta}\frac{\partial b(0)}{\partial \theta} W_0 + b(0)\left(\frac{\partial W_0}{\partial \theta}\right)_{I_0} = 0 \tag{47}$$

$$\left(\frac{\partial W_0}{\partial \theta}\right)_{I_0} = \frac{-\delta W_0}{(\delta - 1)V}\frac{\partial V}{\partial \theta} \tag{48}$$

**Shift in optimal portfolio mean ($\theta = a_*$):**

$$\frac{\partial V}{\partial a_*} = \frac{\delta - 1}{\delta} \tag{49}$$

$$\left(\frac{\partial W_0}{\partial a_*}\right)_{I_0} = -\frac{W_0}{V} \tag{50}$$

$$\text{Substitution effect:} \quad \left(\frac{\partial C^*}{\partial a_*}\right)_{I_0} = V\left(\frac{\partial W_0}{\partial a_*}\right)_{I_0} = -\frac{W_0}{\delta} < 0 \tag{51}$$

$$\text{Income effect:} \quad \frac{\partial C^*}{\partial a_*} - \left(\frac{\partial C^*}{\partial a_*}\right)_{I_0} = W_0 > 0 \tag{52}$$

*(Check: `(51) + (52)` $= W_0(1 - 1/\delta) = W_0(\delta - 1)/\delta = W_0 \partial V/\partial a_*$. Erratum `E6`: printed `(50)` writes $\partial C^*/\partial a_*$ on LHS instead of $\partial W_0/\partial a_*$.)*

**Reduction in optimal portfolio variance ($\theta = -\sigma_*^2$):**

$$\left(\frac{\partial W_0}{\partial(-\sigma_*^2)}\right)_{I_0} = \frac{-\delta W_0}{2V} \tag{53}$$

$$\text{Substitution effect:} \quad \left(\frac{\partial C^*}{\partial(-\sigma_*^2)}\right)_{I_0} = -\frac{W_0}{2} < 0 \tag{54}$$

$$\text{Income effect:} \quad \frac{\partial C^*}{\partial(-\sigma_*^2)} - \left(\frac{\partial C^*}{\partial(-\sigma_*^2)}\right)_{I_0} = \frac{\delta}{2}W_0 > 0 \tag{55}$$

*(Check: `(54) + (55)` $= W_0(\delta - 1)/2 = W_0 \partial V/\partial(-\sigma_*^2)$.)*

### Elasticities & Figure 2

$$E_1 \equiv \frac{a_*}{C^*}\frac{\partial C^*}{\partial a_*} = \frac{a_*(\delta - 1)}{\delta V} \tag{56}$$

$$E_2 \equiv \frac{\sigma_*^2}{C^*}\frac{\partial C^*}{\partial \sigma_*^2} = -\frac{\sigma_*^2(\delta - 1)}{2V} \tag{57}$$

**Figure 2 normalized curves** plotted against $\delta > 0$ with $k \equiv \sigma_*^2/(2a_*)$:

$$e_1 \equiv \frac{V E_1}{a_*} = \frac{\delta - 1}{\delta}, \qquad e_2 \equiv -\frac{V E_2}{a_*} = k(\delta - 1)$$

Key intersections and sign regimes: $e_1 = e_2 = 0$ at $\delta = 1$ (log utility); $e_1 = e_2 = 1 - k$ at $\delta = 1/k$; for $1 < \delta < 1/k$ (assuming $k < 1$), $e_1 > e_2 > 0$; for $\delta > 1/k$, $e_2 > e_1 > 0$.

---

## 8. Section VIII — Extension to $m$ Assets (p. 255)

Let $m = n + 1$ assets consist of $n$ risky assets with mean vector $a = (a_1, \dots, a_n)'$, positive-definite covariance matrix $\Omega = [\sigma_{ij}]$, portfolio weight vector $w = (w_1, \dots, w_n)'$, and 1 risk-free asset with return $r$ ($\hat{r} = (r, \dots, r)'$, weight $w_m = 1 - \sum_{i=1}^n w_i$).

Matrix-form moments (Merton repeats equation numbers `(6)` and `(7)`):

$$E(t_0)[W(t) - W(t_0)] = \left[w'(a - \hat{r})W(t_0) + r W(t_0) - C(t_0)\right]h + O(h^2) \tag{6}$$

$$E(t_0)\left[(W(t) - W(t_0))^2\right] = w'\Omega w\, W^2(t_0)h + O(h^2) \tag{7}$$

Stationary $m$-asset HJB equation:

$$0 = \max_{\{C, w\}}\left\{U(C) - \rho J(W) + J'(W)[w'(a - \hat{r})W + r W - C] + \frac{1}{2}J''(W) w'\Omega w\, W^2\right\} \tag{58}$$

Closed-form infinite-horizon CRRA solution:

$$C_\infty^*(t) = \left\{\frac{\rho}{1 - \gamma} - \gamma\left[\frac{(a - \hat{r})'\Omega^{-1}(a - \hat{r})}{2(1 - \gamma)^2} + \frac{r}{1 - \gamma}\right]\right\}W(t) \tag{59}$$

$$w_\infty^*(t) = \frac{1}{1 - \gamma}\Omega^{-1}(a - \hat{r}) \tag{60}$$

---

## 9. Section IX — Constant Absolute Risk Aversion (p. 256)

Exponential utility with Pratt absolute risk aversion $\eta \equiv -U''(C)/U'(C) > 0$:

$$U(C) = -\frac{e^{-\eta C}}{\eta}$$

**System `(*'')`** (stationary HJB after substituting optimal controls $C^* = -\frac{1}{\eta}\log J'(W)$ and $w^* = -\frac{(a-r)J'(W)}{\sigma^2 W J''(W)}$):

$$(*'') \quad 0 = -\frac{J'(W)}{\eta} - \rho J(W) + r W J'(W) + \frac{J'(W)}{\eta}\log J'(W) - \frac{(a - r)^2}{2\sigma^2}\frac{[J'(W)]^2}{J''(W)}$$

Trial solution and constant matching:

$$\bar{J}(W) = -\frac{p}{q}e^{-qW} \tag{61}$$

$$q = \eta r \tag{62}$$

$$p = \exp\left(\frac{r - \rho - (a - r)^2/(2\sigma^2)}{r}\right) \tag{63}$$

Optimal consumption flow (affine in wealth) and portfolio weight (constant dollar allocation in the risky asset):

$$C^*(t) = r W(t) + \frac{\rho - r + (a - r)^2/(2\sigma^2)}{\eta r} \tag{64}$$

$$w^*(t) = \frac{a - r}{\eta r \sigma^2 W(t)} \implies w^*(t) W(t) = \frac{a - r}{\eta r \sigma^2} \tag{65}$$

Note that holding utility constant under CARA gives a zero intertemporal substitution effect, $\left(\partial C^*/\partial \theta\right)_{I_0} = 0$, for every parameter $\theta \ne r$.

---

## 10. Catalog of Printed Errata & Algebraic Notes (`E1`–`E9`)

| ID | Location | Printed in 1969 Paper | Corrected / Mathematical Note |
| --- | --- | --- | --- |
| `E1` | `(5)`, `(9)`, p. 248 | `e^{(a_i - \sigma_i^2/2(h + \Delta Y_i)}` and `e^{(a - \sigma^2/2(h + \Delta Y)}` | Misplaced parenthesis; should be `e^{(a_i - \sigma_i^2/2)h + \Delta Y_i}` and `e^{(a - \sigma^2/2)h + \Delta Y}` |
| `E2` | `(14)`, p. 249 | `\int_0^t e^{-\rho t} U[C(t)]\,dt` | Upper limit should be $T$: `\int_0^T e^{-\rho t} U[C(t)]\,dt` |
| `E3` | `(17)`, p. 249 | `e^{-\rho\bar{t}} U[C(\bar{t})]` and `\frac{\partial I}{\partial t}` without $h$ | Both first-order terms require the step factor $h$ before dividing by $h$ to obtain `(17')` |
| `E4` | `(19)`–`(21)`, pp. 249–250 | `(19)` drops $W$ from both terms; `(20)` omits $e^{-\rho t}$ (lowercase $c$); `(21)` prints $W(t)$ instead of $W^2(t)$ | Exact derivatives of $\phi$: `(19)` $(a-r)W I_W + \sigma^2 W^2 w I_{WW} = 0$, `(20)` $e^{-\rho t} U''(C) < 0$, `(21)` $W^2(t)\sigma^2 I_{WW} < 0$ |
| `E5` | `(*')` `(17'')`, p. 250 | `\left[\frac{(1-\gamma)}{\gamma}\frac{\partial I_t}{\partial W}\right]^{\gamma/(\gamma-1)} e^{-\rho t/(1-\gamma)}` | Prefactor sits outside the exponent: `\frac{1-\gamma}{\gamma}\left[\frac{\partial I_t}{\partial W}\right]^{\gamma/(\gamma-1)} e^{-\rho t/(1-\gamma)}` (matches Merton's own `(23)` and `(36)`) |
| `E6` | `(50)`, p. 254 | `\left(\frac{\partial C^*}{\partial a_*}\right)_{I_0} = -\frac{W_0}{V}` | LHS is a typo for `\left(\frac{\partial W_0}{\partial a_*}\right)_{I_0} = -\frac{W_0}{V}`, immediately used to derive `(51)` |
| `E7` | p. 247 & p. 256 | `Mirrless [5]` (p. 247); `Pratt's [17]` (p. 256) | Should read `Mirrlees [5]` and `Pratt's [7]` |
| `E8` | `(41)`, p. 252 | $\rho > \gamma\left[\frac{(a-r)^2(2-\gamma)}{2\sigma^2(1-\gamma)} + r\right]$ for $0 < \gamma < 1$ | **Analytical note:** Applying Itô's lemma to $E[e^{-\rho t}W(t)^\gamma]$ includes the convexity term $-\frac{1}{2}\gamma(1-\gamma)\sigma_*^2$, giving exact decay rate $-(1-\gamma)V^* - \gamma V^* = -V^*$, so `(39)` holds iff $V^* > 0$, i.e. $\rho > \gamma\left[\frac{(a-r)^2}{2\sigma^2(1-\gamma)} + r\right]$. Requiring $\rho > \gamma\mathring{W}/W = \gamma(a_* - V^*)$ without the Jensen term yields Merton's stricter `(2 - \gamma)` numerator in `(41)`. |
| `E9` | `(36)` p. 252; Sec. X p. 256; Ref. `[8]` p. 257 | `[J'(W)]^{-\gamma/1-\gamma}`; `I[X_2, \dots, X_m, W, t]`; `this REVIEW, L (Aug. 1969)` | Missing denominator parentheses for `-\gamma/(1-\gamma) = \gamma/(\gamma-1)`; minor index slip for `I[X_1, \dots, X_m, W, t]`; Samuelson (1969) appeared in Vol. 51 (`LI`), No. 3, immediately preceding Merton. |

---

## 11. Numerical Replication Target List

For subsequent verification in `scripts/merton_1969.py`:

- **Baseline parameter grid:** $a = 0.10$, $r = 0.04$, $\sigma = 0.20$, $\rho = 0.05$, $T = 20$, $W_0 = 100$, $\gamma \in \{-3, -1, 0, 0.5\}$ ($\delta \in \{4, 2, 1, 0.5\}$), $\epsilon \in \{0, 0.5/\nu, 1/\nu, 2/\nu\}$.
- **Finite-horizon ODE check:** Integrate Bernoulli ODE `(23)` backward from $b(T) = \epsilon^{1-\gamma}$ with RK4 and compare against closed form `(26)` — target max relative error $< 10^{-8}$.
- **HJB residual checks:** Plug closed-form value functions and controls into `(17')`, `(35)`, `(58)`, and `(*'')` — target max absolute residual $< 10^{-11}$.
- **Hicks–Slutsky adding-up:** Verify `(51) + (52) = W_0 \partial V/\partial a_*` and `(54) + (55) = W_0 \partial V/\partial(-\sigma_*^2)` (and finite-difference derivatives of `(46)`) — target error $< 10^{-10}$.
- **Multi-asset & CARA checks:** 3-risky-asset positive-definite $\Omega$ matrix verifying `(59)`–`(60)` (and reduction to `(42)`–`(43)` when $n = 1$); CARA $\eta = 0.02$ verifying `(61)`–`(65)` and zero wealth sensitivity of dollar risky demand $w^*(t)W(t)$.
- **Figure checks:** Figure 1 four regimes of $V(t)$ and hump-saving peak $\bar{t}$ from `(33)`; Figure 2 intersections of $e_1(\delta)$ and $e_2(\delta)$ at $\delta = 1$ and $\delta = 1/k$.
