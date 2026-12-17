"""Grade A FRED Treasury curve, corporate OAS, and macro regime puller."""

from .analytics import build_treasury_curve, interpolate_yield, latest_observation, summarize_credit_regime
from .cache import FredCreditCache, resolve_cache_dir
from .client import FredCreditClient, FredCreditError, Observation, parse_fred_csv, parse_fred_json
from .series import (
    ALL_SERIES,
    CREDIT_SPREAD_SERIES,
    DEFAULT_OBSERVATION_START,
    MACRO_REGIME_SERIES,
    SERIES_REGISTRY,
    TREASURY_SERIES,
    SeriesMeta,
)

__all__ = [
    "ALL_SERIES",
    "CREDIT_SPREAD_SERIES",
    "DEFAULT_OBSERVATION_START",
    "FredCreditCache",
    "FredCreditClient",
    "FredCreditError",
    "MACRO_REGIME_SERIES",
    "Observation",
    "SERIES_REGISTRY",
    "SeriesMeta",
    "TREASURY_SERIES",
    "build_treasury_curve",
    "interpolate_yield",
    "latest_observation",
    "parse_fred_csv",
    "parse_fred_json",
    "resolve_cache_dir",
    "summarize_credit_regime",
]
