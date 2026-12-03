"""On-demand basket commands beside the pinned selected-plan controller.

The pinned controller (``PilotController``) opens only inside
``enter(send_orders=True)`` and sends reduce-only closes only after ``step``
sees the combined-loss trigger, a leg stop, a liquidation or ADL bill, or an
incomplete ledger. It has no owner place, cancel, or flatten. This module is
that missing command. It does not edit the controller, its policy constants,
or ``policy_fingerprint``.

Every place, cancel, and close needs an explicit operator command. The
default is a dry run: nothing is sent and the recovery file is not written.
``--live`` with the confirm token is the only send switch, and it still does
not set ``OKX_LIVE_TRADE``.

The $7 trigger and the leg stops stay in force on top of those commands.
A place is refused while either would already unwind the book. ``step``
still plans that same reduce-only flatten. It does not open risk.

Names, sizes, isolated 2x, and the 30 / 15 caps come from ``pilot_policy``.
This module does not add a contract. Closes are reduce-only, including the
buy that flattens a QQQ short.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Mapping

from tools.okx.errors import RiskLimitError
from tools.okx.guards import assert_order_margin, load_cap_book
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
    GROSS_CAP_USDT,
    INITIAL_MARGIN_CAP_USDT,
    LEVERAGE,
    LOT_STEP,
    NET_LOSS_TRIGGER_USDT,
    PILOT_LEG,
    PILOT_LEGS,
    TD_MODE,
    BillInput,
    PilotPolicy,
    PnlInputError,
    cap_problems,
    commission_rate,
    net_pnl,
    policy_fingerprint,
    policy_problems,
    project_isolated_liq,
    protected_limit_px,
    stop_price,
)
from tools.okx.pilot_policy import PLAN_ID as SOURCE_PLAN_ID
from tools.okx.recovery import (
    AuditError,
    AuditOrder,
    RecoveryAudit,
    create_audit,
    load_audit,
    save_audit,
)

PLAN_ID = "on-demand-usdt-swap"
CLIENT_PREFIX = "APLOD"
SEND_LIVE = "send-live"
POLICY_PATH = Path(__file__).with_name("on_demand_policy.json")
BINDING_SCHEMA = 1
VIEW_SCHEMA = 1

_VERBS = frozenset({"place", "cancel", "close", "step"})


class OnDemandError(Exception):
    """The policy file or the command cannot be used. Nothing was sent."""


@dataclass(frozen=True, slots=True)
class OperatorCommand:
    """One explicit instruction. ``live`` defaults off."""

    verb: str
    operator: str
    policy: PilotPolicy
    legs: tuple[tuple[str, str], ...] = ()
    client_order_ids: tuple[str, ...] = ()
    live: bool = False
    confirm: str = ""
    baseline_ms: int | None = None

    def __post_init__(self) -> None:
        if self.verb not in _VERBS:
            raise OnDemandError("verb must be place, cancel, close, or step")
        if not isinstance(self.live, bool):
            raise OnDemandError("live must be a bool")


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


def binding_document() -> dict[str, object]:
    """Caps and names taken from the pinned policy. Not a second set of numbers."""
    return {
        "gross_cap_usdt": format(GROSS_CAP_USDT, "f"),
        "initial_margin_cap_usdt": format(INITIAL_MARGIN_CAP_USDT, "f"),
        "leverage": format(LEVERAGE, "f"),
        "legs": [
            {
                "close_side": leg.close_side,
                "inst_id": leg.inst_id,
                "max_sz": leg.sz,
                "open_side": leg.open_side,
            }
            for leg in PILOT_LEGS
        ],
        "lot_step": format(LOT_STEP, "f"),
        "net_loss_trigger_usdt": format(NET_LOSS_TRIGGER_USDT, "f"),
        "schema": BINDING_SCHEMA,
        "source_plan_id": SOURCE_PLAN_ID,
        "td_mode": TD_MODE,
    }


def binding_fingerprint() -> str:
    payload = json.dumps(binding_document(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def load_binding(path: Path | None = None) -> str:
    """Return the binding fingerprint, or refuse if the durable file drifted."""
    policy_path = POLICY_PATH if path is None else path
    expected = binding_document()
    fingerprint = binding_fingerprint()
    try:
        raw = json.loads(policy_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OnDemandError("on-demand policy file cannot be read") from exc
    if not isinstance(raw, dict):
        raise OnDemandError("on-demand policy file is not an object")
    body = raw.get("binding")
    if body != expected or raw.get("fingerprint") != fingerprint:
        raise OnDemandError(
            "on-demand policy file does not match the pinned cap fingerprint"
        )
    return fingerprint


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
    problems = policy_problems(command.policy)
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
    if command.verb in {"close", "step"}:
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


def view_from_book(book: Any, *, now_ms: int, baseline_ms: int | None) -> BookView:
    """Read one snapshot through the selected-plan book. Does not place."""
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
    for leg in PILOT_LEGS:
        marks[leg.inst_id] = book.mark(leg.inst_id)
        instruments[leg.inst_id] = book.instrument(leg.inst_id)
        fees[leg.inst_id] = book.fee(leg.inst_id)
        tier = _matching_tier(tuple(book.tiers(leg.inst_id)), leg.size)
        if tier is not None:
            mmrs[leg.inst_id] = tier.mmr
        found = _lever_for(tuple(book.leverage(leg.inst_id)), account.pos_mode, leg.direction)
        if found is not None:
            levers[leg.inst_id] = found
    bills: tuple[BillSnap, ...] | None = None
    if baseline_ms is not None:
        rows: list[BillSnap] = []
        for leg in PILOT_LEGS:
            rows.extend(tuple(book.bills(leg.inst_id, baseline_ms)))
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
        return _done(fingerprint, False, False, ("position sign does not match the selected plan",), reason, (), (), net)
    refusals: list[str] = []
    if view.acct_lv != "2":
        refusals.append("acctLv is not futures mode (2)")
    if view.pos_mode not in {"net_mode", "long_short_mode"}:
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
    for (inst_id, sz_text), cl_ord_id in zip(command.legs, ids, strict=True):
        leg = PILOT_LEG.get(inst_id)
        if leg is None:
            refusals.append(f"{inst_id} is outside the selected plan")
            continue
        if inst_id in seen_open:
            refusals.append(f"{inst_id} is already open; size is not increased")
            continue
        if inst_id in _live_order_legs(view, state):
            refusals.append(f"{inst_id} already has a live order; no second order was sent")
            continue
        size = _size(sz_text)
        if size is None or size != leg.size:
            refusals.append(f"{inst_id} place size must be the plan size {leg.sz}")
            continue
        priced = _priced(view, command, inst_id, leg.open_side, age)
        if isinstance(priced, str):
            refusals.append(priced)
            continue
        mark, instrument, price = priced
        if view.levers.get(inst_id) != "2":
            refusals.append(f"leverage is not isolated 2:{inst_id}")
            continue
        notional = mark.mark_px * instrument.ct_val * size
        margin = notional / LEVERAGE
        try:
            assert_order_margin(book, inst_id, float(margin), open_margins, gate_on=False)
        except RiskLimitError as exc:
            refusals.append(str(exc))
            continue
        open_margins[inst_id] = open_margins.get(inst_id, 0.0) + float(margin)
        notionals.append(notional)
        orders.append(
            PlannedOrder(
                inst_id=inst_id,
                side=leg.open_side,
                sz=leg.sz,
                px=price,
                ord_type=str(command.policy.entry_ord_type),
                td_mode=TD_MODE,
                reduce_only=False,
                pos_side=_pos_side(view.pos_mode, leg.direction, close=False),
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
    return _done(fingerprint, True, sendable, (), reason, tuple(notes), tuple(orders), net)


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
        return _done(fingerprint, False, False, ("position sign does not match the selected plan",), reason, (), (), net)
    refusals: list[str] = []
    orders: list[PlannedOrder] = []
    age = command.policy.max_input_age_ms or 0
    ids = _next_ids(state.submitted_ids, len(command.legs))
    blocked = _live_order_legs(view, state)
    for (inst_id, sz_text), cl_ord_id in zip(command.legs, ids, strict=True):
        leg = PILOT_LEG.get(inst_id)
        if leg is None:
            refusals.append(f"{inst_id} is outside the selected plan")
            continue
        signed = exposed.get(inst_id, Decimal("0"))
        if signed == 0 or (signed > 0) != (leg.direction == "long"):
            refusals.append(f"{inst_id} is not an open plan position to reduce")
            continue
        if inst_id in blocked:
            refusals.append(blocked[inst_id])
            continue
        instrument = view.instruments.get(inst_id)
        if instrument is None:
            refusals.append(f"{inst_id} instrument is missing")
            continue
        sized = _closable(abs(signed), leg.size, instrument.lot_sz, instrument.min_sz)
        requested = _size(sz_text)
        if not isinstance(sized, Decimal) or requested is None or requested != sized:
            refusals.append(f"{inst_id} close size is not the reducible lot {sized}")
            continue
        priced = _priced(view, command, inst_id, leg.close_side, age)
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
                side=leg.close_side,
                sz=_dec_text(sized),
                px=price,
                ord_type="ioc",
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
        if row is None or row.inst_id not in PILOT_LEG:
            refusals.append(f"{cl_ord_id} is not a pending selected-plan order")
            continue
        if cl_ord_id not in state.submitted_ids or not cl_ord_id.startswith(CLIENT_PREFIX):
            refusals.append(f"{cl_ord_id} was not submitted by this runtime and was not cancelled")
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
            ("position sign does not match the selected plan",),
            "position sign does not match the selected plan",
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
    ids = _next_ids(state.submitted_ids, len(PILOT_LEGS))
    cursor = 0
    for leg in PILOT_LEGS:
        signed = exposed.get(leg.inst_id, Decimal("0"))
        if signed == 0:
            continue
        if (signed > 0) != (leg.direction == "long"):
            notes.append(f"{leg.inst_id} exposure is the wrong direction")
            continue
        if leg.inst_id in live:
            notes.append(live[leg.inst_id])
            continue
        instrument = view.instruments.get(leg.inst_id)
        if instrument is None or leg.inst_id not in view.marks:
            notes.append(f"{leg.inst_id} quote is stale or missing; no close price was sent")
            continue
        if not _mark_fresh(view, command.policy, leg.inst_id):
            notes.append(f"{leg.inst_id} quote is stale or missing; no close price was sent")
            continue
        sized = _closable(abs(signed), leg.size, instrument.lot_sz, instrument.min_sz)
        if sized == "oversized":
            notes.append(f"{leg.inst_id} position is larger than the plan; it was not closed larger")
            continue
        if sized == "dust":
            notes.append(f"{leg.inst_id} remainder is below the lot and was not rounded up")
            continue
        if not isinstance(sized, Decimal):
            notes.append(f"{leg.inst_id} close size is not usable")
            continue
        priced = _priced(view, command, leg.inst_id, leg.close_side, age)
        if isinstance(priced, str):
            notes.append(priced)
            continue
        _mark, _instrument, price = priced
        position = _position_row(view.positions, leg.inst_id)
        pos_side = None if position is None else _close_pos_side(position)
        if pos_side is None:
            notes.append(f"{leg.inst_id} position side is not usable")
            continue
        orders.append(
            PlannedOrder(
                inst_id=leg.inst_id,
                side=leg.close_side,
                sz=_dec_text(sized),
                px=price,
                ord_type="ioc",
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


def _safety(
    view: BookView,
    policy: PilotPolicy,
    baseline: int | None,
) -> tuple[str | None, Decimal | None, dict[str, Decimal] | None]:
    exposed = _signed(view.positions)
    if exposed is None:
        return "position sign does not match the selected plan", None, None
    if not any(qty != 0 for qty in exposed.values()):
        return None, Decimal("0"), exposed
    if baseline is None or view.bills is None:
        return "pnl ledger is incomplete; loss is not treated as zero", None, exposed
    try:
        breakdown = net_pnl(
            unrealized_by_inst={inst: _upl(view.positions, inst) for inst in exposed},
            bills=tuple(
                BillInput(row.bill_id, row.inst_id, row.bill_type, row.ts_ms, row.pnl, row.fee, row.ccy)
                for row in view.bills
            ),
            baseline_ms=baseline,
        )
    except PnlInputError as exc:
        return f"pnl inputs are not usable: {exc}", None, exposed
    if breakdown.saw_liquidation:
        return "exchange liquidation or ADL bill; remaining legs are unwound", breakdown.net, exposed
    if breakdown.trigger_hit:
        return "combined net pnl reached the -7 USDT exit trigger", breakdown.net, exposed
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
    leg = PILOT_LEG[inst_id]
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
                direction=leg.direction,
                avg_px=position.avg_px,
                pos=abs(signed),
                ct_val=instrument.ct_val,
                mmr=mmr,
                taker_commission=commission_rate(fee.taker),
            )
        except PnlInputError:
            projected = None
    reference = _conservative_liq(leg.direction, projected, position.liq_px, mark.mark_px)
    if reference is None:
        return None
    try:
        return stop_price(
            direction=leg.direction,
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
    signed = {leg.inst_id: Decimal("0") for leg in PILOT_LEGS}
    for row in positions:
        if row.inst_id not in PILOT_LEG or row.pos == 0:
            continue
        if row.pos_side == "short":
            qty = -abs(row.pos)
        elif row.pos_side == "long":
            qty = abs(row.pos)
        elif row.pos_side in {"", "net"}:
            qty = row.pos
        else:
            return None
        if signed[row.inst_id] != 0:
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
        if row.inst_id not in PILOT_LEG or row.inst_id in found:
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
        if len(command.client_order_ids) > 8:
            refusals.append("cancel list is longer than the selected plan")
    else:
        if command.client_order_ids or not command.legs:
            refusals.append(f"{command.verb} takes legs and no client order ids")
        if len(command.legs) > len(PILOT_LEGS):
            refusals.append("basket is larger than the selected plan")
        names = [inst for inst, _sz in command.legs]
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
    leg = PILOT_LEG.get(order.inst_id)
    if leg is None:
        raise OnDemandError("refusing a name outside the selected plan")
    if order.intent == "cancel":
        if not order.cl_ord_id.startswith(CLIENT_PREFIX):
            raise OnDemandError("refusing to cancel an order this runtime did not submit")
        return
    if order.td_mode != TD_MODE:
        raise OnDemandError("refusing an order that is not isolated")
    if order.intent == "close":
        if order.reduce_only is not True or order.side != leg.close_side:
            raise OnDemandError("close is not a reduce-only plan close")
        return
    if order.intent == "place":
        if order.reduce_only or order.side != leg.open_side or order.sz != leg.sz:
            raise OnDemandError("place is not an exact plan open")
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
