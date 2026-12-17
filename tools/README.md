# tools

Custom tools, plugins, and CLI helpers shared by the owner and agents.

Add a short note on how to install and run each tool. This repository is public, so keep credentials out of this directory.

- `edgar` — Grade A SEC EDGAR ticker-to-CIK lookup, filing index, and XBRL `companyfacts` extractor with point-in-time (`as_of`) filtering. See `tools/edgar/README.md`. Zero external dependencies; requires `SEC_USER_AGENT` in the environment. Cache: `EDGAR_DATA_DIR` or `~/.cache/apollo/edgar`.
- `exchange_calendar` — Build and refresh `data/exchange_calendar`. See `tools/exchange_calendar/README.md`. No API keys.
- `firm_profile` — Local canonical `FirmProfile` schema and assembler merging `edgar`, `fred_credit`, `market_data`, and per-company 10-K footnote overrides (debt tranche ladders, ring-fenced SPVs, leases, RPO backlog) with weakest-link provenance grading and staleness checks. See `tools/firm_profile/README.md`. Zero external dependencies.
- `fred_credit` — Grade A FRED Treasury yield curve (`DGS1`–`DGS30`), ICE BofA IG/BBB/HY OAS, and macro regime indicators (`T10Y2Y`, `VIXCLS`, `USREC`) with linear curve interpolation. See `tools/fred_credit/README.md`. Zero external dependencies; works keyless via public CSV or with `FRED_API_KEY`. Cache: `FRED_CREDIT_DATA_DIR` or `~/.cache/apollo/fred_credit`.
- `hawkes` — Simulate and fit linear Hawkes processes (exponential and power-law kernels). See `tools/hawkes/README.md`. Requires `numpy` and `scipy`.
- `macro` — Rates and DXY puller (`docs/macro-rates-dxy.md`). FRED `DGS2`, `DGS10`, `T10Y2Y`, `DFII10`, and research Yahoo `DX-Y.NYB`. Live hard gate is `DGS10` and `DFII10`. See `tools/macro/README.md`. Cache: `MACRO_DATA_DIR` or `~/.cache/apollo/macro`. `FRED_API_KEY` stays in the secret store.
- `market_data` — Grade B daily equity bars, dividends, realized volatility, and market-cap MLE series via Yahoo Finance v8 JSON. See `tools/market_data/README.md`. Zero external dependencies. Cache: `MARKET_DATA_DIR` or `~/.cache/apollo/market_data`.
- `okx` — OKX v5 public market data (keyless REST, public WebSocket, historical-trade zips, maintenance windows) and a private client for live balance, positions, and funding reads, demo place/cancel/amend, and opt-in live `limit` or `ioc` on tradable candidate-pool names (isolated; market orders refused; no BTC live allowlist). The OKX Basket Dashboard (`python -m tools.okx.gui`) is the local book view. See `tools/okx/README.md` and `docs/on-demand-commands.md`. Keys stay in the environment. No withdrawals. Bulk downloads and optional stream recordings go to `OKX_DATA_DIR` (default `~/.cache/apollo/okx`) under a 4 GiB cache cap. WebSocket extra: `websockets`.
