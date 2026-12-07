"""Offline checks for the on-demand basket. No network and no live order.

Fractions here are fixtures, not approved settings. A passing recorder is
not proof of a live exit.
"""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest

from tools.okx.on_demand import (
    SEND_LIVE,
    BookView,
    FeeSnap,
    InstrumentSnap,
    MarkSnap,
    OnDemandError,
    OperatorCommand,
    OrderSnap,
    PlannedOrder,
    PositionSnap,
    RuntimeState,
    binding_fingerprint,
    build_plan,
    execute,
    load_binding,
    load_view,
    runtime_fingerprint,
    view_from_book,
)
from tools.okx.on_demand_cli import main, open_live_sender
from tools.okx.pilot_control import OrderRequest, projection_ready
from tools.okx.pilot_policy import (
    GROSS_CAP_USDT,
    INITIAL_MARGIN_CAP_USDT,
    NET_LOSS_TRIGGER_USDT,
    PLAN_ID,
    PilotPolicy,
    policy_fingerprint,
)
from tools.okx.recovery import AuditOrder, create_audit, load_audit, save_audit

pytestmark = pytest.mark.usefixtures("clean_okx_env")

NOW = 1_700_000_000_000
MARKS = {
    "MU-USDT-SWAP": Decimal("370"),
    "LITE-USDT-SWAP": Decimal("350"),
    "COHR-USDT-SWAP": Decimal("280"),
    "QQQ-USDT-SWAP": Decimal("670"),
}
SIZES = {
    "MU-USDT-SWAP": "0.01",
    "LITE-USDT-SWAP": "0.01",
    "COHR-USDT-SWAP": "0.02",
    "QQQ-USDT-SWAP": "0.01",
}
SIDES = {
    "MU-USDT-SWAP": "buy",
    "LITE-USDT-SWAP": "buy",
    "COHR-USDT-SWAP": "buy",
    "QQQ-USDT-SWAP": "sell",
}
PIN_POLICY_FINGERPRINT = "cbbed1990f3c739f"
# dddd939's venue-age check lives in pilot_control.py. This change does not
# edit that file, the book, or the audit module.
PIN_SHA256 = {
    "tools/okx/pilot_control.py": "f932a1ad26e01478d4ca35a49d87601d2f62833b277aa93b67155affb7cf40e4",
    "tools/okx/pilot_book.py": "672f9d6ef13a7a188ea2ddd6d6e446e0b7f584b0d10f926a744c9adcb3ba55b1",
    "tools/okx/pilot_audit.py": "e656354495c5716b98d7847d422b632c2167eb6928bac5647dc55d44a43f888d",
}


def _policy(**overrides: object) -> PilotPolicy:
    values: dict[str, object] = {
        "distance_to_liq_fraction": Decimal("0.25"),
        "max_slippage_fraction": Decimal("0.01"),
        "max_input_age_ms": 5_000,
        "entry_ord_type": "ioc",
        "limit_rest_steps": None,
        "max_close_attempts": 3,
        "acknowledge_leg_can_liquidate_before_portfolio_stop": True,
        "acknowledge_public_tier_table": True,
        "acknowledge_between_check_risk": True,
    }
    values.update(overrides)
    return PilotPolicy(**values)  # type: ignore[arg-type]


def _instrument() -> InstrumentSnap:
    return InstrumentSnap(
        Decimal("1"),
        "1",
        "linear",
        "USDT",
        "live",
        Decimal("0.1"),
        Decimal("0.01"),
        Decimal("0.01"),
        "g1",
        NOW,
    )


