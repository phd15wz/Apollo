"""Display-only last prices for the OKX Basket Dashboard.

One public ``tickers`` socket, no book channel. The first paint is REST.
If the socket drops, REST last prices fill the board and the stream is
started again. Last prices are not marks and are not used for orders.
"""

from __future__ import annotations

import asyncio
import queue
import threading
from typing import Callable, Sequence

from tools.okx.gui.board import fetch_lasts, plain_decimal
from tools.okx.stream import DEFAULT_RECONNECT_BASE, OkxPublicStream


class PriceHub:
    """Latest last prices and the listeners that paint them."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.lasts: dict[str, str] = {}
        self.sources: dict[str, str] = {}
        self.websocket_up = False
        self.rest_only = False
        self._listeners: list[queue.Queue[tuple[str, dict[str, object]]]] = []

    def set_last(self, inst_id: str, last: str, source: str) -> None:
        with self._lock:
            if self.lasts.get(inst_id) == last and self.sources.get(inst_id) == source:
                return
            self.lasts[inst_id] = last
            self.sources[inst_id] = source
            self._fanout(("last", {"inst_id": inst_id, "last": last, "source": source}))

    def replace_lasts(self, lasts: dict[str, str], source: str) -> None:
        for inst_id, last in lasts.items():
            self.set_last(inst_id, last, source)

    def mark_socket(self, up: bool) -> None:
        with self._lock:
            self.websocket_up = up

    def publish_book(self) -> None:
        with self._lock:
            self._fanout(("book", {}))

    def snapshot(self) -> tuple[dict[str, str], dict[str, str], bool]:
        with self._lock:
            return dict(self.lasts), dict(self.sources), self.websocket_up

    def listen(self) -> queue.Queue[tuple[str, dict[str, object]]]:
        listener: queue.Queue[tuple[str, dict[str, object]]] = queue.Queue(maxsize=32)
        with self._lock:
            self._listeners.append(listener)
        return listener

    def unlisten(self, listener: queue.Queue[tuple[str, dict[str, object]]]) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def _fanout(self, event: tuple[str, dict[str, object]]) -> None:
        for listener in self._listeners:
            try:
                listener.put_nowait(event)
            except queue.Full:
                try:
                    listener.get_nowait()
                except queue.Empty:
                    pass
                try:
                    listener.put_nowait(event)
                except queue.Full:
                    pass


def ticker_subscriptions(inst_ids: Sequence[str]) -> tuple[tuple[str, str], ...]:
    """Public ticker channel only. No books, trades, or candle channels."""
    return tuple(("tickers", inst_id) for inst_id in inst_ids)


def classify_ticker_message(channel: str, kind: str) -> str:
    """How a stream message affects the last-price board."""
    if channel != "tickers":
        return "ignore"
    if kind == "data":
        return "last"
    if kind in {"stale", "gap"}:
        return "rest"
    return "ignore"


def lasts_from_rows(rows: object) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if not isinstance(rows, list):
        return found
    for row in rows:
        if not isinstance(row, dict):
            continue
        inst_id = str(row.get("instId") or "")
        text = plain_decimal(row.get("last"))
        if inst_id and text is not None:
            found.append((inst_id, text))
    return found


class PriceFeed:
    """REST snapshot, then one public ticker stream. Reconnects after a drop."""

    def __init__(
        self,
        public: object,
        inst_ids: Sequence[str],
        hub: PriceHub,
        stop: threading.Event,
        *,
        stream_factory: Callable[..., object] | None = None,
    ) -> None:
        self.public = public
        self.inst_ids = tuple(inst_ids)
        self.hub = hub
        self.stop = stop
        self.stream_factory = stream_factory or _open_stream
        self._clean_stop = False

    def rest_snapshot(self) -> None:
        lasts = fetch_lasts(self.public, set(self.inst_ids))
        self.hub.replace_lasts(lasts, "rest")

    def on_socket_down(self) -> None:
        """REST last prices, then the caller reconnects the public stream."""
        self.hub.mark_socket(False)
        self.rest_snapshot()

    def run(self) -> None:
        try:
            self.rest_snapshot()
        except Exception:
            pass
        while not self.stop.is_set():
            try:
                asyncio.run(self._session())
            except ImportError:
                self.hub.rest_only = True
                self.hub.mark_socket(False)
                return
            except Exception:
                try:
                    self.on_socket_down()
                except Exception:
                    self.hub.mark_socket(False)
            if self._clean_stop or self.stop.is_set():
                return
            if self.stop.wait(DEFAULT_RECONNECT_BASE):
                return

    async def _session(self) -> None:
        self._clean_stop = False
        subs = ticker_subscriptions(self.inst_ids)
        stream = self.stream_factory(subs, rest=self.public)
        async with stream:
            self.hub.mark_socket(True)
            async for msg in stream:
                if self.stop.is_set():
                    self._clean_stop = True
                    break
                decision = classify_ticker_message(str(getattr(msg, "channel", "")), str(getattr(msg, "kind", "")))
                if decision == "ignore":
                    continue
                if decision == "rest":
                    self.on_socket_down()
                    continue
                self.hub.mark_socket(True)
                for inst_id, last in lasts_from_rows(getattr(msg, "data", None)):
                    if inst_id in self.inst_ids:
                        self.hub.set_last(inst_id, last, "websocket")
        if self.stop.is_set():
            self._clean_stop = True


def _open_stream(subs: Sequence[tuple[str, str]], *, rest: object) -> OkxPublicStream:
    return OkxPublicStream(list(subs), rest=rest)
