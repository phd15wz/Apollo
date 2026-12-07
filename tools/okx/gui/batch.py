"""Target-share batch for the OKX Basket Dashboard.

Blank cells are not orders. An explicit 0 flattens that name. Deltas are
target minus current. The resulting book is checked against the caps in
``tools/okx/config`` before any send. Sending uses the existing place and
set-leverage guards. This module does not open a socket and does not set
``OKX_LIVE_TRADE``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Mapping

from tools.okx.chase import (
    ChaseAction,
    ChaseError,
    ChaseQuote,
    ChaseReport,
    ChaseSpec,
    apply_chase,
    resolve_chase_seconds,
    resolve_order_type,
    run_chase,
)
from tools.okx.errors import LiveTradingDisabled, RiskLimitError
from tools.okx.guards import (
    assert_live_place,
    assert_order_margin,
    assert_set_leverage_payload,
    load_cap_book,
)
from tools.okx.okx_config import load_operations, load_pool, load_risk, load_trading
from tools.okx.pilot_control import OrderRequest, _dec_text, _pos_side
from tools.okx.pilot_policy import PnlInputError, cap_problems, protected_limit_px


class BatchError(ValueError):
    """A target cell cannot be read. Nothing is sent."""


@dataclass(frozen=True, slots=True)
class NamePosition:
    """Signed contracts already on the book. ``upl`` is the official figure."""

    shares: Decimal
    upl: Decimal | None = None
    pos_side: str = ""
    lever: Decimal | None = None


@dataclass(frozen=True, slots=True)
class BatchOrder:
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
    current_shares: str
    target_shares: str
    delta: str
    style: str = "ioc"
    chase_seconds: str | None = None
    chase_group: int | None = None


@dataclass(frozen=True, slots=True)
class PlannedLeverage:
    inst_id: str
    lever: str
    mgn_mode: str


@dataclass(frozen=True, slots=True)
class BatchPlan:
    accepted: bool
    sendable: bool
    sent: bool
    dry_run: bool
    orders: tuple[BatchOrder, ...]
    leverages: tuple[PlannedLeverage, ...]
    refusals: tuple[str, ...]
    notes: tuple[str, ...]
    gross_usdt: str | None
    initial_margin_usdt: str | None
    net_pnl: str | None
    order_type: str


def plan_targets(
    targets: Mapping[str, object],
    positions: Mapping[str, NamePosition],
    marks: Mapping[str, Decimal],
    *,
    pos_mode: str,
    gate_on: bool = False,
    order_types: Mapping[str, object] | None = None,
    order_prices: Mapping[str, object] | None = None,
    chase_seconds: Mapping[str, object] | None = None,
) -> BatchPlan:
    """Plan the delta batch. Does not send and does not read the network.

    Each included name uses its own row type. The dashboard default is IOC.
    ``marks`` are official OKX mark prices. A last price is not an input.
    """
    risk = load_risk()
    trading = load_trading()
    ops = load_operations()
    pool = load_pool()
    order_type = "ioc"
    empty = _empty(order_type)
    styles = order_types or {}
    prices = order_prices or {}
    chases = chase_seconds or {}
    refusals: list[str] = []
    if trading.market_orders_live or "market" in trading.live_order_types:
        refusals.append("market orders are not used")
    if risk.leverage != int(risk.leverage):
        refusals.append("configured leverage is not a whole-number set-leverage value")
    elif int(risk.leverage) < 1 or int(risk.leverage) > risk.max_set_leverage:
        refusals.append("configured leverage is above the set-leverage ceiling")
    parsed: dict[str, Decimal] = {}
    for inst_id, raw in targets.items():
        if inst_id not in pool.by_inst_id:
            refusals.append(f"{inst_id} is not a candidate-pool name")
            continue
        try:
            cell = _parse_cell(raw)
        except BatchError as exc:
            refusals.append(f"{inst_id} {exc}")
            continue
        if cell is None:
            continue
        try:
            _row_style(styles.get(inst_id))
        except BatchError as exc:
            refusals.append(f"{inst_id} {exc}")
            continue
        parsed[inst_id] = cell
    for inst_id, position in positions.items():
        if position.shares == 0:
            continue
        row = pool.by_inst_id.get(inst_id)
        if row is None or not row.tradable:
            refusals.append(f"{inst_id} is not a tradable candidate-pool name")
    if refusals:
        return _refuse(empty, refusals)

    current = {inst_id: position.shares for inst_id, position in positions.items()}
    resulting = dict(current)
    for inst_id, target in parsed.items():
        resulting[inst_id] = target
    pieces: list[_Piece] = []
    for inst_id, target in parsed.items():
        held = current.get(inst_id, Decimal("0"))
        if target == held:
            continue
        row = pool.by_inst_id[inst_id]
        if not row.tradable:
            refusals.append(f"{inst_id} is not a tradable candidate-pool name")
            continue
        for side, size, reduce_only in _pieces(held, target):
            pieces.append(
                _Piece(
                    inst_id,
                    side,
                    size,
                    reduce_only,
                    held,
                    target,
                    _row_style(styles.get(inst_id)),
                    prices.get(inst_id),
                    chases.get(inst_id),
                )
            )
    if pieces and pos_mode not in ops.pos_modes:
        refusals.append("posMode is not net_mode or long_short_mode")
    orders: list[BatchOrder] = []
    leverages: list[PlannedLeverage] = []
    leverage_ids: set[str] = set()
    chase_notes: list[str] = []
    plain = [piece for piece in pieces if piece.style != "chs"]
    ids = _client_ids(ops.client_order_prefix, len(plain))
    plain_ids = iter(ids)
    chase_group = 0
    for piece in pieces:
        if piece.style == "chs":
            chase_group += 1
            built = _chase_piece(
                piece,
                chase_group,
                marks=marks,
                pos_mode=pos_mode,
                positions=positions,
                td_mode=risk.td_mode,
                leverage=risk.leverage,
                slippage=trading.max_slippage_fraction,
                age_ms=ops.max_input_age_ms,
            )
        else:
            built = _price_piece(
                piece,
                next(plain_ids),
                marks=marks,
                pos_mode=pos_mode,
                positions=positions,
                td_mode=risk.td_mode,
                leverage=risk.leverage,
                slippage=trading.max_slippage_fraction,
            )
        if isinstance(built, str):
            refusals.append(built)
            continue
        built_orders, step, note = built
        orders.extend(built_orders)
        if note:
            chase_notes.append(note)
        if step is not None and step.inst_id not in leverage_ids:
            try:
                assert_set_leverage_payload(
                    {"instId": step.inst_id, "lever": step.lever, "mgnMode": step.mgn_mode}
                )
            except ValueError as exc:
                refusals.append(str(exc))
                continue
            leverages.append(step)
            leverage_ids.add(step.inst_id)
    gross, initial, cap_refusals = _book_caps(
        resulting,
        marks,
        leverage=risk.leverage,
        gate_on=gate_on,
    )
    refusals.extend(cap_refusals)
    net = _net_pnl(positions, pool.by_inst_id)
    if any(not piece.reduce_only for piece in pieces):
        if net is None and _has_open_pool_position(positions, pool.by_inst_id):
            refusals.append("pnl is not usable; loss is not treated as zero")
        elif net is not None and net <= -risk.net_loss_trigger_usdt:
            refusals.append(
                f"combined net pnl reached the -{risk.net_loss_trigger_usdt} USDT exit trigger"
            )
    if refusals:
        refused = _refuse(empty, refusals)
        return replace(
            refused,
            gross_usdt=None if gross is None else _dec_text(gross),
            initial_margin_usdt=None if initial is None else _dec_text(initial),
            net_pnl=None if net is None else _dec_text(net),
        )
    notes = ["dry-run: nothing was sent"]
    notes.extend(chase_notes)
    for step in leverages:
        notes.append(f"set isolated leverage {step.lever} on {step.inst_id} before the order")
    if not orders:
        notes = ["no target changes the book"]
    return BatchPlan(
        accepted=True,
        sendable=False,
        sent=False,
        dry_run=True,
        orders=tuple(orders),
        leverages=tuple(leverages),
        refusals=(),
        notes=tuple(notes),
        gross_usdt=None if gross is None else _dec_text(gross),
        initial_margin_usdt=None if initial is None else _dec_text(initial),
        net_pnl=None if net is None else _dec_text(net),
        order_type=order_type,
    )


def submit_batch(
    plan: BatchPlan,
    *,
    live: bool,
    confirm: str,
    env_live: bool,
    sender: object | None = None,
    sender_factory: object | None = None,
) -> BatchPlan:
    """Send only when the plan is accepted, live is requested, and the env gate is already on.

    Does not set ``OKX_LIVE_TRADE``. A dry run does not call ``sender`` or ``sender_factory``.
    """
    if not plan.accepted or not plan.orders:
        return replace(plan, sent=False, sendable=False, dry_run=True)
    token = load_operations().live_confirm_token
    if not live or not env_live or confirm != token:
        if live and not env_live:
            note = "dry-run: live trading is not enabled in the environment; nothing was sent"
        elif live and confirm != token:
            note = "dry-run: live confirm did not match; nothing was sent"
        else:
            note = "dry-run: nothing was sent"
        return replace(plan, sent=False, sendable=False, dry_run=True, notes=plan.notes + (note,))
    if sender is None:
        if not callable(sender_factory):
            return _refuse(plan, ["live send has no sender"])
        sender = sender_factory()
    sent = 0
    try:
        for step in plan.leverages:
            assert_set_leverage_payload(
                {"instId": step.inst_id, "lever": step.lever, "mgnMode": step.mgn_mode}
            )
            setter = getattr(sender, "set_leverage")
            setter(step.inst_id, step.lever, step.mgn_mode)
        index = 0
        while index < len(plan.orders):
            order = plan.orders[index]
            if order.chase_group is None:
                assert_live_place(
                    inst_id=order.inst_id,
                    side=order.side,
                    sz=order.sz,
                    td_mode=order.td_mode,
                    ord_type=order.ord_type,
                    px=order.px,
                    pos_side=order.pos_side,
                    reduce_only=order.reduce_only,
                )
                getattr(sender, "place")(_request(order))
                sent += 1
                index += 1
                continue
            group = order.chase_group
            chunk: list[BatchOrder] = []
            while index < len(plan.orders) and plan.orders[index].chase_group == group:
                chunk.append(plan.orders[index])
                index += 1
            _apply_chase(chunk, sender)
            sent += len(chunk)
    except (LiveTradingDisabled, RiskLimitError, ValueError) as exc:
        return replace(
            plan,
            accepted=False,
            sendable=False,
            sent=False,
            dry_run=False,
            refusals=plan.refusals + (str(exc),),
            notes=plan.notes + (f"send stopped after {sent} order(s): {exc.__class__.__name__}",),
        )
    except Exception:  # noqa: BLE001 — stop the basket; do not send the rest
        return replace(
            plan,
            accepted=False,
            sendable=False,
            sent=False,
            dry_run=False,
            notes=plan.notes + (f"send stopped after {sent} order(s)",),
        )
    return replace(plan, sendable=True, sent=True, dry_run=False, notes=plan.notes + ("sent",))


def clear_targets(positions: Mapping[str, NamePosition]) -> Mapping[str, NamePosition]:
    """Reset drops draft targets. The returned positions are the same object contents."""
    return dict(positions)


def plan_to_json(plan: BatchPlan) -> dict[str, object]:
    return {
        "accepted": plan.accepted,
        "dry_run": plan.dry_run,
        "gross_usdt": plan.gross_usdt,
        "initial_margin_usdt": plan.initial_margin_usdt,
        "leverages": [
            {"inst_id": step.inst_id, "lever": step.lever, "td_mode": step.mgn_mode}
            for step in plan.leverages
        ],
        "net_pnl": plan.net_pnl,
        "notes": list(plan.notes),
        "order_type": plan.order_type,
        "orders": [_order_json(order) for order in plan.orders],
        "refusals": list(plan.refusals),
        "sendable": plan.sendable,
        "sent": plan.sent,
    }


@dataclass(frozen=True, slots=True)
class _Piece:
    inst_id: str
    side: str
    size: Decimal
    reduce_only: bool
    current: Decimal
    target: Decimal
    style: str = "ioc"
    price_raw: object = None
    chase_raw: object = None


def _parse_cell(value: object) -> Decimal | None:
    """Return None for a blank cell. Explicit 0 is a decimal zero, not blank."""
    if value is None:
        return None
    if isinstance(value, bool) or isinstance(value, float):
        raise BatchError("target_shares must be a decimal string or blank")
    text = str(value).strip() if not isinstance(value, int) else str(value)
    if text == "":
        return None
    if text.startswith("+") or "e" in text.lower():
        raise BatchError("target_shares must be a plain decimal")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise BatchError("target_shares must be a plain decimal") from exc
    if not number.is_finite():
        raise BatchError("target_shares must be a plain decimal")
    return number


def _pieces(current: Decimal, target: Decimal) -> tuple[tuple[str, Decimal, bool], ...]:
    if target == current:
        return ()
    if current == 0:
        side = "buy" if target > 0 else "sell"
        return ((side, abs(target), False),)
    same_side = (current > 0) == (target > 0)
    if target == 0 or (same_side and abs(target) < abs(current)):
        side = "sell" if current > 0 else "buy"
        return ((side, abs(current - target), True),)
    if (current > 0) == (target > 0):
        side = "buy" if target > 0 else "sell"
        return ((side, abs(target - current), False),)
    close_side = "sell" if current > 0 else "buy"
    open_side = "buy" if target > 0 else "sell"
    return (
        (close_side, abs(current), True),
        (open_side, abs(target), False),
    )


def _row_style(raw: object) -> str:
    if raw is None or str(raw).strip() == "":
        return "ioc"
    text = str(raw).strip().lower()
    if text in {"market", "mkt"}:
        raise BatchError("market orders are not used")
    if text not in {"ioc", "lmt", "chs"}:
        raise BatchError("order type must be IOC, LMT, or CHS")
    return text


def _price_piece(
    piece: _Piece,
    cl_ord_id: str,
    *,
    marks: Mapping[str, Decimal],
    pos_mode: str,
    positions: Mapping[str, NamePosition],
    td_mode: str,
    leverage: Decimal,
    slippage: Decimal,
) -> tuple[list[BatchOrder], PlannedLeverage | None, str] | str:
    row = load_pool().by_inst_id[piece.inst_id]
    lot = Decimal(row.lot_sz)
    minimum = Decimal(row.min_sz)
    if lot <= 0 or minimum <= 0 or piece.size < minimum or piece.size % lot != 0:
        return f"{piece.inst_id} size is not a multiple of the instrument lot"
    mark = marks.get(piece.inst_id)
    if mark is None or mark <= 0:
        return f"{piece.inst_id} quote is stale or missing; no price was sent"
    tick = Decimal(row.tick_sz)
    try:
        protected = protected_limit_px(side=piece.side, mark=mark, slippage=slippage, tick=tick)
    except PnlInputError as exc:
        return f"{piece.inst_id} price was not sent: {exc}"
    if piece.style == "lmt":
        priced = _limit_price(piece.inst_id, piece.price_raw, piece.side, protected, tick)
        if not isinstance(priced, Decimal):
            return priced
        price = _dec_text(priced)
        order_type = "limit"
    else:
        price = protected
        order_type = "ioc"
    if piece.reduce_only:
        position = positions.get(piece.inst_id)
        if position is None or position.shares == 0:
            return f"{piece.inst_id} is not an open position to reduce"
        pos_side = _close_pos_side(position.pos_side)
        if pos_side is None:
            return f"{piece.inst_id} position side is not usable"
        margin = None
        intent = "close"
        step = None
    else:
        direction = "long" if piece.side == "buy" else "short"
        pos_side = _pos_side(pos_mode, direction, close=False)
        notional = mark * Decimal(row.ct_val) * piece.size
        margin = _dec_text(notional / leverage)
        intent = "place"
        position = positions.get(piece.inst_id)
        held_lever = None if position is None else position.lever
        step = None
        if held_lever != leverage:
            step = PlannedLeverage(piece.inst_id, str(int(leverage)), td_mode)
    delta = piece.target - piece.current
    order = BatchOrder(
        inst_id=piece.inst_id,
        side=piece.side,
        sz=_dec_text(piece.size),
        px=price,
        ord_type=order_type,
        td_mode=td_mode,
        reduce_only=piece.reduce_only,
        pos_side=pos_side,
        cl_ord_id=cl_ord_id,
        margin_usd=margin,
        intent=intent,
        current_shares=_dec_text(piece.current),
        target_shares=_dec_text(piece.target),
        delta=_dec_text(delta),
        style=piece.style,
    )
    try:
        assert_live_place(
            inst_id=order.inst_id,
            side=order.side,
            sz=order.sz,
            td_mode=order.td_mode,
            ord_type=order.ord_type,
            px=order.px,
            pos_side=order.pos_side,
            reduce_only=order.reduce_only,
        )
    except LiveTradingDisabled as exc:
        return str(exc)
    return [order], step, ""


def _limit_price(inst_id: str, raw: object, side: str, protected: str, tick: Decimal) -> Decimal | str:
    if raw is None or str(raw).strip() == "":
        return f"{inst_id} limit order needs an order price"
    text = str(raw).strip()
    if text.startswith("+") or "e" in text.lower():
        return f"{inst_id} order price must be a plain decimal"
    try:
        price = Decimal(text)
    except InvalidOperation:
        return f"{inst_id} order price must be a plain decimal"
    if not price.is_finite() or price <= 0 or tick <= 0 or price % tick != 0:
        return f"{inst_id} order price is not a multiple of the tick"
    cap = Decimal(protected)
    if side == "buy" and price > cap:
        return f"{inst_id} limit price is through the slippage cap"
    if side == "sell" and price < cap:
        return f"{inst_id} limit price is through the slippage cap"
    return price


def _chase_piece(
    piece: _Piece,
    group: int,
    *,
    marks: Mapping[str, Decimal],
    pos_mode: str,
    positions: Mapping[str, NamePosition],
    td_mode: str,
    leverage: Decimal,
    slippage: Decimal,
    age_ms: int,
) -> tuple[list[BatchOrder], PlannedLeverage | None, str] | str:
    trading = load_trading()
    row = load_pool().by_inst_id[piece.inst_id]
    lot = Decimal(row.lot_sz)
    minimum = Decimal(row.min_sz)
    if lot <= 0 or minimum <= 0 or piece.size < minimum or piece.size % lot != 0:
        return f"{piece.inst_id} size is not a multiple of the instrument lot"
    mark = marks.get(piece.inst_id)
    if mark is None or mark <= 0:
        return f"{piece.inst_id} quote is stale or missing; no price was sent"
    seconds = _chase_window(piece.chase_raw)
    if isinstance(seconds, str):
        return f"{piece.inst_id} {seconds}"
    try:
        chase_type = resolve_order_type(trading.default_order_type, close=piece.reduce_only)
    except ChaseError as exc:
        return f"{piece.inst_id} {exc}"
    common = _side_fields(piece, pos_mode, positions, mark, leverage, td_mode)
    if isinstance(common, str):
        return common
    pos_side, margin, intent, step = common
    spec = ChaseSpec(
        inst_id=piece.inst_id,
        side=piece.side,
        sz=_dec_text(piece.size),
        ord_type=chase_type,
        seconds=seconds,
        slippage=slippage,
        max_input_age_ms=age_ms,
        td_mode=td_mode,
        reduce_only=piece.reduce_only,
        pos_side=pos_side,
        tick=Decimal(row.tick_sz),
        lot=lot,
        min_sz=minimum,
        start_ms=0,
    )
    quote = ChaseQuote(0, mark, 0, 0, Decimal("0"), True)
    try:
        report = run_chase(spec, (quote,))
    except ChaseError as exc:
        return f"{piece.inst_id} {exc}"
    if report.hanging:
        return f"{piece.inst_id} chase cancel was not acknowledged; no replacement was planned"
    delta = _dec_text(piece.target - piece.current)
    orders: list[BatchOrder] = []
    for action in report.actions:
        if action.kind == "cancel":
            orders.append(
                _order_from_piece(
                    piece,
                    cl_ord_id=action.cl_ord_id,
                    px="",
                    ord_type="",
                    pos_side=pos_side,
                    margin=None,
                    intent="cancel",
                    delta=delta,
                    chase_seconds=str(seconds),
                    chase_group=group,
                )
            )
            continue
        order = _order_from_piece(
            piece,
            cl_ord_id=action.cl_ord_id,
            px=action.px,
            ord_type=action.ord_type,
            pos_side=pos_side,
            margin=margin,
            intent="chase",
            delta=delta,
            chase_seconds=str(seconds),
            chase_group=group,
        )
        try:
            assert_live_place(
                inst_id=order.inst_id,
                side=order.side,
                sz=order.sz,
                td_mode=order.td_mode,
                ord_type=order.ord_type,
                px=order.px,
                pos_side=order.pos_side,
                reduce_only=order.reduce_only,
            )
        except LiveTradingDisabled as exc:
            return str(exc)
        orders.append(order)
    note = (
        f"chase {piece.inst_id} for {seconds} seconds inside the slippage cap; "
        f"residual is cancelled at the window; minimum reprice interval is {trading.chase_min_interval_ms} ms"
    )
    return orders, step, note


def _chase_window(raw: object) -> int | str:
    trading = load_trading()
    if raw is None or str(raw).strip() == "":
        try:
            return resolve_chase_seconds(None)
        except ChaseError as exc:
            return str(exc)
    text = str(raw).strip()
    if text.startswith("+") or not text.isdigit():
        return f"chase seconds must be an integer from 1 to {trading.max_chase_seconds}"
    try:
        return resolve_chase_seconds(int(text))
    except ChaseError as exc:
        return str(exc)


def _side_fields(
    piece: _Piece,
    pos_mode: str,
    positions: Mapping[str, NamePosition],
    mark: Decimal,
    leverage: Decimal,
    td_mode: str,
) -> tuple[str, str | None, str, PlannedLeverage | None] | str:
    if piece.reduce_only:
        position = positions.get(piece.inst_id)
        if position is None or position.shares == 0:
            return f"{piece.inst_id} is not an open position to reduce"
        pos_side = _close_pos_side(position.pos_side)
        if pos_side is None:
            return f"{piece.inst_id} position side is not usable"
        return pos_side, None, "close", None
    direction = "long" if piece.side == "buy" else "short"
    pos_side = _pos_side(pos_mode, direction, close=False)
    row = load_pool().by_inst_id[piece.inst_id]
    margin = _dec_text(mark * Decimal(row.ct_val) * piece.size / leverage)
    position = positions.get(piece.inst_id)
    held_lever = None if position is None else position.lever
    step = None
    if held_lever != leverage:
        step = PlannedLeverage(piece.inst_id, str(int(leverage)), td_mode)
    return pos_side, margin, "place", step


def _order_from_piece(
    piece: _Piece,
    *,
    cl_ord_id: str,
    px: str,
    ord_type: str,
    pos_side: str,
    margin: str | None,
    intent: str,
    delta: str,
    chase_seconds: str | None,
    chase_group: int | None,
) -> BatchOrder:
    return BatchOrder(
        inst_id=piece.inst_id,
        side=piece.side,
        sz=_dec_text(piece.size) if intent != "cancel" else "0",
        px=px,
        ord_type=ord_type,
        td_mode=load_risk().td_mode,
        reduce_only=piece.reduce_only,
        pos_side=pos_side,
        cl_ord_id=cl_ord_id,
        margin_usd=margin,
        intent=intent,
        current_shares=_dec_text(piece.current),
        target_shares=_dec_text(piece.target),
        delta=delta,
        style="chs",
        chase_seconds=chase_seconds,
        chase_group=chase_group,
    )


def _apply_chase(chunk: list[BatchOrder], sender: object) -> None:
    actions: list[ChaseAction] = []
    margins: dict[str, str | None] = {}
    for order in chunk:
        if order.intent == "cancel":
            actions.append(
                ChaseAction(
                    "cancel",
                    order.inst_id,
                    order.side,
                    "0",
                    "",
                    "",
                    order.cl_ord_id,
                    order.reduce_only,
                    order.pos_side,
                    order.td_mode,
                )
            )
            continue
        actions.append(
            ChaseAction(
                "place",
                order.inst_id,
                order.side,
                order.sz,
                order.px,
                order.ord_type,
                order.cl_ord_id,
                order.reduce_only,
                order.pos_side,
                order.td_mode,
            )
        )
        margins[order.cl_ord_id] = order.margin_usd
    seconds = int(chunk[0].chase_seconds or "0")
    report = ChaseReport(
        tuple(actions),
        "0",
        "0",
        "window_elapsed",
        False,
        seconds,
        chunk[0].ord_type or "limit",
    )

    class _Adapt:
        def place_chase(self, action: ChaseAction) -> None:
            getattr(sender, "place")(
                OrderRequest(
                    inst_id=action.inst_id,
                    side=action.side,
                    sz=action.sz,
                    px=action.px,
                    ord_type=action.ord_type,
                    reduce_only=action.reduce_only,
                    pos_side=action.pos_side,
                    cl_ord_id=action.cl_ord_id,
                    margin_usd=margins.get(action.cl_ord_id),
                    intent="chase",
                )
            )

        def cancel(self, inst_id: str, cl_ord_id: str) -> None:
            getattr(sender, "cancel")(inst_id, cl_ord_id)

    apply_chase(report, _Adapt())


def _book_caps(
    resulting: Mapping[str, Decimal],
    marks: Mapping[str, Decimal],
    *,
    leverage: Decimal,
    gate_on: bool,
) -> tuple[Decimal | None, Decimal | None, list[str]]:
    pool = load_pool()
    refusals: list[str] = []
    margins: dict[str, Decimal] = {}
    gross = Decimal("0")
    for inst_id, shares in resulting.items():
        if shares == 0:
            continue
        row = pool.by_inst_id.get(inst_id)
        if row is None or not row.tradable:
            refusals.append(f"{inst_id} is not a tradable candidate-pool name")
            continue
        mark = marks.get(inst_id)
        ct_val = Decimal(row.ct_val)
        if mark is None or mark <= 0 or ct_val <= 0:
            refusals.append(f"open margin is not priced for {inst_id}")
            continue
        notional = abs(shares) * mark * ct_val
        gross += notional
        margins[inst_id] = notional / leverage
    if refusals:
        return None, None, refusals
    initial = gross / leverage if gross != 0 else Decimal("0")
    if gross > 0:
        refusals.extend(cap_problems(gross, initial))
    book = load_cap_book()
    for inst_id, margin in margins.items():
        others = {name: float(value) for name, value in margins.items() if name != inst_id}
        try:
            assert_order_margin(book, inst_id, float(margin), others, gate_on=gate_on)
        except RiskLimitError as exc:
            refusals.append(str(exc))
    return gross, initial, refusals


def _net_pnl(positions: Mapping[str, NamePosition], pool_ids: Mapping[str, object]) -> Decimal | None:
    total = Decimal("0")
    saw = False
    for inst_id, position in positions.items():
        if position.shares == 0 or inst_id not in pool_ids:
            continue
        if position.upl is None:
            return None
        total += position.upl
        saw = True
    if not saw:
        return Decimal("0")
    return total


def _has_open_pool_position(positions: Mapping[str, NamePosition], pool_ids: Mapping[str, object]) -> bool:
    return any(position.shares != 0 and inst_id in pool_ids for inst_id, position in positions.items())


def _close_pos_side(pos_side: str) -> str | None:
    if pos_side in {"long", "short"}:
        return pos_side
    if pos_side in {"", "net"}:
        return ""
    return None


def _client_ids(prefix: str, count: int) -> tuple[str, ...]:
    if not prefix.isalnum():
        return tuple("" for _ in range(count))
    return tuple(f"{prefix}{index:04d}" for index in range(1, count + 1))


def _request(order: BatchOrder) -> OrderRequest:
    return OrderRequest(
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


def _empty(order_type: str) -> BatchPlan:
    return BatchPlan(
        accepted=True,
        sendable=False,
        sent=False,
        dry_run=True,
        orders=(),
        leverages=(),
        refusals=(),
        notes=(),
        gross_usdt=None,
        initial_margin_usdt=None,
        net_pnl=None,
        order_type=order_type,
    )


def _refuse(plan: BatchPlan, refusals: list[str]) -> BatchPlan:
    return replace(plan, accepted=False, sendable=False, sent=False, dry_run=True, orders=(), leverages=(), refusals=tuple(refusals))


def _order_json(order: BatchOrder) -> dict[str, object]:
    return {
        "cl_ord_id": order.cl_ord_id,
        "current_shares": order.current_shares,
        "delta": order.delta,
        "inst_id": order.inst_id,
        "intent": order.intent,
        "margin_usd": order.margin_usd,
        "ord_type": order.ord_type,
        "pos_side": order.pos_side,
        "px": order.px,
        "reduce_only": order.reduce_only,
        "side": order.side,
        "sz": order.sz,
        "style": order.style,
        "target_shares": order.target_shares,
        "td_mode": order.td_mode,
        "chase_seconds": order.chase_seconds,
    }
