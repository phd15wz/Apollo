"""CLI entry point for fetching and summarizing SEC EDGAR financials.

Usage:
    SEC_USER_AGENT="ApolloResearch contact@example.com" \\
        python -m tools.edgar.cli --ticker ORCL --frequency annual
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import sys
from typing import Any, Dict, List, Optional

from .cache import EdgarCache
from .client import EdgarClient, MissingSecUserAgent, parse_filings, utc_now_iso
from .xbrl import compute_derived_summary, extract_financials, latest_snapshot


def fetch_and_summarize(
    ticker: str,
    *,
    client: EdgarClient,
    cache: EdgarCache,
    frequency: str = "annual",
    as_of: Optional[str] = None,
    refresh: bool = False,
    filing_limit: int = 12,
) -> Dict[str, Any]:
    """Fetch (or load from cache) SEC EDGAR filings & XBRL facts for a ticker."""
    tickers_payload = None if refresh else cache.load_tickers()
    if tickers_payload is None:
        tickers_payload = client.fetch_company_tickers()
        cache.save_tickers(tickers_payload)

    cik10, title = client.lookup_cik(ticker, tickers_payload=tickers_payload)

    submissions = None if refresh else cache.load_submissions(cik10)
    if submissions is None:
        submissions = client.fetch_submissions(cik10)
        cache.save_submissions(cik10, submissions)

    facts = None if refresh else cache.load_company_facts(cik10)
    if facts is None:
        facts = client.fetch_company_facts(cik10)
        cache.save_company_facts(cik10, facts)

    retrieved_at = utc_now_iso()
    series_map = extract_financials(
        facts,
        frequency=frequency,
        as_of=as_of,
        retrieved_at=retrieved_at,
    )
    snap = latest_snapshot(series_map)
    derived = compute_derived_summary(snap)
    filings = parse_filings(submissions, limit=filing_limit)

    summary: Dict[str, Any] = {
        "ticker": ticker.strip().upper(),
        "cik": cik10,
        "entity_name": title or str(facts.get("entityName", "")),
        "frequency": frequency,
        "as_of": as_of,
        "retrieved_at": retrieved_at,
        "grade": "A",
        "status": "official",
        "derived": derived,
        "latest": {k: (v.to_dict() if v is not None else None) for k, v in snap.items()},
        "series": {k: [pt.to_dict() for pt in pts] for k, pts in series_map.items()},
        "recent_filings": [asdict(f) for f in filings],
    }
    cache.save_summary(ticker, summary)
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch and summarize Grade A SEC EDGAR XBRL financials."
    )
    parser.add_argument("--ticker", required=True, help="Equity ticker symbol (e.g. ORCL)")
    parser.add_argument(
        "--frequency",
        choices=("annual", "quarterly"),
        default="annual",
        help="Filing frequency to extract (default: annual)",
    )
    parser.add_argument(
        "--as-of",
        default=None,
        help="Optional point-in-time filing-date cutoff YYYY-MM-DD (prevents look-ahead)",
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help="Cache directory (default: $EDGAR_DATA_DIR or ~/.cache/apollo/edgar)",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore cached raw SEC JSON and re-fetch from data.sec.gov",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full JSON summary to stdout",
    )
    args = parser.parse_args(argv)

    try:
        client = EdgarClient()
        cache = EdgarCache(args.cache_dir)
    except (MissingSecUserAgent, ValueError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    summary = fetch_and_summarize(
        args.ticker,
        client=client,
        cache=cache,
        frequency=args.frequency,
        as_of=args.as_of,
        refresh=args.refresh,
    )

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"{summary['ticker']} — {summary['entity_name']} (CIK {summary['cik']}) [Grade A official]")
        print(f"Frequency: {summary['frequency']} | Cache: {cache.summary_path(args.ticker)}")
        print("Derived summary:")
        for k, v in summary["derived"].items():
            if v is None:
                print(f"  {k:22s}: N/A")
            elif k == "effective_tax_rate":
                print(f"  {k:22s}: {v:.2%}")
            else:
                print(f"  {k:22s}: ${v:,.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
