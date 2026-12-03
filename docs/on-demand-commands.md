# On-demand USDT-SWAP baskets

This is a separate command path for Isaac. It is not a change to the pinned
selected-plan controller, and it is not live clearance.

On 2026-12-02 the owner asked to unwind a still-profitable four-leg book:
MU, LITE, and COHR longs plus a QQQ short. The pinned controller can send
reduce-only closes only after `step` sees the combined-loss trigger, a leg
stop, a liquidation or ADL bill, or an incomplete ledger. It has no owner
place, cancel, or flatten. Isaac could not send those closes through that
controller. The owner closed the four legs on the exchange. The official
read at 8:23 PM PT (`America/Los_Angeles`) was flat, with no open positions,
no pending orders, and official cost-inclusive net `+1.3279` USDT. Standing
limits stay gross 30 USDT, initial margin 15 USDT, and the 7 USDT
cost-inclusive trigger.

The gap is that missing owner command. This path sits beside
`PilotController`. It does not edit `pilot_control.py`, `pilot_policy.py`,
`pilot_book.py`, or `pilot_audit.py`, and it does not replace
`policy_fingerprint`. The empty pinned policy still fingerprints to
`cbbed1990f3c739f`. The binding file
`tools/okx/on_demand_policy.json` must match `3ba3a810fd876773`, which is
the hash of the pinned caps and the four names. A drift refuses the command
before any send.

## What Isaac runs

From the repository root. The default is a dry run. It reads a book snapshot
from a file, prints the orders, and does not open a private client.

```bash
python -m tools.okx.on_demand_cli plan --verb close --operator Isaac \
  --leg MU-USDT-SWAP:0.01 \
  --leg LITE-USDT-SWAP:0.01 \
  --leg COHR-USDT-SWAP:0.02 \
  --leg QQQ-USDT-SWAP:0.01 \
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

`place` uses the same shape. Sizes must be the plan size: MU `0.01` buy,
LITE `0.01` buy, COHR `0.02` buy, QQQ `0.01` sell. `cancel` takes
`--cl-ord-id` for an id this runtime submitted (`APLOD…`) and takes no
legs. `step` takes no legs. It is the safety check.

The `0.25`, `0.01`, `5000`, and `3` above are the same kind of fixture the
pinned tests use. They are not a risk approval. Leaving an acknowledgement
off refuses the command.

A close is reduce-only. The side is the plan close, not a side the operator
types. Flattening the QQQ short is a reduce-only buy. A long close is a
reduce-only sell. `tdMode` is `isolated`. Close orders are `ioc`.

## Dry-run versus live

| | Dry-run | Live |
| --- | --- | --- |
| Command | `plan`, or `execute` without `--live` | `execute --live --confirm send-live` |
| Book | `--view book.json` | Read through the selected-plan book at that moment |
| HTTP write | None | Only when the plan is sendable |
| Recovery file | Not written | Required via `--audit` |
| `OKX_LIVE_TRADE` | Unchanged | Not set by this tool |

`--confirm send-live` without `--live` does not send. `--live` without that
exact confirm token does not send. A key whose permission string does not
include `trade` does not send. `OKX_READ_ONLY` still wins inside the
existing client.

The live client is constructed with `pilot_plan=True`, `demo=False`, and
`allow_orders=True`. `live_trade` is left unset, so the existing
`OKX_LIVE_TRADE` gate still decides. This tool does not turn that variable
on, does not set a Trade unlock, and does not ask for Withdraw permission.
API keys must not include Withdraw. This pull request does not place,
cancel, or flatten anything on the exchange. Tests are offline.

`execute --live` still needs an audit path that is not the pinned
controller's recovery file. The plan id is `on-demand-usdt-swap`. A
fingerprint mismatch refuses to load.

## Safety that stays in force

These are the pinned controller's checks, not a replacement for them.

- Combined net loss at or past 7 USDT, from `pilot_policy.net_pnl`, blocks
  a new place. `step` then plans a reduce-only flatten of every open plan
  leg. The 7 is a trigger, not a guaranteed maximum loss.
- A leg stop on one fresh quote does the same full flatten, including the
  QQQ buy-to-cover. The stop fraction is the operator's. This code does
  not choose one.
- An incomplete ledger is not treated as zero. `step` plans the flatten.
- A clock gap, including 15 minutes, does not flatten by itself.
- Gross above 30 USDT or initial margin above 15 USDT refuses the place.
  The existing per-name margin cap (10 USD) and the optical shared cap on
  LITE and COHR still refuse inside the same guard the private client uses.
- Isolated leverage must already be 2. This path does not call set-leverage
  or set-position-mode.
- Names outside MU, LITE, COHR, and QQQ are refused. SKHY and TSM stay on
  the mild-3.1 stub only. Sizes above the plan, dust, and a position larger
  than the plan are not rounded and are not closed larger.
- An unknown live order is not cancelled. Cancel reaches only `APLOD` ids
  this runtime recorded.
- One rejected submit stops the rest of that basket.
- After `max_close_attempts`, `step` will not send more automatic closes.
  An explicit owner `close` still can. That is the command the pinned
  controller does not have.

`step` does not open risk. Nothing here starts a daemon, a cron job, or a
watcher between calls.

## Out of scope

- Switching the live pin. Isaac takes that only after review. Do not point
  this audit file at the pinned controller's recovery file, and do not run
  both runtimes against the same book.
- Enabling `OKX_LIVE_TRADE`, changing GitHub Actions secrets, or sending
  the Dec 2 closes again. Those legs are already flat.
- Amend, withdraw, transfer, deposit, and cross margin.
- A new contract, a larger size, or a second automatic entry.
- Proof that the liquidation projection matches OKX `liqPx`, or that the
  public tier table is this account's maintenance rate.
- Filling a basket atomically. One leg can be handed to the client and the
  next can fail. The unsent legs are not marked submitted. A person still
  has to finish a leg this process will not price.
