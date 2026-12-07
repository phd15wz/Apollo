"""OKX Basket Dashboard session.

Reads the account and official marks on the configured check interval, on
open, and after a preview or place. Last prices are a separate display feed.
Orders stay on the existing place path and are dry-run unless live trading
is already enabled. This module does not set ``OKX_LIVE_TRADE``.
"""

from __future__ import annotations

import os
import threading
from decimal import Decimal
from typing import Callable

from tools.okx.errors import MissingCredentials
from tools.okx.guards import env_flag, resolve_demo, resolve_risk_gate
from tools.okx.okx_config import load_operations, load_pool, load_risk

from tools.okx.gui.batch import BatchPlan, NamePosition, plan_targets, plan_to_json, submit_batch
from tools.okx.gui.board import assemble_board, fetch_ct_vals, fetch_marks
from tools.okx.gui.prices import PriceFeed, PriceHub


class Dashboard:
    """One local board. The price thread is display-only."""

    def __init__(
        self,
        public: object,
        private_factory: Callable[[], object],
        *,
        sender_factory: Callable[[], object] | None = None,
        enable_stream: bool = True,
        stream_factory: Callable[..., object] | None = None,
    ) -> None:
        self.public = public
        self.private_factory = private_factory
        self.sender_factory = sender_factory
        self.enable_stream = enable_stream
        self.stop = threading.Event()
        self.hub = PriceHub()
        inst_ids = tuple(row.okx_inst_id for row in load_pool().instruments)
        self.feed = PriceFeed(public, inst_ids, self.hub, self.stop, stream_factory=stream_factory)
        self._lock = threading.Lock()
        self.error: str | None = None
        self.connected = False
        self.demo: bool | None = None
        self.block: str | None = None
        self.balance = None
        self.account = None
        self.positions: list[object] = []
        self.marks: dict[str, Decimal] = {}
        self.extra_ct: dict[str, Decimal] = {}
        self.plan_positions: dict[str, NamePosition] = {}
        self.pos_mode = ""
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        if self._threads:
            return
        account = threading.Thread(target=self._account_loop, name="okx-basket-account", daemon=True)
        self._threads.append(account)
        account.start()
        if self.enable_stream:
            prices = threading.Thread(target=self.feed.run, name="okx-basket-last", daemon=True)
            self._threads.append(prices)
            prices.start()
        else:
            try:
                self.feed.rest_snapshot()
            except Exception as exc:  # noqa: BLE001 — keep the board up
                self.error = str(exc)

    def stop_board(self) -> None:
        self.stop.set()

    def refresh_account(self) -> None:
        """Balance, positions, and official marks. Does not open a socket."""
        error: str | None = None
        connected = False
        demo = self.demo
        balance = None
        account = None
        positions: list[object] = []
        try:
            private = self.private_factory()
            balance = private.balance(ccy=load_risk().settle_ccy)
            positions = list(private.positions(inst_type="SWAP"))
            account = private.account_config()
            demo = bool(getattr(private, "demo", demo))
            connected = True
        except MissingCredentials as exc:
            error = str(exc)
        except Exception as exc:  # noqa: BLE001 — show the read failure and keep the pool
            error = str(exc)
        inst_ids = {row.okx_inst_id for row in load_pool().instruments}
        inst_ids.update(str(getattr(row, "inst_id", "")) for row in positions)
        inst_ids.discard("")
        try:
            marks = fetch_marks(self.public, inst_ids)
        except Exception as exc:  # noqa: BLE001
            marks = {}
            error = error or str(exc)
        outside = inst_ids - set(load_pool().by_inst_id)
        extra: dict[str, Decimal] = {}
        if outside:
            try:
                extra = fetch_ct_vals(self.public, outside)
            except Exception:  # noqa: BLE001 — notional stays blank if the contract is missing
                extra = {}
        if not self.hub.websocket_up:
            try:
                self.feed.rest_snapshot()
            except Exception as exc:  # noqa: BLE001 — lasts stay on the last good print
                error = error or str(exc)
        with self._lock:
            self.error = error
            if connected:
                self.connected = True
                self.demo = demo
                self.balance = balance
                self.account = account
                self.positions = positions
                self.pos_mode = "" if account is None else str(account.pos_mode)
            if marks:
                self.marks = marks
            if extra:
                self.extra_ct = extra
        self.hub.publish_book()

    def snapshot(self) -> dict[str, object]:
        lasts, sources, socket_up = self.hub.snapshot()
        if self.hub.rest_only:
            price_source = "rest"
        elif socket_up:
            price_source = "websocket"
        elif lasts:
            price_source = "rest"
        else:
            price_source = "none"
        with self._lock:
            payload = assemble_board(
                balance=self.balance,
                positions=self.positions,
                account=self.account,
                marks=self.marks,
                lasts=lasts,
                last_sources=sources,
                connected=self.connected,
                error=self.error,
                block=self.block,
                price_source=price_source,
                demo=self.demo,
                extra_ct_val=self.extra_ct,
            )
            self.plan_positions = _positions_from_payload(payload)
            self.pos_mode = str(payload["pos_mode"])
        payload["live_enabled"] = env_flag("OKX_LIVE_TRADE")
        payload["dry_run"] = True
        payload["price_socket"] = socket_up
        return payload

    def preview(
        self,
        targets: dict[str, object],
        *,
        order_types: dict[str, object] | None = None,
        order_prices: dict[str, object] | None = None,
        chase_seconds: dict[str, object] | None = None,
    ) -> BatchPlan:
        self.refresh_account()
        if not self.hub.websocket_up:
            try:
                self.feed.rest_snapshot()
            except Exception as exc:  # noqa: BLE001
                self.error = str(exc)
        return self._plan(
            targets,
            order_types=order_types or {},
            order_prices=order_prices or {},
            chase_seconds=chase_seconds or {},
        )

    def place(
        self,
        targets: dict[str, object],
        *,
        live: bool,
        confirm: str,
        order_types: dict[str, object] | None = None,
        order_prices: dict[str, object] | None = None,
        chase_seconds: dict[str, object] | None = None,
    ) -> BatchPlan:
        plan = self.preview(
            targets,
            order_types=order_types,
            order_prices=order_prices,
            chase_seconds=chase_seconds,
        )
        result = submit_batch(
            plan,
            live=live,
            confirm=confirm,
            env_live=env_flag("OKX_LIVE_TRADE"),
            sender_factory=self.sender_factory,
        )
        self.refresh_account()
        return result

    def reset(self) -> dict[str, object]:
        """Clear draft targets. Does not read or change the live book."""
        snapshot = self.snapshot()
        positions = snapshot["positions"]
        return {"positions": positions, "targets": {}}

    def _plan(
        self,
        targets: dict[str, object],
        *,
        order_types: dict[str, object] | None = None,
        order_prices: dict[str, object] | None = None,
        chase_seconds: dict[str, object] | None = None,
    ) -> BatchPlan:
        snapshot = self.snapshot()
        block = snapshot.get("block")
        if block:
            plan = plan_targets({}, {}, {}, pos_mode=str(snapshot["pos_mode"]))
            return _blocked(plan, str(block))
        return plan_targets(
            targets,
            self.plan_positions,
            dict(self.marks),
            pos_mode=str(snapshot["pos_mode"]),
            gate_on=resolve_risk_gate(None),
            order_types=order_types or {},
            order_prices=order_prices or {},
            chase_seconds=chase_seconds or {},
        )

    def _account_loop(self) -> None:
        while not self.stop.is_set():
            self.refresh_account()
            interval = load_operations().intended_check_interval_ms / 1000
            if self.stop.wait(interval):
                return


