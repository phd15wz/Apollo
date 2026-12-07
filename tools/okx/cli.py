"""One OKX command line.

Account reads, demo smokes, and set-leverage sit beside the only order path:
``place``, ``cancel``, ``close``, ``chase``, and ``step``. Those five are
dry-run unless ``--live`` and the confirm token. This module does not set
``OKX_LIVE_TRADE`` and does not request Withdraw.

::

    python -m tools.okx balance
    python -m tools.okx place --operator Isaac --leg MU-USDT-SWAP:buy:0.01 ...
    python -m tools.okx chase --operator Isaac --leg MU-USDT-SWAP:buy:0.01 --seconds 15 ...
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Sequence

from tools.okx.errors import (
    LiveTradingDisabled,
    MissingCredentials,
    OkxError,
    OkxHttpError,
    OrdersDisabled,
    RiskLimitError,
    UnsafeEndpointError,
)
from tools.okx.guards import env_flag, require_cli_demo, resolve_demo
from tools.okx.okx_config import load_trading
from tools.okx.on_demand import (
    SEND_LIVE,
    BookView,
    OnDemandError,
    OperatorCommand,
    execute,
    load_view,
    result_to_json,
    view_from_book,
)
from tools.okx.pilot_policy import PilotPolicy
from tools.okx.private import PrivateClient

_LIVE_READ_CMDS = frozenset({"balance", "positions", "funding"})
_TRADE_CMDS = frozenset({"place", "cancel", "close", "chase", "step"})


def main(argv: Sequence[str] | None = None, *, client: PrivateClient | None = None) -> int:
    args = _parser().parse_args(list(argv) if argv is not None else None)
    if args.cmd in _TRADE_CMDS:
        return _trade_main(args)
    try:
        if client is None:
            demo = cli_demo(args.cmd, allow_orders=bool(args.allow_orders))
            options = client_options(args)
            if not demo and args.cmd in {"smoke", "smoke-swap", "set-leverage"}:
                options["live_trade"] = True
            client = PrivateClient(demo=demo, **options)
        _run_account(args, client)
    except (
        LiveTradingDisabled,
        OrdersDisabled,
        MissingCredentials,
        RiskLimitError,
        UnsafeEndpointError,
        ValueError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (OkxError, OkxHttpError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def open_live_sender(now_ms: int) -> object:
    """Build the book used by a confirmed live command. Does not set ``OKX_LIVE_TRADE``."""
    from tools.okx.client import PublicClient
    from tools.okx.pilot_book import OkxPilotBook
    from tools.okx.private import PrivateClient as LiveClient

    private = LiveClient(demo=False, pilot_plan=True, allow_orders=True)
    return OkxPilotBook(private, PublicClient(), now_ms=now_ms)


def cli_demo(command: str, *, allow_orders: bool = False) -> bool:
    """Demo flag for account commands. Trade verbs do not use this."""
    if command in {"smoke", "smoke-swap", "set-leverage"} and env_flag("OKX_LIVE_TRADE"):
        if not allow_orders:
            raise LiveTradingDisabled(
                "Live set-leverage requires --allow-orders and OKX_LIVE_TRADE=1. "
                "OKX_DEMO must be unset or off. Smoke commands stay on demo. Withdraw stays off."
            )
        raw_demo = os.environ.get("OKX_DEMO", "").strip().lower()
        if raw_demo in {"1", "true", "yes", "on"}:
            raise LiveTradingDisabled(
                "OKX_LIVE_TRADE=1 conflicts with OKX_DEMO on. Unset OKX_DEMO for a live account write."
            )
        return resolve_demo(False)
    if command not in _LIVE_READ_CMDS:
        require_cli_demo()
        return True
    raw = os.environ.get("OKX_DEMO")
    if raw is None or raw.strip() == "":
        return resolve_demo(False)
    return resolve_demo(None)


def client_options(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "allow_orders": True if args.allow_orders else None,
        "read_only": True if args.read_only else None,
        "risk_gate": True if args.risk_gate else None,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "OKX tool. balance, positions, and funding can be live reads. "
            "place, cancel, close, chase, and step are dry-run unless --live "
            "and --confirm send-live. Does not set OKX_LIVE_TRADE. No withdrawals."
        )
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--read-only", action="store_true", help="force the kill switch even if OKX_ALLOW_ORDERS=1")
    mode.add_argument(
        "--allow-orders",
        action="store_true",
        help="allow demo smokes and set-leverage; live set-leverage also needs OKX_LIVE_TRADE=1",
    )
    parser.add_argument("--risk-gate", action="store_true", help="apply the configured gate fraction to the name margin cap")
    sub = parser.add_subparsers(dest="cmd", required=True)

    balance = sub.add_parser("balance", help="account balance (live when OKX_DEMO is unset)")
    balance.add_argument("--ccy", default="")
    positions = sub.add_parser("positions", help="positions (live when OKX_DEMO is unset)")
    positions.add_argument("--inst-type", default="")
    positions.add_argument("--inst", default="")
    funding = sub.add_parser("funding", help="funding balances (live when OKX_DEMO is unset)")
    funding.add_argument("--ccy", default="")
    order = sub.add_parser("order", help="fetch one demo order")
    order.add_argument("--inst", required=True)
    order.add_argument("--ord-id", default="")
    order.add_argument("--cl-ord-id", default="")

    smoke = sub.add_parser("smoke", help="demo-only BTC-USDT limit, cancelled in this process")
    smoke.add_argument("--px", default=None)
    smoke.add_argument("--margin-usd", type=float, default=1.0)
    smoke.add_argument("--cl-ord-id", default="")
    swap = sub.add_parser("smoke-swap", help="demo-only BTC-USDT-SWAP limit, cancelled in this process")
    swap.add_argument("--px", default=None)
    swap.add_argument("--margin-usd", type=float, default=1.0)
    swap.add_argument("--cl-ord-id", default="")

    leverage = sub.add_parser("set-leverage", help="set isolated leverage within the configured maximum")
    leverage.add_argument("--inst", required=True)
    leverage.add_argument("--lever", required=True)
    leverage.add_argument("--mgn-mode", default="isolated")
    leverage.add_argument("--pos-side", default="")

    for name, help_text in (
        ("place", "dry-run a pool entry; IOC with --entry-ord-type ioc"),
        ("cancel", "dry-run a cancel of a pending pool order"),
        ("close", "dry-run a reduce-only close (default IOC)"),
        ("chase", "dry-run a chase; default order type is limit"),
        ("step", "dry-run the safety check; does not open risk"),
    ):
        _add_trade(sub, name, help_text)
    return parser


def _add_trade(sub: argparse._SubParsersAction[argparse.ArgumentParser], name: str, help_text: str) -> None:
    command = sub.add_parser(name, help=help_text)
    command.add_argument("--operator", required=True)
    command.add_argument("--leg", action="append", default=[])
    command.add_argument("--cl-ord-id", action="append", default=[])
    command.add_argument("--view", default="")
    command.add_argument("--audit", default="")
    command.add_argument("--baseline-ms", type=int, default=None)
    command.add_argument("--distance-to-liq", required=True)
    command.add_argument("--max-slippage", required=True)
    command.add_argument("--max-input-age-ms", type=int, required=True)
    command.add_argument("--entry-ord-type", default="", choices=("", "ioc", "limit"))
    command.add_argument("--close-ord-type", default="", choices=("", "ioc", "limit"))
    command.add_argument("--seconds", type=int, default=None)
    command.add_argument("--limit-rest-steps", type=int, default=None)
    command.add_argument("--max-close-attempts", type=int, required=True)
    command.add_argument("--ack-leg-liquidation", action="store_true")
    command.add_argument("--ack-public-tier", action="store_true")
    command.add_argument("--ack-between-checks", action="store_true")
    command.add_argument("--live", action="store_true")
    command.add_argument("--confirm", default="")


def _trade_main(args: argparse.Namespace) -> int:
    try:
        command = _command(args)
        if args.live and args.confirm == SEND_LIVE and command.live:
            view, sender = _live_view(command)
            result = execute(command, view, sender=sender, audit_path=Path(args.audit) if args.audit else None)
        else:
            view = load_view(Path(args.view)) if args.view else None
            if view is None:
                raise OnDemandError("a book view JSON file is required")
            result = execute(command, view, sender=None, audit_path=Path(args.audit) if args.audit else None)
    except OnDemandError as exc:
        print(json.dumps({"accepted": False, "refusals": [str(exc)], "sent": False}, indent=2, sort_keys=True))
        return 2
    payload = result_to_json(result)
    print(json.dumps(payload, indent=2, sort_keys=True))
    if result.sent or (result.accepted and not args.live):
        return 0
    if not result.accepted or (args.live and not result.sendable):
        return 2
    return 0 if result.sent or not args.live else 1


def _live_view(command: OperatorCommand) -> tuple[BookView, object]:
    sender = open_live_sender(0)
    clock = getattr(sender, "clock_ms", None)
    now_ms = int(clock()) if callable(clock) else 0
    return view_from_book(sender, now_ms=now_ms, baseline_ms=command.baseline_ms), sender


def _command(args: argparse.Namespace) -> OperatorCommand:
    entry = args.entry_ord_type or load_trading().default_order_type
    policy = PilotPolicy(
        distance_to_liq_fraction=_decimal(args.distance_to_liq, "distance-to-liq"),
        max_slippage_fraction=_decimal(args.max_slippage, "max-slippage"),
        max_input_age_ms=args.max_input_age_ms,
        entry_ord_type=entry,
        limit_rest_steps=args.limit_rest_steps,
        max_close_attempts=args.max_close_attempts,
        acknowledge_leg_can_liquidate_before_portfolio_stop=args.ack_leg_liquidation is True,
        acknowledge_public_tier_table=args.ack_public_tier is True,
        acknowledge_between_check_risk=args.ack_between_checks is True,
    )
    return OperatorCommand(
        verb=args.cmd,
        operator=args.operator,
        policy=policy,
        legs=tuple(_leg(item) for item in args.leg),
        client_order_ids=tuple(args.cl_ord_id),
        live=bool(args.live),
        confirm=args.confirm,
        baseline_ms=args.baseline_ms,
        chase_seconds=args.seconds,
        close_ord_type=args.close_ord_type or None,
    )


def _leg(text: str) -> tuple[str, str] | tuple[str, str, str]:
    parts = text.split(":")
    if len(parts) == 2 and parts[0] and parts[1]:
        return parts[0], parts[1]
    if len(parts) == 3 and all(parts):
        return parts[0], parts[1], parts[2]
    raise OnDemandError("leg must be INST:sz or INST:side:sz")


def _decimal(value: str, label: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except Exception as exc:  # noqa: BLE001
        raise OnDemandError(f"{label} is not a decimal") from exc
    return number


def _run_account(args: argparse.Namespace, client: PrivateClient) -> None:
    if args.cmd == "balance":
        _emit(client.balance(ccy=args.ccy))
        return
    if args.cmd == "positions":
        _emit(client.positions(inst_type=args.inst_type, inst_id=args.inst))
        return
    if args.cmd == "funding":
        _emit(client.funding(ccy=args.ccy))
        return
    if args.cmd == "smoke":
        placed, cancelled = client.smoke_place_cancel(px=args.px, margin_usd=args.margin_usd, cl_ord_id=args.cl_ord_id)
        _emit({"placed": placed, "cancelled": cancelled})
        return
    if args.cmd == "smoke-swap":
        placed, cancelled = client.smoke_swap_place_cancel(
            px=args.px, margin_usd=args.margin_usd, cl_ord_id=args.cl_ord_id
        )
        _emit({"placed": placed, "cancelled": cancelled})
        return
    if args.cmd == "set-leverage":
        _emit(client.set_leverage(args.inst, args.lever, mgn_mode=args.mgn_mode, pos_side=args.pos_side))
        return
    if args.cmd == "order":
        _emit(client.get_order(args.inst, ord_id=args.ord_id, cl_ord_id=args.cl_ord_id))
        return
    raise ValueError(f"unknown command {args.cmd}")


def _emit(value: Any) -> None:
    print(json.dumps(_jsonable(value), indent=2, sort_keys=True))


def _jsonable(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    return value


if __name__ == "__main__":
    raise SystemExit(main())
