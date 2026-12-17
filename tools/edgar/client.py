"""SEC EDGAR HTTP client (stdlib only, Grade A official source).

Endpoints:
- Ticker -> CIK map: https://www.sec.gov/files/company_tickers.json
- Submissions index: https://data.sec.gov/submissions/CIK{cik10}.json
- XBRL company facts: https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json

SEC fair-access policy requires a descriptive User-Agent header (for example,
``ApolloResearch research@example.com``) and <= 10 requests/second. Set
``SEC_USER_AGENT`` in the environment or pass ``user_agent=...`` explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
import time
from typing import Any, Callable, Dict, List, Optional
import urllib.error
import urllib.request

COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL_TMPL = "https://data.sec.gov/submissions/CIK{cik10}.json"
COMPANY_FACTS_URL_TMPL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json"
ARCHIVES_DOC_URL_TMPL = (
    "https://www.sec.gov/Archives/edgar/data/{cik_int}/{accession_nodash}/{primary_doc}"
)

DEFAULT_MIN_INTERVAL_SEC = 0.15  # ~6.6 req/s (well below SEC's 10 req/s cap)
DEFAULT_TIMEOUT_SEC = 30.0
DEFAULT_MAX_RETRIES = 3

# Injectable HTTP fetcher signature: (url, headers, timeout) -> raw response bytes
HttpFetcher = Callable[[str, Dict[str, str], float], bytes]


class EdgarError(RuntimeError):
    """Base error for SEC EDGAR client failures."""


class MissingSecUserAgent(EdgarError):
    """Raised when SEC_USER_AGENT is missing or blank."""


class TickerNotFound(EdgarError):
    """Raised when a ticker symbol is not present in SEC company_tickers.json."""


@dataclass(frozen=True)
class FilingRecord:
    """Metadata for a single SEC filing from submissions JSON."""

    cik: str
    form: str
    filing_date: str
    report_date: str
    accession_number: str
    primary_document: str
    primary_doc_description: str
    filing_url: str
    grade: str = "A"
    status: str = "official"


def normalize_cik(cik: str | int) -> str:
    """Return a zero-padded 10-digit SEC CIK string."""
    digits = "".join(ch for ch in str(cik).strip() if ch.isdigit())
    if not digits or len(digits) > 10:
        raise ValueError(f"Invalid SEC CIK: {cik!r}")
    return digits.zfill(10)


def resolve_user_agent(user_agent: Optional[str] = None) -> str:
    """Resolve and validate the SEC User-Agent header."""
    ua = (user_agent if user_agent is not None else os.environ.get("SEC_USER_AGENT", "")).strip()
    if not ua:
        raise MissingSecUserAgent(
            "SEC EDGAR requires a descriptive User-Agent header. "
            "Set SEC_USER_AGENT (e.g. 'ApolloResearch contact@example.com') "
            "or pass user_agent explicitly."
        )
    return ua


def default_http_fetcher(url: str, headers: Dict[str, str], timeout: float) -> bytes:
    """Fetch raw bytes using Python stdlib urllib."""
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


class EdgarClient:
    """Polite, rate-limited SEC EDGAR JSON client with injectable transport."""

    def __init__(
        self,
        user_agent: Optional[str] = None,
        *,
        fetcher: Optional[HttpFetcher] = None,
        min_interval_sec: float = DEFAULT_MIN_INTERVAL_SEC,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        max_retries: int = DEFAULT_MAX_RETRIES,
        sleep_fn: Callable[[float], None] = time.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self.user_agent = resolve_user_agent(user_agent)
        self._fetcher = fetcher or default_http_fetcher
        self._min_interval = max(0.0, float(min_interval_sec))
        self._timeout = float(timeout_sec)
        self._max_retries = max(1, int(max_retries))
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._last_request_at: Optional[float] = None

    def _headers(self) -> Dict[str, str]:
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
            "Accept-Encoding": "identity",
        }

    def _throttle(self) -> None:
        if self._last_request_at is not None and self._min_interval > 0.0:
            elapsed = self._clock() - self._last_request_at
            if elapsed < self._min_interval:
                self._sleep(self._min_interval - elapsed)
        self._last_request_at = self._clock()

    def get_json(self, url: str) -> Dict[str, Any]:
        """GET a JSON document from SEC EDGAR with pacing and transient retry."""
        last_exc: Optional[Exception] = None
        for attempt in range(self._max_retries):
            self._throttle()
            try:
                raw = self._fetcher(url, self._headers(), self._timeout)
                return json.loads(raw.decode("utf-8"))
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise EdgarError(f"SEC EDGAR HTTP {exc.code} for {url}") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_exc = exc
                if attempt + 1 < self._max_retries:
                    self._sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise EdgarError(f"SEC EDGAR request failed for {url}: {exc}") from exc
        raise EdgarError(f"SEC EDGAR request failed after retries for {url}: {last_exc}")

    def fetch_company_tickers(self) -> Dict[str, Dict[str, Any]]:
        """Download SEC's official ticker-to-CIK registry."""
        return self.get_json(COMPANY_TICKERS_URL)

    def lookup_cik(
        self,
        ticker: str,
        tickers_payload: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, str]:
        """Resolve ticker -> (cik10, company_title) from SEC company_tickers.json."""
        target = ticker.strip().upper()
        if not target:
            raise ValueError("Ticker must be non-empty.")
        payload = tickers_payload if tickers_payload is not None else self.fetch_company_tickers()
        for entry in payload.values():
            if not isinstance(entry, dict):
                continue
            if str(entry.get("ticker", "")).strip().upper() == target:
                return normalize_cik(entry["cik_str"]), str(entry.get("title", "")).strip()
        raise TickerNotFound(f"Ticker {target!r} not found in SEC company_tickers.json")

    def fetch_submissions(self, cik: str | int) -> Dict[str, Any]:
        """Download submissions metadata JSON for a CIK."""
        cik10 = normalize_cik(cik)
        return self.get_json(SUBMISSIONS_URL_TMPL.format(cik10=cik10))

    def fetch_company_facts(self, cik: str | int) -> Dict[str, Any]:
        """Download full XBRL companyfacts JSON for a CIK."""
        cik10 = normalize_cik(cik)
        return self.get_json(COMPANY_FACTS_URL_TMPL.format(cik10=cik10))


