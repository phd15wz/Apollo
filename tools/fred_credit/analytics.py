"""Treasury yield-curve interpolation and credit-regime diagnostics."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .client import Observation
from .series import SERIES_REGISTRY, TREASURY_SERIES


def latest_observation(
    observations: List[Observation],
    *,
    as_of: Optional[str] = None,
) -> Optional[Observation]:
    """Return the latest observation on or before ``as_of`` (YYYY-MM-DD)."""
    if not observations:
        return None
    if as_of is None:
        return observations[-1]
    eligible = [o for o in observations if o.obs_date <= as_of]
    return eligible[-1] if eligible else None


def build_treasury_curve(
    series_map: Dict[str, List[Observation]],
    *,
    as_of: Optional[str] = None,
) -> Dict[float, float]:
    """Build ``{maturity_years: rate_decimal}`` from cached Treasury series.

    Converts FRED percent units (e.g. ``4.25``) to decimal rates (``0.0425``).
    """
    curve: Dict[float, float] = {}
    for sid in TREASURY_SERIES:
        obs = latest_observation(series_map.get(sid, []), as_of=as_of)
        meta = SERIES_REGISTRY[sid]
        if obs is not None and meta.maturity_years is not None:
            curve[meta.maturity_years] = obs.value / 100.0
    return dict(sorted(curve.items()))


def interpolate_yield(curve: Dict[float, float], maturity_years: float) -> float:
    """Linearly interpolate (flat extrapolation at ends) on a Treasury curve."""
    if not curve:
        raise ValueError("Treasury curve is empty.")
    if maturity_years <= 0.0:
        raise ValueError(f"maturity_years must be positive, got {maturity_years}")

    points: List[Tuple[float, float]] = sorted(curve.items())
    if maturity_years <= points[0][0]:
        return points[0][1]
    if maturity_years >= points[-1][0]:
        return points[-1][1]

    for (t0, r0), (t1, r1) in zip(points, points[1:]):
        if t0 <= maturity_years <= t1:
            w = (maturity_years - t0) / (t1 - t0)
            return r0 + w * (r1 - r0)
    return points[-1][1]


def summarize_credit_regime(
    series_map: Dict[str, List[Observation]],
    *,
    as_of: Optional[str] = None,
) -> Dict[str, Optional[float | str]]:
    """Summarize latest corporate credit spreads and macro regime indicators.

    Spreads are reported in basis points (``1.25% -> 125.0 bps``) alongside
    the BBB-to-HY "fallen angel" spread jump (``hy_oas_bps - bbb_oas_bps``)
    and a transparent ``regime`` flag (``"stress"`` vs ``"expansion"``) for
    Chen (2010) calibration.
    """

    def _val(sid: str) -> Optional[float]:
        obs = latest_observation(series_map.get(sid, []), as_of=as_of)
        return obs.value if obs is not None else None

    def _date(sid: str) -> Optional[str]:
        obs = latest_observation(series_map.get(sid, []), as_of=as_of)
        return obs.obs_date if obs is not None else None

    ig_pct = _val("BAMLC0A0CM")
    bbb_pct = _val("BAMLC0A4CBBB")
    hy_pct = _val("BAMLH0A0HYM2")
    slope_pct = _val("T10Y2Y")
    vix = _val("VIXCLS")
    usrec = _val("USREC")

    ig_bps = ig_pct * 100.0 if ig_pct is not None else None
    bbb_bps = bbb_pct * 100.0 if bbb_pct is not None else None
    hy_bps = hy_pct * 100.0 if hy_pct is not None else None
    fallen_angel_jump_bps = (
        hy_bps - bbb_bps if (hy_bps is not None and bbb_bps is not None) else None
    )

    stress_signals = (
        (usrec is not None and usrec >= 0.5)
        or (hy_bps is not None and hy_bps >= 500.0)
        or (bbb_bps is not None and bbb_bps >= 200.0)
        or (hy_bps is not None and hy_bps >= 425.0 and vix is not None and vix >= 25.0)
    )
    has_any_regime_input = any(x is not None for x in (usrec, hy_bps, vix))
    regime: Optional[str] = (
        ("stress" if stress_signals else "expansion") if has_any_regime_input else None
    )

    return {
        "as_of": as_of,
        "ig_oas_bps": ig_bps,
        "bbb_oas_bps": bbb_bps,
        "hy_oas_bps": hy_bps,
        "fallen_angel_jump_bps": fallen_angel_jump_bps,
        "t10y2y_pct": slope_pct,
        "vix": vix,
        "usrec": usrec,
        "regime": regime,
        "latest_spread_date": _date("BAMLC0A4CBBB") or _date("BAMLH0A0HYM2"),
    }
