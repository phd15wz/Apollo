# skills

Reusable skills for agents.

Each skill lives in `skills/<slug>/SKILL.md`. `<slug>` is lowercase and hyphenated. Put files that skill needs in the same directory, and add a one-line entry here when you add one.

## Skills

- `exchange-calendar` — Look up NYSE (Nasdaq aliases to NYSE), CME, HKEX, SSE, JPX, and KRX holidays and refresh the sourced dataset.
- `hawkes-process` — Fit and diagnose Hawkes models on event times (OKX trade arrivals, buy/sell cross-excitation). Toolkit: `tools/hawkes/`.
- `okx-market-data` — Fetch OKX public (keyless) market data, bulk trade history, and maintenance windows. Toolkit: `tools/okx/` `PublicClient`. `PrivateClient` is live read-only balance, positions, and funding balances, demo orders, opt-in BTC-USDT cash plus BTC-USDT-SWAP `isolated` place-then-cancel smokes, a locked mild-3.1 equity SWAP stub (isolated, sz caps, lever ≤2), reduce-only closes for the remaining open lots (MU/SKHY/TSM sells and a QQQ buy-to-cover, sz at most the open lot) and a LITE reduce-only sell (sz ≤ 0.01; live exit deferred, owner hold; dual-flag; does not auto-flatten; Jessie skim before live use), and isolated set-leverage 1-5 on a USDT-SWAP (`OKX_LIVE_TRADE=1` plus the order go flag). On-demand place and reduce-only close of a MU/LITE/COHR/QQQ basket is a separate dry-run-first command (`docs/on-demand-commands.md`); it does not set `OKX_LIVE_TRADE`. No withdrawals.