def _view(
    *,
    positions: tuple[PositionSnap, ...] = (),
    pending: tuple[OrderSnap, ...] = (),
    marks: dict[str, Decimal] | None = None,
    upl: dict[str, Decimal] | None = None,
    now_ms: int = NOW,
    baseline_ms: int | None = NOW,
    bills: tuple = (),
    perm: str = "read_only,trade",
    acct_lv: str = "2",
) -> BookView:
    chosen = dict(MARKS if marks is None else marks)
    unrealized = upl or {}
    rows = list(positions)
    if not rows and unrealized:
        rows = [_position(inst, MARKS[inst], unrealized.get(inst, Decimal("0"))) for inst in MARKS]
    return BookView(
        now_ms=now_ms,
        pos_mode="net_mode",
        acct_lv=acct_lv,
        perm=perm,
        account_observed_ms=now_ms,
        positions=tuple(rows),
        pending=pending,
        marks={
            inst: MarkSnap(price, now_ms, now_ms)
            for inst, price in chosen.items()
        },
        instruments={inst: _instrument() for inst in MARKS},
        fees={inst: FeeSnap(Decimal("-0.001"), "Lv1", "g1", now_ms, now_ms) for inst in MARKS},
        mmrs={inst: Decimal("0.01") for inst in MARKS},
        levers={inst: "2" for inst in MARKS},
        bills=bills,
        baseline_ms=baseline_ms,
    )


def _position(inst: str, avg: Decimal, upl: Decimal, *, liq: Decimal | None = None) -> PositionSnap:
    short = inst.startswith("QQQ")
    if liq is None:
        liq = avg * (Decimal("1.5") if short else Decimal("0.5"))
    return PositionSnap(
        inst_id=inst,
        pos_side="net",
        pos=Decimal(SIZES[inst]) * (Decimal("-1") if short else Decimal("1")),
        avg_px=avg,
        upl=upl,
        liq_px=liq,
        mgn_mode="isolated",
        observed_ms=NOW,
    )


def _open_view(**kwargs: object) -> BookView:
    upl = kwargs.pop("upl", {inst: Decimal("0") for inst in MARKS})
    marks = kwargs.pop("marks", None)
    now_ms = int(kwargs.pop("now_ms", NOW))  # type: ignore[arg-type]
    positions = tuple(
        _position(inst, MARKS[inst], upl.get(inst, Decimal("0")))  # type: ignore[union-attr]
        for inst in MARKS
    )
    view = _view(positions=positions, marks=marks, now_ms=now_ms, **kwargs)  # type: ignore[arg-type]
    return view


def _command(verb: str, **overrides: object) -> OperatorCommand:
    legs = overrides.pop("legs", None)
    if legs is None and verb in {"place", "close", "chase"}:
        if verb == "close":
            legs = tuple((inst, SIZES[inst]) for inst in MARKS)
        else:
            legs = tuple((inst, SIDES[inst], SIZES[inst]) for inst in MARKS)
    values: dict[str, object] = {
        "verb": verb,
        "operator": "Isaac",
        "policy": _policy(),
        "legs": tuple(legs or ()),
        "client_order_ids": (),
        "live": False,
        "confirm": "",
        "baseline_ms": None,
    }
    values.update(overrides)
    return OperatorCommand(**values)  # type: ignore[arg-type]


class Recorder:
    def __init__(self, fail_after: int | None = None) -> None:
        self.placed: list[OrderRequest] = []
        self.cancelled: list[tuple[str, str]] = []
        self.fail_after = fail_after

    def place(self, request: OrderRequest) -> None:
        if self.fail_after is not None and len(self.placed) >= self.fail_after:
            raise RuntimeError("rejected")
        self.placed.append(request)

    def cancel(self, inst_id: str, cl_ord_id: str) -> None:
        self.cancelled.append((inst_id, cl_ord_id))

    def set_leverage(self, *_args: object, **_kwargs: object) -> None:
        raise AssertionError("on-demand must not set leverage")


def _closes(orders: tuple[PlannedOrder, ...]) -> list[PlannedOrder]:
    return [row for row in orders if row.intent == "close"]


