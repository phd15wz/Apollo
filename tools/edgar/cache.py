"""Local JSON cache for SEC EDGAR raw payloads and extracted summaries.

Default cache directory is ``$EDGAR_DATA_DIR``, falling back to
``~/.cache/apollo/edgar``. Refuses to write inside ``tools/edgar/`` so cached
SEC dumps are never accidentally committed to the public repository.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .client import normalize_cik

_PACKAGE_ROOT = Path(__file__).resolve().parent


def resolve_cache_dir(cache_dir: Optional[str | Path] = None) -> Path:
    """Resolve and validate the EDGAR cache directory."""
    if cache_dir is not None:
        path = Path(cache_dir).expanduser().resolve()
    else:
        env_dir = os.environ.get("EDGAR_DATA_DIR", "").strip()
        if env_dir:
            path = Path(env_dir).expanduser().resolve()
        else:
            path = (Path.home() / ".cache" / "apollo" / "edgar").resolve()

    if path == _PACKAGE_ROOT or _PACKAGE_ROOT in path.parents:
        raise ValueError(
            f"Refusing to write EDGAR cache inside package directory: {path}"
        )
    return path


def _write_json(path: Path, payload: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(path)
    return path


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


class EdgarCache:
    """Simple file-based cache for SEC EDGAR JSON documents."""

    def __init__(self, cache_dir: Optional[str | Path] = None) -> None:
        self.root = resolve_cache_dir(cache_dir)

    def tickers_path(self) -> Path:
        return self.root / "company_tickers.json"

    def submissions_path(self, cik: str | int) -> Path:
        return self.root / "submissions" / f"CIK{normalize_cik(cik)}.json"

    def company_facts_path(self, cik: str | int) -> Path:
        return self.root / "companyfacts" / f"CIK{normalize_cik(cik)}.json"

    def summary_path(self, ticker: str) -> Path:
        safe = "".join(ch for ch in ticker.strip().upper() if ch.isalnum() or ch in ("-", "."))
        if not safe:
            raise ValueError(f"Invalid ticker for cache path: {ticker!r}")
        return self.root / "summaries" / f"{safe}.json"

    def save_tickers(self, payload: Dict[str, Any]) -> Path:
        return _write_json(self.tickers_path(), payload)

    def load_tickers(self) -> Optional[Dict[str, Any]]:
        return _read_json(self.tickers_path())

    def save_submissions(self, cik: str | int, payload: Dict[str, Any]) -> Path:
        return _write_json(self.submissions_path(cik), payload)

    def load_submissions(self, cik: str | int) -> Optional[Dict[str, Any]]:
        return _read_json(self.submissions_path(cik))

    def save_company_facts(self, cik: str | int, payload: Dict[str, Any]) -> Path:
        return _write_json(self.company_facts_path(cik), payload)

    def load_company_facts(self, cik: str | int) -> Optional[Dict[str, Any]]:
        return _read_json(self.company_facts_path(cik))

    def save_summary(self, ticker: str, payload: Dict[str, Any]) -> Path:
        return _write_json(self.summary_path(ticker), payload)

    def load_summary(self, ticker: str) -> Optional[Dict[str, Any]]:
        return _read_json(self.summary_path(ticker))
