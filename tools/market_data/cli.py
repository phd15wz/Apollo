"""CLI entry point for fetching and summarizing daily equity market data.

Usage:
    python -m tools.market_data.cli --ticker ORCL --range 2y
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from .analytics import summarize_market_history
from .cache import MarketDataCache
from .client import YahooMarketClient


def fetch_and_summarize(
    ticker: str,
    *,
    client: YahooMarketClient,
    cache: MarketDataCache,
    range_str: str = "2y",
    as_of: Optional[str] = None,
    refresh: bool = False,
) -> Dict[str, Any]:
    """Fetch (or load from cache) daily bars + dividends and summarize."""
    history = None if refresh else cache.load_history(ticker)
    if history is None:
        history = client.fetch_history(ticker, range_str=range_str)
        cache.save_history(history)

    summary = summarize_market_history(history.bars, history.dividends, as_of=as_of)
    return {
        "ticker": history.ticker,
        "currency": history.currency,
        "exchange_name": history.exchange_name,
        "retrieved_at": history.retrieved_at,
        "grade": history.grade,
        "status": history.status,
        "source_url": history.source_url,
        "summary": summary,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch Grade B Yahoo Finance daily equity bars, realized vol, and dividends."
    )
    parser.add_argument("--ticker", required=True, help="Equity ticker symbol (e.g. ORCL)")
    parser.add_argument("--range", dest="range_str", default="2y", help="Yahoo range (default: 2y)")
    parser.add_argument("--as-of", default=None, help="Optional point-in-time cutoff YYYY-MM-DD")
    parser.add_argument("--cache-dir", default=None, help="Cache directory override")
    parser.add_argument("--refresh", action="store_true", help="Ignore local cache and re-fetch")
    parser.add_argument("--json", action="store_true", help="Print JSON summary to stdout")
    args = parser.parse_args(argv)

    try:
        cache = MarketDataCache(args.cache_dir)
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    client = YahooMarketClient()
    res = fetch_and_summarize(
        args.ticker,
        client=client,
        cache=cache,
        range_str=args.range_str,
        as_of=args.as_of,
        refresh=args.refresh,
    )

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        s = res["summary"]
        print(f"{res['ticker']} ({res['exchange_name']}, {res['currency']}) [Grade B secondary-confirmed]")
        print(f"  Latest ({s['latest_date']}): {s['latest_close']}")
        print(f"  Realized vol (63d / 252d): {s['realized_vol_63d']} / {s['realized_vol_252d']}")
        print(f"  TTM dividends / yield    : {s['ttm_dividends_per_share']} / {s['dividend_yield']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
