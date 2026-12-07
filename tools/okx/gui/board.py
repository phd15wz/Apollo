"""Assemble the OKX Basket Dashboard book.

Marks come from ``PublicClient.mark_price``. Last prices are display-only
and never become notional or unrealized PnL. Account fields come from the
private read. This module does not place orders and does not open a socket.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Mapping

from tools.okx.okx_config import CandidatePool, RiskSettings, load_operations, load_pool, load_risk, load_trading
from tools.okx.pilot_control import _dec_text
from tools.okx.private import AccountBalance, AccountConfig, Position

from tools.okx.gui.batch import NamePosition


def fetch_marks(public: object, inst_ids: set[str]) -> dict[str, Decimal]:
    """Official mark prices for these instruments. One bulk read, then any gaps."""
    found: dict[str, Decimal] = {}
    for row in public.mark_price("SWAP"):
        if row.inst_id in inst_ids and row.mark_px > 0:
            found[row.inst_id] = Decimal(str(row.mark_px))
    for inst_id in sorted(inst_ids - set(found)):
        for row in public.mark_price("SWAP", inst_id=inst_id):
            if row.inst_id == inst_id and row.mark_px > 0:
                found[inst_id] = Decimal(str(row.mark_px))
    return found


def fetch_ct_vals(public: object, inst_ids: set[str]) -> dict[str, Decimal]:
    """Official contract value for holdings that are not in the candidate pool."""
    found: dict[str, Decimal] = {}
    for inst_id in sorted(inst_ids):
        for row in public.instruments("SWAP", inst_id=inst_id):
            if row.inst_id == inst_id and row.ct_val:
                found[inst_id] = Decimal(str(row.ct_val))
    return found


def fetch_lasts(public: object, inst_ids: set[str]) -> dict[str, str]:
    """REST last prices. Display only. Not used for notional or PnL."""
    found: dict[str, str] = {}
    for row in public.tickers("SWAP"):
        if row.inst_id not in inst_ids:
            continue
        text = plain_decimal(row.last)
        if text is not None:
            found[row.inst_id] = text
    return found


def plain_decimal(value: object) -> str | None:
    text = str(value).strip()
    if not text or text.startswith("+") or "e" in text.lower():
        return None
    try:
        number = Decimal(text)
    except Exception:
        return None
    if not number.is_finite() or number <= 0:
        return None
    return _dec_text(number)


def signed_shares(pos: Decimal, pos_side: str) -> Decimal | None:
    if pos_side == "short":
        return -abs(pos)
    if pos_side == "long":
        return abs(pos)
    if pos_side in {"", "net"}:
        return pos
    return None


def assemble_board(
    *,
    balance: AccountBalance | None,
    positions: list[Position],
    account: AccountConfig | None,
    marks: Mapping[str, Decimal],
    lasts: Mapping[str, str],
    last_sources: Mapping[str, str],
    connected: bool,
    error: str | None,
    block: str | None,
    price_source: str,
    demo: bool | None,
    extra_ct_val: Mapping[str, Decimal] | None = None,
) -> dict[str, object]:
    """JSON book. ``current_notional`` uses marks. ``current_price`` uses lasts."""
    risk = load_risk()
    pool = load_pool()
    trading = load_trading()
    ops = load_operations()
    held, hold_rows, block_reason = _holdings(positions, pool, marks, risk, extra_ct_val or {})
    if block:
        block_reason = block
    rows = _pool_rows(pool, held, marks, lasts, last_sources)
    return {
        "block": block_reason,
        "cash": _cash(balance, risk),
        "confirm_token": ops.live_confirm_token,
        "connected": connected,
        "demo": demo,
        "error": error,
        "holdings": hold_rows,
        "order_defaults": {
            "chase_min_interval_ms": trading.chase_min_interval_ms,
            "chase_seconds": trading.default_chase_seconds,
            "default_row_type": "ioc",
            "max_chase_seconds": trading.max_chase_seconds,
        },
        "order_type": "ioc",
        "pos_mode": "" if account is None else account.pos_mode,
        "positions": {inst_id: _position_json(row) for inst_id, row in held.items()},
        "price_source": price_source,
        "monitor": _monitor(
            held,
            marks,
            pool,
            risk,
            extra_ct_val or {},
            connected=connected,
            blocked=block_reason,
        ),
        "refresh_interval_ms": ops.intended_check_interval_ms,
        "rows": rows,
        "title": "OKX Basket Dashboard",
    }


def _holdings(
    positions: list[Position],
    pool: CandidatePool,
    marks: Mapping[str, Decimal],
    risk: RiskSettings,
    extra_ct_val: Mapping[str, Decimal],
) -> tuple[dict[str, NamePosition], list[dict[str, object]], str | None]:
    held: dict[str, NamePosition] = {}
    rows: list[dict[str, object]] = []
    block: str | None = None
    seen: set[str] = set()
    for position in positions:
        shares_abs = Decimal(str(position.pos))
        if shares_abs == 0:
            continue
        signed = signed_shares(shares_abs, position.pos_side)
        spec = pool.by_inst_id.get(position.inst_id)
        symbol = spec.ticker if spec is not None else position.inst_id
        mark = marks.get(position.inst_id)
        ct_val = extra_ct_val.get(position.inst_id)
        if spec is not None and spec.ct_val:
            ct_val = Decimal(spec.ct_val)
        notional = None
        if signed is not None and mark is not None and ct_val is not None and ct_val > 0 and mark > 0:
            notional = abs(signed) * mark * ct_val
        if position.inst_id in seen:
            block = f"{position.inst_id} position side is not usable"
        seen.add(position.inst_id)
        if signed is None:
            block = f"{position.inst_id} position side is not usable"
        else:
            held[position.inst_id] = NamePosition(
                shares=signed,
                upl=Decimal(str(position.upl)),
                pos_side=position.pos_side,
                lever=Decimal(str(position.lever)) if position.lever else None,
            )
        rows.append(
            {
                "avg_px": _num(position.avg_px),
                "ccy": position.ccy or risk.settle_ccy,
                "fee": position.fee,
                "funding_fee": position.funding_fee,
                "imr": position.imr,
                "inst_id": position.inst_id,
                "leverage": _num(position.lever),
                "liq_px": position.liq_px,
                "margin": _num(position.margin),
                "margin_mode": position.margin_mode,
                "mark": None if mark is None else _dec_text(mark),
                "mgn_ratio": position.mgn_ratio,
                "mmr": position.mmr,
                "notional": None if notional is None else _dec_text(notional),
                "pos_side": position.pos_side,
                "realized_pnl": position.realized_pnl,
                "shares": None if signed is None else _dec_text(signed),
                "symbol": symbol,
                "unrealized_pnl": _num(position.upl),
            }
        )
    rows.sort(key=lambda row: str(row["symbol"]))
    return held, rows, block


def _pool_rows(
    pool: CandidatePool,
    held: Mapping[str, NamePosition],
    marks: Mapping[str, Decimal],
    lasts: Mapping[str, str],
    last_sources: Mapping[str, str],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for spec in pool.instruments:
        position = held.get(spec.okx_inst_id)
        shares = Decimal("0") if position is None else position.shares
        mark = marks.get(spec.okx_inst_id)
        notional = Decimal("0") if shares == 0 else None
        if shares != 0 and mark is not None and mark > 0:
            ct_val = Decimal(spec.ct_val)
            if ct_val > 0:
                notional = abs(shares) * mark * ct_val
        upl = None
        if position is not None and position.upl is not None and shares != 0:
            upl = _dec_text(position.upl)
        elif shares == 0:
            upl = "0"
        rows.append(
            {
                "current_notional": None if notional is None else _dec_text(notional),
                "current_price": lasts.get(spec.okx_inst_id),
                "current_price_source": last_sources.get(spec.okx_inst_id, ""),
                "current_shares": _dec_text(shares),
                "inst_id": spec.okx_inst_id,
                "mark": None if mark is None else _dec_text(mark),
                "name": spec.name,
                "symbol": spec.ticker,
                "unrealized_pnl": upl,
            }
        )
    rows.sort(key=lambda row: (Decimal(str(row["current_shares"])) == 0, str(row["symbol"])))
    return rows


def _monitor(
    held: Mapping[str, NamePosition],
    marks: Mapping[str, Decimal],
    pool: CandidatePool,
    risk: RiskSettings,
    extra_ct_val: Mapping[str, Decimal],
    *,
    connected: bool,
    blocked: str | None,
) -> dict[str, object]:
    """Caps from config, totals from official marks and account unrealized PnL."""
    caps = {
        "gross_usdt": _dec_text(risk.gross_cap_usdt),
        "initial_margin_usdt": _dec_text(risk.initial_margin_cap_usdt),
        "leverage": _dec_text(risk.leverage),
        "name_margin_usd": _dec_text(risk.name_margin_cap_usd),
        "net_loss_trigger_usdt": _dec_text(risk.net_loss_trigger_usdt),
        "settle_ccy": risk.settle_ccy,
        "td_mode": risk.td_mode,
    }
    empty_current = {
        "margin_usdt": None,
        "name_margin_symbol": None,
        "name_margin_usdt": None,
        "notional_usdt": None,
        "pnl_usdt": None,
    }
    if blocked or (not connected and not held):
        return {"caps": caps, "current": empty_current}
    gross = Decimal("0")
    priced = True
    pnl = Decimal("0")
    pnl_ok = True
    open_names = 0
    tightest: tuple[Decimal, str] | None = None
    for inst_id, position in held.items():
        if position.shares == 0:
            continue
        open_names += 1
        if position.upl is None:
            pnl_ok = False
        else:
            pnl += position.upl
        spec = pool.by_inst_id.get(inst_id)
        ct_val = Decimal(spec.ct_val) if spec is not None and spec.ct_val else extra_ct_val.get(inst_id)
        mark = marks.get(inst_id)
        if mark is None or mark <= 0 or ct_val is None or ct_val <= 0:
            priced = False
            continue
        notional_row = abs(position.shares) * mark * ct_val
        gross += notional_row
        name_margin = notional_row / risk.leverage
        symbol = spec.ticker if spec is not None else inst_id
        if tightest is None or name_margin > tightest[0]:
            tightest = (name_margin, symbol)
    if not priced:
        margin = None
        notional = None
        name_margin_usdt = None
        name_symbol = None
    elif open_names == 0:
        margin = "0"
        notional = "0"
        name_margin_usdt = "0"
        name_symbol = None
    else:
        notional = _dec_text(gross)
        margin = _dec_text(gross / risk.leverage)
        name_margin_usdt = None if tightest is None else _dec_text(tightest[0])
        name_symbol = None if tightest is None else tightest[1]
    return {
        "caps": caps,
        "current": {
            "margin_usdt": margin,
            "name_margin_symbol": name_symbol,
            "name_margin_usdt": name_margin_usdt,
            "notional_usdt": notional,
            "pnl_usdt": None if not pnl_ok else _dec_text(pnl),
        },
    }


def _cash(balance: AccountBalance | None, risk: RiskSettings) -> dict[str, object] | None:
    if balance is None:
        return None
    detail = next((row for row in balance.details if row.ccy == risk.settle_ccy), None)
    payload: dict[str, object] = {
        "ccy": risk.settle_ccy,
        "total_eq_usd": _num(balance.total_eq_usd),
    }
    if detail is None:
        payload.update({"available": None, "cash": None, "equity": None, "frozen": None})
        return payload
    payload.update(
        {
            "available": _num(detail.available_bal),
            "cash": _num(detail.cash_bal),
            "equity": _num(detail.equity),
            "frozen": _num(detail.frozen_bal),
        }
    )
    return payload


def _position_json(position: NamePosition) -> dict[str, object]:
    return {
        "lever": None if position.lever is None else _dec_text(position.lever),
        "pos_side": position.pos_side,
        "shares": _dec_text(position.shares),
        "upl": None if position.upl is None else _dec_text(position.upl),
    }


def _num(value: float) -> str:
    return _dec_text(Decimal(str(value)))
