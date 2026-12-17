"""Assembler merging EDGAR, FRED Credit, Market Data, and footnote overrides."""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from tools.market_data.analytics import equity_series_for_mle, summarize_market_history
from tools.market_data.client import MarketHistory

from .schema import (
    BacklogCommitment,
    DebtTranche,
    FinancialSnapshot,
    FirmProfile,
    MacroSnapshot,
    MarketQuotes,
    Provenance,
    weakest_grade,
)

_PACKAGE_ROOT = Path(__file__).resolve().parent

DEFAULT_FINANCIAL_STALE_DAYS = 135
DEFAULT_MARKET_STALE_DAYS = 5
DEFAULT_MACRO_STALE_DAYS = 7


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_date(text: Optional[str]) -> Optional[date]:
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def load_override(path: str | Path) -> Dict[str, Any]:
    """Load a per-company JSON footnote override file."""
    p = Path(path).expanduser().resolve()
    return json.loads(p.read_text(encoding="utf-8"))


def check_staleness(
    as_of: str,
    *,
    financial_filed_date: Optional[str],
    market_latest_date: Optional[str],
    macro_latest_date: Optional[str],
    max_financial_days: int = DEFAULT_FINANCIAL_STALE_DAYS,
    max_market_days: int = DEFAULT_MARKET_STALE_DAYS,
    max_macro_days: int = DEFAULT_MACRO_STALE_DAYS,
) -> List[str]:
    """Return human-readable staleness warnings relative to ``as_of``."""
    ref = _parse_date(as_of)
    if ref is None:
        return [f"Invalid as_of date: {as_of!r}"]

    warnings: List[str] = []
    checks = (
        ("financials", financial_filed_date, max_financial_days),
        ("market_data", market_latest_date, max_market_days),
        ("fred_credit", macro_latest_date, max_macro_days),
    )
    for label, dt_str, limit in checks:
        dt = _parse_date(dt_str)
        if dt is None:
            warnings.append(f"{label}: missing date")
            continue
        age = (ref - dt).days
        if age > limit:
            warnings.append(f"{label}: stale ({age} days old as of {as_of}, limit {limit}d)")
    return warnings


def _extract_latest_val(edgar_summary: Dict[str, Any], key: str) -> Optional[float]:
    item = (edgar_summary.get("latest") or {}).get(key)
    if isinstance(item, dict) and item.get("value") is not None:
        return float(item["value"])
    return None


def _extract_latest_meta(edgar_summary: Dict[str, Any], key: str, field_name: str) -> Optional[str]:
    item = (edgar_summary.get("latest") or {}).get(key)
    if isinstance(item, dict) and item.get(field_name):
        return str(item[field_name])
    return None


