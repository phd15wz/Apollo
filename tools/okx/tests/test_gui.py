"""OKX Basket Dashboard. Fakes only: no live orders and no network."""

from __future__ import annotations

import ast
import asyncio
import json
import urllib.request
from decimal import Decimal
from pathlib import Path

import pytest

from tools.okx.errors import MissingCredentials, RiskLimitError
from tools.okx.guards import env_flag, load_cap_book
from tools.okx.gui import APP_TITLE
from tools.okx.gui.batch import (
    NamePosition,
    clear_targets,
    plan_targets,
    submit_batch,
)
from tools.okx.gui.board import assemble_board
from tools.okx.gui.dashboard import Dashboard
from tools.okx.gui.prices import PriceFeed, PriceHub, classify_ticker_message, ticker_subscriptions
from tools.okx.gui.server import serve_in_thread
from tools.okx.okx_config import load_operations, load_pool, load_risk, load_trading
from tools.okx.pilot_policy import protected_limit_px
from tools.okx.private import AccountBalance, AccountConfig, CurrencyBalance, Position
from tools.okx.types import MarkPrice, Ticker

_GUI = Path(__file__).resolve().parents[1] / "gui"
_HTML = _GUI / "static" / "index.html"


class _Sender:
    def __init__(self) -> None:
        self.placed: list[object] = []
        self.levers: list[tuple[str, str, str]] = []

    def place(self, request: object) -> None:
        self.placed.append(request)

    def set_leverage(self, inst_id: str, lever: str, mgn_mode: str) -> None:
        self.levers.append((inst_id, lever, mgn_mode))


class _Public:
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []
        self.marks: dict[str, MarkPrice] = {}
        self.lasts: dict[str, Ticker] = {}

    def mark_price(self, inst_type: str, inst_id: str = "", inst_family: str = "") -> list[MarkPrice]:
        self.calls.append(("mark_price", inst_type, inst_id))
        if inst_id:
            row = self.marks.get(inst_id)
            return [] if row is None else [row]
        return list(self.marks.values())

    def tickers(self, inst_type: str, inst_family: str = "") -> list[Ticker]:
        self.calls.append(("tickers", inst_type))
        return list(self.lasts.values())

    def instruments(self, inst_type: str, inst_id: str = "", inst_family: str = "") -> list[object]:
        self.calls.append(("instruments", inst_id))
        return []

    def ticker(self, inst_id: str) -> object:
        raise AssertionError("single ticker")

    def order_book(self, inst_id: str, depth: int | None = None) -> object:
        raise AssertionError("order book")


class _Private:
    def __init__(self, positions: list[Position]) -> None:
        self.positions_rows = positions
        self.demo = False
        self.calls: list[str] = []

    def balance(self, ccy: str = "") -> AccountBalance:
        self.calls.append("balance")
        detail = CurrencyBalance("USDT", 80.0, 70.0, 90.0, 4.0, 1)
        return AccountBalance(90.0, 1, (detail,))

    def positions(self, inst_type: str = "", inst_id: str = "") -> list[Position]:
        self.calls.append("positions")
        return list(self.positions_rows)

    def account_config(self) -> AccountConfig:
        self.calls.append("config")
        return AccountConfig("2", "net_mode", "read_only", "", "")

    def place_order(self, *args: object, **kwargs: object) -> object:
        raise AssertionError("private place")


def _inst(ticker: str) -> str:
    return load_pool().by_ticker[ticker].okx_inst_id


def _mark(inst_id: str, px: str) -> MarkPrice:
    return MarkPrice("SWAP", inst_id, float(px), 1)


def _last(inst_id: str, px: str) -> Ticker:
    return Ticker.from_dict({"instType": "SWAP", "instId": inst_id, "last": px, "ts": "1"})


def _held(shares: str, upl: str | None = "0", side: str = "net", lever: str | None = "2") -> NamePosition:
    return NamePosition(
        shares=Decimal(shares),
        upl=None if upl is None else Decimal(upl),
        pos_side=side,
        lever=None if lever is None else Decimal(lever),
    )


def _plan(targets: dict[str, object], positions: dict[str, NamePosition], marks: dict[str, Decimal], **kwargs):
    return plan_targets(targets, positions, marks, pos_mode="net_mode", **kwargs)


