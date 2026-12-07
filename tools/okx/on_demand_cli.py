"""Plan or send one on-demand basket. Dry-run unless ``--live`` and the confirm token.

Nothing in this module sets ``OKX_LIVE_TRADE`` or turns on Withdraw. A plan
reads the book view from a file. A confirmed live command reads through the
selected-plan book and can place, cancel, or close. This repository does not
invoke that live command.

::

    python -m tools.okx.on_demand_cli plan --verb close --operator Isaac \\
        --leg MU-USDT-SWAP:0.01 --leg LITE-USDT-SWAP:0.01 \\
        --leg COHR-USDT-SWAP:0.02 --leg QQQ-USDT-SWAP:0.01 \\
        --view book.json \\
        --distance-to-liq 0.25 --max-slippage 0.01 --max-input-age-ms 5000 \\
        --entry-ord-type ioc --max-close-attempts 3 \\
        --ack-leg-liquidation --ack-public-tier --ack-between-checks
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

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
from tools.okx.okx_config import load_trading
from tools.okx.pilot_policy import PilotPolicy


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        command = _command(args)
        if args.live and args.confirm == SEND_LIVE and command.live:
            view, sender = _live_view(command)
            result = execute(command, view, sender=sender, audit_path=Path(args.audit) if args.audit else None)
        else:
            view = load_view(Path(args.view)) if args.view else None
            if view is None:
                raise OnDemandError("a book view JSON file is required")
            result = execute(
                command,
                view,
                sender=None,
                audit_path=Path(args.audit) if args.audit else None,
            )
    except OnDemandError as exc:
        print(json.dumps({"accepted": False, "refusals": [str(exc)], "sent": False}, indent=2, sort_keys=True))
        return 2
    payload = result_to_json(result)
    print(json.dumps(payload, indent=2, sort_keys=True))
    if result.sent:
        return 0
    if result.accepted and not args.live:
        return 0
    if result.accepted and args.live and not result.sendable:
        return 2
    if not result.accepted:
        return 2
    return 0 if result.sent or not args.live else 1


def open_live_sender(now_ms: int) -> object:
    """Build the selected-plan book. Does not set ``OKX_LIVE_TRADE`` or ``live_trade``."""
    from tools.okx.client import PublicClient
    from tools.okx.pilot_book import OkxPilotBook
    from tools.okx.private import PrivateClient

    private = PrivateClient(demo=False, pilot_plan=True, allow_orders=True)
    return OkxPilotBook(private, PublicClient(), now_ms=now_ms)


def _live_view(command: OperatorCommand) -> tuple[BookView, object]:
    sender = open_live_sender(0)
    clock = getattr(sender, "clock_ms", None)
    now_ms = int(clock()) if callable(clock) else 0
    view = view_from_book(sender, now_ms=now_ms, baseline_ms=command.baseline_ms)
    return view, sender


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "On-demand OKX USDT-SWAP basket. Dry-run unless --live and "
            "--confirm send-live. Does not set OKX_LIVE_TRADE. No withdrawals."
        )
    )
    parser.add_argument("action", choices=("plan", "execute"))
    parser.add_argument("--verb", required=True, choices=("place", "cancel", "close", "step", "chase"))
    parser.add_argument("--operator", required=True)
    parser.add_argument("--leg", action="append", default=[])
    parser.add_argument("--cl-ord-id", action="append", default=[])
    parser.add_argument("--view", default="")
    parser.add_argument("--audit", default="")
    parser.add_argument("--baseline-ms", type=int, default=None)
    parser.add_argument("--distance-to-liq", required=True)
    parser.add_argument("--max-slippage", required=True)
    parser.add_argument("--max-input-age-ms", type=int, required=True)
    parser.add_argument("--entry-ord-type", default="", choices=("", "ioc", "limit"))
    parser.add_argument("--close-ord-type", default="", choices=("", "ioc", "limit"))
    parser.add_argument("--seconds", type=int, default=None)
    parser.add_argument("--limit-rest-steps", type=int, default=None)
    parser.add_argument("--max-close-attempts", type=int, required=True)
    parser.add_argument("--ack-leg-liquidation", action="store_true")
    parser.add_argument("--ack-public-tier", action="store_true")
    parser.add_argument("--ack-between-checks", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--confirm", default="")
    return parser


def _command(args: argparse.Namespace) -> OperatorCommand:
    live = bool(args.live and args.action == "execute")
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
        verb=args.verb,
        operator=args.operator,
        policy=policy,
        legs=tuple(_leg(item) for item in args.leg),
        client_order_ids=tuple(args.cl_ord_id),
        live=live,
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


if __name__ == "__main__":
    sys.exit(main())
