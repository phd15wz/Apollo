"""Chase a protected limit or IOC for a bounded number of seconds.

The price is always the protected limit from the current mark and the
slippage cap. A chase never sends a market order, never increases size,
and never rests a second order while the first is unacknowledged.
After the window it cancels any residual. A missing cancel acknowledgement
stops the chase and does not replace the order.

This module does not open a network client and does not set
``OKX_LIVE_TRADE``.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from tools.okx.account_ledger import LedgerInputError
from tools.okx.okx_config import TradingSettings, load_trading
from tools.okx.pilot_policy import protected_limit_px


class ChaseError(ValueError):
    """The chase cannot be planned. Nothing was sent."""


@dataclass(frozen=True, slots=True)
class ChaseSpec:
    inst_id: str
    side: str
    sz: str
    ord_type: str
    seconds: int
    slippage: Decimal
    max_input_age_ms: int
    td_mode: str
    reduce_only: bool
    pos_side: str
    tick: Decimal
    lot: Decimal
    min_sz: Decimal
    start_ms: int


@dataclass(frozen=True, slots=True)
class ChaseQuote:
    """One observation. ``filled_sz`` is the fill since the previous quote."""

    now_ms: int
    mark: Decimal
    exchange_ts_ms: int
    observed_ms: int
    filled_sz: Decimal = Decimal("0")
    cancel_ack: bool = True


@dataclass(frozen=True, slots=True)
class ChaseAction:
    kind: str
    inst_id: str
    side: str
    sz: str
    px: str
    ord_type: str
    cl_ord_id: str
    reduce_only: bool
    pos_side: str
    td_mode: str


@dataclass(frozen=True, slots=True)
class ChaseReport:
    actions: tuple[ChaseAction, ...]
    filled_sz: str
    residual_sz: str
    stopped_reason: str
    hanging: bool
    seconds: int
    ord_type: str


def resolve_chase_seconds(override: int | None, trading: TradingSettings | None = None) -> int:
    settings = trading or load_trading()
    seconds = settings.default_chase_seconds if override is None else override
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise ChaseError("chase seconds must be an integer")
    if not 1 <= seconds <= settings.max_chase_seconds:
        raise ChaseError(
            f"chase seconds must be 1..{settings.max_chase_seconds}"
        )
    return seconds


def resolve_order_type(override: str | None, *, close: bool, trading: TradingSettings | None = None) -> str:
    settings = trading or load_trading()
    chosen = override or (settings.close_order_type if close else settings.default_order_type)
    if chosen not in settings.live_order_types or chosen == "market":
        raise ChaseError("order type must be limit or ioc")
    if settings.market_orders_live and chosen == "market":
        raise ChaseError("market orders are not used")
    return chosen


def run_chase(spec: ChaseSpec, quotes: tuple[ChaseQuote, ...]) -> ChaseReport:
    """Replay a chase against quotes. Does not call a sender."""
    trading = load_trading()
    if spec.ord_type not in {"limit", "ioc"}:
        raise ChaseError("chase order type must be limit or ioc")
    if spec.seconds < 1 or spec.seconds > trading.max_chase_seconds:
        raise ChaseError("chase window is outside the configured bound")
    total = _size(spec.sz)
    if total is None or (total % spec.lot) != 0 or total < spec.min_sz:
        raise ChaseError("chase size is not a tradable lot")
    deadline = spec.start_ms + spec.seconds * 1000
    max_steps = max(1, spec.seconds * 1000 // trading.chase_min_interval_ms) + 1
    remaining = total
    filled = Decimal("0")
    actions: list[ChaseAction] = []
    working_px = ""
    working_id = ""
    # The previous order can still report a fill on the next quote after an
    # IOC residual has already been cancelled by the venue.
    fill_id = ""
    seq = 0
    reason = "deadline"
    hanging = False
    used = 0

    for quote in quotes:
        if used >= max_steps or quote.now_ms > deadline:
            break
        used += 1
        if quote.filled_sz < 0:
            raise ChaseError("fill size cannot be negative")
        if fill_id and quote.filled_sz > 0:
            take = min(quote.filled_sz, remaining)
            remaining -= take
            filled += take
            if remaining == 0:
                working_id = ""
                working_px = ""
                fill_id = ""
                reason = "filled"
                break
        age = quote.observed_ms - quote.exchange_ts_ms
        fresh = 0 <= age <= spec.max_input_age_ms and quote.observed_ms <= quote.now_ms
        if not fresh:
            if working_id:
                actions.append(_cancel(spec, working_id))
                if not quote.cancel_ack:
                    hanging = True
                    reason = "uncertain_cancel"
                    break
                working_id = ""
                working_px = ""
                fill_id = ""
            reason = "stale_quote"
            break
        try:
            price = protected_limit_px(
                side=spec.side, mark=quote.mark, slippage=spec.slippage, tick=spec.tick
            )
        except LedgerInputError as exc:
            raise ChaseError(str(exc)) from exc
        if spec.ord_type == "ioc":
            if working_id:
                reason = "uncertain_cancel"
                hanging = True
                break
            seq += 1
            order_id = _client_id(spec, seq)
            actions.append(_place(spec, order_id, price, remaining))
            fill_id = order_id
            # cancel_ack on this quote means the venue dropped the IOC residual.
            if not quote.cancel_ack:
                hanging = True
                reason = "uncertain_cancel"
                working_id = order_id
                break
            continue
        if working_id and working_px == price:
            continue
        if working_id:
            actions.append(_cancel(spec, working_id))
            if not quote.cancel_ack:
                hanging = True
                reason = "uncertain_cancel"
                break
            working_id = ""
            working_px = ""
            fill_id = ""
        seq += 1
        order_id = _client_id(spec, seq)
        actions.append(_place(spec, order_id, price, remaining))
        working_id = order_id
        working_px = price
        fill_id = order_id

    if working_id and not hanging and spec.ord_type == "limit":
        actions.append(_cancel(spec, working_id))
        working_id = ""
        if reason == "deadline":
            reason = "window_elapsed"
    if working_id and not hanging:
        actions.append(_cancel(spec, working_id))
        working_id = ""
    return ChaseReport(
        actions=tuple(actions),
        filled_sz=_dec_text(filled),
        residual_sz=_dec_text(remaining),
        stopped_reason=reason,
        hanging=hanging,
        seconds=spec.seconds,
        ord_type=spec.ord_type,
    )


def drive_live_chase(
    spec: ChaseSpec,
    quotes: tuple[ChaseQuote, ...],
    sender: object,
) -> ChaseReport:
    """Send a scripted chase. A failed cancel stops the rest of the actions.

    ``quotes`` are the observations, including fills. Nothing here sleeps or
    opens a socket. Callers that have not confirmed a live send must not
    pass a live sender.
    """
    report = run_chase(spec, quotes)
    if report.hanging:
        raise ChaseError("refusing to send a chase whose cancel is uncertain")
    apply_chase(report, sender)
    return report


def apply_chase(report: ChaseReport, sender: object) -> int:
    """Send the planned actions in order. Stop before a replace if cancel fails.

    Returns how many actions were sent. A failure does not send the rest,
    so a failed cancel cannot be followed by a second live order.
    """
    if report.hanging:
        raise ChaseError("refusing to send a chase whose cancel is uncertain")
    sent = 0
    open_ids: set[str] = set()
    for action in report.actions:
        if action.kind == "cancel":
            cancel = getattr(sender, "cancel")
            cancel(action.inst_id, action.cl_ord_id)
            open_ids.discard(action.cl_ord_id)
        elif action.kind == "place":
            if open_ids:
                raise ChaseError("refusing a second order while one is still working")
            place = getattr(sender, "place_chase")
            place(action)
            if action.ord_type == "limit":
                open_ids.add(action.cl_ord_id)
        else:
            raise ChaseError("unknown chase action")
        sent += 1
    if open_ids:
        raise ChaseError("chase ended with a working order still open")
    return sent


def _place(spec: ChaseSpec, cl_ord_id: str, px: str, remaining: Decimal) -> ChaseAction:
    return ChaseAction(
        kind="place",
        inst_id=spec.inst_id,
        side=spec.side,
        sz=_dec_text(remaining),
        px=px,
        ord_type=spec.ord_type,
        cl_ord_id=cl_ord_id,
        reduce_only=spec.reduce_only,
        pos_side=spec.pos_side,
        td_mode=spec.td_mode,
    )


def _cancel(spec: ChaseSpec, cl_ord_id: str) -> ChaseAction:
    return ChaseAction(
        kind="cancel",
        inst_id=spec.inst_id,
        side=spec.side,
        sz="0",
        px="",
        ord_type="",
        cl_ord_id=cl_ord_id,
        reduce_only=spec.reduce_only,
        pos_side=spec.pos_side,
        td_mode=spec.td_mode,
    )


def _client_id(spec: ChaseSpec, seq: int) -> str:
    ticker = "".join(ch for ch in spec.inst_id.split("-", 1)[0] if ch.isalnum())[:8]
    return f"CH{ticker}{seq:02d}"


def _size(value: str) -> Decimal | None:
    text = str(value).strip()
    if not text or text.startswith("+") or "e" in text.lower():
        return None
    try:
        number = Decimal(text)
    except Exception:
        return None
    if not number.is_finite() or number <= 0:
        return None
    return number


def _dec_text(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text
