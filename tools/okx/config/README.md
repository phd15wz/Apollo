# OKX configuration

These files live inside `tools/okx/config` so the tool can be taken on its
own. Runtime code loads them from here. There is no second copy at the
repository root.

| File | What it holds |
| --- | --- |
| `risk.json` | Gross cap 50 USDT, initial margin cap 25 USDT, net-loss trigger 15 USDT, name margin cap 10 USD, gate fraction, isolated leverage 2, set-leverage ceiling, standing lot step, settle currency |
| `trading.json` | Default order type `limit`, close order type `ioc`, live order types, slippage ceiling, chase seconds, stop-loss spec |
| `operations.json` | Max input age, intended check interval, PnL watch period in seconds, client-order prefix, plan ids, live confirm token |
| `demo_smoke.json` | Demo-only BTC smoke shapes. `live_allowed` is false |
| `controller_book.json` | Temporary controller's four legs. `admission` is false. Not a name allowlist |
| `candidate_pool.yaml` | Every current name, all investable. Official contract fields from OKX public instruments |

The PnL watch period does not start a process. The stop-loss block records
the method (a fraction of the entry-to-liquidation gap) and does not choose
the fraction. A command must pass one.

Chase default is 30 seconds and a limit. The ceiling is 120 seconds. A chase
reprices only inside the slippage cap and then cancels any residual. It is
not a market order.

Contract fields in the pool were copied from
`GET /api/v5/public/instruments?instType=SWAP` on 2026-12-07. Do not edit
lot size, tick size, contract value, or listing state by hand. The exchange
max leverage on those rows is 50. Operating leverage stays 2 in `risk.json`.
SNDK's official `state` on that pull is `live`, so `pending_contract_confirm`
is false and the official lot is recorded.