def test_binding_file_matches_the_pinned_caps_and_the_pin_fingerprint_is_unchanged() -> None:
    assert GROSS_CAP_USDT == Decimal("30")
    assert INITIAL_MARGIN_CAP_USDT == Decimal("15")
    assert NET_LOSS_TRIGGER_USDT == Decimal("7")
    assert PLAN_ID == "2026-11-19-mu-lite-cohr-qqq"
    assert policy_fingerprint(PilotPolicy()) == PIN_POLICY_FINGERPRINT
    assert load_binding() == binding_fingerprint()
    for name, digest in PIN_SHA256.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest


def test_policy_file_drift_refuses_before_a_send(tmp_path: Path) -> None:
    path = tmp_path / "config"
    path.mkdir()
    (path / "risk.json").write_text("{", encoding="utf-8")
    with pytest.raises(OnDemandError, match="config"):
        build_plan(_command("step"), _view(), policy_path=path)
    sender = Recorder()
    result = execute(_command("step", live=True, confirm=SEND_LIVE), _view(), sender=sender, audit_path=tmp_path / "a.json", policy_path=path)
    assert result.sent is False
    assert sender.placed == []
    assert not (tmp_path / "a.json").exists()


def test_dry_run_close_of_the_four_leg_book_is_reduce_only_and_sends_nothing(tmp_path: Path) -> None:
    sender = Recorder()
    result = execute(_command("close"), _open_view(), sender=sender, audit_path=tmp_path / "audit.json")
    assert result.accepted is True
    assert result.sent is False
    assert sender.placed == []
    assert sender.cancelled == []
    assert not (tmp_path / "audit.json").exists()
    closes = _closes(result.orders)
    assert {row.inst_id for row in closes} == set(MARKS)
    assert all(row.reduce_only is True and row.td_mode == "isolated" and row.ord_type == "ioc" for row in closes)
    qqq = next(row for row in closes if row.inst_id == "QQQ-USDT-SWAP")
    assert qqq.side == "buy"
    assert qqq.pos_side == ""
    assert next(row.side for row in closes if row.inst_id == "MU-USDT-SWAP") == "sell"


def test_dry_run_place_uses_open_sides_and_exact_plan_sizes() -> None:
    result = build_plan(_command("place"), _view(baseline_ms=None, bills=None))
    assert result.accepted is True
    assert result.sent is False
    assert {row.inst_id: (row.side, row.sz, row.reduce_only) for row in result.orders} == {
        "MU-USDT-SWAP": ("buy", "0.01", False),
        "LITE-USDT-SWAP": ("buy", "0.01", False),
        "COHR-USDT-SWAP": ("buy", "0.02", False),
        "QQQ-USDT-SWAP": ("sell", "0.01", False),
    }
    assert all(row.td_mode == "isolated" for row in result.orders)


def test_place_refuses_names_and_sizes_outside_the_plan() -> None:
    refused = build_plan(
        _command("place", legs=(("BTC-USDT-SWAP", "buy", "0.01"), ("MU-USDT-SWAP", "buy", "0.01"))),
        _view(baseline_ms=None, bills=None),
    )
    assert refused.accepted is False
    assert refused.orders == ()
    oversized = build_plan(
        _command("place", legs=(("MU-USDT-SWAP", "buy", "1"),)),
        _view(baseline_ms=None, bills=None),
    )
    assert oversized.accepted is False
    assert oversized.orders == ()


def test_place_refuses_the_book_cap_and_the_shared_name_cap() -> None:
    marks = dict(MARKS)
    marks["MU-USDT-SWAP"] = Decimal("10000")
    capped = build_plan(_command("place"), _view(marks=marks, baseline_ms=None, bills=None))
    assert capped.accepted is False
    assert capped.orders == ()
    optical = build_plan(
        _command("place", legs=(("LITE-USDT-SWAP", "buy", "0.01"), ("COHR-USDT-SWAP", "buy", "0.02"))),
        _view(
            marks={"LITE-USDT-SWAP": Decimal("2200"), "COHR-USDT-SWAP": Decimal("100"), **{k: v for k, v in MARKS.items() if k not in {"LITE-USDT-SWAP", "COHR-USDT-SWAP"}}},
            baseline_ms=None,
            bills=None,
        ),
    )
    assert optical.accepted is False
    assert any("cap" in item.lower() or "margin" in item.lower() for item in optical.refusals)


