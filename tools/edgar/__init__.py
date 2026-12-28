"""Grade A SEC EDGAR XBRL & filings connector for Apollo corporate finance."""

from .cache import EdgarCache, resolve_cache_dir
from .client import (
    EdgarClient,
    EdgarError,
    FilingRecord,
    MissingSecUserAgent,
    TickerNotFound,
    normalize_cik,
    parse_filings,
)
from .xbrl import (
    METRIC_SPECS,
    FactPoint,
    check_snapshot_alignment,
    compute_derived_summary,
    extract_financials,
    extract_metric_series,
    latest_snapshot,
)

__all__ = [
    "EdgarCache",
    "EdgarClient",
    "EdgarError",
    "FactPoint",
    "FilingRecord",
    "METRIC_SPECS",
    "MissingSecUserAgent",
    "TickerNotFound",
    "check_snapshot_alignment",
    "compute_derived_summary",
    "extract_financials",
    "extract_metric_series",
    "latest_snapshot",
    "normalize_cik",
    "parse_filings",
    "resolve_cache_dir",
]
