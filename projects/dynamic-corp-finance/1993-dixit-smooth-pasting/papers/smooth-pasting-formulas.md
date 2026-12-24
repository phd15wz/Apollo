# The Art of Smooth Pasting — Essential Formulas (Dixit, 1993)

Structured mathematical reference and original formula summary aligned with the notation and equation numbering of Avinash Dixit, *The Art of Smooth Pasting* (Harwood Academic Publishers, 1993, *Fundamentals of Pure and Applied Economics*, Vol. 55).

---

## Chapter 1. Brownian Motion and Itô's Lemma

- **Arithmetic (absolute) Brownian motion (eq. 1.1):**

$$ dx = \mu \, dt + \sigma \, dw , \qquad \sigma > 0 . $$
(1.1)

- **Random-walk scaling limit (eqs. 1.4–1.5):** $\Delta h = \sigma \sqrt{\Delta t}$, $p = \frac{1}{2}\left[1 + \frac{\mu}{\sigma}\sqrt{\Delta t}\right]$, $q = 1 - p$.

- **Itô's Lemma (eqs. 1.6–1.7):** For $y = f(x)$ and $y = f(x, t)$:

$$ dy = \left[ f^{'}(x) \mu + \frac{1}{2} f^{''}(x) \sigma^{2} \right] dt + f^{'}(x) \sigma \, dw , $$
(1.6)

$$ dy = \left[ f_{x}(x, t) \mu + \frac{1}{2} f_{xx}(x, t) \sigma^{2} + f_{t}(x, t) \right] dt + f_{x}(x, t) \sigma \, dw . $$
(1.7)

- **Geometric Brownian motion (eq. 1.8):**

$$ dX / X = \nu \, dt + \sigma \, dw . $$
(1.8)

  Setting $x = \ln X$ gives $dx = \left(\nu - \frac{1}{2}\sigma^{2}\right) dt + \sigma \, dw$, so $\mu = \nu - \frac{1}{2}\sigma^{2}$.

- **Linear mean-reverting (Ornstein–Uhlenbeck) process (eq. 1.10):**

$$ dx = -\theta (x - \bar{x}) \, dt + \sigma \, dw , \qquad \theta > 0 . $$
(1.10)

---

## Chapter 2. Discounted Present Values and Fundamental Quadratics

Let $\rho > 0$ be the discount rate and $F(x) = \mathbb{E}\left[\int_{0}^{\infty} f(x_{t}) e^{-\rho t} dt \mid x_{0} = x\right]$ (eq. 2.1).

### 2.1 ABM Fundamental Quadratic and ODE

- **Fundamental quadratic of ABM (eq. 2.4):**

$$ \phi(\xi) \equiv \rho - \xi \mu - \frac{1}{2} \xi^{2} \sigma^{2} , $$
(2.4)

  with $\phi(\xi) = 0$ having one negative root $-\alpha < 0$ (so $\alpha > 0$) and one positive root $\beta > 0$ *(derived closed form, not printed as a display equation in Dixit 1993)*:

$$ -\alpha, \; \beta = \frac{-\mu \mp \sqrt{\mu^{2} + 2 \rho \sigma^{2}}}{\sigma^{2}} . $$

- **Discounted present values of $e^{\lambda x}$, $x$, and $x^{2}$ (eqs. 2.3, 2.5–2.6):** For $\lambda \in (-\alpha, \beta)$,

$$ \mathbb{E}_{x} \int_{0}^{\infty} e^{\lambda x_{t} - \rho t} dt = \frac{e^{\lambda x}}{\phi(\lambda)} , $$
(2.3)

$$ \mathbb{E}_{x} \int_{0}^{\infty} x_{t} e^{-\rho t} dt = \frac{\mu}{\rho^{2}} + \frac{x}{\rho} , \qquad \mathbb{E}_{x} \int_{0}^{\infty} x_{t}^{2} e^{-\rho t} dt = \left( \frac{\sigma^{2}}{\rho^{2}} + \frac{2 \mu^{2}}{\rho^{3}} \right) + \frac{2 \mu x}{\rho^{2}} + \frac{x^{2}}{\rho} . $$
(2.5–2.6)

- **Basic ODE and general homogeneous solution (eqs. 2.10–2.11):**

$$ \frac{1}{2} \sigma^{2} F^{''}(x) + \mu F^{'}(x) - \rho F(x) + f(x) = 0 , \qquad F_{h}(x) = A e^{-\alpha x} + B e^{\beta x} . $$
(2.10–2.11)

### 2.2 GBM Fundamental Quadratic and ODE

- **Fundamental quadratic of GBM (eq. 2.8):** Assuming $\rho > 0$ and $\rho > \nu$,

$$ \psi(\xi) \equiv \rho - \nu \xi - \frac{1}{2} \sigma^{2} \xi (\xi - 1) , $$
(2.8)

  with $\psi(\xi) = 0$ having one negative root $-\gamma < 0$ ($\gamma > 0$) and one root $\delta > 1$ *(derived closed form, not printed as a display equation in Dixit 1993)*:

$$ -\gamma, \; \delta = \left( \frac{1}{2} - \frac{\nu}{\sigma^{2}} \right) \mp \sqrt{ \left( \frac{1}{2} - \frac{\nu}{\sigma^{2}} \right)^{2} + \frac{2 \rho}{\sigma^{2}} } . $$

  Note that substituting $\nu = \mu + \frac{1}{2}\sigma^{2}$ gives $\psi(\xi) = \phi(\xi)$, so $\gamma = \alpha$ and $\delta = \beta$.

- **Power payoff and Euler ODE (eqs. 2.7, 2.16–2.17):** For $\lambda \in (-\gamma, \delta)$,

$$ \mathbb{E}_{X} \int_{0}^{\infty} X_{t}^{\lambda} e^{-\rho t} dt = \frac{X^{\lambda}}{\psi(\lambda)} , $$
(2.7)

$$ \frac{1}{2} \sigma^{2} X^{2} G^{''}(X) + \nu X G^{'}(X) - \rho G(X) + g(X) = 0 , \qquad G_{h}(X) = C X^{-\gamma} + D X^{\delta} . $$
(2.16–2.17)

---

## Chapter 3. Exogenous Barriers

Let $F_{0}(x)$ (or $G_{0}(X)$) be the unrestricted present value ignoring barriers. Then $F(x) = F_{0}(x) + A e^{-\alpha x} + B e^{\beta x}$ (eq. 3.1) and $G(X) = G_{0}(X) + C X^{-\gamma} + D X^{\delta}$ (eq. 3.2).

- **Stopping (absorbing barrier at $b$, terminal payoff $W(b)$) — Value Matching (eq. 3.4):**

$$ F(b) = W(b) . $$
(3.4)

- **Resetting (jump from $b$ to $c < b$ at cost $k$):** $F(b) = F(c) - k$.

- **Reflection (upper reflecting barrier $b$, eq. 3.5):**

$$ F^{'}(b) = 0 \quad (\text{costless}), \qquad F^{'}(b) + m = 0 \quad (\text{linear cost } m \text{ per unit}) . $$
(3.5)

- **Example — Price ceiling at $P = b$ (eqs. 3.6–3.8):** Flow profit $P - W$ under GBM (1.8) gives $G_{0}(P) = P / (\rho - \nu) - W / \rho$, and with upper reflecting barrier at $b$:

$$ G(P) = -\frac{P^{\delta} b^{1 - \delta}}{\delta (\rho - \nu)} + \frac{P}{\rho - \nu} - \frac{W}{\rho} . $$
(3.8)

- **Example — Exchange Rate Target Zone (Krugman, eq. 3.11):** For $s = x + \lambda \mathbb{E}[ds]/dt$ ($\rho = 1/\lambda$, $\mu = 0$, $\beta = \sqrt{2\rho}/\sigma$) with symmetric reflecting barriers at $\pm b$:

$$ S(x) = x - \frac{1}{\beta} \frac{e^{\beta x} - e^{-\beta x}}{e^{\beta b} + e^{-\beta b}} . $$
(3.11)

- **Transitional boundary & Temporary Suspension (McDonald–Siegel, eqs. 3.12–3.15):** For $g(P) = \max(P - W, 0)$, matching $G_{1}(P) = D_{1} P^{\delta}$ ($P < W$) and $G_{2}(P) = C_{2} P^{-\gamma} + P/(\rho - \nu) - W/\rho$ ($P > W$) via $G_{1}(W) = G_{2}(W)$ and $G_{1}^{'}(W) = G_{2}^{'}(W)$ yields:

$$ D_{1} = \frac{(\rho + \gamma \nu) W^{1 - \delta}}{\rho (\rho - \nu) (\gamma + \delta)} , \qquad C_{2} = \frac{(\rho - \delta \nu) W^{1 + \gamma}}{\rho (\rho - \nu) (\gamma + \delta)} . $$
(3.15)

---

## Chapter 4. Optimal Control and Regulation

### 4.1 Optimal Stopping and Smooth Pasting (eqs. 4.1–4.4)

Choosing the upper stopping threshold $b$ to maximize $F(x; b) = F_{0}(x) + B(b) e^{\beta x}$ gives $B^{'}(b) = 0$, which yields **smooth pasting**:

$$ F(b) = W(b) , \qquad F^{'}(b) = W^{'}(b) . $$
(4.2–4.3)

- **Irreversible investment (McDonald–Siegel, eq. 4.4):** Sunk cost $K$, cash flow $X$ following GBM (1.8), terminal payoff $W(X) = X/(\rho - \nu) - K$:

$$ b = \frac{\delta}{\delta - 1} (\rho - \nu) K . $$
(4.4)

  *(When the state variable is project asset value $V = X/(\rho - \nu)$ directly, the trigger reduces to $V^{*} = \frac{\delta}{\delta - 1} K$.)*

### 4.2 Impulse Control and Menu Costs (eqs. 4.7–4.13)

- **One-sided resetting ($b \to c$ at lump-sum cost $k$, eqs. 4.8–4.9):**

$$ F(b) = F(c) - k , \qquad F^{'}(b) = F^{'}(c) = 0 . $$
(4.8–4.9)

- **Two-sided resetting ($a < c < b$, eqs. 4.11–4.12):** $F(a) = F(c) - k$, $F(b) = F(c) - k$, and $F^{'}(a) = F^{'}(c) = F^{'}(b) = 0$.

- **Symmetric Menu Costs (eq. 4.13):** For $dx = \sigma \, dw$ ($\mu = 0$, $\alpha = \beta = \sqrt{2\rho}/\sigma$), flow cost $x^{2}$, and reset cost $k$ (resetting $\pm b \to 0$):

$$ -\frac{e^{\alpha b} + e^{-\alpha b} - 2}{e^{\alpha b} - e^{-\alpha b}} = \frac{\alpha (k - b^{2} / \rho)}{2 b / \rho} , \qquad b \approx (6 k \sigma^{2})^{1/4} \quad (\text{small } k) . $$
(4.13)

### 4.3 Barrier Control and Super-Contact (eqs. 4.14–4.18)

- **Linear adjustment cost $m$ per unit at upper reflecting barrier $b$ (eqs. 4.15–4.16):**

$$ F^{'}(b) = -m \quad (\text{value/slope condition}), \qquad F^{''}(b) = 0 \quad (\text{Super-Contact Condition}) . $$
(4.15–4.16)

- **Combined lump-sum ($K_{u}, K_{d}$) and linear ($m_{u}, m_{d}$) costs — $(a, c, d, b)$ policy (eqs. 4.17–4.18):**

$$ F(c) - F(a) = K_{u} + m_{u} (c - a) , \qquad F(d) - F(b) = K_{d} + m_{d} (b - d) , $$
(4.17)

$$ F^{'}(c) = F^{'}(a) = m_{u} , \qquad F^{'}(d) = F^{'}(b) = -m_{d} . $$
(4.18)

  As $K_{d} \to 0$, $d \to b$ and $F^{'}(d) = F^{'}(b) = -m_{d}$ collapses to the super-contact condition $F^{''}(b) = 0$.

- **Reflected-ABM Dividend Barrier *(extension, not printed in Dixit 1993 — corporate finance application of eqs. 4.15–4.16)*:** Cash $x$ follows ABM (1.1) with $\mu > 0$, liquidation $V(0) = 0$, costless dividend payout at upper reflecting barrier $\bar{x}$ ($V^{'}(\bar{x}) = 1$, $V^{''}(\bar{x}) = 0$):

$$ \bar{x} = \frac{2}{\alpha + \beta} \ln \left( \frac{\alpha}{\beta} \right) , \qquad V(x) = \frac{e^{\beta x} - e^{-\alpha x}}{\beta e^{\beta \bar{x}} + \alpha e^{-\alpha \bar{x}}} . $$

---

## Chapter 5. Mean-Reverting Menu-Cost Model (Ornstein–Uhlenbeck)

For $dx = -\lambda x \, dt + \sigma \, dw$ (eq. 5.1) with quadratic flow cost $x^{2}$ and lump-sum reset cost $k$ at $\pm h$:

$$ \frac{1}{2} \sigma^{2} C^{''}(x) - \lambda x C^{'}(x) - \rho C(x) + x^{2} = 0 . $$
(5.2)

Define $d_{n} = \frac{2 n \lambda + \rho}{\sigma^{2} (n + 1) (2 n + 1)}$ (eq. 5.3), $s_{0} = 1$, $s_{n+1} = d_{n} s_{n}$ (eq. 5.4). The symmetric solution is

$$ C(x) = \frac{\sigma^{2}}{\rho (2 \lambda + \rho)} + \frac{x^{2}}{2 \lambda + \rho} + c_{0} \sum_{n=0}^{\infty} s_{n} x^{2n} , $$
(5.5)

pinned down by value matching $C(h) = C(0) + k$ (eq. 5.6) and smooth pasting $C^{'}(h) = 0$ (eq. 5.7).

---

## Chapter 6. Optimal Paths: First-Passage Times, Stationary Distributions, and Kolmogorov Equations

For ABM (1.1) on $(a, b)$ starting at $x$:

- **Probability of hitting $a$ before $b$ (eqs. 6.4, 6.4'):**

$$ Q(x) = \frac{e^{-2 x \mu / \sigma^{2}} - e^{-2 b \mu / \sigma^{2}}}{e^{-2 a \mu / \sigma^{2}} - e^{-2 b \mu / \sigma^{2}}} \quad (\mu \ne 0) , \qquad Q(x) = \frac{b - x}{b - a} \quad (\mu = 0) . $$
(6.4, 6.4')

- **Expected time to hit either absorbing barrier $a$ or $b$ (eqs. 6.8, 6.8'):**

$$ T(x) = \frac{b - a}{\mu} \left[ \frac{e^{-2 a \mu / \sigma^{2}} - e^{-2 x \mu / \sigma^{2}}}{e^{-2 a \mu / \sigma^{2}} - e^{-2 b \mu / \sigma^{2}}} - \frac{x - a}{b - a} \right] \quad (\mu \ne 0) , \qquad T(x) = \frac{(b - x)(x - a)}{\sigma^{2}} \quad (\mu = 0) . $$
(6.8, 6.8')

- **Expected time to hit absorbing $a$ when $b$ is reflecting (eqs. 6.11, 6.11'):**

$$ T(x) = -\frac{x - a}{\mu} + \frac{\sigma^{2}}{2 \mu^{2}} \left[ e^{2 (b - a) \mu / \sigma^{2}} - e^{2 (b - x) \mu / \sigma^{2}} \right] \quad (\mu \ne 0) , \qquad T(x) = \frac{(x - a)(2 b - x - a)}{\sigma^{2}} \quad (\mu = 0) . $$
(6.11, 6.11')

- **Long-run stationary density between reflecting barriers $[a, b]$ (eqs. 6.17, 6.17'):**

$$ \Pi(x) = \frac{2 \mu}{\sigma^{2}} \frac{e^{2 x \mu / \sigma^{2}}}{e^{2 b \mu / \sigma^{2}} - e^{2 a \mu / \sigma^{2}}} \quad (\mu \ne 0) , \qquad \Pi(x) = \frac{1}{b - a} \quad (\mu = 0) . $$
(6.17, 6.17')

- **Long-run average reflection cost at lower barrier $a$ (unit cost $c_{l}$, eq. 6.19):**

$$ \bar{C}_{l} = \frac{c_{l} \mu}{e^{2 (b - a) \mu / \sigma^{2}} - 1} \quad (\mu \ne 0) , \qquad \bar{C}_{l} = \frac{c_{l} \sigma^{2}}{2 (b - a)} \quad (\mu = 0) . $$
(6.19)

- **Symmetric resetting ($\mu = 0$, barriers $\pm b \to 0$, reset cost $k$, eqs. 6.21–6.22):**

$$ \Pi(x) = \frac{b - |x|}{b^{2}} , \qquad \text{Average resetting cost} = \frac{k \sigma^{2}}{b^{2}} . $$
(6.21–6.22)

- **Kolmogorov Forward & Backward Equations (eqs. 6.23, 6.30):**

$$ \frac{1}{2} \sigma^{2} \Pi_{xx}(x_{1}, t_{1}) - \mu \Pi_{x}(x_{1}, t_{1}) = \Pi_{t}(x_{1}, t_{1}) , $$
(6.23)

$$ \frac{1}{2} \sigma^{2} \Pi_{xx}(x_{0}, t_{0}) + \mu \Pi_{x}(x_{0}, t_{0}) = -\Pi_{t}(x_{0}, t_{0}) . $$
(6.30)