def test_missing_operator_and_live_without_confirm_send_nothing(tmp_path: Path) -> None:
    sender = Recorder()
    missing = execute(_command("close", operator="  "), _open_view(), sender=sender)
    assert missing.accepted is False
    assert sender.placed == []
    unconfirmed = execute(
        _command("close", live=True, confirm=""),
        _open_view(),
        sender=sender,
        audit_path=tmp_path / "audit.json",
    )
    assert unconfirmed.sent is False
    assert sender.placed == []
    assert not (tmp_path / "audit.json").exists()
    no_audit = execute(_command("close", live=True, confirm=SEND_LIVE), _open_view(), sender=sender)
    assert no_audit.sent is False
    assert sender.placed == []


def test_live_close_sends_the_basket_once_and_records_it(tmp_path: Path) -> None:
    sender = Recorder()
    path = tmp_path / "audit.json"
    result = execute(_command("close", live=True, confirm=SEND_LIVE), _open_view(), sender=sender, audit_path=path)
    assert result.sent is True
    assert len(sender.placed) == 4
    assert all(row.reduce_only is True for row in sender.placed)
    assert next(row.side for row in sender.placed if row.inst_id == "QQQ-USDT-SWAP") == "buy"
    audit = load_audit(path, plan_id="on-demand-usdt-swap", policy_fingerprint=runtime_fingerprint(_policy()))
    assert [row.intent for row in audit.orders] == ["close"] * 4
    assert audit.phase == "unwinding"
    with pytest.raises(Exception, match="fingerprint"):
        load_audit(path, plan_id="on-demand-usdt-swap", policy_fingerprint="ab" * 8)


def test_read_only_permission_does_not_send(tmp_path: Path) -> None:
    sender = Recorder()
    result = execute(
        _command("close", live=True, confirm=SEND_LIVE),
        _open_view(perm="read_only"),
        sender=sender,
        audit_path=tmp_path / "audit.json",
    )
    assert result.sent is False
    assert sender.placed == []


def test_trigger_and_leg_stop_flatten_every_open_leg_and_block_a_new_place() -> None:
    triggered = build_plan(_command("step"), _open_view(upl={inst: Decimal("-1.75") for inst in MARKS}))
    assert triggered.safety_reason is not None and "-7" in triggered.safety_reason
    assert {row.inst_id for row in _closes(triggered.orders)} == set(MARKS)
    assert all(row.reduce_only is True for row in _closes(triggered.orders))
    held = build_plan(_command("step"), _open_view(upl={"MU-USDT-SWAP": Decimal("-6.999")}))
    assert held.orders == ()
    assert held.safety_reason is None
    blocked = build_plan(
        _command("place", legs=(("MU-USDT-SWAP", "buy", "0.01"),)),
        _open_view(upl={inst: Decimal("-1.75") for inst in MARKS}),
    )
    assert blocked.accepted is False
    assert blocked.orders == ()

    _liq, stop, _loss = projection_ready(
        direction="long",
        mark=Decimal("370"),
        pos=Decimal("0.01"),
        ct_val=Decimal("1"),
        mmr=Decimal("0.01"),
        taker_signed=Decimal("-0.001"),
        distance_fraction=Decimal("0.25"),
    )
    positions = []
    for inst in MARKS:
        row = _position(inst, MARKS[inst], Decimal("0"))
        if inst == "MU-USDT-SWAP":
            row = PositionSnap(
                inst, "net", Decimal("0.01"), Decimal("370"), Decimal("0"), _liq, "isolated", NOW
            )
        positions.append(row)
    view = _view(
        positions=tuple(positions),
        marks={**MARKS, "MU-USDT-SWAP": stop},
    )
    stopped = build_plan(_command("step"), view)
    assert stopped.safety_reason is not None and "leg stop" in stopped.safety_reason
    assert {row.inst_id for row in _closes(stopped.orders)} == set(MARKS)
    assert next(row for row in stopped.orders if row.inst_id == "QQQ-USDT-SWAP").side == "buy"