def test_blank_target_is_not_an_order_and_zero_flattens() -> None:
    mu = _inst("MU")
    lite = _inst("LITE")
    qqq = _inst("QQQ")
    positions = {
        mu: _held("-0.03", "1.25", side="short"),
        lite: _held("0.02", "0.5"),
    }
    marks = {mu: Decimal("80"), lite: Decimal("100"), qqq: Decimal("400")}
    blank = _plan({mu: "", lite: "  ", qqq: None}, positions, marks)
    assert blank.accepted is True
    assert blank.orders == ()
    assert blank.sent is False

    flat = _plan({mu: "0", lite: "0.02"}, positions, marks)
    assert flat.accepted is True
    assert len(flat.orders) == 1
    order = flat.orders[0]
    assert order.inst_id == mu
    assert order.reduce_only is True
    assert order.intent == "close"
    assert order.side == "buy"
    assert order.sz == "0.03"
    assert order.ord_type == "ioc"
    assert order.style == "ioc"
    assert order.ord_type != "market"
    assert order.td_mode == load_risk().td_mode


def test_reset_clears_targets_and_leaves_positions() -> None:
    mu = _inst("MU")
    positions = {mu: _held("0.02", "1")}
    draft = {mu: "0.05"}
    cleared = clear_targets(positions)
    assert cleared[mu].shares == Decimal("0.02")
    assert cleared[mu].upl == Decimal("1")
    assert draft[mu] == "0.05"
    assert _plan({}, cleared, {mu: Decimal("100")}).orders == ()
    assert _plan({mu: "0"}, cleared, {mu: Decimal("100")}).orders[0].reduce_only is True


def test_place_orders_builds_the_delta_batch() -> None:
    mu = _inst("MU")
    lite = _inst("LITE")
    qqq = _inst("QQQ")
    positions = {mu: _held("0.01"), lite: _held("0.05"), qqq: _held("0.02")}
    marks = {mu: Decimal("100"), lite: Decimal("20"), qqq: Decimal("400")}
    plan = _plan({mu: "0.03", lite: "0.02", qqq: "-0.01"}, positions, marks)
    assert plan.accepted is True
    assert plan.sent is False
    by_id = {order.inst_id: order for order in plan.orders if order.inst_id != qqq or order.reduce_only}
    mu_order = next(order for order in plan.orders if order.inst_id == mu)
    lite_order = next(order for order in plan.orders if order.inst_id == lite)
    assert mu_order.side == "buy" and mu_order.sz == "0.02" and mu_order.reduce_only is False
    assert lite_order.side == "sell" and lite_order.sz == "0.03" and lite_order.reduce_only is True
    closes = [order for order in plan.orders if order.inst_id == qqq and order.reduce_only]
    opens = [order for order in plan.orders if order.inst_id == qqq and not order.reduce_only]
    assert len(closes) == 1 and closes[0].side == "sell" and closes[0].sz == "0.02"
    assert len(opens) == 1 and opens[0].side == "sell" and opens[0].sz == "0.01"
    assert by_id
    limit = protected_limit_px(
        side="buy",
        mark=Decimal("100"),
        slippage=load_trading().max_slippage_fraction,
        tick=Decimal("0.01"),
    )
    assert mu_order.px == limit
    assert mu_order.px != "50"


