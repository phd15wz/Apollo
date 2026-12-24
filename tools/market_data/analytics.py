"""Equity return, realized volatility, dividend yield, and MLE series helpers."""

from __future__ import annotations

from datetime import date, timedelta
import math
from typing import Dict, List, Optional, Tuple

from .client import DividendEvent, PriceBar


def filter_bars_as_of(
    bars: List[PriceBar],
    *,
    as_of: Optional[str] = None,
) -> List[PriceBar]:
    """Return bars with ``trade_date <= as_of`` in chronological order."""
    if as_of is None:
        return list(bars)
    return [b for b in bars if b.trade_date <= as_of]


def daily_log_returns(
    bars: List[PriceBar],
    *,
    use_adjusted: bool = True,
    as_of: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Compute daily log returns ``ln(P_t / P_{t-1})``."""
    filtered = filter_bars_as_of(bars, as_of=as_of)
    if len(filtered) < 2:
        return []
    out: List[Tuple[str, float]] = []
    for prev, curr in zip(filtered, filtered[1:]):
        p0 = prev.adj_close if use_adjusted else prev.close
        p1 = curr.adj_close if use_adjusted else curr.close
        if p0 > 0.0 and p1 > 0.0:
            out.append((curr.trade_date, math.log(p1 / p0)))
    return out


def realized_volatility(
    bars: List[PriceBar],
    *,
    window: int = 252,
    trading_days_per_year: int = 252,
    use_adjusted: bool = True,
    as_of: Optional[str] = None,
) -> Optional[float]:
    """Compute annualized sample realized equity volatility over the last ``window`` returns."""
    rets = [r for _, r in daily_log_returns(bars, use_adjusted=use_adjusted, as_of=as_of)]
    if window > 0 and len(rets) > window:
        rets = rets[-window:]
    n = len(rets)
    if n < 2:
        return None
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / (n - 1)
    return math.sqrt(var * trading_days_per_year)


def trailing_dividends(
    dividends: List[DividendEvent],
    *,
    as_of: Optional[str] = None,
    lookback_days: int = 365,
) -> float:
    """Sum cash dividends per share over the trailing ``lookback_days`` ending on ``as_of``."""
    if not dividends:
        return 0.0
    if as_of is None:
        end_d = date.fromisoformat(dividends[-1].ex_date[:10])
    else:
        end_d = date.fromisoformat(as_of[:10])
    start_d = end_d - timedelta(days=lookback_days)
    start_iso = start_d.isoformat()
    end_iso = end_d.isoformat()
    return sum(d.amount for d in dividends if start_iso < d.ex_date <= end_iso)


def equity_series_for_mle(
    bars: List[PriceBar],
    shares_outstanding: float,
    *,
    as_of: Optional[str] = None,
    window: Optional[int] = None,
    use_adjusted: bool = False,
) -> List[Tuple[str, float]]:
    """Build ``[(trade_date, market_cap)]`` series for Ericsson & Reneby (2005) MLE.

    Yahoo v8 ``close`` is split-adjusted (historical shares assumed constant over the
    window; pass historical share counts externally if major equity issuance occurred).
    Set ``use_adjusted=True`` to use dividend-and-split-adjusted ``adj_close``.
    """
    if shares_outstanding <= 0.0:
        raise ValueError(f"shares_outstanding must be positive, got {shares_outstanding}")
    filtered = filter_bars_as_of(bars, as_of=as_of)
    if window is not None and window > 0 and len(filtered) > window:
        filtered = filtered[-window:]
    return [
        (b.trade_date, (b.adj_close if use_adjusted else b.close) * shares_outstanding)
        for b in filtered
    ]


def summarize_market_history(
    bars: List[PriceBar],
    dividends: List[DividendEvent],
    *,
    as_of: Optional[str] = None,
) -> Dict[str, Optional[float | str | int]]:
    """Compute latest close, realized vols (63d/252d), TTM dividends, and dividend yield."""
    filtered = filter_bars_as_of(bars, as_of=as_of)
    latest = filtered[-1] if filtered else None
    ref_date = as_of or (latest.trade_date if latest else None)
    ttm_div = trailing_dividends(dividends, as_of=ref_date) if ref_date else 0.0
    div_yield = (ttm_div / latest.close) if (latest is not None and latest.close > 0.0) else None
    return {
        "as_of": ref_date,
        "bar_count": len(filtered),
        "latest_date": latest.trade_date if latest else None,
        "latest_close": latest.close if latest else None,
        "latest_adj_close": latest.adj_close if latest else None,
        "realized_vol_63d": realized_volatility(filtered, window=63),
        "realized_vol_252d": realized_volatility(filtered, window=252),
        "ttm_dividends_per_share": ttm_div,
        "dividend_yield": div_yield,
    }