def test_a_later_clock_does_not_flatten_a_profitable_book() -> None:
    later = NOW + 15 * 60 * 1000
    view = _open_view(now_ms=later, upl={inst: Decimal("0.1") for inst in MARKS})
    result = build_plan(_command("step"), view)
    assert result.orders == ()
    assert result.safety_reason is None


def test_incomplete_ledger_is_not_treated_as_zero() -> None:
    view = _open_view(bills=None, baseline_ms=None)
    result = build_plan(_command("step"), view)
    assert result.safety_reason is not None
    assert "not treated as zero" in result.safety_reason
    assert {row.inst_id for row in _closes(result.orders)} == set(MARKS)


def test_dust_and_oversized_legs_are_not_rounded_or_closed_larger() -> None:
    positions = []
    for inst in MARKS:
        row = _position(inst, MARKS[inst], Decimal("-1.75"))
        if inst == "MU-USDT-SWAP":
            row = PositionSnap(inst, "net", Decimal("0.001"), MARKS[inst], Decimal("-1.75"), Decimal("100"), "isolated", NOW)
        if inst == "LITE-USDT-SWAP":
            row = PositionSnap(inst, "net", Decimal("0.05"), MARKS[inst], Decimal("-1.75"), Decimal("100"), "isolated", NOW)
        positions.append(row)
    result = build_plan(_command("step"), _view(positions=tuple(positions)))
    closed = {row.inst_id for row in _closes(result.orders)}
    assert "MU-USDT-SWAP" not in closed
    assert "LITE-USDT-SWAP" in closed
    assert "COHR-USDT-SWAP" in closed
    assert "QQQ-USDT-SWAP" in closed
    lite = next(row for row in _closes(result.orders) if row.inst_id == "LITE-USDT-SWAP")
    assert lite.sz == "0.05"
    assert any("not rounded up" in note for note in result.notes)


def test_cancel_is_limited_to_this_runtime(tmp_path: Path) -> None:
    pending = (
        OrderSnap("MU-USDT-SWAP", "APLOD0001", "buy", Decimal("0.01"), Decimal("0"), "live", NOW),
        OrderSnap("QQQ-USDT-SWAP", "EXT999", "sell", Decimal("0.01"), Decimal("0"), "live", NOW),
    )
    state = RuntimeState(submitted_ids=frozenset({"APLOD0001"}))
    view = _view(pending=pending, baseline_ms=None, bills=None)
    foreign = build_plan(_command("cancel", client_order_ids=("EXT999",)), view, state)
    assert foreign.accepted is True
    assert foreign.orders[0].cl_ord_id == "EXT999"
    missing = build_plan(_command("cancel", client_order_ids=("NO-SUCH",)), view, state)
    assert missing.accepted is False
    assert missing.orders == ()
    ours = build_plan(_command("cancel", client_order_ids=("APLOD0001",)), view, state)
    assert ours.accepted is True
    assert ours.orders[0].intent == "cancel"
    sender = Recorder()
    path = tmp_path / "audit.json"
    created = create_audit(path, plan_id="on-demand-usdt-swap", policy_fingerprint=runtime_fingerprint(_policy()))
    created.orders.append(AuditOrder("APLOD0001", "MU-USDT-SWAP", "place", True))
    save_audit(path, created)
    sent = execute(
        _command("cancel", client_order_ids=("APLOD0001",), live=True, confirm=SEND_LIVE),
        view,
        sender=sender,
        audit_path=path,
    )
    assert sent.sent is True
    assert sender.cancelled == [("MU-USDT-SWAP", "APLOD0001")]
    assert sender.placed == []