def assemble_firm_profile(
    edgar_summary: Dict[str, Any],
    fred_summary: Dict[str, Any],
    market_history: MarketHistory,
    *,
    override: Optional[Dict[str, Any]] = None,
    as_of: Optional[str] = None,
    mle_window: int = 252,
) -> FirmProfile:
    """Merge EDGAR, FRED Credit, Market Data, and optional footnote overrides."""
    assembled_at = _utc_now_iso()
    mkt_sum = summarize_market_history(
        market_history.bars, market_history.dividends, as_of=as_of
    )
    ref_as_of = as_of or str(mkt_sum.get("latest_date") or date.today().isoformat())

    # --- 1. Financials (Grade A EDGAR) ---
    derived = edgar_summary.get("derived") or {}
    period_end = (
        _extract_latest_meta(edgar_summary, "revenue", "end_date")
        or _extract_latest_meta(edgar_summary, "total_assets", "end_date")
    )
    filed_date = (
        _extract_latest_meta(edgar_summary, "revenue", "filed_date")
        or _extract_latest_meta(edgar_summary, "total_assets", "filed_date")
    )
    edgar_shares = _extract_latest_val(edgar_summary, "shares_outstanding")
    fin_prov = Provenance(
        source_name="SEC EDGAR XBRL",
        source_url=f"https://data.sec.gov/api/xbrl/companyfacts/CIK{edgar_summary.get('cik', '')}.json",
        retrieved_at=str(edgar_summary.get("retrieved_at") or assembled_at),
        grade=str(edgar_summary.get("grade", "A")),
        status=str(edgar_summary.get("status", "official")),
        as_of=filed_date,
    )
    financials = FinancialSnapshot(
        fiscal_period_end=period_end,
        filed_date=filed_date,
        revenue=_extract_latest_val(edgar_summary, "revenue"),
        operating_income=_extract_latest_val(edgar_summary, "operating_income"),
        depreciation_amortization=_extract_latest_val(edgar_summary, "depreciation_amortization"),
        ebitda=derived.get("ebitda"),
        interest_expense=_extract_latest_val(edgar_summary, "interest_expense"),
        operating_cash_flow=_extract_latest_val(edgar_summary, "operating_cash_flow"),
        capex=_extract_latest_val(edgar_summary, "capex"),
        free_cash_flow=derived.get("free_cash_flow"),
        total_cash=derived.get("total_cash"),
        total_debt=derived.get("total_debt"),
        total_leases=derived.get("total_leases"),
        net_debt=derived.get("net_debt"),
        total_assets=_extract_latest_val(edgar_summary, "total_assets"),
        stockholders_equity=_extract_latest_val(edgar_summary, "stockholders_equity"),
        shares_outstanding=edgar_shares,
        effective_tax_rate=derived.get("effective_tax_rate"),
        provenance=fin_prov,
    )

    # --- 2. Market Quotes (Grade B Yahoo / pluggable Grade A) ---
    ov = override or {}
    shares_for_mcap = ov.get("shares_outstanding_override") or edgar_shares
    latest_close = mkt_sum.get("latest_close")
    mcap = (
        float(latest_close) * float(shares_for_mcap)
        if (latest_close is not None and shares_for_mcap is not None and shares_for_mcap > 0)
        else None
    )
    mle_series = (
        equity_series_for_mle(
            market_history.bars,
            float(shares_for_mcap),
            as_of=ref_as_of,
            window=mle_window,
        )
        if (shares_for_mcap is not None and shares_for_mcap > 0)
        else []
    )
    mkt_prov = Provenance(
        source_name="Yahoo Finance v8 chart",
        source_url=market_history.source_url,
        retrieved_at=market_history.retrieved_at,
        grade=market_history.grade,
        status=market_history.status,
        as_of=str(mkt_sum.get("latest_date") or ""),
    )
    market = MarketQuotes(
        latest_date=str(mkt_sum.get("latest_date")) if mkt_sum.get("latest_date") else None,
        equity_price=float(latest_close) if latest_close is not None else None,
        shares_outstanding=float(shares_for_mcap) if shares_for_mcap is not None else None,
        market_cap_usd=mcap,
        realized_vol_63d=mkt_sum.get("realized_vol_63d"),
        realized_vol_252d=mkt_sum.get("realized_vol_252d"),
        dividend_yield=mkt_sum.get("dividend_yield"),
        cds_5y_bps=ov.get("cds_5y_bps"),
        equity_mle_series=mle_series,
        provenance=mkt_prov,
    )

    # --- 3. Macro & Credit Spreads (Grade A FRED) ---
    reg = fred_summary.get("credit_regime") or {}
    macro_prov = Provenance(
        source_name="FRED / Federal Reserve",
        source_url="https://fred.stlouisfed.org/",
        retrieved_at=str(fred_summary.get("retrieved_at") or assembled_at),
        grade=str(fred_summary.get("grade", "A")),
        status=str(fred_summary.get("status", "official")),
        as_of=reg.get("latest_spread_date"),
    )
    macro = MacroSnapshot(
        latest_spread_date=reg.get("latest_spread_date"),
        treasury_curve=dict(fred_summary.get("treasury_curve") or {}),
        ig_oas_bps=reg.get("ig_oas_bps"),
        bbb_oas_bps=reg.get("bbb_oas_bps"),
        hy_oas_bps=reg.get("hy_oas_bps"),
        fallen_angel_jump_bps=reg.get("fallen_angel_jump_bps"),
        vix=reg.get("vix"),
        t10y2y_pct=reg.get("t10y2y_pct"),
        regime=reg.get("regime"),
        provenance=macro_prov,
    )

    # --- 4. Footnote Overrides (Debt Tranches & Backlog/SPV) ---
    grades: List[str] = [fin_prov.grade, mkt_prov.grade, macro_prov.grade]
    tranches: List[DebtTranche] = []
    for raw_t in ov.get("debt_tranches", []):
        t_prov_raw = raw_t.get("provenance")
        t_prov = Provenance(**t_prov_raw) if isinstance(t_prov_raw, dict) else None
        if t_prov is not None:
            grades.append(t_prov.grade)
        tranches.append(
            DebtTranche(
                label=str(raw_t["label"]),
                principal_usd=float(raw_t["principal_usd"]),
                coupon_rate=float(raw_t["coupon_rate"]),
                maturity_years=float(raw_t["maturity_years"]),
                seniority=str(raw_t.get("seniority", "senior_unsecured")),
                ring_fenced_spv=bool(raw_t.get("ring_fenced_spv", False)),
                collateral_type=raw_t.get("collateral_type"),
                collateral_half_life_years=(
                    float(raw_t["collateral_half_life_years"])
                    if raw_t.get("collateral_half_life_years") is not None
                    else None
                ),
                market_yield=(
                    float(raw_t["market_yield"])
                    if raw_t.get("market_yield") is not None
                    else None
                ),
                provenance=t_prov,
            )
        )

    backlog: Optional[BacklogCommitment] = None
    if isinstance(ov.get("backlog"), dict):
        b_raw = ov["backlog"]
        b_prov_raw = b_raw.get("provenance")
        b_prov = Provenance(**b_prov_raw) if isinstance(b_prov_raw, dict) else None
        if b_prov is not None:
            grades.append(b_prov.grade)
        backlog = BacklogCommitment(
            total_rpo_usd=b_raw.get("total_rpo_usd"),
            top_customer_share=b_raw.get("top_customer_share"),
            avg_contract_years=b_raw.get("avg_contract_years"),
            off_balance_sheet_leases_usd=b_raw.get("off_balance_sheet_leases_usd"),
            provenance=b_prov,
        )

    warnings = check_staleness(
        ref_as_of,
        financial_filed_date=filed_date,
        market_latest_date=market.latest_date,
        macro_latest_date=macro.latest_spread_date,
    )

    return FirmProfile(
        ticker=str(edgar_summary.get("ticker") or market_history.ticker).upper(),
        entity_name=str(edgar_summary.get("entity_name") or ""),
        cik=str(edgar_summary["cik"]) if edgar_summary.get("cik") else None,
        as_of=ref_as_of,
        assembled_at=assembled_at,
        overall_grade=weakest_grade(grades),
        financials=financials,
        market=market,
        macro=macro,
        debt_tranches=tranches,
        backlog=backlog,
        staleness_warnings=warnings,
        notes=list(ov.get("notes", [])),
    )


def save_profile(profile: FirmProfile, path: str | Path) -> Path:
    """Persist ``FirmProfile`` atomically as JSON (refuses package directory)."""
    dest = Path(path).expanduser().resolve()
    if dest == _PACKAGE_ROOT or _PACKAGE_ROOT in dest.parents:
        raise ValueError(f"Refusing to write FirmProfile inside package directory: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_text(json.dumps(profile.to_dict(), indent=2), encoding="utf-8")
    tmp.replace(dest)
    return dest


def load_profile(path: str | Path) -> FirmProfile:
    """Load a persisted ``FirmProfile`` JSON file."""
    p = Path(path).expanduser().resolve()
    return FirmProfile.from_dict(json.loads(p.read_text(encoding="utf-8")))
