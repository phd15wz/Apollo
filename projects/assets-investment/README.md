# Assets & Investment

Replications, theoretical studies, and dynamic portfolio-allocation models aimed at building a quantitative **capital-allocation and macro-aware asset-pricing framework** for Apollo.

While `dynamic-corp-finance/` answers **what a firm's equity and debt are worth** (cash flows, growth options, intangibles, credit spreads, and belief-space probabilities), `assets-investment/` answers **how to price and allocate across assets over time** under macroeconomic/Fed-rate uncertainty, technological revolutions, volatility regimes, and trading frictions.

---

## Research Roadmap (v0 Draft)

### Core Dimensions
1. **Dynamic Optimization under Uncertainty** — Real-options timing, hysteresis, and continuous-time lifetime portfolio selection (HJB, smooth pasting, myopic vs. hedging demand).
2. **Macro Factors, Monetary Policy & Equity Duration** — Present-value return decompositions, long-run risks, Fed policy/information shocks, and why long-duration AI/growth equities exhibit amplified sensitivity to interest-rate uncertainty.
3. **Technological Revolutions & Learning** — Valuation convexity under growth-rate uncertainty, adoption cycles, and the transition from idiosyncratic to systematic risk during major technology waves.
4. **Transaction Costs, Rebalancing & Risk Scaling** — No-trade regions, dynamic partial-adjustment trading toward an aim portfolio, leverage constraints, and volatility-managed sizing.
5. **Demand-System Flows & Portfolio Construction** — Inelastic markets, passive/ETF flow multipliers in concentrated mega-cap leaders, and robust Bayesian/shrinkage allocation wired to Apollo's fundamental valuation outputs.

### Phased Plan

| Phase | Focus | Key Building Blocks & Target Papers | Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Dynamic Optimization & Uncertainty Foundations | Irreversible investment, waiting options & hysteresis (Dixit & Pindyck, 1994); continuous-time portfolio selection & intertemporal hedging demand (Merton, 1969, 1971). | In Progress |
| **Phase 1** | Intertemporal Macro, Fed Policy & Equity Duration | Log-linear cash-flow vs. discount-rate decomposition (Campbell & Shiller, 1988); strategic asset allocation with mean-reverting returns (Campbell & Viceira, 1999, 2002); long-run risks & Epstein–Zin preferences (Bansal & Yaron, 2004); FOMC policy & information shocks (Bernanke & Kuttner, 2005; Nakamura & Steinsson, 2018); equity duration & long-duration growth sensitivity (van Binsbergen, Brandt & Koijen, 2012; Gormsen & Lazarus, 2023). | Planned |
| **Phase 2** | Technology Revolutions & Parameter Uncertainty | Valuation convexity under profitability/growth uncertainty (Pástor & Veronesi, 2003, 2006); technological revolutions & idiosyncratic-to-systematic risk shifts (Pástor & Veronesi, 2009). | Planned |
| **Phase 3** | Dynamic Trading, Frictions & Volatility Scaling | Proportional transaction costs & no-trade bands (Davis & Norman, 1990); dynamic trading with predictable returns & quadratic costs (Gârleanu & Pedersen, 2013); leverage constraints & funding liquidity (Frazzini & Pedersen, 2014); dynamic volatility-managed portfolios (Moreira & Muir, 2017). | Planned |
| **Phase 4** | Demand-System Flows & Allocation Engine | Demand-system asset pricing & passive/ETF flow multipliers (Koijen & Yogo, 2019; Gabaix & Koijen, 2021); shrinkage covariance & Bayesian allocation (Black & Litterman, 1992; Ledoit & Wolf, 2020) bridged with `tools/corp_finance/` and `tools/macro/`. | Planned |

---

## Study Layout Convention

Each study follows `<year-authors-short-name>/` (see [projects/README.md](../README.md) for the v1.0 replication workflow):

```text
projects/assets-investment/<year-authors-short-name>/
├── README.md # Study overview, benchmarks, and caveats (optional for medium/low-value papers)
├── papers/   # LaTeX formula sheets and reference bibliographies (source PDFs kept local/gitignored)
└── scripts/  # English-only Python replication and verification scripts
```

---

## Studies

| Folder | Citation | Status | Notes |
| :--- | :--- | :--- | :--- |
| `1994-dixit-pindyck-investment-uncertainty/` | Dixit & Pindyck (1994), *Investment under Uncertainty*, Princeton Univ. Press | Replicated | Ch. 2, 5, 6, 7, 8, 10, 11 & 12 models, Tables 5.1/7.1/8.1/10.1/10.2/10.4/12.2, zero-dep Python stdlib; printed errata documented |
| `1969-merton-lifetime-portfolio/` | Merton (1969), *Lifetime Portfolio Selection under Uncertainty: The Continuous-Time Case*, *REStat* 51(3) | Replicated | Finite/infinite CRRA, Bernoulli ODE (23), Figs. 1–2, Hicks–Slutsky, $m$-asset & CARA closed forms, zero-dep stdlib; errata E1–E9 documented |