def test_a_failed_leg_stops_the_rest_of_the_basket(tmp_path: Path) -> None:
    sender = Recorder(fail_after=1)
    result = execute(
        _command("close", live=True, confirm=SEND_LIVE),
        _open_view(),
        sender=sender,
        audit_path=tmp_path / "audit.json",
    )
    assert result.sent is False
    assert [row.inst_id for row in sender.placed] == ["MU-USDT-SWAP"]
    assert "stopped" in result.notes[-1]
    audit = load_audit(
        tmp_path / "audit.json",
        plan_id="on-demand-usdt-swap",
        policy_fingerprint=runtime_fingerprint(_policy()),
    )
    assert [row.inst_id for row in audit.orders] == ["MU-USDT-SWAP", "LITE-USDT-SWAP"]


def test_exhausted_step_does_not_send_but_an_owner_close_still_can(tmp_path: Path) -> None:
    state = RuntimeState(close_attempts=3, phase="escalated", baseline_ms=NOW)
    view = _open_view(upl={inst: Decimal("-1.75") for inst in MARKS})
    stepped = build_plan(_command("step"), view, state)
    assert stepped.sendable is False
    assert _closes(stepped.orders)
    sender = Recorder()
    # Live step loads attempts from the audit, not from the unused state argument.
    path = tmp_path / "audit.json"
    audit = create_audit(path, plan_id="on-demand-usdt-swap", policy_fingerprint=runtime_fingerprint(_policy()))
    audit.close_attempts = 3
    audit.phase = "escalated"
    audit.baseline_ms = NOW
    save_audit(path, audit)
    stepped_live = execute(_command("step", live=True, confirm=SEND_LIVE), view, sender=sender, audit_path=path)
    assert stepped_live.sent is False
    assert sender.placed == []
    closed = execute(_command("close", live=True, confirm=SEND_LIVE), view, sender=sender, audit_path=path)
    assert closed.sent is True
    assert len(sender.placed) == 4
    assert all(row.reduce_only is True for row in sender.placed)


