# On-demand USDT-SWAP commands

Dry-run place, cancel, close, and chase for candidate-pool names. This is
not a reviewed live pin and it is not live clearance. It does not start the
15-minute monitor. It does not set `OKX_LIVE_TRADE` and it does not request
Withdraw permission.

Config lives in `tools/okx/config/`. The candidate pool is the only name source.
Caps stay gross 50 USDT, initial margin 25 USDT, net-loss trigger 15 USDT,
name margin 10 USD, isolated, leverage 2. The fingerprint is a hash of
those files, not a duplicate of the constants in Python.

## What an agent runs

From the repository root. A command without `--live` reads a book snapshot
and does not open a private client.

Place (IOC). Side is explicit. Size must match the instrument lot in the
snapshot and the name must be tradable in the pool.

```bash
python -m tools.okx place --operator Isaac \
  --leg MU-USDT-SWAP:buy:0.01 \
  --view book.json \
  --distance-to-liq 0.25 \
  --max-slippage 0.01 \
  --max-input-age-ms 5000 \
  --entry-ord-type ioc \
  --max-close-attempts 3 \
  --ack-leg-liquidation \
  --ack-public-tier \
  --ack-between-checks
```

Close is reduce-only. The side is the opposite of the open position, so a
short covers with a buy. The default close type is `ioc`. Override with
`--close-ord-type limit`.

```bash
python -m tools.okx close --operator Isaac \
  --leg MU-USDT-SWAP:0.01 \
  --view book.json \
  --distance-to-liq 0.25 \
  --max-slippage 0.01 \
  --max-input-age-ms 5000 \
  --max-close-attempts 3 \
  --ack-leg-liquidation \
  --ack-public-tier \
  --ack-between-checks
```

Cancel an order that is pending in the snapshot. The id does not have to
have been recorded by this process. An id that is not pending is refused.
`step` still auto-cancels only ids this runtime submitted.

```bash
python -m tools.okx cancel --operator Isaac \
  --cl-ord-id APLOD0001 \
  --view book.json \
  --distance-to-liq 0.25 \
  --max-slippage 0.01 \
  --max-input-age-ms 5000 \
  --max-close-attempts 3 \
  --ack-leg-liquidation \
  --ack-public-tier \
  --ack-between-checks
```

Chase. Default order type is `limit`. Default seconds are in
`tools/okx/config/trading.json` (30). Override both. The price is the protected
limit under the slippage cap. After the window the residual is cancelled.
A missing cancel acknowledgement does not place a replacement. IOC is
optional via `--entry-ord-type ioc`.

```bash
python -m tools.okx chase --operator Isaac \
  --leg MU-USDT-SWAP:buy:0.01 \
  --seconds 15 \
  --entry-ord-type limit \
  --view book.json \
  --distance-to-liq 0.25 \
  --max-slippage 0.01 \
  --max-input-age-ms 5000 \
  --max-close-attempts 3 \
  --ack-leg-liquidation \
  --ack-public-tier \
  --ack-between-checks
```

`step` takes no legs. It is the safety check. A loss trigger, a leg stop,
or an incomplete ledger plans a reduce-only IOC flatten of open pool
positions. It does not open risk and it does not start a watcher.

The fractions above are the same kind of fixture the tests use. They are
not a risk approval. Leaving an acknowledgement off refuses the command.

## Dry-run versus live

| | Dry-run | Live |
| --- | --- | --- |
| Command | `place`, `cancel`, `close`, `chase`, or `step` | the same command with `--live --confirm send-live` |
| Book | `--view book.json` | Read at that moment |
| HTTP write | None | Only when the plan is sendable and `OKX_LIVE_TRADE` is already set |
| Recovery file | Not written | Required via `--audit` |
| `OKX_LIVE_TRADE` | Unchanged | Not set by this tool |

`--confirm send-live` without `--live` does not send. `--live` without that
exact confirm token does not send. A key whose permission string does not
include `trade` does not send. `OKX_READ_ONLY` forces `allow_orders` off.

The live client is constructed with `demo=False` and `allow_orders=True`.
`live_trade` is left unset, so the existing `OKX_LIVE_TRADE` gate still
decides. If the snapshot leverage is not the configured isolated leverage,
a confirmed live place sets it before the order. A dry-run only reports
that step. API keys must not include Withdraw.

## Safety that stays in force

- Combined net loss at or past 15 USDT blocks a new place. `step` then plans
  a reduce-only flatten. The 15 is a trigger, not a guaranteed maximum loss.
- A leg stop uses the operator's fraction of the entry-to-liquidation gap.
  Config records the method and does not choose the fraction.
- An incomplete ledger is not treated as zero.
- A clock gap, including the 900-second PnL watch period, does not flatten
  by itself and does not start a process.
- Gross above 50 USDT, initial margin above 25 USDT, or the 10 USD name
  cap (and a shared group cap) refuses the place.
- One working order at a time. An uncertain cancel does not get a
  replacement. Chase cannot become a market order.
- One rejected submit stops the rest of that basket.

## Out of scope

- Treating this change as a reviewed live pin, or editing the venue-age
  check in the selected-book controller as if this were that pin.
- Enabling `OKX_LIVE_TRADE`, requesting Withdraw, or starting the
  15-minute monitor.
- Amend, withdraw, transfer, deposit, and cross margin.
- Inventing a lot size for a contract the public instruments endpoint
  does not list.
