"""Chase replays. No network and no live order."""

from __future__ import annotations

from decimal import Decimal

import pytest

from tools.okx.chase import ChaseQuote, ChaseSpec, apply_chase, drive_live_chase, resolve_chase_seconds, run_chase
from tools.okx.okx_config import load_trading

pytestmark = pytest.mark.usefixtures("clean_okx_env")


def _spec(**overrides: object) -> ChaseSpec:
    trading = load_trading()
    values: dict[str, object] = {
        "inst_id": "MU-USDT-SWAP",
        "side": "buy",
        "sz": "0.02",
        "ord_type": trading.default_order_type,
        "seconds": trading.default_chase_seconds,
        "slippage": Decimal("0.01"),
        "max_input_age_ms": 5000,
        "td_mode": "isolated",
        "reduce_only": False,
        "pos_side": "",
        "tick": Decimal("0.01"),
        "lot": Decimal("0.01"),
        "min_sz": Decimal("0.01"),
        "start_ms": 1_000_000,
    }
    values.update(overrides)
    return ChaseSpec(**values)  # type: ignore[arg-type]


def _quote(now: int, mark: str, *, filled: str = "0", ack: bool = True, age: int = 0) -> ChaseQuote:
    return ChaseQuote(
        now_ms=now,
        mark=Decimal(mark),
        exchange_ts_ms=now - age,
        observed_ms=now,
        filled_sz=Decimal(filled),
        cancel_ack=ack,
    )


class _Book:
    def __init__(self) -> None:
        self.open_ids: set[str] = set()
        self.events: list[tuple[str, str, str]] = []

    def place_chase(self, action: object) -> None:
        kind = getattr(action, "ord_type")
        if kind == "market":
            raise AssertionError("chase sent a market order")
        order_id = getattr(action, "cl_ord_id")
        if self.open_ids and kind == "limit":
            raise AssertionError("a second limit was sent while one was working")
        if kind == "limit":
            self.open_ids.add(order_id)
        self.events.append(("place", order_id, getattr(action, "px")))

    def cancel(self, inst_id: str, cl_ord_id: str) -> None:
        del inst_id
        self.open_ids.discard(cl_ord_id)
        self.events.append(("cancel", cl_ord_id, ""))


def test_default_order_type_is_limit_and_seconds_come_from_config() -> None:
    trading = load_trading()
    assert trading.default_order_type == "limit"
    assert trading.market_orders_live is False
    assert resolve_chase_seconds(None) == trading.default_chase_seconds
    with pytest.raises(ValueError, match="1.."):
        resolve_chase_seconds(trading.max_chase_seconds + 1)


def test_limit_chase_reprices_inside_the_cap_and_cancels_the_residual() -> None:
    spec = _spec(seconds=2)
    report = run_chase(
        spec,
        (
            _quote(1_000_000, "100"),
            _quote(1_000_500, "101"),
            _quote(1_002_000, "102", filled="0.01"),
        ),
    )
    places = [row for row in report.actions if row.kind == "place"]
    assert places[0].ord_type == "limit"
    assert places[0].px == "101"
    assert Decimal(places[-1].px) <= Decimal("102") * Decimal("1.01")
    assert report.actions[-1].kind == "cancel"
    assert report.hanging is False
    assert report.filled_sz == "0.01"
    book = _Book()
    apply_chase(report, book)
    assert book.open_ids == set()
    assert book.events[-1][0] == "cancel"


def test_ioc_chase_does_not_stack_and_stops_when_the_residual_is_uncertain() -> None:
    spec = _spec(ord_type="ioc", seconds=2)
    clean = run_chase(
        spec,
        (
            _quote(1_000_000, "100"),
            _quote(1_000_400, "100.2", filled="0.01"),
        ),
    )
    assert all(row.ord_type == "ioc" for row in clean.actions if row.kind == "place")
    assert clean.hanging is False
    assert clean.filled_sz == "0.01"
    stuck = run_chase(spec, (_quote(1_000_000, "100", ack=False),))
    assert stuck.hanging is True
    assert sum(1 for row in stuck.actions if row.kind == "place") == 1
    with pytest.raises(ValueError, match="uncertain"):
        drive_live_chase(spec, (_quote(1_000_000, "100", ack=False),), _Book())


def test_stale_quote_cancels_and_does_not_replace() -> None:
    spec = _spec(seconds=3, max_input_age_ms=1000)
    report = run_chase(
        spec,
        (
            _quote(1_000_000, "100"),
            _quote(1_001_000, "110", age=5000),
        ),
    )
    assert report.stopped_reason == "stale_quote"
    assert report.hanging is False
    assert [row.kind for row in report.actions] == ["place", "cancel"]
    assert Decimal(report.actions[0].px) <= Decimal("101")


def test_dry_run_apply_is_not_required_to_leave_an_order() -> None:
    report = run_chase(_spec(seconds=1), (_quote(1_000_000, "50"),))
    assert report.hanging is False
    assert report.actions[-1].kind == "cancel"