def parse_filings(
    submissions: Dict[str, Any],
    *,
    forms: Optional[tuple[str, ...]] = ("10-K", "10-Q", "8-K"),
    limit: Optional[int] = 20,
) -> List[FilingRecord]:
    """Extract structured FilingRecord entries from a submissions JSON payload."""
    cik10 = normalize_cik(submissions["cik"])
    cik_int = int(cik10)
    recent = submissions.get("filings", {}).get("recent", {})
    form_list = recent.get("form", [])
    filing_dates = recent.get("filingDate", [])
    report_dates = recent.get("reportDate", [])
    accessions = recent.get("accessionNumber", [])
    primary_docs = recent.get("primaryDocument", [])
    descriptions = recent.get("primaryDocDescription", [])

    allowed = {f.upper() for f in forms} if forms is not None else None
    records: List[FilingRecord] = []
    n = len(form_list)
    for i in range(n):
        form = str(form_list[i]).strip()
        if allowed is not None and form.upper() not in allowed:
            continue
        acc = str(accessions[i]) if i < len(accessions) else ""
        doc = str(primary_docs[i]) if i < len(primary_docs) else ""
        url = (
            ARCHIVES_DOC_URL_TMPL.format(
                cik_int=cik_int,
                accession_nodash=acc.replace("-", ""),
                primary_doc=doc,
            )
            if acc and doc
            else SUBMISSIONS_URL_TMPL.format(cik10=cik10)
        )
        records.append(
            FilingRecord(
                cik=cik10,
                form=form,
                filing_date=str(filing_dates[i]) if i < len(filing_dates) else "",
                report_date=str(report_dates[i]) if i < len(report_dates) else "",
                accession_number=acc,
                primary_document=doc,
                primary_doc_description=str(descriptions[i]) if i < len(descriptions) else "",
                filing_url=url,
            )
        )
        if limit is not None and len(records) >= limit:
            break
    return records


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
