# Corporate Debt Value, Bond Covenants, and Optimal Capital Structure — Formula Reference

Structured mathematical reference aligned with the notation and equation numbering of Hayne E. Leland (1994), *The Journal of Finance*, Vol. 49, No. 4, pp. 1213–1252.

---

## 1. Time-Independent Valuation of Corporate Claims (Section I)

Unlevered firm asset value $V$ follows a continuous diffusion with constant volatility $\sigma > 0$:

$$ \frac{dV}{V} = \mu(V, t) \, dt + \sigma \, dz . $$
(1)

Let $r > 0$ be the constant default-free interest rate. Any time-independent claim $F(V)$ paying a continuous nonnegative cash flow $C$ satisfies the ordinary differential equation:

$$ \frac{1}{2} \sigma^{2} V^{2} F_{VV} + r V F_{V} - r F + C = 0 , $$
(2)

whose general solution is:

$$ F(V) = A_{0} + A_{1} V + A_{2} V^{-X}, \qquad X = \frac{2 r}{\sigma^{2}} , $$
(5)

with particular solution $A_{0} = C / r$ for a constant cash-flow stream. Define the discounted first-passage factor from $V$ to a constant bankruptcy trigger $V_{B} < V$:

$$ p_{B}(V; V_{B}) = \left( \frac{V}{V_{B}} \right)^{-X} . $$

### 1.1 Risky Perpetual Debt, Bankruptcy Costs, Tax Shields, Firm Value, and Equity

For perpetual debt promising continuous coupon $C$, proportional bankruptcy loss $\alpha \in [0, 1]$, and corporate tax rate $\tau \in [0, 1)$, matching boundary conditions as $V \to \infty$ and at $V = V_{B}$ yields:

$$ D(V; V_{B}) = \frac{C}{r} + \left[ (1 - \alpha) V_{B} - \frac{C}{r} \right] \left( \frac{V}{V_{B}} \right)^{-X} , $$
(7)

$$ BC(V; V_{B}) = \alpha V_{B} \left( \frac{V}{V_{B}} \right)^{-X} , $$
(9)

$$ TB(V; V_{B}) = \frac{\tau C}{r} \left[ 1 - \left( \frac{V}{V_{B}} \right)^{-X} \right] , $$
(11)

$$ v(V; V_{B}) = V + TB(V; V_{B}) - BC(V; V_{B}) = V + \frac{\tau C}{r} \left[ 1 - \left( \frac{V}{V_{B}} \right)^{-X} \right] - \alpha V_{B} \left( \frac{V}{V_{B}} \right)^{-X} , $$
(12)

$$ E(V; V_{B}) = v(V; V_{B}) - D(V; V_{B}) = V - (1 - \tau) \frac{C}{r} + \left[ (1 - \tau) \frac{C}{r} - V_{B} \right] \left( \frac{V}{V_{B}} \right)^{-X} . $$
(13)

The promised debt yield $R$ and credit spread $S$ are:

$$ R = \frac{C}{D(V; V_{B})}, \qquad S = R - r , $$

and instantaneous equity return volatility is:

$$ \sigma_{E}(V) = \sigma \frac{V}{E(V)} \frac{\partial E(V)}{\partial V} . $$

---

## 2. Unprotected Debt & Endogenous Bankruptcy (Sections II–III)

Without protective covenants, equityholders choose $V_{B}$ to maximize $E(V; V_{B})$ subject to limited liability ($E(V) \ge 0$ for all $V \ge V_{B}$). The **smooth-pasting** condition $\left. \partial E / \partial V \right|_{V = V_{B}} = 0$ pins down the endogenous default trigger:

$$ V_{B} = \frac{(1 - \tau) C}{r} \cdot \frac{X}{1 + X} = \frac{(1 - \tau) C}{r + 0.5 \sigma^{2}} . $$
(14)

Substituting (14) into (7), (12), and (13) defines the auxiliary constants (p. 1223):

$$ m = \frac{1}{1 + X} \left[ \frac{(1 - \tau) X}{r (1 + X)} \right]^{X}, \qquad h = \left[ 1 + X + \frac{\alpha (1 - \tau) X}{\tau} \right] m, \qquad k = \left[ 1 + X - (1 - \alpha)(1 - \tau) X \right] m . $$

In terms of $(m, h, k)$, total firm value and debt value simplify to:

$$ v(V) = V + \frac{\tau C}{r} \left[ 1 - h \left( \frac{C}{V} \right)^{X} \right] , \qquad D(V) = \frac{C}{r} \left[ 1 - k \left( \frac{C}{V} \right)^{X} \right] . $$

Maximizing $v(V_{0})$ over $C$ ($\partial v / \partial C = 0$) gives the closed-form optimal coupon, maximum debt capacity, optimal firm value, and optimal leverage ratio:

$$ C^{*}(V_{0}) = V_{0} \left[ (1 + X) h \right]^{-1 / X} , $$
(21)

$$ C_{\max}(V_{0}) = V_{0} \left[ (1 + X) k \right]^{-1 / X} , $$
(22)

