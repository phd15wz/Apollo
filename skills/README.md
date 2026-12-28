# skills

Reusable skills for agents.

Each skill lives in `skills/<slug>/SKILL.md`. `<slug>` is lowercase and hyphenated. Put files that skill needs in the same directory, and add a one-line entry here when you add one.

## Skills

- `corporate-credit-equity-analysis` — Run a reproducible dual-view corporate credit & equity valuation study (EDGAR/Yahoo/FRED → KP 2014 DCF + LT96/CK09/DH21/HM12 structural bridge → validated `AnalysisReportPayload v1.0` Markdown report and offline 8-page HTML exhibition). Workflow: `workflows/corporate-credit-equity-analysis.md`; toolkit: `tools/corp_finance/`.
- `exchange-calendar` — Look up NYSE (Nasdaq aliases to NYSE), CME, HKEX, SSE, JPX, and KRX holidays and refresh the sourced dataset.
- `hawkes-process` — Fit and diagnose Hawkes models on event times (OKX trade arrivals, buy/sell cross-excitation). Toolkit: `tools/hawkes/`.
- `okx-market-data` — Fetch OKX public (keyless) market data, bulk trade history, and maintenance windows. Toolkit: `tools/okx/` `PublicClient`. `PrivateClient` is live read-only balance, positions, and funding balances, demo orders, and opt-in live `limit` or `ioc` on tradable candidate-pool names (isolated; market orders refused; no BTC live allowlist). On-demand place, cancel, reduce-only close, and chase are a dry-run-first command (`docs/on-demand-commands.md`); it does not set `OKX_LIVE_TRADE`. No withdrawals.
