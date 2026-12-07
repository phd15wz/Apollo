"""On-demand commands for candidate-pool USDT-SWAP names.

Place, cancel, close, step, and chase. The default is a dry run: nothing is
sent and the recovery file is not written. ``--live`` with the confirm token
is the only send switch, and it still does not set ``OKX_LIVE_TRADE``.

Names come from the candidate pool. Caps, leverage, and order-type rules
come from ``tools/okx/config``. Closes are reduce-only. IOC is a protected-price
immediate-or-cancel. Chase reprices inside the slippage cap for a bounded
number of seconds and then cancels any residual. It is not a market order.

The loss trigger and the leg stops stay in force. A place is refused while
either would already unwind the book. ``step`` plans that reduce-only
flatten. It does not open risk and it does not start a watcher.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Mapping

from tools.okx.account_ledger import net_pnl as _ledger_net_pnl
from tools.okx.chase import (
    ChaseError,
    ChaseQuote,
    ChaseSpec,
    apply_chase,
    resolve_chase_seconds,
    resolve_order_type,
    run_chase,
)
from tools.okx.errors import RiskLimitError
from tools.okx.guards import assert_order_margin, load_cap_book
from tools.okx.okx_config import (
    ConfigError,
    config_fingerprint,
    load_controller_book,
    load_operations,
    load_pool,
    load_trading,
)
from tools.okx.pilot_control import (
    AccountSnap,
    BillSnap,
    FeeSnap,
    InstrumentSnap,
    MarkSnap,
    OrderRequest,
    OrderSnap,
    PositionSnap,
    _closable,
    _conservative_liq,
    _dec_text,
    _fresh,
    _instrument_problems,
    _lever_for,
    _matching_tier,
    _pos_side,
)
from tools.okx.pilot_policy import (
    LEVERAGE,
    NET_LOSS_TRIGGER_USDT,
    TD_MODE,
    BillInput,
    PilotPolicy,
    PnlInputError,
    cap_problems,
    commission_rate,
    policy_fingerprint,
    policy_problems,
    project_isolated_liq,
    protected_limit_px,
    stop_price,
)
from tools.okx.recovery import (
    AuditError,
    AuditOrder,
    RecoveryAudit,
    create_audit,
    load_audit,
    save_audit,
)

_OPS = load_operations()
PLAN_ID = _OPS.on_demand_plan_id
CLIENT_PREFIX = _OPS.client_order_prefix
SEND_LIVE = _OPS.live_confirm_token
VIEW_SCHEMA = 1

_VERBS = frozenset({"place", "cancel", "close", "step", "chase"})


class OnDemandError(Exception):
    """The policy file or the command cannot be used. Nothing was sent."""


@dataclass(frozen=True, slots=True)
class LegOrder:
    inst_id: str
    sz: str
    side: str = ""


@dataclass(frozen=True, slots=True)
class PlannedLeverage:
    inst_id: str
    lever: str
    mgn_mode: str


@dataclass(frozen=True, slots=True)
class OperatorCommand:
    """One explicit instruction. ``live`` defaults off."""

    verb: str
    operator: str
    policy: PilotPolicy
    legs: tuple[LegOrder, ...] = ()
    client_order_ids: tuple[str, ...] = ()
    live: bool = False
    confirm: str = ""
    baseline_ms: int | None = None
    chase_seconds: int | None = None
    close_ord_type: str | None = None

    def __post_init__(self) -> None:
        if self.verb not in _VERBS:
            raise OnDemandError("verb must be place, cancel, close, step, or chase")
        if not isinstance(self.live, bool):
            raise OnDemandError("live must be a bool")
        object.__setattr__(self, "legs", tuple(_coerce_leg(item) for item in self.legs))


@dataclass(frozen=True, slots=True)
class BookView:
    """One snapshot. Planning does not read the network."""

    now_ms: int
    pos_mode: str
    acct_lv: str
    perm: str
    account_observed_ms: int
    positions: tuple[PositionSnap, ...]
    pending: tuple[OrderSnap, ...]
    marks: dict[str, MarkSnap]
    instruments: dict[str, InstrumentSnap]
    fees: dict[str, FeeSnap]
    mmrs: dict[str, Decimal]
    levers: dict[str, str]
    bills: tuple[BillSnap, ...] | None
    baseline_ms: int | None = None


@dataclass(frozen=True, slots=True)
class RuntimeState:
    baseline_ms: int | None = None
    submitted_ids: frozenset[str] = frozenset()
    close_attempts: int = 0
    phase: str = "unarmed"


@dataclass(frozen=True, slots=True)
class PlannedOrder:
    inst_id: str
    side: str
    sz: str
    px: str
    ord_type: str
    td_mode: str
    reduce_only: bool
    pos_side: str
    cl_ord_id: str
    margin_usd: str | None
    intent: str


@dataclass(frozen=True, slots=True)
class CommandResult:
    accepted: bool
    sendable: bool
    sent: bool
    refusals: tuple[str, ...]
    safety_reason: str | None
    notes: tuple[str, ...]
    orders: tuple[PlannedOrder, ...]
    net_pnl: str | None
    binding_fingerprint: str
    leverages: tuple[PlannedLeverage, ...] = ()
    chase_seconds: int | None = None
    hanging: bool = False


def binding_fingerprint(path: Path | None = None) -> str:
    """Hash of the config files. There is no second copy of the numbers."""
    return config_fingerprint(path)


def load_binding(path: Path | None = None) -> str:
    """Return the config fingerprint, or refuse if a config file cannot be read."""
    try:
        return config_fingerprint(path)
    except ConfigError as exc:
        raise OnDemandError("okx config cannot be read") from exc


def runtime_fingerprint(policy: PilotPolicy) -> str:
    """Audit identity. The pinned ``policy_fingerprint`` is one input, not replaced."""
    payload = json.dumps(
        {"binding": binding_fingerprint(), "operator": policy_fingerprint(policy)},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def build_plan(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState | None = None,
    *,
    policy_path: Path | None = None,
) -> CommandResult:
    """Plan one command. Does not send and does not write a recovery file."""
    fingerprint = load_binding(policy_path)
    held = state or RuntimeState()
    baseline = _baseline(command, view, held)
    refusals = _command_refusals(command)
    problems = _on_demand_problems(command.policy)
    if problems:
        refusals.extend(problems)
    if refusals:
        return _empty(fingerprint, refusals)
    reason, net, exposed = _safety(view, command.policy, baseline)
    if command.verb == "place":
        return _plan_place(command, view, held, reason, net, exposed, fingerprint)
    if command.verb == "close":
        return _plan_close(command, view, held, reason, net, exposed, fingerprint)
    if command.verb == "cancel":
        return _plan_cancel(command, view, held, reason, net, fingerprint)
    if command.verb == "chase":
        return _plan_chase(command, view, held, reason, net, exposed, fingerprint)
    return _plan_step(command, view, held, reason, net, exposed, fingerprint)


def execute(
    command: OperatorCommand,
    view: BookView,
    *,
    sender: Any | None = None,
    audit_path: Path | None = None,
    policy_path: Path | None = None,
) -> CommandResult:
    """Send only when the command sets ``live`` and the confirm token.

    A dry run returns the plan. The sender is not called and the audit file
    is left untouched. A live send records client ids before the call and
    stops the rest of the basket if one call fails.
    """
    try:
        state = _load_state(audit_path, command.policy, policy_path)
        result = build_plan(command, view, state, policy_path=policy_path)
    except OnDemandError as exc:
        return _empty(binding_fingerprint(), [str(exc)])
    if not command.live:
        return result
    if command.confirm != SEND_LIVE:
        return _refuse(result, "live send requires confirm " + SEND_LIVE)
    if not result.sendable or not result.orders:
        return result
    if audit_path is None:
        return _refuse(result, "live send requires an audit path")
    if sender is None:
        return _refuse(result, "live send has no sender")
    if not _permission_allows_send(view):
        return _refuse(result, "API key permission does not include trade; Trade is not enabled by a read")
    try:
        for order in result.orders:
            _assert_sendable(order)
        audit = _open_audit(audit_path, command.policy, policy_path)
    except OnDemandError as exc:
        return _refuse(result, str(exc))
    if command.verb in {"close", "step", "chase"} and any(row.reduce_only for row in result.orders):
        audit.close_attempts += 1
    if command.baseline_ms is not None:
        audit.baseline_ms = command.baseline_ms
    elif audit.baseline_ms is None and view.baseline_ms is not None:
        audit.baseline_ms = view.baseline_ms
    elif audit.baseline_ms is None and command.verb == "place":
        audit.baseline_ms = view.now_ms
    if command.verb == "place":
        audit.phase = "monitoring"
    elif command.verb in {"close", "step"}:
        audit.phase = "unwinding"
    sent = 0
    note = ""
    try:
        for lev in result.leverages:
            setter = getattr(sender, "set_leverage", None)
            if not callable(setter):
                return _refuse(result, "live send cannot set isolated leverage")
            setter(lev.inst_id, lev.lever, lev.mgn_mode)
    except Exception as exc:  # noqa: BLE001 — do not place if leverage was not set
        return _refuse(result, f"leverage was not set: {exc.__class__.__name__}")
    for order in result.orders:
        audit.orders.append(AuditOrder(order.cl_ord_id, order.inst_id, order.intent, True))
        save_audit(audit_path, audit)
        try:
            _dispatch(sender, order)
        except Exception as exc:  # noqa: BLE001 — stop the basket; do not send the rest
            note = f"send stopped after {sent} order(s): {exc.__class__.__name__}"
            break
        sent += 1
    notes = result.notes if not note else result.notes + (note,)
    return replace(result, sent=sent == len(result.orders) and sent > 0, notes=notes)


def load_view(path: Path) -> BookView:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OnDemandError("book view cannot be read") from exc
    if not isinstance(raw, dict) or raw.get("schema") != VIEW_SCHEMA:
        raise OnDemandError("book view schema is not recognized")
    return _view_from_mapping(raw)


def view_from_book(
    book: Any,
    *,
    now_ms: int,
    baseline_ms: int | None,
    inst_ids: tuple[str, ...] = (),
) -> BookView:
    """Read one snapshot. Does not place.

    ``inst_ids`` are the names to price. When omitted, the temporary
    controller book is read so an existing recovery call still has marks.
    That book is not the admission list.
    """
    begin = getattr(book, "begin_reads", None)
    if callable(begin):
        begin()
    account = book.account()
    if not isinstance(account, AccountSnap):
        raise OnDemandError("book account snapshot is not usable")
    positions = tuple(book.positions())
    pending = tuple(book.pending())
    marks: dict[str, MarkSnap] = {}
    instruments: dict[str, InstrumentSnap] = {}
    fees: dict[str, FeeSnap] = {}
    mmrs: dict[str, Decimal] = {}
    levers: dict[str, str] = {}
    targets = inst_ids or tuple(row.inst_id for row in load_controller_book().legs)
    for inst_id in targets:
        marks[inst_id] = book.mark(inst_id)
        instruments[inst_id] = book.instrument(inst_id)
        fees[inst_id] = book.fee(inst_id)
        spec = load_pool().by_inst_id.get(inst_id)
        size = Decimal(spec.min_sz) if spec is not None and spec.min_sz else Decimal("0")
        tier = _matching_tier(tuple(book.tiers(inst_id)), size)
        if tier is not None:
            mmrs[inst_id] = tier.mmr
        found = _lever_for(tuple(book.leverage(inst_id)), account.pos_mode, "long")
        if found is None:
            found = _lever_for(tuple(book.leverage(inst_id)), account.pos_mode, "short")
        if found is not None:
            levers[inst_id] = found
    bills: tuple[BillSnap, ...] | None = None
    if baseline_ms is not None:
        rows: list[BillSnap] = []
        for inst_id in targets:
            rows.extend(tuple(book.bills(inst_id, baseline_ms)))
        bills = tuple(rows)
    return BookView(
        now_ms=now_ms,
        pos_mode=account.pos_mode,
        acct_lv=account.acct_lv,
        perm=account.perm,
        account_observed_ms=account.observed_ms,
        positions=positions,
        pending=pending,
        marks=marks,
        instruments=instruments,
        fees=fees,
        mmrs=mmrs,
        levers=levers,
        bills=bills,
        baseline_ms=baseline_ms,
    )


def result_to_json(result: CommandResult) -> dict[str, object]:
    return {
        "accepted": result.accepted,
        "binding_fingerprint": result.binding_fingerprint,
        "net_pnl": result.net_pnl,
        "notes": list(result.notes),
        "orders": [_order_json(order) for order in result.orders],
        "refusals": list(result.refusals),
        "safety_reason": result.safety_reason,
        "chase_seconds": result.chase_seconds,
        "hanging": result.hanging,
        "leverages": [
            {"inst_id": row.inst_id, "lever": row.lever, "td_mode": row.mgn_mode} for row in result.leverages
        ],
        "sendable": result.sendable,
        "sent": result.sent,
    }


def _plan_place(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState,
    reason: str | None,
    net: Decimal | None,
    exposed: Mapping[str, Decimal] | None,
    fingerprint: str,
) -> CommandResult:
    notes: list[str] = []
    if reason is not None:
        return _done(fingerprint, False, False, (f"place refused while {reason}",), reason, (), (), net)
    if state.phase == "escalated" or state.close_attempts >= int(command.policy.max_close_attempts or 0):
        return _done(
            fingerprint,
            False,
            False,
            ("place refused because automatic closes are exhausted or the book is escalated",),
            reason,
            (),
            (),
            net,
        )
    if exposed is None:
        return _done(fingerprint, False, False, ("position is not a candidate-pool position",), reason, (), (), net)
    refusals: list[str] = []
    if view.acct_lv != _OPS.futures_acct_lv:
        refusals.append(f"acctLv is not futures mode ({_OPS.futures_acct_lv})")
    if view.pos_mode not in _OPS.pos_modes:
        refusals.append("posMode is not net_mode or long_short_mode")
    age = command.policy.max_input_age_ms or 0
    if not _fresh(view.account_observed_ms, None, view.now_ms, age):
        refusals.append("account config is stale")
    if not _permission_allows_send(view):
        notes.append("preview only; the key permission in this snapshot does not include trade")
    orders: list[PlannedOrder] = []
    open_margins: dict[str, float] = {}
    book = load_cap_book()
    ids = _next_ids(state.submitted_ids, len(command.legs))
    notionals: list[Decimal] = []
    seen_open = {inst for inst, qty in exposed.items() if qty != 0}
    for inst_id, qty in exposed.items():
        if qty == 0:
            continue
        margin = _existing_margin(view, inst_id, abs(qty))
        if margin is None:
            refusals.append(f"open margin is not priced for {inst_id}")
        else:
            open_margins[inst_id] = float(margin)
            notionals.append(margin * LEVERAGE)
    if refusals:
        return _done(fingerprint, False, False, tuple(refusals), reason, tuple(notes), (), net)
    leverages: list[PlannedLeverage] = []
    pool = load_pool()
    for leg, cl_ord_id in zip(command.legs, ids, strict=True):
        inst_id = leg.inst_id
        row = pool.by_inst_id.get(inst_id)
        if row is None or not row.tradable:
            refusals.append(f"{inst_id} is not a tradable candidate-pool name")
            continue
        if leg.side not in {"buy", "sell"}:
            refusals.append(f"{inst_id} place requires side buy or sell")
            continue
        if inst_id in seen_open:
            refusals.append(f"{inst_id} is already open; size is not increased")
            continue
        if inst_id in _live_order_legs(view, state):
            refusals.append(f"{inst_id} already has a live order; no second order was sent")
            continue
        size = _size(leg.sz)
        priced = _priced(view, command, inst_id, leg.side, age)
        if isinstance(priced, str):
            refusals.append(priced)
            continue
        mark, instrument, price = priced
        if size is None or not _lot_ok(size, instrument):
            refusals.append(f"{inst_id} size is not a multiple of the instrument lot")
            continue
        if view.levers.get(inst_id) != format(LEVERAGE, "f"):
            leverages.append(PlannedLeverage(inst_id, format(LEVERAGE, "f"), TD_MODE))
            notes.append(f"set isolated leverage {format(LEVERAGE, 'f')} on {inst_id} before the order")
        notional = mark.mark_px * instrument.ct_val * size
        margin = notional / LEVERAGE
        try:
            assert_order_margin(book, inst_id, float(margin), open_margins, gate_on=False)
        except RiskLimitError as exc:
            refusals.append(str(exc))
            continue
        open_margins[inst_id] = open_margins.get(inst_id, 0.0) + float(margin)
        notionals.append(notional)
        direction = "long" if leg.side == "buy" else "short"
        orders.append(
            PlannedOrder(
                inst_id=inst_id,
                side=leg.side,
                sz=_dec_text(size),
                px=price,
                ord_type=str(command.policy.entry_ord_type),
                td_mode=TD_MODE,
                reduce_only=False,
                pos_side=_pos_side(view.pos_mode, direction, close=False),
                cl_ord_id=cl_ord_id,
                margin_usd=format(margin, "f"),
                intent="place",
            )
        )
    if not refusals and notionals:
        gross = sum(notionals, Decimal("0"))
        refusals.extend(cap_problems(gross, gross / LEVERAGE))
    if refusals:
        return _done(fingerprint, False, False, tuple(refusals), reason, tuple(notes), (), net)
    sendable = _permission_allows_send(view)
    return _done(
        fingerprint,
        True,
        sendable,
        (),
        reason,
        tuple(notes),
        tuple(orders),
        net,
        leverages=tuple(leverages),
    )


def _plan_close(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState,
    reason: str | None,
    net: Decimal | None,
    exposed: Mapping[str, Decimal] | None,
    fingerprint: str,
) -> CommandResult:
    if exposed is None:
        return _done(fingerprint, False, False, ("position is not a candidate-pool position",), reason, (), (), net)
    refusals: list[str] = []
    orders: list[PlannedOrder] = []
    age = command.policy.max_input_age_ms or 0
    ids = _next_ids(state.submitted_ids, len(command.legs))
    blocked = _live_order_legs(view, state)
    pool = load_pool()
    try:
        close_type = resolve_order_type(command.close_ord_type, close=True)
    except ChaseError as exc:
        return _done(fingerprint, False, False, (str(exc),), reason, (), (), net)
    for leg, cl_ord_id in zip(command.legs, ids, strict=True):
        inst_id = leg.inst_id
        row = pool.by_inst_id.get(inst_id)
        if row is None or not row.tradable:
            refusals.append(f"{inst_id} is not a tradable candidate-pool name")
            continue
        signed = exposed.get(inst_id, Decimal("0"))
        if signed == 0:
            refusals.append(f"{inst_id} is not an open position to reduce")
            continue
        if inst_id in blocked:
            refusals.append(blocked[inst_id])
            continue
        instrument = view.instruments.get(inst_id)
        if instrument is None:
            refusals.append(f"{inst_id} instrument is missing")
            continue
        sized = _reducible(abs(signed), instrument.lot_sz, instrument.min_sz)
        requested = _size(leg.sz)
        if not isinstance(sized, Decimal) or requested is None or requested > sized or not _lot_ok(requested, instrument):
            refusals.append(f"{inst_id} close size is not a reducible lot at or under {sized}")
            continue
        close_side = "sell" if signed > 0 else "buy"
        priced = _priced(view, command, inst_id, close_side, age)
        if isinstance(priced, str):
            refusals.append(priced)
            continue
        _mark, _instrument, price = priced
        position = _position_row(view.positions, inst_id)
        if position is None:
            refusals.append(f"{inst_id} position disappeared before the close")
            continue
        pos_side = _close_pos_side(position)
        if pos_side is None:
            refusals.append(f"{inst_id} position side is not usable")
            continue
        orders.append(
            PlannedOrder(
                inst_id=inst_id,
                side=close_side,
                sz=_dec_text(requested),
                px=price,
                ord_type=close_type,
                td_mode=TD_MODE,
                reduce_only=True,
                pos_side=pos_side,
                cl_ord_id=cl_ord_id,
                margin_usd=None,
                intent="close",
            )
        )
    if refusals:
        return _done(fingerprint, False, False, tuple(refusals), reason, (), (), net)
    return _done(fingerprint, True, True, (), reason, (), tuple(orders), net)


def _plan_cancel(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState,
    reason: str | None,
    net: Decimal | None,
    fingerprint: str,
) -> CommandResult:
    by_id = {row.cl_ord_id: row for row in view.pending}
    refusals: list[str] = []
    orders: list[PlannedOrder] = []
    for cl_ord_id in command.client_order_ids:
        row = by_id.get(cl_ord_id)
        if row is None or row.inst_id not in load_pool().by_inst_id:
            refusals.append(f"{cl_ord_id} is not a pending candidate-pool order")
            continue
        orders.append(
            PlannedOrder(
                inst_id=row.inst_id,
                side=row.side,
                sz=_dec_text(row.sz),
                px="",
                ord_type="",
                td_mode="",
                reduce_only=False,
                pos_side="",
                cl_ord_id=cl_ord_id,
                margin_usd=None,
                intent="cancel",
            )
        )
    if refusals:
        return _done(fingerprint, False, False, tuple(refusals), reason, (), (), net)
    return _done(fingerprint, True, True, (), reason, (), tuple(orders), net)


def _plan_step(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState,
    reason: str | None,
    net: Decimal | None,
    exposed: Mapping[str, Decimal] | None,
    fingerprint: str,
) -> CommandResult:
    if exposed is None:
        return _done(
            fingerprint,
            False,
            False,
            ("position is not a candidate-pool position",),
            "position is not a candidate-pool position",
            (),
            (),
            net,
        )
    open_book = any(qty != 0 for qty in exposed.values())
    live = _live_order_legs(view, state)
    if reason is None and not open_book and not live:
        return _done(fingerprint, True, False, (), None, ("flat",), (), net)
    if reason is None:
        notes = tuple(live.values())
        return _done(fingerprint, True, False, (), None, notes or ("trigger is not hit",), (), net)
    exhausted = state.close_attempts >= int(command.policy.max_close_attempts or 0)
    notes = [reason]
    orders: list[PlannedOrder] = []
    for row in view.pending:
        if row.cl_ord_id in state.submitted_ids and row.cl_ord_id.startswith(CLIENT_PREFIX):
            orders.append(
                PlannedOrder(
                    inst_id=row.inst_id,
                    side=row.side,
                    sz=_dec_text(row.sz),
                    px="",
                    ord_type="",
                    td_mode="",
                    reduce_only=False,
                    pos_side="",
                    cl_ord_id=row.cl_ord_id,
                    margin_usd=None,
                    intent="cancel",
                )
            )
    age = command.policy.max_input_age_ms or 0
    open_names = [inst for inst, qty in exposed.items() if qty != 0]
    ids = _next_ids(state.submitted_ids, len(open_names))
    cursor = 0
    close_type = load_trading().close_order_type
    for inst_id in open_names:
        signed = exposed[inst_id]
        if inst_id in live:
            notes.append(live[inst_id])
            continue
        instrument = view.instruments.get(inst_id)
        if instrument is None or inst_id not in view.marks:
            notes.append(f"{inst_id} quote is stale or missing; no close price was sent")
            continue
        if not _mark_fresh(view, command.policy, inst_id):
            notes.append(f"{inst_id} quote is stale or missing; no close price was sent")
            continue
        sized = _reducible(abs(signed), instrument.lot_sz, instrument.min_sz)
        if sized == "dust":
            notes.append(f"{inst_id} remainder is below the lot and was not rounded up")
            continue
        if not isinstance(sized, Decimal):
            notes.append(f"{inst_id} close size is not usable")
            continue
        close_side = "sell" if signed > 0 else "buy"
        priced = _priced(view, command, inst_id, close_side, age)
        if isinstance(priced, str):
            notes.append(priced)
            continue
        _mark, _instrument, price = priced
        position = _position_row(view.positions, inst_id)
        pos_side = None if position is None else _close_pos_side(position)
        if pos_side is None:
            notes.append(f"{inst_id} position side is not usable")
            continue
        orders.append(
            PlannedOrder(
                inst_id=inst_id,
                side=close_side,
                sz=_dec_text(sized),
                px=price,
                ord_type=close_type,
                td_mode=TD_MODE,
                reduce_only=True,
                pos_side=pos_side,
                cl_ord_id=ids[cursor],
                margin_usd=None,
                intent="close",
            )
        )
        cursor += 1
    sendable = bool(orders) and not exhausted
    if exhausted:
        notes.append("close attempts exhausted; step will not send more orders")
    return _done(fingerprint, True, sendable, (), reason, tuple(notes), tuple(orders), net)


def _plan_chase(
    command: OperatorCommand,
    view: BookView,
    state: RuntimeState,
    reason: str | None,
    net: Decimal | None,
    exposed: Mapping[str, Decimal] | None,
    fingerprint: str,
) -> CommandResult:
    if exposed is None:
        return _done(fingerprint, False, False, ("position is not a candidate-pool position",), reason, (), (), net)
    if reason is not None:
        return _done(fingerprint, False, False, (f"chase refused while {reason}",), reason, (), (), net)
    try:
        seconds = resolve_chase_seconds(command.chase_seconds)
    except ChaseError as exc:
        return _done(fingerprint, False, False, (str(exc),), reason, (), (), net)
    notes = [f"chase for {seconds} seconds; residual is cancelled at the window"]
    orders: list[PlannedOrder] = []
    hanging = False
    age = command.policy.max_input_age_ms or 0
    pool = load_pool()
    for leg in command.legs:
        row = pool.by_inst_id.get(leg.inst_id)
        if row is None or not row.tradable:
            return _done(fingerprint, False, False, (f"{leg.inst_id} is not a tradable candidate-pool name",), reason, (), (), net)
        signed = exposed.get(leg.inst_id, Decimal("0"))
        reduce_only = signed != 0
        if reduce_only:
            side = "sell" if signed > 0 else "buy"
            pos_side = ""
            position = _position_row(view.positions, leg.inst_id)
            if position is not None:
                found = _close_pos_side(position)
                pos_side = "" if found is None else found
        else:
            if leg.side not in {"buy", "sell"}:
                return _done(fingerprint, False, False, (f"{leg.inst_id} chase requires side buy or sell",), reason, (), (), net)
            side = leg.side
            direction = "long" if side == "buy" else "short"
            pos_side = _pos_side(view.pos_mode, direction, close=False)
        instrument = view.instruments.get(leg.inst_id)
        mark = view.marks.get(leg.inst_id)
        if instrument is None or mark is None:
            return _done(fingerprint, False, False, (f"{leg.inst_id} quote is stale or missing; no price was sent",), reason, (), (), net)
        size = _size(leg.sz)
        if size is None or not _lot_ok(size, instrument):
            return _done(fingerprint, False, False, (f"{leg.inst_id} size is not a multiple of the instrument lot",), reason, (), (), net)
        slip = command.policy.max_slippage_fraction
        if slip is None or age <= 0:
            return _done(fingerprint, False, False, ("slippage cap missing",), reason, (), (), net)
        try:
            ord_type = resolve_order_type(command.policy.entry_ord_type, close=reduce_only)
        except ChaseError as exc:
            return _done(fingerprint, False, False, (str(exc),), reason, (), (), net)
        spec = ChaseSpec(
            inst_id=leg.inst_id,
            side=side,
            sz=_dec_text(size),
            ord_type=ord_type,
            seconds=seconds,
            slippage=slip,
            max_input_age_ms=age,
            td_mode=TD_MODE,
            reduce_only=reduce_only,
            pos_side=pos_side,
            tick=instrument.tick_sz,
            lot=instrument.lot_sz,
            min_sz=instrument.min_sz,
            start_ms=view.now_ms,
        )
        quote = ChaseQuote(view.now_ms, mark.mark_px, mark.exchange_ts_ms, mark.observed_ms, Decimal("0"), True)
        try:
            report = run_chase(spec, (quote,))
        except ChaseError as exc:
            return _done(fingerprint, False, False, (str(exc),), reason, (), (), net)
        if report.hanging:
            hanging = True
        for action in report.actions:
            orders.append(
                PlannedOrder(
                    inst_id=action.inst_id,
                    side=action.side,
                    sz=action.sz,
                    px=action.px,
                    ord_type=action.ord_type,
                    td_mode=action.td_mode,
                    reduce_only=action.reduce_only,
                    pos_side=action.pos_side,
                    cl_ord_id=action.cl_ord_id,
                    margin_usd=None,
                    intent="cancel" if action.kind == "cancel" else "place",
                )
            )
        del state
    if hanging:
        notes.append("chase stopped because a cancel was not acknowledged; no replacement was planned")
    return _done(
        fingerprint,
        True,
        not hanging,
        (),
        reason,
        tuple(notes),
        tuple(orders),
        net,
        chase_seconds=seconds,
        hanging=hanging,
    )


def _safety(
    view: BookView,
    policy: PilotPolicy,
    baseline: int | None,
) -> tuple[str | None, Decimal | None, dict[str, Decimal] | None]:
    exposed = _signed(view.positions)
    if exposed is None:
        return "position is not a candidate-pool position", None, None
    if not any(qty != 0 for qty in exposed.values()):
        return None, Decimal("0"), exposed
    if baseline is None or view.bills is None:
        return "pnl ledger is incomplete; loss is not treated as zero", None, exposed
    try:
        breakdown = _ledger_net_pnl(
            inst_ids=frozenset(exposed),
            unrealized_by_inst={inst: _upl(view.positions, inst) for inst in exposed},
            bills=tuple(
                BillInput(row.bill_id, row.inst_id, row.bill_type, row.ts_ms, row.pnl, row.fee, row.ccy)
                for row in view.bills
            ),
            baseline_ms=baseline,
            loss_trigger=NET_LOSS_TRIGGER_USDT,
        )
    except PnlInputError as exc:
        return f"pnl inputs are not usable: {exc}", None, exposed
    if breakdown.saw_liquidation:
        return "exchange liquidation or ADL bill; remaining legs are unwound", breakdown.net, exposed
    if breakdown.trigger_hit:
        return (
            f"combined net pnl reached the -{NET_LOSS_TRIGGER_USDT} USDT exit trigger",
            breakdown.net,
            exposed,
        )
    for inst_id, signed in exposed.items():
        if signed == 0:
            continue
        # A stale quote is not an exit by itself. The pinned controller drops
        # it and will not invent a close price. A fresh quote with no stop is.
        if not _mark_fresh(view, policy, inst_id):
            continue
        mark = view.marks[inst_id]
        stop = _stop_for(view, policy, inst_id, signed)
        if stop is None:
            return f"leg protection for {inst_id} is not verifiable", breakdown.net, exposed
        if signed > 0 and mark.mark_px <= stop:
            return f"leg stop on {inst_id}", breakdown.net, exposed
        if signed < 0 and mark.mark_px >= stop:
            return f"leg stop on {inst_id}", breakdown.net, exposed
    return None, breakdown.net, exposed


def _stop_for(view: BookView, policy: PilotPolicy, inst_id: str, signed: Decimal) -> Decimal | None:
    direction = "long" if signed > 0 else "short"
    position = _position_row(view.positions, inst_id)
    mark = view.marks.get(inst_id)
    fraction = policy.distance_to_liq_fraction
    if position is None or position.avg_px is None or mark is None or fraction is None:
        return None
    fee = view.fees.get(inst_id)
    instrument = view.instruments.get(inst_id)
    mmr = view.mmrs.get(inst_id)
    projected = None
    if fee is not None and mmr is not None and instrument is not None and fee.group_id == instrument.group_id:
        try:
            projected = project_isolated_liq(
                direction=direction,
                avg_px=position.avg_px,
                pos=abs(signed),
                ct_val=instrument.ct_val,
                mmr=mmr,
                taker_commission=commission_rate(fee.taker),
            )
        except PnlInputError:
            projected = None
    reference = _conservative_liq(direction, projected, position.liq_px, mark.mark_px)
    if reference is None:
        return None
    try:
        return stop_price(
            direction=direction,
            entry=position.avg_px,
            liq=reference,
            distance_fraction=fraction,
        )
    except PnlInputError:
        return None


def _priced(
    view: BookView,
    command: OperatorCommand,
    inst_id: str,
    side: str,
    age: int,
) -> tuple[MarkSnap, InstrumentSnap, str] | str:
    if not _mark_fresh(view, command.policy, inst_id):
        return f"{inst_id} quote is stale or missing; no price was sent"
    mark = view.marks[inst_id]
    instrument = view.instruments.get(inst_id)
    if instrument is None or not _fresh(instrument.observed_ms, None, view.now_ms, age):
        return f"{inst_id} instrument is missing"
    problems = _instrument_problems(instrument)
    if problems:
        return f"{inst_id} " + "; ".join(problems)
    slip = command.policy.max_slippage_fraction
    if slip is None:
        return "slippage cap missing"
    try:
        price = protected_limit_px(side=side, mark=mark.mark_px, slippage=slip, tick=instrument.tick_sz)
    except PnlInputError as exc:
        return f"{inst_id} price was not sent: {exc}"
    return mark, instrument, price


def _mark_fresh(view: BookView, policy: PilotPolicy, inst_id: str) -> bool:
    mark = view.marks.get(inst_id)
    age = policy.max_input_age_ms
    if mark is None or age is None:
        return False
    return _fresh(mark.observed_ms, mark.exchange_ts_ms, view.now_ms, age)


def _existing_margin(view: BookView, inst_id: str, qty: Decimal) -> Decimal | None:
    mark = view.marks.get(inst_id)
    instrument = view.instruments.get(inst_id)
    if mark is None or instrument is None:
        return None
    if mark.mark_px <= 0 or instrument.ct_val <= 0 or qty <= 0:
        return None
    return mark.mark_px * instrument.ct_val * qty / LEVERAGE


def _signed(positions: tuple[PositionSnap, ...]) -> dict[str, Decimal] | None:
    pool = load_pool().by_inst_id
    signed: dict[str, Decimal] = {}
    for row in positions:
        if row.pos == 0:
            continue
        if row.inst_id not in pool:
            return None
        if row.pos_side == "short":
            qty = -abs(row.pos)
        elif row.pos_side == "long":
            qty = abs(row.pos)
        elif row.pos_side in {"", "net"}:
            qty = row.pos
        else:
            return None
        if row.inst_id in signed:
            return None
        signed[row.inst_id] = qty
    return signed


def _upl(positions: tuple[PositionSnap, ...], inst_id: str) -> Decimal:
    for row in positions:
        if row.inst_id == inst_id and row.pos != 0:
            return row.upl
    return Decimal("0")


def _position_row(positions: tuple[PositionSnap, ...], inst_id: str) -> PositionSnap | None:
    rows = [row for row in positions if row.inst_id == inst_id and row.pos != 0]
    if len(rows) != 1:
        return None
    return rows[0]


def _close_pos_side(position: PositionSnap) -> str | None:
    if position.pos_side in {"long", "short"}:
        return position.pos_side
    if position.pos_side in {"", "net"}:
        return ""
    return None


def _live_order_legs(view: BookView, state: RuntimeState) -> dict[str, str]:
    found: dict[str, str] = {}
    for row in view.pending:
        if row.inst_id not in load_pool().by_inst_id or row.inst_id in found:
            continue
        if row.inst_id not in load_pool().by_inst_id:
            continue
        if row.cl_ord_id in state.submitted_ids and row.cl_ord_id.startswith(CLIENT_PREFIX):
            found[row.inst_id] = (
                f"{row.inst_id} still has live order {row.cl_ord_id}; no second order was sent"
            )
        else:
            found[row.inst_id] = (
                f"{row.inst_id} has an unknown live order; it was not cancelled and no second order was sent"
            )
    return found


def _command_refusals(command: OperatorCommand) -> list[str]:
    refusals: list[str] = []
    operator = command.operator.strip()
    if not operator or len(operator) > 80 or any(ord(ch) < 32 for ch in operator):
        refusals.append("operator command requires an explicit operator name")
    if command.verb == "step":
        if command.legs or command.client_order_ids:
            refusals.append("step takes no legs and no client order ids")
    elif command.verb == "cancel":
        if command.legs or not command.client_order_ids:
            refusals.append("cancel takes client order ids and no legs")
        if len(command.client_order_ids) > len(load_pool().instruments):
            refusals.append("cancel list is longer than the candidate pool")
    else:
        if command.client_order_ids or not command.legs:
            refusals.append(f"{command.verb} takes legs and no client order ids")
        if len(command.legs) > len(load_pool().instruments):
            refusals.append("basket is larger than the candidate pool")
        names = [leg.inst_id for leg in command.legs]
        if len(names) != len(set(names)):
            refusals.append("basket repeats an instrument")
    return refusals


def _baseline(command: OperatorCommand, view: BookView, state: RuntimeState) -> int | None:
    if command.baseline_ms is not None:
        return command.baseline_ms
    if state.baseline_ms is not None:
        return state.baseline_ms
    return view.baseline_ms


def _permission_allows_send(view: BookView) -> bool:
    tokens = {part.strip() for part in view.perm.split(",") if part.strip()}
    return "trade" in tokens


def _on_demand_problems(policy: PilotPolicy) -> tuple[str, ...]:
    kept: list[str] = []
    for item in policy_problems(policy):
        if item.startswith("limit_rest_steps is required"):
            continue
        kept.append(item)
    return tuple(kept)


def _coerce_leg(item: object) -> LegOrder:
    if isinstance(item, LegOrder):
        return item
    if isinstance(item, tuple) and len(item) == 2:
        return LegOrder(str(item[0]), str(item[1]), "")
    if isinstance(item, tuple) and len(item) == 3:
        return LegOrder(str(item[0]), str(item[2]), str(item[1]))
    raise OnDemandError("leg must be inst and size, with an optional side")


def _lot_ok(size: Decimal, instrument: InstrumentSnap) -> bool:
    if size <= 0 or instrument.lot_sz <= 0 or instrument.min_sz <= 0:
        return False
    return size >= instrument.min_sz and size % instrument.lot_sz == 0


def _reducible(qty: Decimal, lot: Decimal, min_sz: Decimal) -> Decimal | str:
    return _closable(qty, qty, lot, min_sz)


def _size(value: str) -> Decimal | None:
    text = str(value).strip()
    if not text or text.startswith("+") or "e" in text.lower():
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    if not number.is_finite() or number <= 0:
        return None
    return number


def _next_ids(existing: frozenset[str], count: int) -> tuple[str, ...]:
    used = 0
    for item in existing:
        if not item.startswith(CLIENT_PREFIX):
            continue
        suffix = item[len(CLIENT_PREFIX) :]
        if suffix.isdigit():
            used = max(used, int(suffix))
    return tuple(f"{CLIENT_PREFIX}{used + offset:04d}" for offset in range(1, count + 1))


def _assert_sendable(order: PlannedOrder) -> None:
    row = load_pool().by_inst_id.get(order.inst_id)
    if row is None:
        raise OnDemandError("refusing a name outside the candidate pool")
    if order.intent == "cancel":
        if not order.cl_ord_id:
            raise OnDemandError("refusing to cancel without an order id")
        return
    if order.td_mode != TD_MODE:
        raise OnDemandError("refusing an order that is not isolated")
    if order.ord_type not in load_trading().live_order_types:
        raise OnDemandError("refusing an order type that is not limit or ioc")
    if order.intent == "close":
        if order.reduce_only is not True or order.side not in {"buy", "sell"}:
            raise OnDemandError("close is not a reduce-only close")
        return
    if order.intent in {"place", "chase"}:
        if order.reduce_only or order.side not in {"buy", "sell"}:
            raise OnDemandError("place is not a pool open")
        return
    raise OnDemandError("refusing an unknown order intent")


def _dispatch(sender: Any, order: PlannedOrder) -> None:
    if order.intent == "cancel":
        sender.cancel(order.inst_id, order.cl_ord_id)
        return
    sender.place(
        OrderRequest(
            inst_id=order.inst_id,
            side=order.side,
            sz=order.sz,
            px=order.px,
            ord_type=order.ord_type,
            reduce_only=order.reduce_only,
            pos_side=order.pos_side,
            cl_ord_id=order.cl_ord_id,
            margin_usd=order.margin_usd,
            intent=order.intent,
        )
    )


def _load_state(path: Path | None, policy: PilotPolicy, policy_path: Path | None) -> RuntimeState:
    if path is None or not path.exists():
        return RuntimeState()
    try:
        audit = load_audit(path, plan_id=PLAN_ID, policy_fingerprint=runtime_fingerprint(policy))
    except AuditError as exc:
        raise OnDemandError(str(exc)) from exc
    load_binding(policy_path)
    return _state_from_audit(audit)


def _open_audit(path: Path, policy: PilotPolicy, policy_path: Path | None) -> RecoveryAudit:
    load_binding(policy_path)
    fingerprint = runtime_fingerprint(policy)
    if path.exists():
        try:
            return load_audit(path, plan_id=PLAN_ID, policy_fingerprint=fingerprint)
        except AuditError as exc:
            raise OnDemandError(str(exc)) from exc
    try:
        return create_audit(path, plan_id=PLAN_ID, policy_fingerprint=fingerprint)
    except AuditError as exc:
        raise OnDemandError(str(exc)) from exc


def _state_from_audit(audit: RecoveryAudit) -> RuntimeState:
    return RuntimeState(
        baseline_ms=audit.baseline_ms,
        submitted_ids=frozenset(row.cl_ord_id for row in audit.orders if row.submitted),
        close_attempts=audit.close_attempts,
        phase=audit.phase,
    )


def _empty(fingerprint: str, refusals: list[str]) -> CommandResult:
    return _done(fingerprint, False, False, tuple(refusals), None, (), (), None)


def _refuse(result: CommandResult, reason: str) -> CommandResult:
    return replace(result, accepted=False, sendable=False, sent=False, refusals=result.refusals + (reason,))


def _done(
    fingerprint: str,
    accepted: bool,
    sendable: bool,
    refusals: tuple[str, ...],
    reason: str | None,
    notes: tuple[str, ...],
    orders: tuple[PlannedOrder, ...],
    net: Decimal | None,
    *,
    leverages: tuple[PlannedLeverage, ...] = (),
    chase_seconds: int | None = None,
    hanging: bool = False,
) -> CommandResult:
    return CommandResult(
        accepted=accepted,
        sendable=sendable and accepted and bool(orders),
        sent=False,
        refusals=refusals,
        safety_reason=reason,
        notes=notes,
        orders=orders if accepted else (),
        net_pnl=None if net is None else format(net, "f"),
        binding_fingerprint=fingerprint,
        leverages=leverages if accepted else (),
        chase_seconds=chase_seconds,
        hanging=hanging,
    )


def _order_json(order: PlannedOrder) -> dict[str, object]:
    return {
        "cl_ord_id": order.cl_ord_id,
        "inst_id": order.inst_id,
        "intent": order.intent,
        "margin_usd": order.margin_usd,
        "ord_type": order.ord_type,
        "pos_side": order.pos_side,
        "px": order.px,
        "reduce_only": order.reduce_only,
        "side": order.side,
        "sz": order.sz,
        "td_mode": order.td_mode,
    }


def _view_from_mapping(raw: Mapping[str, Any]) -> BookView:
    try:
        now_ms = _required_int(raw, "now_ms")
        account_observed = _required_int(raw, "account_observed_ms")
        positions = tuple(_position(row) for row in _list(raw, "positions"))
        pending = tuple(_pending(row) for row in _list(raw, "pending"))
        marks = {inst: _mark(inst, row) for inst, row in _map(raw, "marks").items()}
        instruments = {inst: _instrument(row) for inst, row in _map(raw, "instruments").items()}
        fees = {inst: _fee(row) for inst, row in _map(raw, "fees").items()}
        mmrs = {inst: _decimal_value(value, "mmr") for inst, value in _map(raw, "mmrs").items()}
        levers = {str(inst): str(value) for inst, value in _map(raw, "levers").items()}
        bills_raw = raw.get("bills")
        bills = None if bills_raw is None else tuple(_bill(row) for row in bills_raw)
        baseline = raw.get("baseline_ms")
        baseline_ms = None if baseline is None else _as_int(baseline, "baseline_ms")
    except (KeyError, TypeError, ValueError, OnDemandError) as exc:
        raise OnDemandError("book view is missing a required field") from exc
    return BookView(
        now_ms=now_ms,
        pos_mode=str(raw.get("pos_mode") or ""),
        acct_lv=str(raw.get("acct_lv") or ""),
        perm=str(raw.get("perm") or ""),
        account_observed_ms=account_observed,
        positions=positions,
        pending=pending,
        marks=marks,
        instruments=instruments,
        fees=fees,
        mmrs=mmrs,
        levers=levers,
        bills=bills,
        baseline_ms=baseline_ms,
    )


def _position(raw: Mapping[str, Any]) -> PositionSnap:
    avg = raw.get("avg_px")
    liq = raw.get("liq_px")
    return PositionSnap(
        inst_id=str(raw["inst_id"]),
        pos_side=str(raw.get("pos_side") or ""),
        pos=_decimal_value(raw["pos"], "pos"),
        avg_px=None if avg in (None, "") else _decimal_value(avg, "avg_px"),
        upl=_decimal_value(raw.get("upl", "0"), "upl"),
        liq_px=None if liq in (None, "") else _decimal_value(liq, "liq_px"),
        mgn_mode=str(raw.get("mgn_mode") or ""),
        observed_ms=_as_int(raw["observed_ms"], "observed_ms"),
    )


def _pending(raw: Mapping[str, Any]) -> OrderSnap:
    return OrderSnap(
        inst_id=str(raw["inst_id"]),
        cl_ord_id=str(raw["cl_ord_id"]),
        side=str(raw.get("side") or ""),
        sz=_decimal_value(raw["sz"], "sz"),
        acc_fill_sz=_decimal_value(raw.get("acc_fill_sz", "0"), "acc_fill_sz"),
        state=str(raw.get("state") or ""),
        observed_ms=_as_int(raw["observed_ms"], "observed_ms"),
    )


def _mark(inst_id: str, raw: Mapping[str, Any]) -> MarkSnap:
    del inst_id
    return MarkSnap(
        _decimal_value(raw["mark_px"], "mark_px"),
        _as_int(raw["exchange_ts_ms"], "exchange_ts_ms"),
        _as_int(raw["observed_ms"], "observed_ms"),
    )


def _instrument(raw: Mapping[str, Any]) -> InstrumentSnap:
    return InstrumentSnap(
        ct_val=_decimal_value(raw["ct_val"], "ct_val"),
        ct_mult=str(raw.get("ct_mult") or ""),
        ct_type=str(raw.get("ct_type") or ""),
        settle_ccy=str(raw.get("settle_ccy") or ""),
        state=str(raw.get("state") or ""),
        tick_sz=_decimal_value(raw["tick_sz"], "tick_sz"),
        lot_sz=_decimal_value(raw["lot_sz"], "lot_sz"),
        min_sz=_decimal_value(raw["min_sz"], "min_sz"),
        group_id=str(raw.get("group_id") or ""),
        observed_ms=_as_int(raw["observed_ms"], "observed_ms"),
    )


def _fee(raw: Mapping[str, Any]) -> FeeSnap:
    return FeeSnap(
        _decimal_value(raw["taker"], "taker"),
        str(raw.get("level") or ""),
        str(raw.get("group_id") or ""),
        _as_int(raw["ts_ms"], "ts_ms"),
        _as_int(raw["observed_ms"], "observed_ms"),
    )


def _bill(raw: Mapping[str, Any]) -> BillSnap:
    return BillSnap(
        str(raw["bill_id"]),
        str(raw["inst_id"]),
        str(raw["bill_type"]),
        _as_int(raw["ts_ms"], "ts_ms"),
        _decimal_value(raw.get("pnl", "0"), "pnl"),
        _decimal_value(raw.get("fee", "0"), "fee"),
        str(raw.get("ccy") or ""),
    )


def _list(raw: Mapping[str, Any], key: str) -> list[Any]:
    value = raw[key]
    if not isinstance(value, list):
        raise OnDemandError(f"{key} is not a list")
    return value


def _map(raw: Mapping[str, Any], key: str) -> dict[str, Any]:
    value = raw[key]
    if not isinstance(value, dict):
        raise OnDemandError(f"{key} is not an object")
    return value


def _required_int(raw: Mapping[str, Any], key: str) -> int:
    return _as_int(raw[key], key)


def _as_int(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise OnDemandError(f"{label} is not an integer")
    return value


def _decimal_value(value: object, label: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise OnDemandError(f"{label} is not a decimal") from exc
    if not number.is_finite():
        raise OnDemandError(f"{label} is not finite")
    return number