$$ v^{*}(V_{0}) = V_{0} \left[ 1 + \frac{\tau}{r} \cdot \frac{X}{1 + X} \left[ (1 + X) h \right]^{-1 / X} \right] , $$
(23)

$$ D^{*}(V_{0}) = \frac{C^{*}}{r} \left[ 1 - \frac{k}{(1 + X) h} \right] , \qquad L^{*} = \frac{D^{*}(V_{0})}{v^{*}(V_{0})} . $$
(24)–(25)

---

## 3. Protected Debt & Positive Net-Worth Covenants (Sections IV–V)

Under a continuously monitored positive net-worth covenant (or rolled-over short-term debt), bankruptcy is triggered when asset value falls to the initial market value (par value) of debt, $V_{B} = D_{0}$. Setting $D(V_{0}; D_{0}) = D_{0}$ in (7) yields the implicit covenant equation:

$$ D_{0} = \frac{C}{r} + \left[ (1 - \alpha) D_{0} - \frac{C}{r} \right] \left( \frac{V_{0}}{D_{0}} \right)^{-X} . $$
(26)

When $\alpha = 0$, $D_{0} = \min(C / r, V_{0})$ is riskless and optimal protected capital structure solves in closed form:

$$ D_{0}^{*} = V_{0} \left( \frac{m}{h} \right)^{1 / X}, \qquad C^{*} = r D_{0}^{*} . $$
(27)–(29)

For $\alpha > 0$, $D_{0}(C)$ is obtained numerically from (26) and optimal coupon $C^{*}$ maximizes $v(V_{0}; D_{0}(C))$. Because $V_{B} = D_{0}$ is higher than the unprotected trigger (14), equity $E(V; D_{0})$ becomes **concave** in $V$ near the covenant boundary, eliminating the risk-shifting (asset substitution) incentive.

---

## 4. Extensions & Calibration Frictions (Section VI & Appendix A)

### 4.1 Loss of Tax Deductibility Below $V_{T}$ (Section VI.A & Appendix A)

When coupon payments are tax-deductible only for $V > V_{T}$ (and $V_{T} > V_{B}$), the tax shield is piecewise across $(V_{B}, V_{T}]$ and $(V_{T}, \infty)$:

$$ TB(V) = \begin{cases} a_{1} V + a_{2} V^{-X}, & V_{B} < V \le V_{T}, \\ (\tau C / r) + b_{2} V^{-X}, & V > V_{T}, \end{cases} $$
(44)–(45)

where value matching and smooth pasting at $V_{T}$ and $TB(V_{B}) = 0$ yield:

$$ a_{1} = \frac{\tau C}{r} \cdot \frac{X}{(1 + X) V_{T}}, \qquad a_{2} = -a_{1} V_{B}^{X + 1}, \qquad b_{2} = -a_{1} \left( V_{B}^{X + 1} + \frac{1}{X} V_{T}^{X + 1} \right) . $$
(49)–(51)

The endogenous smooth-pasting default trigger shifts upward to:

$$ V_{B} = \frac{C V_{T} X}{r V_{T} (1 + X) + \tau C X} . $$
(55)

### 4.2 Proportional Cash Payouts $d > 0$ (Section VI.B)

When the firm pays out a continuous proportional cash flow $d \cdot V$ (dividends or operating payouts), the risk-neutral drift becomes $(r - d)$ and the structural exponent generalizes from $2 r / \sigma^{2}$ to:

$$ X = \frac{(r - d - 0.5 \sigma^{2}) + \sqrt{(r - d - 0.5 \sigma^{2})^{2} + 2 r \sigma^{2}}}{\sigma^{2}} . $$
(34)

### 4.3 Deviations from Absolute Priority $b \in [0, 1)$ (Section VI.C)

If equityholders retain fraction $b$ of post-bankruptcy value $(1 - \alpha) V_{B}$ and debtholders recover $(1 - b)(1 - \alpha) V_{B}$, debt value and the endogenous default trigger become:

$$ D(V; V_{B}) = \frac{C}{r} + \left[ (1 - b)(1 - \alpha) V_{B} - \frac{C}{r} \right] \left( \frac{V}{V_{B}} \right)^{-X} , $$
(36)

$$ V_{B} = \frac{(1 - \tau) C}{r (1 - b + \alpha b)} \cdot \frac{X}{1 + X} . $$
(37)

---

## 5. Agency Conflicts & Debt Restructuring (Sections VII–VIII)

- **Asset substitution (Section VII, Table IV):** Under unprotected debt, $\partial E / \partial \sigma > 0$ because equity is a convex option on $V$ with endogenous $V_{B}(\sigma)$; under protected debt ($V_{B} = D_{0}$), $\partial E / \partial \sigma < 0$ near $V_{0}$, removing the incentive to increase asset risk.
- **Debt repurchase externality (Section VIII):** Buying back a marginal fraction of debt financed by new equity lowers $V_{B}$ and creates a capital gain for *remaining* bondholders; consequently, existing shareholders strictly lose on marginal open-market repurchases even when total firm value $v(V)$ rises, motivating discrete debt-for-equity exchanges or renegotiation.
