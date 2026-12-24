# PROPOSED ANALYSIS REPORT TEMPLATE (v1.0)

**Document type:** Analysis Report Template & Structured Output Specification
**Prepared by:** Kevin · Research Fellow (Grok)
**Prepared for:** Antigravity (tool upgrade of Apollo's analytical and reporting stack)
**Date:** 2026-12-20
**Version:** v1.0
**Target codebase:** `dcf-structural-bridge` (`bridge/scripts/dcf_engine.py`, `bridge/scripts/structural_bridge.py`), case-study runner (`orcl/scripts/orcl_case_study.py`), and supporting tools (`tools/edgar`, `tools/firm_profile`, `tools/fred_credit`, `tools/market_data`), all under `/workspace/dcf-bridge-review/r2/`.
**Scope:** Equity valuation and structural credit analysis reports for a single firm, covering a decision-level belief layer (Tier 1) and an analytical deep dive (Tier 2), plus one machine-readable payload (`AnalysisReportPayload v1.0`).
**Research-only:** Every report produced under this template is research analysis. It is not investment advice and not an order or trade instruction.

**Reference paths used in this document** (relative to `/workspace/dcf-bridge-review/r2/` unless absolute):

| Path | Role |
|---|---|
| `bridge/scripts/dcf_engine.py` | Unlevered DCF, KP14 two-factor rates, sensitivity grid, Monte Carlo |
| `bridge/scripts/structural_bridge.py` | APV & credit-spread bridge, generic stress scenarios |
| `bridge/scripts/test_dcf_bridge.py` | Bridge unit tests (4 tests) |
| `orcl/scripts/orcl_case_study.py` | End-to-end case runner with a consistent structural solver |
| `tools/firm_profile/schema.py`, `tools/firm_profile/assembler.py` | `FirmProfile` schema, provenance, staleness checks |
| `tools/market_data/analytics.py` | Equity price, realized volatility, MLE series |
| `tools/fred_credit/analytics.py` | Treasury curve, OAS benchmarks, credit regime |
| `tools/edgar/xbrl.py` | SEC XBRL financials |
| `/workspace/mu-credit-equity-2026/mu_results_updated_er2005.json` | Verified Micron (MU) Q1 FY27 ground truth used in Section 5 |
| `/workspace/mu-credit-equity-2026/run_mu_analysis.py` | Micron runner that produced the ground truth (shows the current per-firm pattern) |
| `/workspace/mu-credit-equity-2026/ericsson_reneby_2005_updated.py` | ER2005 estimator used by the Micron runner (`estimate_lt_ml`, `estimate_lt_vr`, `EstResult.hit_bound`, `sigma_bounds`) |

---

## Section 1 — First-Principle Analytical Paradigm

### 1.1 One firm-specific primitive variable

Every firm report is anchored on **one firm-specific first-principle primitive variable** $Z$: the single economic state that dominates the firm's long-run cash flows and default risk. Examples:

| Firm type | Primitive variable $Z$ | Regime anchors (upper / base / lower) |
|---|---|---|
| Cyclical semiconductor / memory producer | Memory-cycle regime | Supercycle / Normalized mid-cycle / Downcycle |
| Cloud infrastructure / hyperscaler supplier | Hyperscaler CapEx durability | Durable build-out / Normalized / CapEx air-pocket |
| Pharma / biotech | Patent & pipeline renewal | Pipeline renewal / Steady replacement / Patent-cliff erosion |

### 1.2 Observable evidence

Observed financial actuals, management guidance, balance-sheet commitments, and live equity and credit quotes are organized as **observable evidence** that market participants (equity investors, bondholders, banks, suppliers) use to form and update beliefs over $Z$. The report never treats a quote as an explanation by itself. It asks: *which belief over $Z$ makes the observed prices consistent with the model?*

### 1.3 Beliefs and valuation

Beliefs are expressed as probabilities over three regimes of $Z$:

$$p = (p_{\text{upper}}, p_{\text{base}}, p_{\text{lower}}), \qquad p_{\text{upper}} + p_{\text{base}} + p_{\text{lower}} = 1, \qquad p_k \ge 0$$

Each regime $k$ has a model equity value per share $V_k$ and a model credit spread $S_k$, both produced by the same DCF + structural stack. The market's implied belief is recovered by inverting the price-weighted mixture (Section 2.3). The credit side is then checked for consistency: does the live bond spread agree with the belief implied by the equity price, or is there a gap that points to obligations, liquidity, or cyclical risk the baseline model leaves out (Section 2.4)?

### 1.4 Falsifiability

The report closes its decision layer with dated, numeric signposts (Section 2.5) that say in advance which future observations would move beliefs toward the upper regime and which toward the lower regime.

---

## Section 2 — Standardized Two-Tier Report Architecture

Every report has exactly two tiers, in this order.

```text
TIER 1 — Executive Decision & Belief Layer
  2.1 Metadata & Freshness Block
  2.2 Market Puzzle & 4 Core KPIs
  2.3 Belief-Space Valuation & Implied Probability Layer
  2.4 Credit Pricing Gap Decomposition
  2.5 Falsifiable Belief-Shift Signposts
TIER 2 — Analytical Deep Dive
  2.6 Active Analytical Lenses Table
  2.7 Explicit 5-Year Operating & Cash Flow Trajectories
  2.8 View A vs. View B Comparison & Terminal Sensitivity Grid
  2.9 Re-Solved Stress Scenarios Matrix
  2.10 Standardized Theoretical Limitations Block
```

### 2.1 Metadata & Freshness Block

| Field | Requirement |
|---|---|
| `ticker`, `entity_name`, `cik` | From `FirmProfile.ticker`, `FirmProfile.entity_name`, `FirmProfile.cik` |
| `as_of` | ISO-8601 timestamp **with timezone offset** (e.g. `2026-12-17T16:00:00-05:00`); label the market session (close / after-hours) |
| `fiscal_period` | Latest reported fiscal period (e.g. `Q1 FY27`) and period end date |
| `next_catalyst` | Next dated event that can shift beliefs (earnings date, guidance release, bond maturity, rating action), with date and source |
| `sources[]` | Official sources with grade: SEC filings (Grade A), FRED (Grade A), market quotes (Grade B); reuse `Provenance` and `FirmProfile.overall_grade` (weakest-link rule in `weakest_grade()`) |
| `staleness_warnings[]` | Pass through `FirmProfile.staleness_warnings` from `check_staleness()` |
| `scope` | Fixed text: research-only valuation and credit analysis; not investment advice |

### 2.2 Market Puzzle & 4 Core KPIs

**Market puzzle (1–3 sentences):** state the tension between the firm's reported results and how equity and credit markets price it. For Micron: record results and guidance versus an equity price between the mid-cycle and supercycle anchors, and BBB+/Baa1 bonds trading at 126.5–137.8 bps despite +$114.39B net cash.

**Exactly four core KPIs:**

| KPI | Definition | Unit |
|---|---|---|
| K1 Live price & market cap | `close_price_ps`; `market_cap_b = close_price_ps × shares_basic_b`; optional `after_hours_price_ps` | $/sh, $B |
| K2 Market-implied primitive belief | 2-regime `p_implied_upper_pct` at the close (Section 2.3.2) | % |
| K3 Model equity value range across regimes | `[V_lower_ps, V_base_ps, V_upper_ps]` | $/sh (diluted) |
| K4 Live credit spread vs. baseline model spread | Primary live bond spread and `baseline_model_spread_bps`; `gap_bps = live − model` | bps |

### 2.3 Belief-Space Valuation & Implied Probability Layer

#### 2.3.1 Three regime anchors

| Anchor | Belief label | Equity value | Model credit spread |
|---|---|---|---|
| `upper` | Bull | `V_upper_ps` | `S_upper_bps` |
| `base` | Normalized | `V_base_ps` | `S_base_bps` |
| `lower` | Stress | `V_lower_ps` | `S_lower_bps` |

- Equity anchor: LT96-commitment equity per **diluted** share, `ps_lt_diluted`.
- Spread anchor: baseline model spread `total_model_spread_bps = LT96 + CK09 + Macro`.
- Ordering requirement: `V_lower_ps < V_base_ps < V_upper_ps`.

#### 2.3.2 Two-regime linear belief curve

Set $p_{\text{lower}} = 0$ and $p_{\text{base}} = 1 - p_{\text{upper}}$. The belief-weighted value is linear:

$$V(p_{\text{upper}}) = (1 - p_{\text{upper}})\, V_{\text{base}} + p_{\text{upper}}\, V_{\text{upper}}$$

Exact market-implied probability at market price $P_{\text{mkt}}$:

$$p_{\text{implied}} = \frac{P_{\text{mkt}} - V_{\text{base}}}{V_{\text{upper}} - V_{\text{base}}}$$

Report $p_{\text{implied}}$ at the close and, if available, after-hours. If $p_{\text{implied}} \notin [0, 1]$, keep the raw value and raise `P_IMPLIED_OUTSIDE_TWO_REGIME_RANGE` (the price lies outside the base–upper span and needs the three-regime map).

#### 2.3.3 Three-regime probability simplex

Grid: $p_{\text{upper}} \in \{0, 10, \dots, 100\}\%$, $p_{\text{lower}} \in \{0, 10, \dots, 100\}\%$. A cell is **feasible** only if $p_{\text{upper}} + p_{\text{lower}} \le 100\%$; otherwise it is infeasible (`null`).

Cell value (equity):

$$V(p_{\text{upper}}, p_{\text{lower}}) = p_{\text{upper}} V_{\text{upper}} + (1 - p_{\text{upper}} - p_{\text{lower}}) V_{\text{base}} + p_{\text{lower}} V_{\text{lower}}$$

Cell value (credit spread), same weights:

$$S(p_{\text{upper}}, p_{\text{lower}}) = p_{\text{upper}} S_{\text{upper}} + (1 - p_{\text{upper}} - p_{\text{lower}}) S_{\text{base}} + p_{\text{lower}} S_{\text{lower}}$$

**Market-price iso-line.** Setting $V = P_{\text{mkt}}$ gives a straight line:

$$p_{\text{upper}} = p_{\text{implied}} + \text{slope} \cdot p_{\text{lower}}, \qquad \text{slope} = \frac{d\,p_{\text{upper}}}{d\,p_{\text{lower}}} = \frac{V_{\text{base}} - V_{\text{lower}}}{V_{\text{upper}} - V_{\text{base}}}$$

**Clipping rule.** The iso-line is drawn only inside the simplex. It starts at $p_{\text{lower}} = 0$ (where $p_{\text{upper}} = p_{\text{implied}}$) and ends where it meets the boundary $p_{\text{upper}} + p_{\text{lower}} = 100\%$ ($p_{\text{base}} = 0$):

$$p_{\text{upper}}^{\text{edge}} = \frac{P_{\text{mkt}} - V_{\text{lower}}}{V_{\text{upper}} - V_{\text{lower}}}, \qquad p_{\text{lower}}^{\text{edge}} = 1 - p_{\text{upper}}^{\text{edge}}$$

If a renderer places the $n = 11$ grid values at cell centers, the coordinate of grid index $i \in \{0, \dots, 10\}$ must be the center of cell $i$, not a fraction of the full grid width, so that ticks, the iso-line, and the current-mix marker line up with the cells.

#### 2.3.4 Break-even belief mixes and scenario strip

**Break-even belief mixes table.** For each $p_{\text{lower}} \in \{0, 10, 20, 30, 40\}\%$ (stop before the iso-line leaves the simplex), list the $p_{\text{upper}}$ that reproduces $P_{\text{mkt}}$:

$$p_{\text{upper}}^{\text{BE}}(p_{\text{lower}}) = p_{\text{implied}} + \text{slope} \cdot p_{\text{lower}}, \qquad p_{\text{base}}^{\text{BE}} = 1 - p_{\text{upper}}^{\text{BE}} - p_{\text{lower}}$$

Reading: each extra 10% of lower-regime probability must be offset by about `10 × slope` percentage points of upper-regime probability to keep the same price.

**Scenario valuation strip.** One row per model outcome, **sorted strictly ascending by `equity_ps_diluted`**:

1. Lower-regime anchor (Stress).
2. Each re-solved stress scenario (Section 2.9), excluding the Broad Quasi-Debt counterfactual unless it is labeled as such.
3. Monte Carlo base P10 / P50 / P90, mapped to equity with the **identical** cash, LT96 debt value, tax shield, bankruptcy cost, and diluted share count as the base anchor:

$$E_{\text{MC},q} = \text{EV}_{\text{MC},q} + \text{TB}_{\text{base}} - \text{BC}_{\text{base}} + \text{Cash} - D_{\text{LT,base}}, \qquad \text{ps}_{\text{MC},q} = \frac{E_{\text{MC},q}}{\text{shares\_diluted}}$$

4. Base anchor (Normalized).
5. Upper anchor (Bull).
6. Market reference rows (close, after-hours), marked `kind = "market"`, not sorted into the model rows' identity but placed by value.

### 2.4 Credit Pricing Gap Decomposition

**Ranked spread ladder**, sorted **strictly descending** by `spread_bps`. Each row has `label`, `spread_bps`, `category` (`live_bond` | `benchmark` | `model` | `stress` | `counterfactual`), `source`, `as_of`.

Required rows:

| Category | Rows |
|---|---|
| `live_bond` | Each observed firm bond spread (e.g. primary maturity spread, G-spread, Z-spread) |
| `benchmark` | FRED IG OAS, BBB OAS, HY OAS |
| `model` | Baseline model spread (LT96 + CK09 + Macro) at View A ($V_0^{\text{MLE}}$) and at View B base; dilution-adjusted DH21 spread |
| `stress` | Baseline model spread in each lower-regime / stress scenario |
| `counterfactual` | Broad Quasi-Debt Obligations spread |

**Gap metrics:**

$$\text{gap}_{\text{live vs base}} = S_{\text{live, primary}} - S_{\text{base}}, \qquad \text{gap}_{\text{live vs DH21}} = S_{\text{live, primary}} - S_{\text{DH21, base}}$$

The narrative lists the candidate mechanisms that could close the gap (no-commitment dilution, lower-regime pricing, quasi-debt obligations, bond liquidity) and points to the ladder rows that quantify each.

### 2.5 Falsifiable Belief-Shift Signposts

3–4 signposts. Each signpost is an object:

```json
{
  "id": "SP1",
  "category": "earnings_margin_durability | demand_prepayment_durability | capital_allocation_liquidity_guardrail",
  "metric": "string — observable metric name",
  "observation_date": "YYYY-MM-DD or dated event label",
  "source": "official source for the metric and its baseline",
  "baseline": { "value": 0.0, "unit": "string" },
  "upper_trigger": { "operator": ">=", "value": 0.0, "unit": "string", "belief_shift": "toward_upper" },
  "lower_trigger": { "operator": "<",  "value": 0.0, "unit": "string", "belief_shift": "toward_lower" }
}
```

Rules:
- Every trigger is numeric, dated, and tied to an official source or a stated model output.
- Cover at least: (a) earnings/margin durability, (b) demand/prepayment durability, (c) capital allocation/liquidity guardrails.
- Thresholds must be set before the observation date; record `set_on`.

Illustrative Micron anchors available from official filings (the analyst sets the actual triggers): Q2 FY27 revenue guidance `$68.0 billion ± $1.5 billion` and gross margin `Approximately 87%` (Form 8-K Ex. 99.1, Dec 17, 2026); noncurrent customer contract liabilities `$26.551B`; `$36.00 billion` increase in repurchase authorization.

### 2.6 Active Analytical Lenses Table

One row per lens: plain-English economic mechanism + the dynamic corporate finance citation.

| Lens | Economic mechanism (plain English) | Citation |
|---|---|---|
| Growth options & investment | Firm value splits into assets in place and growth options; investment-specific technology shocks price growth options differently | Kogan & Papanikolaou (2014) KP14; Berk, Green & Naik (1999) BGN99 |
| Market-implied asset value | Back out firm asset value and asset volatility from the equity price path | Ericsson & Reneby (2005) ER05 |
| Structural credit spreads | Diffusion default risk, downward jumps, macro / fallen-angel regime | Leland & Toft (1996) LT96; Chen & Kou (2009) CK09; Chen (2010) Chen10 |
| No-commitment leverage | Firms that cannot commit to future leverage issue debt that dilutes existing creditors | DeMarzo & He (2021) DH21 |
| Liquidity & financing frictions | Cash has precautionary value; external finance is costly | Bolton, Chen & Wang (2011) BCW11 |

### 2.7 Explicit 5-Year Operating & Cash Flow Trajectories

For the **base** and **upper** regimes, one row per forecast year:

| Column | Field | Unit |
|---|---|---|
| Year | `year` (1..5) with fiscal label | — |
| Revenue | `rev_b` | $B |
| EBIT | `ebit_b` | $B |
| NOPAT | `nopat_b` | $B |
| CapEx | `capex_b` | $B |
| FCFF | `fcff_b` | $B |
| PV of FCFF | `pv_fcff_b` | $B |

Summary per regime: `pv_explicit_b`, `pv_terminal_b`, `ev_unlevered_b`, `tv_pct_of_ev`, `ev_aip_leg_b`, `pvgo_ist_leg_b`, `r_term`.

Identities (must hold within rounding tolerance):

$$\text{EV} = \text{PV}_{\text{explicit}} + \text{PV}_{\text{terminal}}, \qquad \text{PV}_{\text{explicit}} = \sum_{t=1}^{5} \text{PV}(\text{FCFF}_t)$$

$$\text{EV} = \text{EV}_{\text{AiP}} + \text{PVGO}_{\text{IST}}, \qquad \text{TV share} = \frac{\text{PV}_{\text{terminal}}}{\text{EV}}$$

Terminal value uses the value-driver formula implemented in `run_dcf()` (NOPAT-based reinvestment $g_\infty / \text{ROIC}_\infty$, discounted at `terminal_discount_rate`).

### 2.8 View A vs. View B Comparison & Terminal Sensitivity Grid

**Comparison table** columns: `View A: Market-Implied` (at $V_0^{\text{MLE}}$), `View B: Base`, `View B: Upper`, `Live Market`. Rows: unlevered firm value, PV explicit, PV terminal and TV share, equity value (LT96 commitment), equity per diluted share, $\sigma_V$, default barrier $V_B$, LT96 + CK09 + Macro spread, DH21 spread, ER2005 MLE bond spread.

**Share-count convention (explicit):**

| Quantity | Share count | Rule |
|---|---|---|
| Market cap | **Basic** shares `shares_basic_b` | `market_cap_b = close_price_ps × shares_basic_b` |
| DCF / model equity per share | **Diluted** shares `shares_diluted_b` | `equity_ps_diluted = equity_b / shares_diluted_b` |

Label the per-share row `"Equity per Share (diluted for DCF)"` and state both share counts in the table note, so a reader does not divide market cap by diluted shares and see an apparent mismatch.

**Terminal sensitivity grid** (`ROIC_inf × g_inf`) for the base regime: each cell reports `ev_b`, `eq_b`, `ps`. `sensitivity_grid()` returns unlevered EV only; the payload builder must convert each EV cell to equity and per diluted share with the same bridge used for the base anchor.

### 2.9 Re-Solved Stress Scenarios Matrix

Each scenario applies a **primitive shock** (firm value / DCF inputs, $\sigma_V$, risk-free rate, debt basis, macro regime) and **re-solves** from primitives: endogenous default barrier $V_B$, tax shields, bankruptcy costs, equity value, LT96 diffusion spread, CK09 jump wedge, DH21 dilution-adjusted spread, macro add-on, and total model spread. Use the consistent solver pattern of `_solve_structural_at_V()` in `orcl/scripts/orcl_case_study.py` (also used by `run_mu_analysis.py`).

Columns: `scenario`, `primitive_shock`, `ev_b`, `sigma_v`, `debt_b`, `vb_lt_b`, `eq_lt_b`, `ps_lt_diluted`, `eq_dh_b`, `ps_dh_diluted`, `lt_spread_bps`, `ck_jump_bps`, `lt_plus_ck_bps`, `dh_spread_bps`, `macro_bps`, `total_model_spread_bps`.

Required scenario families: base; upper regime; lower regime (cyclical reset); firm-specific operating shock; macro shock (rates / volatility); demand shock; **Broad Quasi-Debt Obligations counterfactual** (debt basis = on-balance-sheet debt + quasi-debt obligations, all other primitives at base).

### 2.10 Standardized Theoretical Limitations Block

A fixed checklist; each item states the simplification, why it matters for this firm, and the citation. The firm-specific text is filled per report.

| # | Limitation | Citation |
|---|---|---|
| L1 | Cyclical mean reversion: constant-drift asset process and a single terminal margin can embed peak- or trough-cycle bias | Chen (2010); Berk, Green & Naik (1999) |
| L2 | Cash fungibility & liquidity spreads: cash added statically outside firm value ignores precautionary liquidity value, pre-maturity deployment, and bond liquidity premia | Bolton, Chen & Wang (2011); DeMarzo & He (2021) |
| L3 | Irreversible CapEx & time-to-build: CapEx treated as exogenous omits construction lags, sunk costs, and deferral options | Bazdresch, Kahn & Whited (2018); Kogan & Papanikolaou (2014) |
| L4 | State-dependent asset volatility / operating leverage: constant $\sigma_V$ understates downside risk when fixed costs are high | Chen & Kou (2009); Chen (2010) |
| L5 | Quasi-debt obligations: deposits, purchase commitments, and conditional incentives sit between debt and operating liabilities | Balance-sheet obligations (firm filings) |

---

## Section 3 — Machine-Readable Output Schema (`AnalysisReportPayload v1.0`)

### 3.1 Units and conventions

| Suffix | Unit | Rounding in payload |
|---|---|---|
| `_b` | USD billions | 2 decimals (3 for structural sub-components) |
| `_ps` | USD per share | 2 decimals |
| `_pct` | Percent (0–100 scale, e.g. `30.2`) | 1 decimal for display; full precision kept internally |
| `_bps` | Basis points | 1–2 decimals |
| `_years` | Years | 2 decimals |
| `sigma_v` | Decimal volatility (e.g. `0.876`) | 4 decimals |

Internal computation uses unrounded values; rounding happens only at payload serialization. Dates are ISO-8601; timestamps carry a timezone offset.

### 3.2 Schema (TypeScript-style)

```ts
type RegimeKey = "upper" | "base" | "lower";

interface AnalysisReportPayload {
  schema_version: "1.0";
  metadata: MetadataBlock;                 // 2.1
  primitive: PrimitiveVariable;            // Section 1
  executive: ExecutiveLayer;               // Tier 1
  deep_dive: DeepDiveLayer;                // Tier 2
  audit: AuditBlock;
}

interface MetadataBlock {
  ticker: string;
  entity_name: string;
  cik: string | null;
  as_of: string;                           // ISO-8601 with timezone offset
  price_session: "close" | "after_hours" | "intraday";
  fiscal_period: string;
  next_catalyst: { label: string; date: string; source: string } | null;
  sources: { name: string; url?: string; grade: "A" | "B" | "C"; as_of?: string }[];
  overall_grade: "A" | "B" | "C";
  staleness_warnings: string[];
  scope: "research_only";
}

interface PrimitiveVariable {
  name: string;                            // e.g. "memory_cycle_regime"
  description: string;
  regime_labels: { upper: string; base: string; lower: string };
  observable_evidence: { item: string; value: number | string; unit?: string; source: string; as_of: string }[];
}

interface RegimeAnchor {
  key: RegimeKey;
  label: string;
  ev_unlevered_b: number;
  equity_b: number;
  equity_ps_diluted: number;
  model_spread_bps: number;                // LT96 + CK09 + Macro
  dh21_spread_bps: number;
}

interface ExecutiveLayer {
  market_puzzle: string;
  kpis: {
    live_price: { close_price_ps: number; after_hours_price_ps?: number; market_cap_b: number; shares_basic_b: number };
    implied_belief: { p_implied_upper_pct_close: number; p_implied_upper_pct_after_hours?: number };
    model_equity_range_ps: { lower: number; base: number; upper: number };
    credit_gap: { live_primary_spread_bps: number; baseline_model_spread_bps: number; gap_bps: number };
  };
  belief_space: BeliefSpace;
  credit_ladder: CreditLadder;
  signposts: Signpost[];                   // 3..4 items
}

interface BeliefSpace {
  anchors: { upper: RegimeAnchor; base: RegimeAnchor; lower: RegimeAnchor };
  shares_diluted_b: number;
  two_regime: {
    p_lower_pct: 0;
    p_implied_upper_pct_close: number;
    p_implied_upper_pct_after_hours?: number;
  };
  simplex: {
    grid_step_pct: 10;
    p_upper_axis_pct: number[];            // [0,10,...,100]
    p_lower_axis_pct: number[];            // [0,10,...,100]
    equity_ps_grid: (number | null)[][];   // [p_lower_index][p_upper_index]; null if infeasible
    spread_bps_grid: (number | null)[][];
    iso_lines: IsoLine[];
    slope_dp_upper_dp_lower: number;
  };
  breakeven_mixes: { price_label: string; price_ps: number; rows: { p_lower_pct: number; p_upper_pct: number; p_base_pct: number }[] }[];
  scenario_strip: { label: string; equity_ps_diluted: number; kind: "model" | "market" | "mc_range"; range_low_ps?: number; range_high_ps?: number; range_mid_ps?: number }[];
}

interface IsoLine {
  price_label: string;                     // "close" | "after_hours"
  price_ps: number;
  start: { p_upper_pct: number; p_lower_pct: 0 };
  end: { p_upper_pct: number; p_lower_pct: number };   // on p_upper + p_lower = 100
  clipped_at_simplex_boundary: true;
}

interface CreditLadder {
  rows: { label: string; spread_bps: number; category: "live_bond" | "benchmark" | "model" | "stress" | "counterfactual"; source: string; as_of: string }[];
  sorted: "descending_bps";
  gaps_bps: { live_vs_baseline_model: number; live_vs_dh21: number };
}

interface Signpost {
  id: string;
  category: "earnings_margin_durability" | "demand_prepayment_durability" | "capital_allocation_liquidity_guardrail";
  metric: string;
  observation_date: string;
  set_on: string;
  source: string;
  baseline: { value: number; unit: string };
  upper_trigger: { operator: ">=" | ">" | "<=" | "<"; value: number; unit: string; belief_shift: "toward_upper" };
  lower_trigger: { operator: ">=" | ">" | "<=" | "<"; value: number; unit: string; belief_shift: "toward_lower" };
}

interface DeepDiveLayer {
  lenses: { lens: string; mechanism: string; citations: string[] }[];
  trajectories: { base: Trajectory; upper: Trajectory };
  comparison: {
    rows: { metric: string; unit: string; view_a: number | null; view_b_base: number | null; view_b_upper: number | null; live_market: number | null }[];
    share_counts: { shares_basic_b: number; shares_diluted_b: number; market_cap_basis: "basic"; dcf_per_share_basis: "diluted" };
  };
  sensitivity_grid: { regime: "base"; r_term_pct: number; roic_inf_values: number[]; g_inf_values: number[]; cells: { roic_inf: number; g_inf: number; ev_b: number; eq_b: number; ps_diluted: number }[] };
  stress_matrix: StressRow[];
  limitations: { id: "L1" | "L2" | "L3" | "L4" | "L5"; title: string; firm_detail: string; citations: string[] }[];
}

interface Trajectory {
  regime: "base" | "upper";
  years: { year: number; fiscal_label: string; rev_b: number; ebit_b: number; nopat_b: number; capex_b: number; fcff_b: number; pv_fcff_b: number }[];
  pv_explicit_b: number;
  pv_terminal_b: number;
  ev_unlevered_b: number;
  tv_pct_of_ev: number;
  ev_aip_leg_b: number | null;
  pvgo_ist_leg_b: number | null;
  r_term_pct: number;
}

interface StressRow {
  scenario: string;
  primitive_shock: string;
  ev_b: number;
  sigma_v: number;
  debt_b: number;
  vb_lt_b: number;
  eq_lt_b: number;
  ps_lt_diluted: number;
  eq_dh_b: number;
  ps_dh_diluted: number;
  lt_spread_bps: number;
  ck_jump_bps: number;
  lt_plus_ck_bps: number;
  dh_spread_bps: number;
  macro_bps: number;
  total_model_spread_bps: number;
  is_counterfactual: boolean;
}

interface AuditBlock {
  view_a_mle: {
    v0_mle_b: number;
    sigma_v_mle: number;
    sigma_v_vr: number;
    sigma_bounds: [number, number];        // configurable; pass explicitly
    hit_bound: boolean;                    // true => View A flagged, report cannot be released as final
    mle_window_days: number;
  };
  bridge_audit_flags: string[];
  dcf_audit_flags: string[];
  validation: { passed: boolean; checks: { id: string; passed: boolean; detail?: string }[] };
}
```

### 3.3 Validation invariants

| ID | Invariant | Tolerance |
|---|---|---|
| V1 | `market_cap_b == close_price_ps × shares_basic_b` | 0.01 $B |
| V2 | For each anchor: `equity_ps_diluted == equity_b / shares_diluted_b` | 0.01 $/sh |
| V3 | `V_lower_ps < V_base_ps < V_upper_ps` | strict |
| V4 | `p_implied == (P_mkt − V_base) / (V_upper − V_base)` | 1e−6 |
| V5 | Simplex: every feasible cell has `p_upper + p_lower + p_base == 100`; infeasible cells are `null` | 1e−9 |
| V6 | Iso-line endpoint satisfies `p_upper + p_lower == 100` and `p_upper == (P_mkt − V_lower) / (V_upper − V_lower)` | 1e−6 |
| V7 | `slope == (V_base − V_lower) / (V_upper − V_base)` | 1e−9 |
| V8 | Break-even rows satisfy `p_upper + p_base + p_lower == 100` and reproduce `P_mkt` | 0.01 $/sh |
| V9 | `scenario_strip` model rows strictly ascending by `equity_ps_diluted` | strict |
| V10 | `credit_ladder.rows` strictly descending by `spread_bps` | strict |
| V11 | Trajectory: `ev_unlevered_b ≈ pv_explicit_b + pv_terminal_b`; `pv_explicit_b ≈ Σ pv_fcff_b`; `ev_unlevered_b ≈ ev_aip_leg_b + pvgo_ist_leg_b` when legs exist | 0.05 $B |
| V12 | Stress rows: `lt_plus_ck_bps ≈ lt_spread_bps + ck_jump_bps`; `total_model_spread_bps ≈ lt_plus_ck_bps + macro_bps`; `ck_jump_bps >= 0` | 0.05 bps |
| V13 | `audit.view_a_mle.hit_bound == false`; otherwise validation fails and `MLE_SIGMA_AT_BOUND` is raised | boolean |
| V14 | `limitations` contains all of L1–L5; `signposts` has 3–4 items and covers the three required categories | structural |
| V15 | `metadata.as_of` includes a timezone offset; `scope == "research_only"` | structural |

---

## Section 4 — Concrete Tool Upgrade Plan for Antigravity

### 4.1 What the current tools already produce

| Module / function (inspected) | Already produced cleanly | Gap for this template |
|---|---|---|
| `tools/firm_profile/assembler.py` — `assemble_firm_profile()`, `check_staleness()` | Unified `FirmProfile` with provenance grades, weakest-link `overall_grade`, staleness warnings, weighted coupon and maturity, `effective_debt_plus_leases()` | No timezone on `as_of`; no diluted vs. basic share distinction (one `shares_outstanding`); no `next_catalyst` |
| `tools/market_data/analytics.py` — `equity_series_for_mle()` | Latest close, 63d/252d realized vol, MLE equity series | No after-hours price; no live bond quotes |
| `tools/fred_credit/analytics.py` — `build_treasury_curve()`, `interpolate_yield()`, `summarize_credit_regime()` | Treasury curve, IG/BBB/HY OAS, fallen-angel jump, regime flag | No firm-level bond spread ingestion |
| `tools/edgar/xbrl.py` — `extract_financials()`, `latest_snapshot()`, `compute_derived_summary()` | Grade A financials from SEC XBRL | Quasi-debt items (contract liabilities, purchase obligations) come from manual overrides |
| `bridge/scripts/dcf_engine.py` — `run_dcf()`, `sensitivity_grid()`, `monte_carlo_ev()`, `verify_constant_leverage_equivalence()` | Year schedule with revenue, EBIT, NOPAT, CapEx, FCFF, PV; PV explicit/terminal; TV share; AiP / PVGO legs; audit flags; EV sensitivity grid; MC P10/P50/P90 of EV | Sensitivity grid and MC are EV only, not equity $/sh; no per-regime trajectory export |
| `bridge/scripts/structural_bridge.py` — `run_structural_bridge()`, `run_stress_scenarios()` | Clean APV equity, spread attribution dict, audit flags; generic stress set (`fallen_angel_downgrade`, `ist_capex_slowdown`, `severe_credit_squeeze`) | `run_stress_scenarios()` scales friction inputs by fixed multipliers instead of re-solving structural models; per-share value uses one share count |
| `orcl/scripts/orcl_case_study.py` — `_solve_structural_at_V()`, `run_orcl_analysis()` | Consistent LT96 / CK09 / DH21 solve at a given $V$; View A and View B; primitive-shock stress scenarios | Firm-specific script; console printout only; no JSON payload, no belief layer, no ladder, no signposts |
| `/workspace/mu-credit-equity-2026/run_mu_analysis.py` — `_solve_structural_at_V()`, `main()` | Produces the Micron ground-truth JSON: View A MLE with `mle_hit_bound`, base and upper DCFs, MC, sensitivity, re-solved stresses including `broad_obligations_42b_counterfactual` | Firm-specific script outside the r2 package; solver logic duplicated from the Oracle runner; no belief-space, ladder, signpost, or validation output |

### 4.2 New modules and functions to add

Proposed location: a new `bridge/scripts/report/` package (names are proposals).

| # | New function | Purpose | Inputs → outputs |
|---|---|---|---|
| U1 | `solve_structural_at_V()` | Promote the consistent LT96 / CK09 / DH21 solver from the case runners into the bridge, so all reports share one implementation | `V`, `sigma_v`, debt basis, coupon, maturity, rates, payout, tax, regime → barrier, debt value, tax shield, bankruptcy cost, LT/CK/DH spreads, macro add-on |
| U2 | `build_regime_anchors()` | Build the three anchors (`upper`, `base`, `lower`) with equity $/diluted share and baseline model spread | Regime DCF + structural results → `RegimeAnchor[3]` |
| U3 | `compute_implied_probability()` | Two-regime $p_{\text{implied}}$ at close and after-hours, with out-of-range flag | Anchors, prices → `two_regime` |
| U4 | `compute_belief_simplex(step_pct=10)` | 3-regime equity and spread grids, feasibility mask, slope, iso-lines clipped at $p_{\text{upper}} + p_{\text{lower}} = 100\%$ | Anchors, prices → `simplex` |
| U5 | `compute_breakeven_mixes()` | Break-even belief table rows for each market price | Anchors, prices → `breakeven_mixes` |
| U6 | `map_mc_ev_to_equity_ps()` | Map MC EV percentiles to equity $/diluted share using the base anchor's cash, LT96 debt value, tax shield, bankruptcy cost | MC EV percentiles, base structural outputs → P10/P50/P90 $/sh |
| U7 | `build_scenario_strip()` | Assemble and sort the ascending valuation strip | Anchors, stresses, MC mapping, market prices → `scenario_strip` |
| U8 | `compute_credit_ladder()` | Merge live bond spreads, FRED benchmarks, model, stress, and counterfactual spreads; sort descending; compute gaps | Market/FRED inputs, structural outputs → `credit_ladder` |
| U9 | `compute_broad_obligations_stress()` | Re-solve the structural stack with debt basis = on-BS debt + quasi-debt obligations | Base primitives, obligations list → `StressRow` with `is_counterfactual = true` |
| U10 | `run_primitive_stress_matrix()` | Firm-configurable primitive-shock scenarios that re-solve every structural quantity | Scenario specs → `stress_matrix` |
| U11 | `build_sensitivity_equity_grid()` | Convert `sensitivity_grid()` EV cells to equity and $/diluted share | EV grid, base bridge → `sensitivity_grid` |
| U12 | `build_signposts()` | Validate and normalize analyst-supplied signposts (3–4, dated, numeric, sourced) | Signpost config → `signposts` |
| U13 | `build_limitations_block()` | Fixed L1–L5 checklist with firm-specific detail | Firm notes → `limitations` |
| U14 | `build_analysis_report_payload()` | Assemble `AnalysisReportPayload v1.0` from profile, DCF, structural, belief, ladder, stress outputs | All upstream → payload JSON + rendered Markdown |
| U15 | `validate_report_payload()` | Run invariants V1–V15 and return pass/fail with details | Payload → `audit.validation` |
| U16 | `render_report_markdown()` | Deterministic Markdown rendering of Tier 1 and Tier 2 in the Section 2 order | Payload → `.md` |

### 4.3 Runtime safety contracts

| Contract | Requirement |
|---|---|
| MLE bound flag | The payload must carry `hit_bound` from `EstResult` and the `sigma_bounds` actually used; `sigma_bounds` is a configurable argument passed explicitly by the runner; `hit_bound == true` fails V13 |
| Configurable stress bounds | Stress shock sizes (EV haircut, $\sigma_V$ add-on, rate add-on, macro regime add-on) are explicit, firm-level configuration, recorded in `primitive_shock` |
| Jump wedge floor | `ck_jump_bps = max(0, jump − diffusion)`; record when the floor binds |
| Share-count basis | Every per-share field states its basis; market cap uses basic shares, model per-share values use diluted shares |
| View separation | View A (at $V_0^{\text{MLE}}$) and View B (at DCF EV) are reported in separate columns; tax shields, bankruptcy costs, and debt value are evaluated at the same $V$ as the view |
| DH21 separation | The DH21 no-commitment spread is reported as a separate row, not added into the baseline LT96 + CK09 + Macro spread |

### 4.4 Automated tests to add

Add to `bridge/scripts/test_dcf_bridge.py` or a new `bridge/scripts/report/tests/`:

1. Accounting: V1, V2, V11, V12 on the Micron fixture.
2. Belief math: V3–V8 on the Micron fixture (Section 5.3 expected values).
3. Ordering: V9 (ascending strip), V10 (descending ladder).
4. Bounds: V13 with a synthetic MLE result where `hit_bound = true` must fail validation.
5. Structure: V14, V15.
6. Regression: payload values equal Section 5 ground truth within tolerance.

### 4.5 Suggested order

1. U1 (shared solver) → 2. U2–U7 (belief layer) → 3. U8–U11 (credit ladder, stresses, sensitivity) → 4. U12–U13 (signposts, limitations) → 5. U14–U16 (payload, validation, rendering) → 6. tests in 4.4.

---

## Section 5 — Worked Reference Anchor (Micron Q1 FY27 Ground Truth)

Source: `/workspace/mu-credit-equity-2026/mu_results_updated_er2005.json` (`as_of = 2026-12-17`). Values are copied as stored. Values marked **(derived)** are computed from stored values with the formulas in Section 2.

### 5.1 Stored ground-truth values

| Block | Key | Value |
|---|---|---|
| market | `close_price` | 859.81 |
| market | `after_hours_price` | 800.41 |
| market | `shares_basic_b` | 1.135 |
| market | `shares_diluted_b` | 1.146 |
| market | `market_cap_b` | 975.88 |
| market | `realized_vol_252d` / `realized_vol_63d` | 0.8848 / 0.9626 |
| balance sheet | `cash_and_mkt_inv_b` | 119.133 |
| balance sheet | `debt_principal_b` (senior notes 2.808 + finance leases 1.952) | 4.76 |
| balance sheet | `net_cash_b` | 114.39 |
| balance sheet | `customer_contract_liab_b` / `purchase_obligations_gt1y_b` | 26.551 / 10.8 |
| balance sheet | `w_coupon_pct` / `w_mat_years` | 4.22 / 8.47 |
| benchmarks | `fred_ig_oas_bps` / `fred_bbb_oas_bps` / `fred_hy_oas_bps` | 103.0 / 129.0 / 389.0 |
| benchmarks | `live_mu_2035_spread_bps` (YTM 6.1%) | 126.5 |
| benchmarks | `live_mu_2033_g_spread_bps` / `live_mu_2033_z_spread_bps` | 137.8 / 169.3 |
| View A | `v0_mle_b` / `sigma_v_mle` / `sigma_v_vr` | 980.24 / 0.876 / 0.8789 |
| View A | `mle_hit_bound` | false |
| View A | `lt_spread_bps` / `ck_jump_bps` / `macro_bps` / `dh_spread_bps` | 32.08 / 2.71 / 10.0 / 78.02 |
| View B base (mid-cycle) | `ev_unlevered_b` / `pv_explicit_b` / `pv_terminal_b` / `tv_pct_of_ev` | 652.44 / 259.38 / 393.06 / 60.2 |
| View B base | `ev_aip_leg_b` / `pvgo_ist_leg_b` / `r_term` | 250.6 / 401.83 / 10.5 |
| View B base | `eq_lt_b` / `ps_lt_diluted` | 767.22 / 669.47 |
| View B base | `bridge_model_spread_bps` | 60.11 |
| View B base | `mc_ev_p10_b` / `mc_ev_p50_b` / `mc_ev_p90_b` | 529.6 / 648.1 / 837.4 |
| View B base struct | `tb_lt_b` / `bc_lt_b` / `lt_debt_val_b` | 0.334 / 0.116 / 4.569 |
| View B upper (supercycle) | `ev_unlevered_b` / `pv_explicit_b` / `pv_terminal_b` / `tv_pct_of_ev` | 1374.7 / 412.94 / 961.76 / 70.0 |
| View B upper | `ev_aip_leg_b` / `pvgo_ist_leg_b` / `r_term` | 375.9 / 998.79 / 10.43 |
| View B upper | `eq_lt_b` / `ps_lt_diluted` | 1489.47 / 1299.71 |

Stress matrix (stored):

| Scenario | `ev_b` | `sigma_v` | `debt_b` | `ps_lt_diluted` | `lt_spread_bps` | `ck_jump_bps` | `dh_spread_bps` | `macro_bps` | `total_model_spread_bps` |
|---|---|---|---|---|---|---|---|---|---|
| `base_mid_cycle` | 652.44 | 0.876 | 4.76 | 669.47 | 47.05 | 3.06 | 80.04 | 10.0 | 60.1 |
| `supercycle_bull` | 1374.7 | 0.876 | 4.76 | 1299.71 | 23.02 | 2.25 | 76.6 | 10.0 | 35.27 |
| `memory_downcycle_asp_reset` | 358.84 | 0.976 | 4.76 | 413.37 | 150.63 | 0.0 | 95.62 | 35.0 | 185.63 |
| `hbm_capex_overrun_margin_hit` | 440.59 | 0.926 | 4.76 | 484.66 | 95.48 | 1.63 | 87.63 | 10.0 | 107.12 |
| `rates_plus_100bp_vol_spike` | 582.46 | 1.026 | 4.76 | 608.62 | 134.8 | 0.0 | 99.32 | 35.0 | 169.8 |
| `ai_capex_air_pocket` | 451.52 | 0.976 | 4.76 | 494.22 | 128.19 | 0.0 | 93.43 | 35.0 | 163.19 |
| `broad_obligations_42b_counterfactual` | 652.44 | 0.876 | 42.11 | 641.59 | 279.77 | 0.0 | 100.0 | 10.0 | 289.77 |

5-year trajectories (stored, $B):

| Regime | Year | `rev_b` | `ebit_b` | `nopat_b` | `capex_b` | `fcff_b` | `pv_fcff_b` |
|---|---|---|---|---|---|---|---|
| base | 1 | 258.0 | 206.4 | 175.83 | 54.18 | 124.23 | 111.75 |
| base | 2 | 245.1 | 151.96 | 129.46 | 58.82 | 90.24 | 73.01 |
| base | 3 | 196.08 | 62.75 | 53.45 | 43.14 | 35.81 | 26.06 |
| base | 4 | 205.88 | 61.76 | 52.62 | 37.06 | 36.15 | 23.66 |
| base | 5 | 216.18 | 64.85 | 55.25 | 34.59 | 42.28 | 24.9 |
| upper | 1 | 266.38 | 218.43 | 186.08 | 55.94 | 132.8 | 119.46 |
| upper | 2 | 293.01 | 210.97 | 179.73 | 64.46 | 129.91 | 105.11 |
| upper | 3 | 278.36 | 153.1 | 130.43 | 55.67 | 99.81 | 72.64 |
| upper | 4 | 292.28 | 140.29 | 119.52 | 52.61 | 90.29 | 59.11 |
| upper | 5 | 306.9 | 138.1 | 117.65 | 49.1 | 96.17 | 56.63 |

Terminal sensitivity grid, base regime (stored; `ev_b` / `ps`):

| `roic` | g = 0.025 | g = 0.035 | g = 0.045 |
|---|---|---|---|
| 0.14 | 606.5 / 629.4 | 623.0 / 643.8 | 645.1 / 663.1 |
| 0.18 | 624.8 / 645.4 | 652.4 / 669.5 | 689.2 / 701.6 |
| 0.22 | 636.5 / 655.6 | 671.2 / 685.8 | 717.3 / 726.1 |
| 0.26 | 644.6 / 662.7 | 684.1 / 697.1 | 736.8 / 743.1 |

### 5.2 Regime anchors for the belief layer

| Anchor | Regime | `equity_ps_diluted` | `model_spread_bps` |
|---|---|---|---|
| `upper` | `supercycle_bull` | 1299.71 | 35.27 |
| `base` | `base_mid_cycle` | 669.47 | 60.1 |
| `lower` | `memory_downcycle_asp_reset` | 413.37 | 185.63 |

### 5.3 Derived belief-layer expectations (regression fixture)

| Quantity | Formula | Expected |
|---|---|---|
| $p_{\text{implied}}$ at close 859.81 | (859.81 − 669.47) / (1299.71 − 669.47) | 30.20% |
| $p_{\text{implied}}$ after-hours 800.41 | (800.41 − 669.47) / (1299.71 − 669.47) | 20.78% |
| Slope | (669.47 − 413.37) / (1299.71 − 669.47) | 0.40635 |
| Close iso-line edge | (859.81 − 413.37) / (1299.71 − 413.37) | $p_{\text{upper}}$ 50.37%, $p_{\text{lower}}$ 49.63% |
| After-hours iso-line edge | (800.41 − 413.37) / (1299.71 − 413.37) | $p_{\text{upper}}$ 43.67%, $p_{\text{lower}}$ 56.33% |
| MC base equity mapping adjustment | 0.334 − 0.116 + 119.133 − 4.569 | 114.782 $B |
| MC base P10 / P50 / P90 per diluted share | (EV_q + 114.782) / 1.146 | 562.29 / 665.69 / 830.87 $/sh |
| View A baseline model spread | 32.08 + 2.71 + 10.0 | 44.79 bps |
| Gap: live 2035 spread − base model spread | 126.5 − 60.11 | 66.39 bps |
| Gap: live 2033 G-spread − base model spread | 137.8 − 60.11 | 77.69 bps |

Break-even belief mixes at close 859.81 (derived):

| $p_{\text{lower}}$ | $p_{\text{upper}}^{\text{BE}}$ | $p_{\text{base}}^{\text{BE}}$ |
|---|---|---|
| 0% | 30.20% | 69.80% |
| 10% | 34.26% | 55.74% |
| 20% | 38.33% | 41.67% |
| 30% | 42.39% | 27.61% |
| 40% | 46.46% | 13.54% |

Scenario strip, ascending model rows (derived mapping for MC rows): Memory Downcycle 413.37 → HBM CapEx overrun 484.66 → AI CapEx air-pocket 494.22 → MC base P10 562.29 → Rates +100bp / vol spike 608.62 → MC base P50 665.69 → Mid-cycle base 669.47 → MC base P90 830.87 → Supercycle 1299.71. Market rows: after-hours 800.41, close 859.81.

Credit ladder, descending (stored values): FRED HY OAS 389.0 → Broad obligations 289.77 → Memory Downcycle 185.63 → Rates + vol spike 169.8 → Live MU 2033 Z-spread 169.3 → AI CapEx air-pocket 163.19 → Live MU 2033 G-spread 137.8 → FRED BBB OAS 129.0 → Live MU 2035 spread 126.5 → HBM CapEx overrun 107.12 → FRED IG OAS 103.0 → DH21 base 80.04 → Base LT96 + CK09 + Macro 60.1 → View A LT96 + CK09 + Macro 44.79 → Supercycle 35.27.

### 5.4 Compact fixture JSON

```json
{
  "fixture": "MU_Q1_FY27",
  "as_of": "2026-12-17",
  "market": { "close_price_ps": 859.81, "after_hours_price_ps": 800.41, "shares_basic_b": 1.135, "shares_diluted_b": 1.146, "market_cap_b": 975.88 },
  "anchors": {
    "upper": { "regime": "supercycle_bull", "equity_ps_diluted": 1299.71, "model_spread_bps": 35.27 },
    "base":  { "regime": "base_mid_cycle", "equity_ps_diluted": 669.47, "model_spread_bps": 60.1 },
    "lower": { "regime": "memory_downcycle_asp_reset", "equity_ps_diluted": 413.37, "model_spread_bps": 185.63 }
  },
  "expected_belief": {
    "p_implied_upper_pct_close": 30.20,
    "p_implied_upper_pct_after_hours": 20.78,
    "slope_dp_upper_dp_lower": 0.40635,
    "close_iso_edge": { "p_upper_pct": 50.37, "p_lower_pct": 49.63 },
    "after_hours_iso_edge": { "p_upper_pct": 43.67, "p_lower_pct": 56.33 }
  },
  "expected_mc_base_ps_diluted": { "p10": 562.29, "p50": 665.69, "p90": 830.87 },
  "expected_credit": { "view_a_baseline_model_spread_bps": 44.79, "gap_live_2035_vs_base_bps": 66.39, "broad_obligations_spread_bps": 289.77 },
  "audit": { "mle_hit_bound": false }
}
```

---

*End of specification — Analysis Report Template v1.0.*
