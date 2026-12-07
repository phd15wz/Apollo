"""Load OKX operational, trading, and risk settings.

The JSON files under ``tools/okx/config/`` and the candidate-pool YAML are the
source of truth. This module does not choose a second set of numbers.
A fingerprint hashes those files. It is not a live-trading pin.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Mapping


class ConfigError(ValueError):
    """A config file is missing or does not match the expected shape."""


def default_config_dir() -> Path:
    """Config shipped next to this package so ``tools/okx`` can be used alone."""
    return Path(__file__).resolve().parent / "config"


@dataclass(frozen=True, slots=True)
class RiskSettings:
    gross_cap_usdt: Decimal
    initial_margin_cap_usdt: Decimal
    net_loss_trigger_usdt: Decimal
    name_margin_cap_usd: Decimal
    risk_gate_size_fraction: Decimal
    leverage: Decimal
    td_mode: str
    max_set_leverage: int
    lot_step: Decimal
    settle_ccy: str


@dataclass(frozen=True, slots=True)
class StopLossSpec:
    method: str
    default_distance_to_liq_fraction: Decimal | None
    min_exclusive: Decimal
    max_exclusive: Decimal


@dataclass(frozen=True, slots=True)
class TradingSettings:
    default_order_type: str
    close_order_type: str
    live_order_types: frozenset[str]
    market_orders_live: bool
    max_slippage_fraction: Decimal
    default_chase_seconds: int
    max_chase_seconds: int
    chase_min_interval_ms: int
    max_close_attempts: int
    limit_rest_steps_max: int
    stop_loss: StopLossSpec


@dataclass(frozen=True, slots=True)
class OperationsSettings:
    max_input_age_ms: int
    intended_check_interval_ms: int
    pnl_watch_period_seconds: int
    pnl_watch_starts_process: bool
    client_order_prefix: str
    on_demand_plan_id: str
    controller_plan_id: str
    live_confirm_token: str
    futures_acct_lv: str
    pos_modes: frozenset[str]


@dataclass(frozen=True, slots=True)
class SmokeShape:
    inst_id: str
    side: str
    sz: str
    td_mode: str
    ord_type: str
    px_max: str


@dataclass(frozen=True, slots=True)
class DemoSmokeSettings:
    live_allowed: bool
    cash: SmokeShape
    swap: SmokeShape


@dataclass(frozen=True, slots=True)
class ControllerLeg:
    inst_id: str
    open_side: str
    close_side: str
    sz: str
    direction: str
    open_pos_sides: frozenset[str]
    close_pos_sides: frozenset[str]

    @property
    def size(self) -> Decimal:
        return Decimal(self.sz)


@dataclass(frozen=True, slots=True)
class ControllerBook:
    plan_id: str
    admission: bool
    legs: tuple[ControllerLeg, ...]


@dataclass(frozen=True, slots=True)
class PoolInstrument:
    ticker: str
    name: str
    okx_inst_id: str
    status: str
    inst_family: str
    settle_ccy: str
    ct_val: str
    ct_val_ccy: str
    ct_mult: str
    ct_type: str
    tick_sz: str
    lot_sz: str
    min_sz: str
    listing_state: str
    list_time_ms: str
    max_leverage: str
    pending_contract_confirm: bool
    groups: tuple[str, ...]

    @property
    def tradable(self) -> bool:
        """Official listing state is live and the order sizes are present."""
        if self.listing_state != "live" or self.pending_contract_confirm:
            return False
        return all(field.strip() for field in (self.lot_sz, self.min_sz, self.tick_sz, self.ct_val))


@dataclass(frozen=True, slots=True)
class PoolGroup:
    name: str
    shared_cap: bool
    tickers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CandidatePool:
    instruments: tuple[PoolInstrument, ...]
    groups: tuple[PoolGroup, ...]
    by_inst_id: Mapping[str, PoolInstrument]
    by_ticker: Mapping[str, PoolInstrument]


_CACHE: dict[str, Any] = {}


def load_risk(directory: Path | None = None) -> RiskSettings:
    body = _read_json("risk.json", directory)
    return RiskSettings(
        gross_cap_usdt=_dec(body, "gross_cap_usdt"),
        initial_margin_cap_usdt=_dec(body, "initial_margin_cap_usdt"),
        net_loss_trigger_usdt=_dec(body, "net_loss_trigger_usdt"),
        name_margin_cap_usd=_dec(body, "name_margin_cap_usd"),
        risk_gate_size_fraction=_dec(body, "risk_gate_size_fraction"),
        leverage=_dec(body, "leverage"),
        td_mode=_text(body, "td_mode"),
        max_set_leverage=_pos_int(body, "max_set_leverage"),
        lot_step=_dec(body, "lot_step"),
        settle_ccy=_text(body, "settle_ccy"),
    )


def load_trading(directory: Path | None = None) -> TradingSettings:
    body = _read_json("trading.json", directory)
    stop = body.get("stop_loss")
    if not isinstance(stop, dict):
        raise ConfigError("trading.json stop_loss is missing")
    default = stop.get("default_distance_to_liq_fraction")
    types = body.get("live_order_types")
    if not isinstance(types, list) or not types:
        raise ConfigError("trading.json live_order_types is missing")
    return TradingSettings(
        default_order_type=_text(body, "default_order_type"),
        close_order_type=_text(body, "close_order_type"),
        live_order_types=frozenset(str(item) for item in types),
        market_orders_live=body.get("market_orders_live") is True,
        max_slippage_fraction=_dec(body, "max_slippage_fraction"),
        default_chase_seconds=_pos_int(body, "default_chase_seconds"),
        max_chase_seconds=_pos_int(body, "max_chase_seconds"),
        chase_min_interval_ms=_pos_int(body, "chase_min_interval_ms"),
        max_close_attempts=_pos_int(body, "max_close_attempts"),
        limit_rest_steps_max=_pos_int(body, "limit_rest_steps_max"),
        stop_loss=StopLossSpec(
            method=_text(stop, "method"),
            default_distance_to_liq_fraction=None if default in (None, "") else _dec(stop, "default_distance_to_liq_fraction"),
            min_exclusive=_dec(stop, "min_exclusive"),
            max_exclusive=_dec(stop, "max_exclusive"),
        ),
    )


def load_operations(directory: Path | None = None) -> OperationsSettings:
    body = _read_json("operations.json", directory)
    modes = body.get("pos_modes")
    if not isinstance(modes, list) or not modes:
        raise ConfigError("operations.json pos_modes is missing")
    if body.get("pnl_watch_starts_process") is not False:
        raise ConfigError("pnl_watch_starts_process must be false; this package does not start a watcher")
    return OperationsSettings(
        max_input_age_ms=_pos_int(body, "max_input_age_ms"),
        intended_check_interval_ms=_pos_int(body, "intended_check_interval_ms"),
        pnl_watch_period_seconds=_pos_int(body, "pnl_watch_period_seconds"),
        pnl_watch_starts_process=False,
        client_order_prefix=_text(body, "client_order_prefix"),
        on_demand_plan_id=_text(body, "on_demand_plan_id"),
        controller_plan_id=_text(body, "controller_plan_id"),
        live_confirm_token=_text(body, "live_confirm_token"),
        futures_acct_lv=_text(body, "futures_acct_lv"),
        pos_modes=frozenset(str(item) for item in modes),
    )


def load_demo_smoke(directory: Path | None = None) -> DemoSmokeSettings:
    body = _read_json("demo_smoke.json", directory)
    if body.get("live_allowed") is not False:
        raise ConfigError("demo_smoke.json live_allowed must be false")
    return DemoSmokeSettings(
        live_allowed=False,
        cash=_smoke(body.get("cash"), "cash"),
        swap=_smoke(body.get("swap"), "swap"),
    )


def load_controller_book(directory: Path | None = None) -> ControllerBook:
    body = _read_json("controller_book.json", directory)
    if body.get("admission") is not False:
        raise ConfigError("controller_book.json is not an admission list")
    rows = body.get("legs")
    if not isinstance(rows, list) or not rows:
        raise ConfigError("controller_book.json legs are missing")
    legs = tuple(_controller_leg(row) for row in rows)
    return ControllerBook(plan_id=_text(body, "plan_id"), admission=False, legs=legs)


def load_pool(directory: Path | None = None) -> CandidatePool:
    folder = _dir(directory)
    text = _read_text(folder / "candidate_pool.yaml")
    instruments, groups = _parse_pool(text)
    rows = tuple(instruments)
    if len(rows) != len({row.okx_inst_id for row in rows}):
        raise ConfigError("candidate pool repeats an instrument")
    by_inst = {row.okx_inst_id: row for row in rows}
    by_ticker = {row.ticker: row for row in rows}
    return CandidatePool(instruments=rows, groups=tuple(groups), by_inst_id=by_inst, by_ticker=by_ticker)


def config_fingerprint(directory: Path | None = None) -> str:
    """Hash the config files. A change of caps or names changes the hash."""
    folder = _dir(directory)
    payload = {
        "controller_book": _read_json("controller_book.json", folder),
        "demo_smoke": _read_json("demo_smoke.json", folder),
        "operations": _read_json("operations.json", folder),
        "pool": [_instrument_dict(row) for row in load_pool(folder).instruments],
        "risk": _read_json("risk.json", folder),
        "trading": _read_json("trading.json", folder),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]


def _instrument_dict(row: PoolInstrument) -> dict[str, object]:
    return {
        "ct_mult": row.ct_mult,
        "ct_type": row.ct_type,
        "ct_val": row.ct_val,
        "ct_val_ccy": row.ct_val_ccy,
        "groups": list(row.groups),
        "inst_family": row.inst_family,
        "list_time_ms": row.list_time_ms,
        "listing_state": row.listing_state,
        "lot_sz": row.lot_sz,
        "max_leverage": row.max_leverage,
        "min_sz": row.min_sz,
        "name": row.name,
        "okx_inst_id": row.okx_inst_id,
        "pending_contract_confirm": row.pending_contract_confirm,
        "settle_ccy": row.settle_ccy,
        "status": row.status,
        "tick_sz": row.tick_sz,
        "ticker": row.ticker,
    }


def _parse_pool(text: str) -> tuple[list[PoolInstrument], list[PoolGroup]]:
    instruments: list[dict[str, str]] = []
    groups: dict[str, dict[str, object]] = {}
    current: dict[str, str] | None = None
    current_group: str | None = None
    section: str | None = None
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()
        if indent == 0 and content.endswith(":"):
            section = content[:-1]
            current_group = None
            if current is not None:
                instruments.append(current)
                current = None
            continue
        if section == "groups":
            if indent == 2 and content.endswith(":"):
                current_group = content[:-1]
                groups[current_group] = {"shared_cap": False, "tickers": []}
                continue
            if current_group is None or indent < 4 or ":" not in content:
                continue
            key, value = content.split(":", 1)
            key = key.strip()
            value = value.strip()
            if key == "shared_cap":
                groups[current_group]["shared_cap"] = value.lower() == "true"
            elif key == "tickers":
                groups[current_group]["tickers"] = _bracket(value)
            continue
        if section != "instruments":
            continue
        if content.startswith("- ticker:"):
            if current is not None:
                instruments.append(current)
            current = {"ticker": content.split(":", 1)[1].strip()}
            continue
        if current is None or ":" not in content:
            continue
        key, value = content.split(":", 1)
        current[key.strip()] = value.strip()
    if current is not None:
        instruments.append(current)
    if not instruments:
        raise ConfigError("candidate pool has no instruments")
    parsed_groups = [
        PoolGroup(name=name, shared_cap=bool(spec["shared_cap"]), tickers=tuple(str(item) for item in spec["tickers"]))
        for name, spec in groups.items()
    ]
    return [_pool_row(row) for row in instruments], parsed_groups


def _pool_row(row: Mapping[str, str]) -> PoolInstrument:
    groups = _bracket(row.get("groups", ""))
    pending = row.get("pending_contract_confirm", "false").lower() == "true"
    status = row.get("status", "")
    if status != "investable":
        raise ConfigError(f"{row.get('ticker', '?')} is not investable")
    return PoolInstrument(
        ticker=row.get("ticker", ""),
        name=row.get("name", ""),
        okx_inst_id=row.get("okx_inst_id", ""),
        status=status,
        inst_family=row.get("inst_family", ""),
        settle_ccy=row.get("settle_ccy", ""),
        ct_val=_unquote(row.get("ct_val", "")),
        ct_val_ccy=row.get("ct_val_ccy", ""),
        ct_mult=_unquote(row.get("ct_mult", "")),
        ct_type=row.get("ct_type", ""),
        tick_sz=_unquote(row.get("tick_sz", "")),
        lot_sz=_unquote(row.get("lot_sz", "")),
        min_sz=_unquote(row.get("min_sz", "")),
        listing_state=row.get("listing_state", ""),
        list_time_ms=_unquote(row.get("list_time_ms", "")),
        max_leverage=_unquote(row.get("max_leverage", "")),
        pending_contract_confirm=pending,
        groups=tuple(groups),
    )


def _controller_leg(row: object) -> ControllerLeg:
    if not isinstance(row, dict):
        raise ConfigError("controller leg is not an object")
    return ControllerLeg(
        inst_id=_text(row, "inst_id"),
        open_side=_text(row, "open_side"),
        close_side=_text(row, "close_side"),
        sz=_text(row, "sz"),
        direction=_text(row, "direction"),
        open_pos_sides=frozenset(str(item) for item in row.get("open_pos_sides") or []),
        close_pos_sides=frozenset(str(item) for item in row.get("close_pos_sides") or []),
    )


def _smoke(row: object, label: str) -> SmokeShape:
    if not isinstance(row, dict):
        raise ConfigError(f"demo smoke {label} is missing")
    return SmokeShape(
        inst_id=_text(row, "inst_id"),
        side=_text(row, "side"),
        sz=_text(row, "sz"),
        td_mode=_text(row, "td_mode"),
        ord_type=_text(row, "ord_type"),
        px_max=_text(row, "px_max"),
    )


def _read_json(name: str, directory: Path | None) -> dict[str, Any]:
    folder = _dir(directory)
    path = folder / name
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"{name} cannot be read") from exc
    if not isinstance(raw, dict) or raw.get("schema") != 1:
        raise ConfigError(f"{name} schema is not 1")
    return raw


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"{path.name} cannot be read") from exc


def _dir(directory: Path | None) -> Path:
    return default_config_dir() if directory is None else directory


def _text(body: Mapping[str, Any], key: str) -> str:
    value = body.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{key} is missing")
    return value.strip()


def _dec(body: Mapping[str, Any], key: str) -> Decimal:
    try:
        number = Decimal(str(body.get(key)))
    except (InvalidOperation, ValueError) as exc:
        raise ConfigError(f"{key} is not a decimal") from exc
    if not number.is_finite():
        raise ConfigError(f"{key} is not finite")
    return number


def _pos_int(body: Mapping[str, Any], key: str) -> int:
    value = body.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        text = str(value)
        if text.isdigit() and int(text) > 0:
            return int(text)
        raise ConfigError(f"{key} must be a positive integer")
    return value


def _unquote(value: str) -> str:
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        return text[1:-1]
    return text


def _bracket(value: str) -> list[str]:
    inner = _unquote(value.strip())
    if inner.startswith("[") and inner.endswith("]"):
        inner = inner[1:-1]
    return [part.strip() for part in inner.split(",") if part.strip()]