def demo_mode() -> bool:
    """Same demo switch as the balance command. Unset means a live read."""
    raw = os.environ.get("OKX_DEMO")
    if raw is None or raw.strip() == "":
        return resolve_demo(False)
    return resolve_demo(None)


def _positions_from_payload(payload: dict[str, object]) -> dict[str, NamePosition]:
    raw = payload.get("positions")
    if not isinstance(raw, dict):
        return {}
    out: dict[str, NamePosition] = {}
    for inst_id, row in raw.items():
        if not isinstance(row, dict):
            continue
        shares = Decimal(str(row.get("shares") or "0"))
        upl_raw = row.get("upl")
        lever_raw = row.get("lever")
        out[str(inst_id)] = NamePosition(
            shares=shares,
            upl=None if upl_raw in (None, "") else Decimal(str(upl_raw)),
            pos_side=str(row.get("pos_side") or ""),
            lever=None if lever_raw in (None, "") else Decimal(str(lever_raw)),
        )
    return out


def _blocked(plan: BatchPlan, reason: str) -> BatchPlan:
    from dataclasses import replace

    return replace(plan, accepted=False, sendable=False, sent=False, dry_run=True, orders=(), refusals=(reason,))


def response_json(plan: BatchPlan, board: dict[str, object]) -> dict[str, object]:
    body = plan_to_json(plan)
    body["book"] = board
    body["title"] = "OKX Basket Dashboard"
    return body
