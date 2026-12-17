"""Series registry for corporate-valuation Treasury curve, OAS, and macro regimes.

All series are Grade A (``official``) Federal Reserve Economic Data (FRED)
series. This package is independent of ``tools/macro`` and does not alter
``tools/macro``'s locked live-gate series.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class SeriesMeta:
    series_id: str
    category: str          # "treasury", "credit_spread", "macro_regime"
    units: str             # "percent", "index", "binary"
    description: str
    maturity_years: float | None = None


SERIES_REGISTRY: Dict[str, SeriesMeta] = {
    # --- US Treasury Constant Maturity Curve (percent) ---
    "DGS1": SeriesMeta("DGS1", "treasury", "percent", "1-Year Treasury Constant Maturity", 1.0),
    "DGS2": SeriesMeta("DGS2", "treasury", "percent", "2-Year Treasury Constant Maturity", 2.0),
    "DGS5": SeriesMeta("DGS5", "treasury", "percent", "5-Year Treasury Constant Maturity", 5.0),
    "DGS10": SeriesMeta("DGS10", "treasury", "percent", "10-Year Treasury Constant Maturity", 10.0),
    "DGS20": SeriesMeta("DGS20", "treasury", "percent", "20-Year Treasury Constant Maturity", 20.0),
    "DGS30": SeriesMeta("DGS30", "treasury", "percent", "30-Year Treasury Constant Maturity", 30.0),
    # --- ICE BofA Corporate Option-Adjusted Spreads (percent; 1.00 = 100 bps) ---
    "BAMLC0A0CM": SeriesMeta("BAMLC0A0CM", "credit_spread", "percent", "ICE BofA US Corporate IG OAS"),
    "BAMLC0A4CBBB": SeriesMeta("BAMLC0A4CBBB", "credit_spread", "percent", "ICE BofA BBB US Corporate OAS"),
    "BAMLH0A0HYM2": SeriesMeta("BAMLH0A0HYM2", "credit_spread", "percent", "ICE BofA US High Yield OAS"),
    # --- Macro / Volatility Regime Indicators (for Chen 2010) ---
    "T10Y2Y": SeriesMeta("T10Y2Y", "macro_regime", "percent", "10Y minus 2Y Treasury Spread"),
    "VIXCLS": SeriesMeta("VIXCLS", "macro_regime", "index", "CBOE Volatility Index (VIX) Close"),
    "USREC": SeriesMeta("USREC", "macro_regime", "binary", "NBER US Recession Indicator (0/1)"),
}

TREASURY_SERIES: Tuple[str, ...] = ("DGS1", "DGS2", "DGS5", "DGS10", "DGS20", "DGS30")
CREDIT_SPREAD_SERIES: Tuple[str, ...] = ("BAMLC0A0CM", "BAMLC0A4CBBB", "BAMLH0A0HYM2")
MACRO_REGIME_SERIES: Tuple[str, ...] = ("T10Y2Y", "VIXCLS", "USREC")
ALL_SERIES: Tuple[str, ...] = TREASURY_SERIES + CREDIT_SPREAD_SERIES + MACRO_REGIME_SERIES

DEFAULT_OBSERVATION_START = "2015-01-01"
