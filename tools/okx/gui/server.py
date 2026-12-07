"""HTTP server for the OKX Basket Dashboard.

Binds to 127.0.0.1 only. Does not set ``OKX_LIVE_TRADE`` and does not open a
WebSocket for orders. The ticker socket lives in the display feed.
"""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from tools.okx.client import PublicClient
from tools.okx.gui import APP_TITLE
from tools.okx.gui.dashboard import Dashboard, demo_mode, response_json
from tools.okx.okx_config import load_operations
from tools.okx.private import PrivateClient

_STATIC = Path(__file__).resolve().parent / "static" / "index.html"
_HOST = "127.0.0.1"
_MAX_BODY = 256_000


def main(argv: list[str] | None = None) -> int:
    """Start the OKX Basket Dashboard and open it in the browser."""
    parser = argparse.ArgumentParser(description=APP_TITLE)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if not isinstance(args.port, int) or isinstance(args.port, bool) or not 0 <= args.port <= 65535:
        print("port is invalid")
        return 2
    public = PublicClient()
    board = Dashboard(public, open_private, sender_factory=open_sender)
    board.start()
    httpd = bind(board, args.port)
    url = f"http://{_HOST}:{httpd.server_address[1]}/"
    print(f"{APP_TITLE} {url}", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        board.stop_board()
        httpd.server_close()
    return 0


def bind(board: Dashboard, port: int = 0) -> ThreadingHTTPServer:
    """Listen on loopback only."""
    httpd = ThreadingHTTPServer((_HOST, port), handler_for(board))
    if httpd.server_address[0] != _HOST:
        httpd.server_close()
        raise RuntimeError(f"{APP_TITLE} refused to bind {httpd.server_address[0]}")
    return httpd


def open_private() -> PrivateClient:
    """Read-only account client. Live trading stays on the environment gate."""
    return PrivateClient(demo=demo_mode(), read_only=True)


def open_sender() -> object:
    """Existing live book. Called only after the dry-run gates pass."""
    import time

    from tools.okx.cli import open_live_sender

    book = open_live_sender(int(time.time() * 1000))

    class _Sender:
        def place(self, request: object) -> None:
            book.place(request)

        def set_leverage(self, inst_id: str, lever: str, mgn_mode: str) -> None:
            book.private.set_leverage(inst_id, lever, mgn_mode=mgn_mode)

    return _Sender()


def handler_for(board: Dashboard) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: object) -> None:
            return

        def do_GET(self) -> None:  # noqa: N802
            if not _local(self.client_address[0]):
                self._send(403, {"error": "local only"})
                return
            path = urlparse(self.path).path
            if path == "/":
                body = _STATIC.read_bytes()
                self._bytes(200, body, "text/html; charset=utf-8")
                return
            if path == "/api/book":
                self._send(200, board.snapshot())
                return
            if path == "/api/events":
                self._events()
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not _local(self.client_address[0]):
                self._send(403, {"error": "local only"})
                return
            path = urlparse(self.path).path
            try:
                payload = _read_json(self)
            except ValueError as exc:
                self._send(400, {"error": str(exc), "sent": False})
                return
            targets = payload.get("targets") if isinstance(payload, dict) else None
            if path == "/api/reset":
                self._send(200, board.reset())
                return
            if not isinstance(targets, dict):
                self._send(400, {"error": "targets must be an object", "sent": False})
                return
            try:
                options = _row_options(payload)
            except ValueError as exc:
                self._send(400, {"error": str(exc), "sent": False})
                return
            try:
                if path == "/api/preview":
                    plan = board.preview(targets, **options)
                elif path == "/api/orders":
                    plan = board.place(
                        targets,
                        live=payload.get("live") is True,
                        confirm=str(payload.get("confirm") or ""),
                        **options,
                    )
                else:
                    self._send(404, {"error": "not found", "sent": False})
                    return
            except Exception as exc:  # noqa: BLE001 — surface the failure; do not keep sending
                self._send(200, {"accepted": False, "dry_run": True, "error": exc.__class__.__name__, "sent": False})
                return
            self._send(200, response_json(plan, board.snapshot()))

        def _events(self) -> None:
            self.protocol_version = "HTTP/1.0"
            self.close_connection = True
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            listener = board.hub.listen()
            interval = load_operations().intended_check_interval_ms / 1000
            try:
                self.wfile.write(b": ok\n\n")
                self.wfile.flush()
                while not board.stop.is_set():
                    try:
                        kind, data = listener.get(timeout=interval)
                    except Exception:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                        continue
                    frame = f"event: {kind}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n".encode()
                    self.wfile.write(frame)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                return
            finally:
                board.hub.unlisten(listener)

        def _send(self, status: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self._bytes(status, body, "application/json; charset=utf-8")

        def _bytes(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def _row_options(payload: dict[str, object]) -> dict[str, dict[str, object]]:
    options: dict[str, dict[str, object]] = {}
    for key, name in (
        ("order_types", "order_types"),
        ("order_prices", "order_prices"),
        ("chase_seconds", "chase_seconds"),
    ):
        raw = payload.get(key, {})
        if raw is None:
            raw = {}
        if not isinstance(raw, dict):
            raise ValueError(f"{name} must be an object")
        options[key] = raw
    return options


def _local(host: str) -> bool:
    return host in {"127.0.0.1", "::1"}


def _read_json(handler: BaseHTTPRequestHandler) -> dict[str, object]:
    length = int(handler.headers.get("Content-Length") or "0")
    if length < 0 or length > _MAX_BODY:
        raise ValueError("body is too large")
    raw = handler.rfile.read(length) if length else b"{}"
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("body is not json") from exc
    if not isinstance(payload, dict):
        raise ValueError("body must be an object")
    return payload


def serve_in_thread(board: Dashboard, port: int = 0) -> tuple[ThreadingHTTPServer, threading.Thread]:
    """Test helper. Does not open a browser."""
    httpd = bind(board, port)
    thread = threading.Thread(target=httpd.serve_forever, name="okx-basket-http", daemon=True)
    thread.start()
    return httpd, thread
