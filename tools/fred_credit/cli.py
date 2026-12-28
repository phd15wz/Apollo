"""CLI entry point for fetching and summarizing FRED Treasury & credit series.

Usage:
    python -m tools.fred_credit.cli --start 2020-01-01
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional, Sequence

from .analytics import build_treasury_curve, summarize_credit_regime
from .cache import FredCreditCache
from .client import FredCreditClient, FredCreditError, Observation, utc_now_iso
from .series import ALL_SERIES, DEFAULT_OBSERVATION_START

_YAHOO_MACRO_FALLBACK_MAP = {
    "DGS5": "^FVX",
    "DGS10": "^TNX",
    "DGS30": "^TYX",
    "VIXCLS": "^VIX",
}


def fetch_and_summarize(
    *,
    client: FredCreditClient,
    cache: FredCreditCache,
    series_ids: Sequence[str] = ALL_SERIES,
    observation_start: str = DEFAULT_OBSERVATION_START,
    as_of: Optional[str] = None,
    refresh: bool = False,
    fallback_to_cache: bool = True,
    yahoo_fallback: bool = False,
) -> Dict[str, Any]:
    """Fetch (or load from cache) FRED series and return curve + credit summary.

    When ``fallback_to_cache=True`` and a live FRED request fails (e.g. timeout),
    any previously cached FRED series is reused with a warning. When
    ``yahoo_fallback=True`` and no cached FRED data exists for Treasury/VIX
    series (``DGS5``, ``DGS10``, ``DGS30``, ``VIXCLS``), falls back to
    ``tools.market_data`` Yahoo quotes and downgrades provenance to Grade B.
    """
    series_map: Dict[str, List[Observation]] = {}
    warnings_out: List[str] = []
    grade = "A"
    status = "official"

    for sid in series_ids:
        cached_existing = cache.load_series(sid)
        cached = None if refresh else cached_existing
        if cached is not None:
            series_map[sid] = cached
            continue
        try:
            obs = client.fetch_series(sid, observation_start=observation_start)
            cache.save_series(sid, obs)
            series_map[sid] = obs
        except FredCreditError as exc:
            if fallback_to_cache and cached_existing:
                last_dt = cached_existing[-1].obs_date
                warnings_out.append(
                    f"{sid}: live FRED failed ({exc}); fell back to cached FRED (last {last_dt})"
                )
                series_map[sid] = cached_existing
            elif yahoo_fallback and sid in _YAHOO_MACRO_FALLBACK_MAP:
                from tools.market_data.client import YahooMarketClient

                yticker = _YAHOO_MACRO_FALLBACK_MAP[sid]
                hist = YahooMarketClient().fetch_chart(yticker, range_str="1mo")
                obs_fb = [
                    Observation(
                        series_id=sid,
                        obs_date=b.trade_date,
                        value=float(b.close),
                        source_url=hist.source_url,
                        retrieved_at=hist.retrieved_at,
                        grade="B",
                        status="secondary-confirmed",
                    )
                    for b in hist.bars
                ]
                series_map[sid] = obs_fb
                grade = "B"
                status = "secondary-confirmed"
                warnings_out.append(
                    f"{sid}: live FRED failed; fell back to Yahoo {yticker} (Grade B)"
                )
            else:
                raise

    curve = build_treasury_curve(series_map, as_of=as_of)
    regime = summarize_credit_regime(series_map, as_of=as_of)
    return {
        "retrieved_at": utc_now_iso(),
        "as_of": as_of,
        "grade": grade,
        "status": status,
        "treasury_curve": {str(k): v for k, v in curve.items()},
        "credit_regime": regime,
        "series_counts": {sid: len(obs) for sid, obs in series_map.items()},
        "warnings": warnings_out,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch Grade A FRED Treasury curve, corporate OAS, and macro regime data."
    )
    parser.add_argument(
        "--series",
        nargs="+",
        default=list(ALL_SERIES),
        help="FRED series IDs to pull (default: full Treasury + OAS + regime suite)",
    )
    parser.add_argument(
        "--start",
        default=DEFAULT_OBSERVATION_START,
        help=f"Observation start YYYY-MM-DD (default: {DEFAULT_OBSERVATION_START})",
    )
    parser.add_argument(
        "--as-of",
        default=None,
        help="Optional point-in-time cutoff YYYY-MM-DD",
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help="Cache directory (default: $FRED_CREDIT_DATA_DIR or ~/.cache/apollo/fred_credit)",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-fetch from FRED even if cached locally",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON summary to stdout",
    )
    args = parser.parse_args(argv)

    try:
        cache = FredCreditCache(args.cache_dir)
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    client = FredCreditClient()
    summary = fetch_and_summarize(
        client=client,
        cache=cache,
        series_ids=args.series,
        observation_start=args.start,
        as_of=args.as_of,
        refresh=args.refresh,
    )

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("FRED Treasury & Corporate Credit Snapshot [Grade A official]")
        print("Treasury curve:")
        for mat, rate in summary["treasury_curve"].items():
            print(f"  {float(mat):4.0f}Y : {rate:.2%}")
        reg = summary["credit_regime"]
        print("Credit spreads & regime:")
        for key in ("ig_oas_bps", "bbb_oas_bps", "hy_oas_bps", "fallen_angel_jump_bps", "vix", "regime"):
            print(f"  {key:22s}: {reg.get(key)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
