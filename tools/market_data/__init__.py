"""Grade B equity market-data puller (stdlib Yahoo v8 JSON) for Apollo valuation."""

from .analytics import (
    daily_log_returns,
    equity_series_for_mle,
    filter_bars_as_of,
    realized_volatility,
    summarize_market_history,
    trailing_dividends,
)
from .cache import MarketDataCache, resolve_cache_dir
from .client import (
    DividendEvent,
    MarketDataError,
    MarketHistory,
    PriceBar,
    YahooMarketClient,
    parse_yahoo_chart,
)

__all__ = [
    "DividendEvent",
    "MarketDataCache",
    "MarketDataError",
    "MarketHistory",
    "PriceBar",
    "YahooMarketClient",
    "daily_log_returns",
    "equity_series_for_mle",
    "filter_bars_as_of",
    "parse_yahoo_chart",
    "realized_volatility",
    "resolve_cache_dir",
    "summarize_market_history",
    "trailing_dividends",
]