def test_cli_plan_prints_the_close_and_does_not_open_a_live_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    view_path = tmp_path / "view.json"
    view_path.write_text(_view_json(_open_view()), encoding="utf-8")

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("plan opened a live client")

    monkeypatch.setattr("tools.okx.on_demand_cli.open_live_sender", _boom)
    code = main(
        [
            "plan",
            "--verb",
            "close",
            "--operator",
            "Isaac",
            "--leg",
            "MU-USDT-SWAP:0.01",
            "--leg",
            "LITE-USDT-SWAP:0.01",
            "--leg",
            "COHR-USDT-SWAP:0.02",
            "--leg",
            "QQQ-USDT-SWAP:0.01",
            "--view",
            str(view_path),
            "--distance-to-liq",
            "0.25",
            "--max-slippage",
            "0.01",
            "--max-input-age-ms",
            "5000",
            "--entry-ord-type",
            "ioc",
            "--max-close-attempts",
            "3",
            "--ack-leg-liquidation",
            "--ack-public-tier",
            "--ack-between-checks",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["sent"] is False
    qqq = next(row for row in payload["orders"] if row["inst_id"] == "QQQ-USDT-SWAP")
    assert qqq["side"] == "buy"
    assert qqq["reduce_only"] is True
    assert qqq["td_mode"] == "isolated"
    loaded = load_view(view_path)
    assert loaded.now_ms == NOW


def test_live_sender_does_not_force_the_trade_unlock(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    class _Stop:
        def __init__(self, *args: object, **kwargs: object) -> None:
            captured.update(kwargs)
            raise OnDemandError("stop before any request")

    monkeypatch.setattr("tools.okx.private.PrivateClient", _Stop)
    with pytest.raises(OnDemandError, match="stop"):
        open_live_sender(NOW)
    assert captured["demo"] is False
    assert captured["pilot_plan"] is True
    assert captured["allow_orders"] is True
    assert "live_trade" not in captured


def test_view_from_book_reads_without_placing() -> None:
    class _Book:
        def __init__(self) -> None:
            self.placed: list[object] = []

        def begin_reads(self) -> None:
            return None

        def account(self) -> object:
            from tools.okx.pilot_control import AccountSnap as Snap

            return Snap("2", "net_mode", "read_only,trade", NOW)

        def positions(self) -> tuple[PositionSnap, ...]:
            return (_position("QQQ-USDT-SWAP", Decimal("670"), Decimal("0.2")),)

        def pending(self) -> tuple[OrderSnap, ...]:
            return ()

        def mark(self, inst_id: str) -> MarkSnap:
            return MarkSnap(MARKS[inst_id], NOW, NOW)

        def instrument(self, inst_id: str) -> InstrumentSnap:
            del inst_id
            return _instrument()

        def fee(self, inst_id: str) -> FeeSnap:
            del inst_id
            return FeeSnap(Decimal("-0.001"), "Lv1", "g1", NOW, NOW)

        def tiers(self, inst_id: str) -> tuple[object, ...]:
            del inst_id
            from tools.okx.pilot_control import TierSnap

            return (TierSnap(Decimal("0"), Decimal("1000"), Decimal("0.01"), Decimal("50"), NOW),)

        def leverage(self, inst_id: str) -> tuple[object, ...]:
            del inst_id
            from tools.okx.pilot_control import LeverSnap

            return (LeverSnap("net", "2", "isolated"),)

        def bills(self, inst_id: str, begin_ms: int) -> tuple[object, ...]:
            del inst_id, begin_ms
            return ()

        def place(self, request: object) -> None:
            self.placed.append(request)

    book = _Book()
    view = view_from_book(book, now_ms=NOW, baseline_ms=NOW)
    assert view.marks["QQQ-USDT-SWAP"].mark_px == Decimal("670")
    assert view.positions[0].pos == Decimal("-0.01")
    assert view.levers["MU-USDT-SWAP"] == "2"
    assert book.placed == []


def _view_json(view: BookView) -> str:
    def dec(value: Decimal | None) -> str | None:
        return None if value is None else format(value, "f")

    payload = {
        "schema": 1,
        "now_ms": view.now_ms,
        "pos_mode": view.pos_mode,
        "acct_lv": view.acct_lv,
        "perm": view.perm,
        "account_observed_ms": view.account_observed_ms,
        "baseline_ms": view.baseline_ms,
        "positions": [
            {
                "inst_id": row.inst_id,
                "pos_side": row.pos_side,
                "pos": dec(row.pos),
                "avg_px": dec(row.avg_px),
                "upl": dec(row.upl),
                "liq_px": dec(row.liq_px),
                "mgn_mode": row.mgn_mode,
                "observed_ms": row.observed_ms,
            }
            for row in view.positions
        ],
        "pending": [],
        "marks": {
            inst: {"mark_px": dec(row.mark_px), "exchange_ts_ms": row.exchange_ts_ms, "observed_ms": row.observed_ms}
            for inst, row in view.marks.items()
        },
        "instruments": {
            inst: {
                "ct_val": dec(row.ct_val),
                "ct_mult": row.ct_mult,
                "ct_type": row.ct_type,
                "settle_ccy": row.settle_ccy,
                "state": row.state,
                "tick_sz": dec(row.tick_sz),
                "lot_sz": dec(row.lot_sz),
                "min_sz": dec(row.min_sz),
                "group_id": row.group_id,
                "observed_ms": row.observed_ms,
            }
            for inst, row in view.instruments.items()
        },
        "fees": {
            inst: {
                "taker": dec(row.taker),
                "level": row.level,
                "group_id": row.group_id,
                "ts_ms": row.ts_ms,
                "observed_ms": row.observed_ms,
            }
            for inst, row in view.fees.items()
        },
        "mmrs": {inst: dec(value) for inst, value in view.mmrs.items()},
        "levers": view.levers,
        "bills": [],
    }
    return json.dumps(payload)