def test_book_caps_and_pool_guard_the_batch() -> None:
    risk = load_risk()
    names = ["GOOGL", "META", "ORCL", "SPCX", "MSFT", "AMZN"]
    targets: dict[str, object] = {}
    marks: dict[str, Decimal] = {}
    for ticker in names:
        inst_id = _inst(ticker)
        targets[inst_id] = "0.18"
        marks[inst_id] = Decimal("100")
        assert load_cap_book().groups_for(inst_id)
        assert all(not group.shared_cap for group in load_cap_book().groups_for(inst_id))
    gross = _plan(targets, {}, marks)
    assert gross.accepted is False
    assert gross.orders == ()
    assert any("gross" in item for item in gross.refusals)

    nvda, amd = _inst("NVDA"), _inst("AMD")
    shared = _plan({nvda: "0.12", amd: "0.12"}, {}, {nvda: Decimal("100"), amd: Decimal("100")})
    assert shared.accepted is False and shared.orders == ()
    assert any("shared" in item for item in shared.refusals)

    solo = _plan({nvda: "0.22"}, {}, {nvda: Decimal("100")})
    assert solo.accepted is False and solo.orders == ()
    assert any(nvda in item and "cap" in item for item in solo.refusals)

    outside = _plan({"BTC-USDT-SWAP": "0.01"}, {}, {"BTC-USDT-SWAP": Decimal("100")})
    assert outside.accepted is False and outside.orders == ()
    assert any("candidate-pool" in item for item in outside.refusals)

    dust = _plan({_inst("MU"): "0.015"}, {}, {_inst("MU"): Decimal("100")})
    assert dust.accepted is False and dust.orders == ()
    assert any("lot" in item for item in dust.refusals)

    triggered = _plan(
        {_inst("MU"): "0.02"},
        {_inst("MU"): _held("0.01", str(-risk.net_loss_trigger_usdt))},
        {_inst("MU"): Decimal("100")},
    )
    assert triggered.accepted is False
    assert any(str(risk.net_loss_trigger_usdt) in item for item in triggered.refusals)
    flatten = _plan(
        {_inst("MU"): "0"},
        {_inst("MU"): _held("0.01", str(-risk.net_loss_trigger_usdt))},
        {_inst("MU"): Decimal("100")},
    )
    assert flatten.accepted is True
    assert flatten.orders[0].reduce_only is True


