"""Yahoo Finance v8 chart JSON client (stdlib only, Grade B secondary-confirmed).

Pulls daily OHLCV + adjusted close bars and dividend events without requiring
``yfinance``. Tagged Grade B (``secondary-confirmed``) per
``docs/data-source-reliability.md``; structured so Grade A exchange/TRACE
providers can implement the same ``PriceBar`` / ``DividendEvent`` types later.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
import json
import math
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request

YAHOO_CHART_URL_TMPL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"

DEFAULT_MIN_INTERVAL_SEC = 0.25
DEFAULT_TIMEOUT_SEC = 30.0
DEFAULT_MAX_RETRIES = 3

HttpFetcher = Callable[[str, Dict[str, str], float], bytes]


class MarketDataError(RuntimeError):
    """Base error for market-data fetch and parse failures."""


@dataclass(frozen=True)
class PriceBar:
    """Single daily equity price bar with provenance."""

    ticker: str
    trade_date: str
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    close: float
    adj_close: float
    volume: Optional[int]
    source_url: str
    retrieved_at: str
    grade: str = "B"
    status: str = "secondary-confirmed"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DividendEvent:
    """Single cash dividend event with provenance."""

    ticker: str
    ex_date: str
    amount: float
    source_url: str
    retrieved_at: str
    grade: str = "B"
    status: str = "secondary-confirmed"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MarketHistory:
    """Parsed daily equity history, dividends, and exchange metadata."""

    ticker: str
    currency: str
    exchange_name: str
    instrument_type: str
    source_url: str
    retrieved_at: str
    bars: List[PriceBar]
    dividends: List[DividendEvent]
    grade: str = "B"
    status: str = "secondary-confirmed"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "currency": self.currency,
            "exchange_name": self.exchange_name,
            "instrument_type": self.instrument_type,
            "source_url": self.source_url,
            "retrieved_at": self.retrieved_at,
            "grade": self.grade,
            "status": self.status,
            "bars": [b.to_dict() for b in self.bars],
            "dividends": [d.to_dict() for d in self.dividends],
        }


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _unix_to_iso_date(ts: int | float) -> str:
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%d")


def _iso_to_unix(date_str: str) -> int:
    d = date.fromisoformat(date_str[:10])
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())


def default_http_fetcher(url: str, headers: Dict[str, str], timeout: float) -> bytes:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_yahoo_chart(
    ticker: str,
    payload: Dict[str, Any],
    *,
    source_url: str,
    retrieved_at: Optional[str] = None,
) -> MarketHistory:
    """Parse Yahoo Finance v8 ``chart`` JSON payload into ``MarketHistory``."""
    stamp = retrieved_at or utc_now_iso()
    chart = payload.get("chart")
    if not isinstance(chart, dict):
        raise MarketDataError(f"Malformed Yahoo chart payload for {ticker}: missing chart")
    if chart.get("error"):
        raise MarketDataError(f"Yahoo chart API error for {ticker}: {chart['error']}")
    results = chart.get("result")
    if not isinstance(results, list) or not results:
        raise MarketDataError(f"Yahoo chart returned empty result for {ticker}")

    res = results[0]
    meta = res.get("meta", {})
    timestamps = res.get("timestamp") or []
    indicators = res.get("indicators", {})
    quotes = (indicators.get("quote") or [{}])[0]
    adj_list = ((indicators.get("adjclose") or [{}])[0]).get("adjclose") or []

    opens = quotes.get("open") or []
    highs = quotes.get("high") or []
    lows = quotes.get("low") or []
    closes = quotes.get("close") or []
    volumes = quotes.get("volume") or []

    norm_ticker = ticker.strip().upper()
    by_date: Dict[str, PriceBar] = {}
    for i, ts in enumerate(timestamps):
        if ts is None or i >= len(closes):
            continue
        c_raw = closes[i]
        if c_raw is None:
            continue
        close_val = float(c_raw)
        if not math.isfinite(close_val) or close_val <= 0.0:
            continue

        adj_raw = adj_list[i] if i < len(adj_list) else None
        adj_val = float(adj_raw) if (adj_raw is not None and math.isfinite(float(adj_raw))) else close_val

        def _opt_float(arr: list, idx: int) -> Optional[float]:
            if idx >= len(arr) or arr[idx] is None:
                return None
            v = float(arr[idx])
            return v if math.isfinite(v) else None

        vol_raw = volumes[i] if i < len(volumes) else None
        vol_val = int(vol_raw) if vol_raw is not None else None
        tdate = _unix_to_iso_date(ts)
        by_date[tdate] = PriceBar(
            ticker=norm_ticker,
            trade_date=tdate,
            open=_opt_float(opens, i),
            high=_opt_float(highs, i),
            low=_opt_float(lows, i),
            close=close_val,
            adj_close=adj_val,
            volume=vol_val,
            source_url=source_url,
            retrieved_at=stamp,
        )

    div_map: Dict[str, DividendEvent] = {}
    raw_divs = (res.get("events") or {}).get("dividends") or {}
    if isinstance(raw_divs, dict):
        for item in raw_divs.values():
            if not isinstance(item, dict):
                continue
            ts = item.get("date")
            amt = item.get("amount")
            if ts is None or amt is None:
                continue
            famt = float(amt)
            if not math.isfinite(famt) or famt < 0.0:
                continue
            ex_d = _unix_to_iso_date(ts)
            div_map[ex_d] = DividendEvent(
                ticker=norm_ticker,
                ex_date=ex_d,
                amount=famt,
                source_url=source_url,
                retrieved_at=stamp,
            )

    return MarketHistory(
        ticker=norm_ticker,
        currency=str(meta.get("currency", "USD")),
        exchange_name=str(meta.get("exchangeName", "")),
        instrument_type=str(meta.get("instrumentType", "EQUITY")),
        source_url=source_url,
        retrieved_at=stamp,
        bars=[by_date[k] for k in sorted(by_date)],
        dividends=[div_map[k] for k in sorted(div_map)],
    )


class YahooMarketClient:
    """Polite, rate-limited Yahoo Finance v8 chart client with injectable transport."""

    def __init__(
        self,
        *,
        fetcher: Optional[HttpFetcher] = None,
        min_interval_sec: float = DEFAULT_MIN_INTERVAL_SEC,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        max_retries: int = DEFAULT_MAX_RETRIES,
        sleep_fn: Callable[[float], None] = time.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetcher = fetcher or default_http_fetcher
        self._min_interval = max(0.0, float(min_interval_sec))
        self._timeout = float(timeout_sec)
        self._max_retries = max(1, int(max_retries))
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._last_request_at: Optional[float] = None

    def _throttle(self) -> None:
        if self._last_request_at is not None and self._min_interval > 0.0:
            elapsed = self._clock() - self._last_request_at
            if elapsed < self._min_interval:
                self._sleep(self._min_interval - elapsed)
        self._last_request_at = self._clock()

    def fetch_history(
        self,
        ticker: str,
        *,
        range_str: str = "2y",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> MarketHistory:
        """Fetch daily bars and dividends for ``ticker``."""
        sym = ticker.strip().upper()
        if not sym:
            raise ValueError("Ticker must be non-empty.")

        params: Dict[str, str] = {"interval": "1d", "events": "div,split"}
        if start_date is not None:
            params["period1"] = str(_iso_to_unix(start_date))
            params["period2"] = str(
                _iso_to_unix(end_date) + 86400 if end_date else int(time.time())
            )
        else:
            params["range"] = range_str

        base = YAHOO_CHART_URL_TMPL.format(ticker=urllib.parse.quote(sym))
        url = f"{base}?{urllib.parse.urlencode(params)}"
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; ApolloResearch/1.0)",
            "Accept": "application/json",
        }

        last_exc: Optional[Exception] = None
        for attempt in range(self._max_retries):
            self._throttle()
            try:
                raw = self._fetcher(url, headers, self._timeout)
                payload = json.loads(raw.decode("utf-8"))
                return parse_yahoo_chart(sym, payload, source_url=url)
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise MarketDataError(f"Yahoo HTTP {exc.code} for {sym}") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_exc = exc
                if attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise MarketDataError(f"Yahoo request failed for {sym}: {exc}") from exc
        raise MarketDataError(f"Yahoo request failed after retries for {sym}: {last_exc}")
