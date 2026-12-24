"""FRED client supporting both keyless public CSV and official FRED JSON API.

- Default (keyless): ``https://fred.stlouisfed.org/graph/fredgraph.csv?id=...``
- When ``FRED_API_KEY`` is present (or passed explicitly):
  ``https://api.stlouisfed.org/fred/series/observations?...``
  API keys are stripped from stored ``source_url`` fields and error messages.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import io
import json
import os
import time
from typing import Any, Callable, Dict, List, Optional
import urllib.error
import urllib.parse
import urllib.request

FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRED_API_URL = "https://api.stlouisfed.org/fred/series/observations"
FRED_PUBLIC_PAGE_TMPL = "https://fred.stlouisfed.org/series/{series_id}"

DEFAULT_MIN_INTERVAL_SEC = 0.20
DEFAULT_TIMEOUT_SEC = 30.0
DEFAULT_MAX_RETRIES = 3

HttpFetcher = Callable[[str, Dict[str, str], float], bytes]


class FredCreditError(RuntimeError):
    """Base error for FRED credit/rates fetch failures."""


@dataclass(frozen=True)
class Observation:
    """Single Grade A FRED observation."""

    series_id: str
    obs_date: str
    value: float
    source_url: str
    retrieved_at: str
    grade: str = "A"
    status: str = "official"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_http_fetcher(url: str, headers: Dict[str, str], timeout: float) -> bytes:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_fred_csv(
    series_id: str,
    csv_text: str,
    *,
    source_url: str,
    retrieved_at: Optional[str] = None,
) -> List[Observation]:
    """Parse FRED ``fredgraph.csv`` output, skipping missing ``'.'`` rows."""
    stamp = retrieved_at or utc_now_iso()
    reader = csv.reader(io.StringIO(csv_text))
    header = next(reader, None)
    if not header or len(header) < 2:
        raise FredCreditError(f"Malformed FRED CSV for {series_id}: missing header")

    out: List[Observation] = []
    for row in reader:
        if len(row) < 2:
            continue
        obs_date = row[0].strip()
        raw_val = row[1].strip()
        if not obs_date or not raw_val or raw_val == ".":
            continue
        try:
            val = float(raw_val)
        except ValueError:
            continue
        out.append(
            Observation(
                series_id=series_id,
                obs_date=obs_date,
                value=val,
                source_url=source_url,
                retrieved_at=stamp,
            )
        )
    out.sort(key=lambda o: o.obs_date)
    return out


def parse_fred_json(
    series_id: str,
    payload: Dict[str, Any],
    *,
    source_url: str,
    retrieved_at: Optional[str] = None,
) -> List[Observation]:
    """Parse official FRED ``series/observations`` JSON output."""
    stamp = retrieved_at or utc_now_iso()
    raw_obs = payload.get("observations")
    if not isinstance(raw_obs, list):
        raise FredCreditError(f"Malformed FRED JSON for {series_id}: missing observations")

    out: List[Observation] = []
    for item in raw_obs:
        if not isinstance(item, dict):
            continue
        obs_date = str(item.get("date", "")).strip()
        raw_val = str(item.get("value", "")).strip()
        if not obs_date or not raw_val or raw_val == ".":
            continue
        try:
            val = float(raw_val)
        except ValueError:
            continue
        out.append(
            Observation(
                series_id=series_id,
                obs_date=obs_date,
                value=val,
                source_url=source_url,
                retrieved_at=stamp,
            )
        )
    out.sort(key=lambda o: o.obs_date)
    return out


class FredCreditClient:
    """Rate-limited FRED client with keyless CSV fallback and injectable transport."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        fetcher: Optional[HttpFetcher] = None,
        min_interval_sec: float = DEFAULT_MIN_INTERVAL_SEC,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        max_retries: int = DEFAULT_MAX_RETRIES,
        sleep_fn: Callable[[float], None] = time.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("FRED_API_KEY", "")
        self._api_key = key.strip() or None
        self._fetcher = fetcher or default_http_fetcher
        self._min_interval = max(0.0, float(min_interval_sec))
        self._timeout = float(timeout_sec)
        self._max_retries = max(1, int(max_retries))
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._last_request_at: Optional[float] = None

    @property
    def uses_api_key(self) -> bool:
        return self._api_key is not None

    def _throttle(self) -> None:
        if self._last_request_at is not None and self._min_interval > 0.0:
            elapsed = self._clock() - self._last_request_at
            if elapsed < self._min_interval:
                self._sleep(self._min_interval - elapsed)
        self._last_request_at = self._clock()

    def _get_bytes(self, url: str, safe_label: str) -> bytes:
        headers = {"User-Agent": "ApolloResearch/1.0"}
        last_exc: Optional[Exception] = None
        for attempt in range(self._max_retries):
            self._throttle()
            try:
                return self._fetcher(url, headers, self._timeout)
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise FredCreditError(f"FRED HTTP {exc.code} for {safe_label}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_exc = exc
                if attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise FredCreditError(f"FRED request failed for {safe_label}: {exc}") from exc
        raise FredCreditError(f"FRED request failed after retries for {safe_label}: {last_exc}")

    def fetch_series(
        self,
        series_id: str,
        *,
        observation_start: Optional[str] = None,
        observation_end: Optional[str] = None,
    ) -> List[Observation]:
        """Fetch a FRED series using JSON API (if key set) or keyless CSV."""
        sid = series_id.strip().upper()
        if not sid:
            raise ValueError("series_id must be non-empty.")

        public_source = FRED_PUBLIC_PAGE_TMPL.format(series_id=sid)
        stamp = utc_now_iso()

        if self._api_key:
            params: Dict[str, str] = {
                "series_id": sid,
                "api_key": self._api_key,
                "file_type": "json",
            }
            if observation_start:
                params["observation_start"] = observation_start
            if observation_end:
                params["observation_end"] = observation_end
            url = f"{FRED_API_URL}?{urllib.parse.urlencode(params)}"
            raw = self._get_bytes(url, safe_label=f"FRED API {sid}")
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise FredCreditError(f"Invalid JSON from FRED API for {sid}") from exc
            return parse_fred_json(sid, payload, source_url=public_source, retrieved_at=stamp)

        params_csv: Dict[str, str] = {"id": sid}
        if observation_start:
            params_csv["cosd"] = observation_start
        if observation_end:
            params_csv["coed"] = observation_end
        url = f"{FRED_CSV_URL}?{urllib.parse.urlencode(params_csv)}"
        raw = self._get_bytes(url, safe_label=f"FRED CSV {sid}")
        return parse_fred_csv(sid, raw.decode("utf-8"), source_url=url, retrieved_at=stamp)