def test_dry_run_does_not_send(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OKX_LIVE_TRADE", raising=False)
    mu = _inst("MU")
    plan = _plan({mu: "0.01"}, {}, {mu: Decimal("100")})
    assert plan.accepted is True and plan.orders
    sender = _Sender()

    def boom() -> object:
        raise AssertionError("sender factory")

    token = load_operations().live_confirm_token
    for live, confirm, env_live in (
        (True, token, False),
        (False, token, True),
        (True, "nope", True),
    ):
        result = submit_batch(
            plan,
            live=live,
            confirm=confirm,
            env_live=env_live,
            sender=sender,
            sender_factory=boom,
        )
        assert result.sent is False
        assert result.dry_run is True
    assert sender.placed == []
    assert sender.levers == []


def test_confirmed_live_uses_the_sender_and_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OKX_LIVE_TRADE", "1")
    mu, qqq, lite = _inst("MU"), _inst("QQQ"), _inst("LITE")
    marks = {mu: Decimal("100"), qqq: Decimal("100"), lite: Decimal("100")}
    plan = _plan({mu: "0.01", qqq: "0.01", lite: "0.01"}, {}, marks)
    assert plan.accepted is True and len(plan.orders) == 3
    sender = _Sender()
    sent = submit_batch(
        plan,
        live=True,
        confirm=load_operations().live_confirm_token,
        env_live=env_flag("OKX_LIVE_TRADE"),
        sender=sender,
    )
    assert sent.sent is True
    assert len(sender.placed) == 3
    assert all(getattr(row, "ord_type") == "ioc" for row in sender.placed)
    assert all(getattr(row, "reduce_only") is False for row in sender.placed)

    class _Stop:
        def __init__(self) -> None:
            self.places = 0

        def set_leverage(self, inst_id: str, lever: str, mgn_mode: str) -> None:
            return None

        def place(self, request: object) -> None:
            self.places += 1
            if self.places == 2:
                raise RiskLimitError("stop")

    stopped = _Stop()
    result = submit_batch(
        plan,
        live=True,
        confirm=load_operations().live_confirm_token,
        env_live=True,
        sender=stopped,
    )
    assert result.sent is False
    assert stopped.places == 2


def test_monitor_reads_config_and_official_marks_not_last_price() -> None:
    risk = load_risk()
    mu = _inst("MU")
    position = Position(mu, "SWAP", "net", 0.02, 100.0, 1.5, 1.0, "isolated", 2.0, 1)
    first = _view([position], {mu: Decimal("100")}, {mu: "50"})
    second = _view([position], {mu: Decimal("250")}, {mu: "999"})
    caps = first["monitor"]["caps"]
    assert caps["gross_usdt"] == _text(risk.gross_cap_usdt)
    assert caps["initial_margin_usdt"] == _text(risk.initial_margin_cap_usdt)
    assert caps["net_loss_trigger_usdt"] == _text(risk.net_loss_trigger_usdt)
    assert caps["name_margin_usd"] == _text(risk.name_margin_cap_usd)
    assert caps["leverage"] == _text(risk.leverage)
    assert caps["td_mode"] == risk.td_mode
    assert first["monitor"]["current"]["notional_usdt"] == "2"
    assert first["monitor"]["current"]["margin_usdt"] == "1"
    assert first["monitor"]["current"]["pnl_usdt"] == "1.5"
    assert second["monitor"]["current"]["notional_usdt"] == "5"
    assert second["monitor"]["current"]["margin_usdt"] == "2.5"
    assert second["monitor"]["current"]["pnl_usdt"] == "1.5"
    assert first["rows"][0]["current_price"] != first["rows"][0]["mark"]
    row = next(item for item in first["rows"] if item["inst_id"] == mu)
    assert row["current_notional"] == "2"
    assert row["current_price"] == "50"
    assert row["unrealized_pnl"] == "1.5"


def test_last_price_socket_is_tickers_only_and_rest_is_the_fallback() -> None:
    subs = ticker_subscriptions([_inst("MU"), _inst("QQQ")])
    assert subs
    assert {channel for channel, _inst_id in subs} == {"tickers"}
    assert classify_ticker_message("books", "data") == "ignore"
    assert classify_ticker_message("tickers", "data") == "last"
    assert classify_ticker_message("tickers", "stale") == "rest"
    public = _Public()
    public.lasts[_inst("MU")] = _last(_inst("MU"), "41")
    hub = PriceHub()
    feed = PriceFeed(public, [_inst("MU")], hub, __import__("threading").Event(), stream_factory=_boom_stream)
    feed.on_socket_down()
    assert hub.lasts[_inst("MU")] == "41"
    assert ("tickers", "SWAP") in public.calls
    assert all(call[0] != "order_book" for call in public.calls)
    feed.run()
    assert hub.rest_only is True
    assert hub.websocket_up is False

    seen: list[tuple[tuple[str, str], ...]] = []

    class _Stream:
        def __init__(self, subscriptions: list[tuple[str, str]], rest: object = None) -> None:
            seen.append(tuple(subscriptions))
            self.pending = [
                _Msg("data", "books", [{"bids": [["1", "1", "0", "1"]]}]),
                _Msg("data", "tickers", [{"instId": _inst("MU"), "last": "40"}]),
            ]

        async def __aenter__(self) -> "_Stream":
            return self

        async def __aexit__(self, *exc: object) -> None:
            return None

        def __aiter__(self) -> "_Stream":
            return self

        async def __anext__(self) -> _Msg:
            if not self.pending:
                raise StopAsyncIteration
            return self.pending.pop(0)

    live = PriceFeed(public, [_inst("MU")], hub, __import__("threading").Event(), stream_factory=_Stream)
    asyncio.run(live._session())
    assert seen and {channel for channel, _inst_id in seen[0]} == {"tickers"}
    assert hub.lasts[_inst("MU")] == "40"
    assert hub.sources[_inst("MU")] == "websocket"


def test_dashboard_preview_is_dry_run_and_refresh_updates_the_monitor(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OKX_LIVE_TRADE", raising=False)
    mu = _inst("MU")
    public = _Public()
    public.marks[mu] = _mark(mu, "100")
    public.lasts[mu] = _last(mu, "50")
    private = _Private([Position(mu, "SWAP", "net", 0.02, 100.0, 1.5, 1.0, "isolated", 2.0, 1)])

    def boom() -> object:
        raise AssertionError("sender")

    board = Dashboard(public, lambda: private, sender_factory=boom, enable_stream=False)
    plan = board.preview({mu: ""})
    assert plan.sent is False and plan.orders == ()
    snap = board.snapshot()
    assert snap["title"] == APP_TITLE
    assert snap["monitor"]["current"]["notional_usdt"] == "2"
    assert snap["refresh_interval_ms"] == load_operations().intended_check_interval_ms
    assert snap["live_enabled"] is False
    public.marks[mu] = _mark(mu, "250")
    public.lasts[mu] = _last(mu, "999")
    board.refresh_account()
    updated = board.snapshot()
    assert updated["monitor"]["current"]["notional_usdt"] == "5"
    assert updated["monitor"]["current"]["pnl_usdt"] == "1.5"
    row = next(item for item in updated["rows"] if item["inst_id"] == mu)
    assert row["current_price"] == "999"
    assert row["current_notional"] == "5"
    opened = board.preview({mu: "0.03"})
    assert opened.sent is False and opened.orders[0].px != "999"
    calls_before = len(private.calls)
    reset = board.reset()
    assert reset["targets"] == {}
    assert reset["positions"][mu]["shares"] == "0.02"
    assert len(private.calls) == calls_before
    placed = board.place({mu: "0.03"}, live=True, confirm=load_operations().live_confirm_token)
    assert placed.sent is False


def test_http_preview_and_reset_do_not_send(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OKX_LIVE_TRADE", raising=False)
    mu = _inst("MU")
    public = _Public()
    public.marks[mu] = _mark(mu, "100")
    public.lasts[mu] = _last(mu, "50")
    private = _Private([])

    def boom() -> object:
        raise AssertionError("sender")

    board = Dashboard(public, lambda: private, sender_factory=boom, enable_stream=False)
    httpd, _thread = serve_in_thread(board)
    try:
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
        assert "<title>OKX Basket Dashboard</title>" in page
        assert 'placeholder = "unchanged"' in page
        assert 'id="cap-monitor"' in page
        book = json.load(urllib.request.urlopen(base + "/api/book", timeout=5))
        assert book["monitor"]["caps"]["gross_usdt"] == _text(load_risk().gross_cap_usdt)
        body = json.dumps({"targets": {mu: "0.01"}}).encode()
        preview = json.load(_post(base + "/api/preview", body))
        assert preview["sent"] is False and preview["dry_run"] is True
        assert preview["orders"][0]["ord_type"] == "ioc"
        reset = json.load(_post(base + "/api/reset", b"{}"))
        assert reset["targets"] == {}
        refused = json.load(_post(base + "/api/orders", json.dumps({"targets": {mu: "0.01"}, "live": True, "confirm": "send-live"}).encode()))
        assert refused["sent"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_missing_credentials_keep_a_dry_view() -> None:
    def missing() -> object:
        raise MissingCredentials(["OKX_API_KEY"])

    public = _Public()
    board = Dashboard(public, missing, enable_stream=False)
    board.refresh_account()
    snap = board.snapshot()
    assert snap["connected"] is False
    assert "OKX_API_KEY" in str(snap["error"])
    assert snap["rows"]
    assert snap["monitor"]["caps"]["gross_usdt"] == _text(load_risk().gross_cap_usdt)
    assert snap["monitor"]["current"]["notional_usdt"] is None


def test_page_and_order_path_do_not_invent_caps_or_a_second_socket() -> None:
    html = _HTML.read_text(encoding="utf-8")
    assert html.count("OKX Basket Dashboard") >= 2
    assert "IOC" in html and "LMT" in html and "CHS" in html
    assert "hide-price" in html and "hide-chase" in html
    assert "function fmt2" in html and "meter-fill" in html
    assert ">Current Price<" in html and ">Target Shares<" in html and ">Chase Time<" in html
    assert "IM Ratio" not in html and "MM Ratio" not in html
    assert ">current_price<" not in html and ">target_shares<" not in html
    assert f'"{load_trading().default_chase_seconds}"' not in html
    apply_last = html.split("function applyLast")[1].split("function ")[0]
    assert "now-notional" not in apply_last
    assert "data-notional" not in apply_last
    assert "data-pnl" not in apply_last
    risk = load_risk()
    for number in (
        risk.gross_cap_usdt,
        risk.initial_margin_cap_usdt,
        risk.net_loss_trigger_usdt,
        risk.name_margin_cap_usd,
    ):
        assert f'"{number}"' not in html
        assert f">{number}<" not in html
    batch = (_GUI / "batch.py").read_text(encoding="utf-8")
    assert "OkxPublicStream" not in batch
    assert "websocket" not in batch.lower()
    for path in _GUI.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert 'environ["OKX_LIVE_TRADE"]' not in text
        assert "environ['OKX_LIVE_TRADE']" not in text
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(getattr(node.func, "attr", ""), "lower", lambda: "")() == "order_book":
                raise AssertionError(path)


def test_row_order_types_are_ioc_by_default_and_limit_and_chase_are_explicit() -> None:
    trading = load_trading()
    mu = _inst("MU")
    qqq = _inst("QQQ")
    marks = {mu: Decimal("100"), qqq: Decimal("400")}
    skipped = _plan({mu: ""}, {}, marks, order_types={mu: "lmt"})
    assert skipped.orders == () and skipped.accepted is True

    missing = _plan({mu: "0.01"}, {}, marks, order_types={mu: "LMT"})
    assert missing.accepted is False and missing.orders == ()
    assert any("order price" in item for item in missing.refusals)
    sender = _Sender()
    assert submit_batch(missing, live=True, confirm="x", env_live=True, sender=sender).sent is False
    assert sender.placed == []

    priced = _plan({mu: "0.01"}, {}, marks, order_types={mu: "lmt"}, order_prices={mu: "100"})
    assert priced.accepted is True
    assert priced.orders[0].ord_type == "limit"
    assert priced.orders[0].px == "100"
    assert priced.orders[0].style == "lmt"
    through = _plan({mu: "0.01"}, {}, marks, order_types={mu: "lmt"}, order_prices={mu: "200"})
    assert through.accepted is False
    assert any("slippage" in item for item in through.refusals)

    chased = _plan({mu: "0.02"}, {}, marks, order_types={mu: "chs"})
    assert chased.accepted is True
    assert chased.orders[0].intent == "chase"
    assert chased.orders[0].ord_type == trading.default_order_type
    assert chased.orders[0].ord_type != "market"
    assert chased.orders[0].chase_seconds == str(trading.default_chase_seconds)
    assert chased.orders[-1].intent == "cancel"
    assert str(trading.chase_min_interval_ms) in " ".join(chased.notes)
    assert str(trading.max_chase_seconds) not in chased.refusals
    too_long = _plan(
        {mu: "0.02"},
        {},
        marks,
        order_types={mu: "CHS"},
        chase_seconds={mu: str(trading.max_chase_seconds + 1)},
    )
    assert too_long.accepted is False and too_long.orders == ()
    flat = _plan(
        {mu: "0"},
        {mu: _held("0.02", "1")},
        marks,
        order_types={mu: "chs"},
        chase_seconds={mu: ""},
    )
    assert flat.orders[0].reduce_only is True and flat.orders[0].side == "sell"

    mixed = _plan(
        {mu: "0.01", qqq: "0.01"},
        {},
        marks,
        order_types={mu: "ioc", qqq: "lmt"},
        order_prices={qqq: "400"},
    )
    assert {order.inst_id: order.ord_type for order in mixed.orders} == {mu: "ioc", qqq: "limit"}


def test_chase_send_uses_the_chase_path_and_stops_when_cancel_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OKX_LIVE_TRADE", "1")
    mu = _inst("MU")
    plan = _plan({mu: "0.02"}, {}, {mu: Decimal("100")}, order_types={mu: "chs"}, chase_seconds={mu: "1"})
    assert plan.accepted is True

    class _Book(_Sender):
        def __init__(self) -> None:
            super().__init__()
            self.cancels: list[str] = []

        def cancel(self, inst_id: str, cl_ord_id: str) -> None:
            self.cancels.append(cl_ord_id)

    book = _Book()
    sent = submit_batch(
        plan,
        live=True,
        confirm=load_operations().live_confirm_token,
        env_live=True,
        sender=book,
    )
    assert sent.sent is True
    assert [getattr(row, "intent") for row in book.placed] == ["chase"]
    assert book.placed[0].ord_type == "limit"
    assert book.cancels

    class _Unacked(_Book):
        def cancel(self, inst_id: str, cl_ord_id: str) -> None:
            raise ValueError("cancel was not acknowledged")

    stopped = _Unacked()
    result = submit_batch(
        plan,
        live=True,
        confirm=load_operations().live_confirm_token,
        env_live=True,
        sender=stopped,
    )
    assert result.sent is False
    assert len(stopped.placed) == 1


def _view(positions: list[Position], marks: dict[str, Decimal], lasts: dict[str, str]) -> dict[str, object]:
    return assemble_board(
        balance=None,
        positions=positions,
        account=AccountConfig("2", "net_mode", "read_only", "", ""),
        marks=marks,
        lasts=lasts,
        last_sources={inst: "rest" for inst in lasts},
        connected=True,
        error=None,
        block=None,
        price_source="rest",
        demo=False,
    )


def _text(number: Decimal) -> str:
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _post(url: str, body: bytes) -> object:
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(request, timeout=5)


def _boom_stream(subscriptions: object, rest: object = None) -> object:
    raise ImportError("no socket")


class _Msg:
    def __init__(self, kind: str, channel: str, data: object) -> None:
        self.kind = kind
        self.channel = channel
        self.data = data
