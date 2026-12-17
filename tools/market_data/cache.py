"""Local JSON cache for equity market-data history.

Default cache directory is ``$MARKET_DATA_DIR``, falling back to
``~/.cache/apollo/market_data``. Refuses to write inside ``tools/market_data/``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from .client import DividendEvent, MarketHistory, PriceBar

_PACKAGE_ROOT = Path(__file__).resolve().parent


def resolve_cache_dir(cache_dir: Optional[str | Path] = None) -> Path:
    if cache_dir is not None:
        path = Path(cache_dir).expanduser().resolve()
    else:
        env_dir = os.environ.get("MARKET_DATA_DIR", "").strip()
        if env_dir:
            path = Path(env_dir).expanduser().resolve()
        else:
            path = (Path.home() / ".cache" / "apollo" / "market_data").resolve()

    if path == _PACKAGE_ROOT or _PACKAGE_ROOT in path.parents:
        raise ValueError(
            f"Refusing to write market data cache inside package directory: {path}"
        )
    return path


class MarketDataCache:
    """Atomic per-ticker JSON cache for ``MarketHistory``."""

    def __init__(self, cache_dir: Optional[str | Path] = None) -> None:
        self.root = resolve_cache_dir(cache_dir)

    def history_path(self, ticker: str) -> Path:
        safe = "".join(ch for ch in ticker.strip().upper() if ch.isalnum() or ch in ("-", "."))
        if not safe:
            raise ValueError(f"Invalid ticker for cache path: {ticker!r}")
        return self.root / "equities" / f"{safe}.json"

    def save_history(self, history: MarketHistory) -> Path:
        path = self.history_path(history.ticker)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(history.to_dict(), indent=2), encoding="utf-8")
        tmp.replace(path)
        return path

    def load_history(self, ticker: str) -> Optional[MarketHistory]:
        path = self.history_path(ticker)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        return MarketHistory(
            ticker=payload["ticker"],
            currency=payload["currency"],
            exchange_name=payload["exchange_name"],
            instrument_type=payload["instrument_type"],
            source_url=payload["source_url"],
            retrieved_at=payload["retrieved_at"],
            grade=payload.get("grade", "B"),
            status=payload.get("status", "secondary-confirmed"),
            bars=[PriceBar(**b) for b in payload.get("bars", [])],
            dividends=[DividendEvent(**d) for d in payload.get("dividends", [])],
        )
