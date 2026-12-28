"""Canonical corporate-finance XBRL extractor for SEC companyfacts JSON.

Maps US-GAAP and DEI XBRL tags to standardized financial statement metrics
with full Grade A provenance (exact tag, accession number, filing date,
period bounds, and source URL) and point-in-time (``as_of``) filtering.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .client import COMPANY_FACTS_URL_TMPL, normalize_cik, utc_now_iso

# Period kind: "flow" (income/cash-flow duration) or "instant" (balance sheet)
MetricSpec = Tuple[str, str, Tuple[Tuple[str, str], ...]]
# (period_kind, unit_preference, ((taxonomy, tag), ...))

METRIC_SPECS: Dict[str, MetricSpec] = {
    # --- Income Statement (flow) ---
    "revenue": (
        "flow",
        "USD",
        (
            ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
            ("us-gaap", "Revenues"),
            ("us-gaap", "SalesRevenueNet"),
            ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
        ),
    ),
    "operating_income": (
        "flow",
        "USD",
        (("us-gaap", "OperatingIncomeLoss"),),
    ),
    "depreciation_amortization": (
        "flow",
        "USD",
        (
            ("us-gaap", "DepreciationDepletionAndAmortization"),
            ("us-gaap", "DepreciationAndAmortization"),
            ("us-gaap", "Depreciation"),
        ),
    ),
    "interest_expense": (
        "flow",
        "USD",
        (
            ("us-gaap", "InterestExpense"),
            ("us-gaap", "InterestExpenseDebt"),
            ("us-gaap", "InterestAndDebtExpense"),
        ),
    ),
    "income_tax_expense": (
        "flow",
        "USD",
        (("us-gaap", "IncomeTaxExpenseBenefit"),),
    ),
    "pretax_income": (
        "flow",
        "USD",
        (
            (
                "us-gaap",
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
            ),
            (
                "us-gaap",
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
            ),
        ),
    ),
    "net_income": (
        "flow",
        "USD",
        (("us-gaap", "NetIncomeLoss"),),
    ),
    "stock_based_compensation": (
        "flow",
        "USD",
        (
            ("us-gaap", "ShareBasedCompensation"),
            ("us-gaap", "AllocatedShareBasedCompensationExpense"),
        ),
    ),
    "rnd_expense": (
        "flow",
        "USD",
        (
            ("us-gaap", "ResearchAndDevelopmentExpense"),
            ("us-gaap", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"),
        ),
    ),
    "remaining_performance_obligations": (
        "instant",
        "USD",
        (("us-gaap", "RevenueRemainingPerformanceObligation"),),
    ),
    # --- Cash Flow Statement (flow) ---
    "operating_cash_flow": (
        "flow",
        "USD",
        (("us-gaap", "NetCashProvidedByUsedInOperatingActivities"),),
    ),
    "capex": (
        "flow",
        "USD",
        (
            ("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"),
            ("us-gaap", "PaymentsToAcquireProductiveAssets"),
        ),
    ),
    "dividends_paid": (
        "flow",
        "USD",
        (
            ("us-gaap", "PaymentsOfDividendsCommonStock"),
            ("us-gaap", "PaymentsOfDividends"),
        ),
    ),
    "share_repurchases": (
        "flow",
        "USD",
        (("us-gaap", "PaymentsForRepurchaseOfCommonStock"),),
    ),
    "debt_issuance": (
        "flow",
        "USD",
        (
            ("us-gaap", "ProceedsFromIssuanceOfLongTermDebt"),
            ("us-gaap", "ProceedsFromIssuanceOfDebt"),
        ),
    ),
    "debt_repayment": (
        "flow",
        "USD",
        (
            ("us-gaap", "RepaymentsOfLongTermDebt"),
            ("us-gaap", "RepaymentsOfDebt"),
        ),
    ),
    # --- Balance Sheet (instant) ---
    "cash_and_equivalents": (
        "instant",
        "USD",
        (
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
            ("us-gaap", "CashCashEquivalentsAndShortTermInvestments"),
        ),
    ),
    "short_term_investments": (
        "instant",
        "USD",
        (
            ("us-gaap", "ShortTermInvestments"),
            ("us-gaap", "MarketableSecuritiesCurrent"),
        ),
    ),
    "total_assets": (
        "instant",
        "USD",
        (("us-gaap", "Assets"),),
    ),
    "short_term_debt": (
        "instant",
        "USD",
        (
            ("us-gaap", "DebtCurrent"),
            ("us-gaap", "ShortTermBorrowings"),
            ("us-gaap", "LongTermDebtCurrent"),
            ("us-gaap", "NotesPayableCurrent"),
        ),
    ),
    "long_term_debt": (
        "instant",
        "USD",
        (
            ("us-gaap", "LongTermDebtNoncurrent"),
            ("us-gaap", "LongTermNotesPayable"),
            ("us-gaap", "LongTermDebt"),
            ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"),
        ),
    ),
    "total_debt_combined": (
        "instant",
        "USD",
        (
            ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"),
            ("us-gaap", "DebtInstrumentCarryingAmount"),
        ),
    ),
    "operating_lease_liability_current": (
        "instant",
        "USD",
        (("us-gaap", "OperatingLeaseLiabilityCurrent"),),
    ),
    "operating_lease_liability_noncurrent": (
        "instant",
        "USD",
        (("us-gaap", "OperatingLeaseLiabilityNoncurrent"),),
    ),
    "finance_lease_liability_current": (
        "instant",
        "USD",
        (("us-gaap", "FinanceLeaseLiabilityCurrent"),),
    ),
    "finance_lease_liability_noncurrent": (
        "instant",
        "USD",
        (("us-gaap", "FinanceLeaseLiabilityNoncurrent"),),
    ),
    "stockholders_equity": (
        "instant",
        "USD",
        (("us-gaap", "StockholdersEquity"),),
    ),
    "current_assets": (
        "instant",
        "USD",
        (("us-gaap", "AssetsCurrent"),),
    ),
    "current_liabilities": (
        "instant",
        "USD",
        (("us-gaap", "LiabilitiesCurrent"),),
    ),
    "shares_outstanding": (
        "instant",
        "shares",
        (
            ("dei", "EntityCommonStockSharesOutstanding"),
            ("us-gaap", "CommonStockSharesOutstanding"),
        ),
    ),
}

ANNUAL_FORMS = frozenset({"10-K", "10-K/A", "20-F", "20-F/A"})
QUARTERLY_FORMS = frozenset({"10-Q", "10-Q/A"})


@dataclass(frozen=True)
class FactPoint:
    """Single provenance-tagged corporate-finance observation from SEC XBRL."""

    metric: str
    value: float
    unit: str
    end_date: str
    filed_date: str
    form: str
    fiscal_year: Optional[int]
    fiscal_period: str
    xbrl_taxonomy: str
    xbrl_tag: str
    accession_number: str
    source_url: str
    retrieved_at: str
    start_date: Optional[str] = None
    grade: str = "A"
    status: str = "official"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _parse_iso_date(text: Optional[str]) -> Optional[date]:
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _duration_matches(
    start_str: Optional[str],
    end_str: Optional[str],
    frequency: str,
) -> bool:
    """Check whether a flow fact's duration matches annual (~365d) or quarterly (~90d)."""
    start_d = _parse_iso_date(start_str)
    end_d = _parse_iso_date(end_str)
    if start_d is None or end_d is None:
        return False
    days = (end_d - start_d).days
    if frequency == "annual":
        return 330 <= days <= 390
    if frequency == "quarterly":
        return 75 <= days <= 105
    raise ValueError(f"Unsupported frequency: {frequency!r}")


def _extract_raw_tag_points(
    company_facts: Dict[str, Any],
    metric: str,
    taxonomy: str,
    tag: str,
    unit_pref: str,
    period_kind: str,
    frequency: str,
    source_url: str,
    retrieved_at: str,
    as_of: Optional[str],
) -> List[FactPoint]:
    """Extract matching FactPoint entries for a single (taxonomy, tag)."""
    facts_root = company_facts.get("facts", {})
    tag_node = facts_root.get(taxonomy, {}).get(tag)
    if not isinstance(tag_node, dict):
        return []
    units = tag_node.get("units", {})
    if unit_pref not in units:
        return []

    allowed_forms = ANNUAL_FORMS if frequency == "annual" else QUARTERLY_FORMS
    as_of_date = _parse_iso_date(as_of) if as_of else None

    out: List[FactPoint] = []
    for item in units[unit_pref]:
        form = str(item.get("form", "")).strip().upper()
        if form not in allowed_forms:
            continue

        filed_str = str(item.get("filed", "")).strip()
        end_str = str(item.get("end", "")).strip()
        start_str = str(item.get("start", "")).strip() or None
        if not filed_str or not end_str:
            continue

        if as_of_date is not None:
            filed_d = _parse_iso_date(filed_str)
            if filed_d is None or filed_d > as_of_date:
                continue

        if period_kind == "flow":
            if not _duration_matches(start_str, end_str, frequency):
                continue
        else:
            # Instant balance-sheet item should not have a duration start
            if start_str is not None:
                continue

        val = item.get("val")
        if val is None:
            continue
        try:
            fval = float(val)
        except (TypeError, ValueError):
            continue

        fy_raw = item.get("fy")
        fy = int(fy_raw) if isinstance(fy_raw, int) else None
        out.append(
            FactPoint(
                metric=metric,
                value=fval,
                unit=unit_pref,
                end_date=end_str,
                filed_date=filed_str,
                form=form,
                fiscal_year=fy,
                fiscal_period=str(item.get("fp", "")).strip(),
                xbrl_taxonomy=taxonomy,
                xbrl_tag=tag,
                accession_number=str(item.get("accn", "")).strip(),
                source_url=source_url,
                retrieved_at=retrieved_at,
                start_date=start_str,
            )
        )
    return out


def _extract_ytd_points(
    company_facts: Dict[str, Any],
    metric: str,
    taxonomy: str,
    tag: str,
    unit_pref: str,
    source_url: str,
    retrieved_at: str,
    as_of: Optional[str],
) -> List[Tuple[int, FactPoint]]:
    """Extract 6M (~180d) and 9M (~270d) YTD flow facts from 10-Q filings for differencing."""
    facts_root = company_facts.get("facts", {})
    tag_node = facts_root.get(taxonomy, {}).get(tag)
    if not isinstance(tag_node, dict):
        return []
    units = tag_node.get("units", {})
    if unit_pref not in units:
        return []
    as_of_date = _parse_iso_date(as_of) if as_of else None
    out: List[Tuple[int, FactPoint]] = []
    for item in units[unit_pref]:
        form = str(item.get("form", "")).strip().upper()
        if form not in QUARTERLY_FORMS:
            continue
        filed_str = str(item.get("filed", "")).strip()
        end_str = str(item.get("end", "")).strip()
        start_str = str(item.get("start", "")).strip() or None
        if not filed_str or not end_str or not start_str:
            continue
        if as_of_date is not None:
            filed_d = _parse_iso_date(filed_str)
            if filed_d is None or filed_d > as_of_date:
                continue
        sd, ed = _parse_iso_date(start_str), _parse_iso_date(end_str)
        if sd is None or ed is None:
            continue
        days = (ed - sd).days
        if 155 <= days <= 205:
            bucket = 6
        elif 245 <= days <= 295:
            bucket = 9
        else:
            continue
        val = item.get("val")
        if val is None:
            continue
        try:
            fval = float(val)
        except (TypeError, ValueError):
            continue
        fy_raw = item.get("fy")
        fy = int(fy_raw) if isinstance(fy_raw, int) else None
        out.append(
            (
                bucket,
                FactPoint(
                    metric=metric,
                    value=fval,
                    unit=unit_pref,
                    end_date=end_str,
                    filed_date=filed_str,
                    form=form,
                    fiscal_year=fy,
                    fiscal_period=str(item.get("fp", "")).strip(),
                    xbrl_taxonomy=taxonomy,
                    xbrl_tag=tag,
                    accession_number=str(item.get("accn", "")).strip(),
                    source_url=source_url,
                    retrieved_at=retrieved_at,
                    start_date=start_str,
                ),
            )
        )
    return out


def extract_metric_series(
    company_facts: Dict[str, Any],
    metric: str,
    *,
    frequency: str = "annual",
    as_of: Optional[str] = None,
    retrieved_at: Optional[str] = None,
    derive_ytd_quarters: bool = True,
) -> List[FactPoint]:
    """Extract a deduplicated chronological series for one canonical metric.

    When multiple XBRL tags map to the same metric, each ``end_date`` takes the
    highest-priority tag available; within the same tag and ``end_date``, the
    most recently filed value (e.g. a restatement or 10-K/A) wins, subject to
    ``filed_date <= as_of`` when ``as_of`` is provided.

    For ``frequency='quarterly'`` flow metrics, when ``derive_ytd_quarters=True``,
    missing standalone Q2 (from 6M YTD - Q1) and Q3 (from 9M YTD - 6M YTD)
    periods sharing the same fiscal ``start_date`` are automatically derived.
    """
    if metric not in METRIC_SPECS:
        raise KeyError(f"Unknown metric {metric!r}. Valid: {sorted(METRIC_SPECS)}")
    if frequency not in ("annual", "quarterly"):
        raise ValueError(f"frequency must be 'annual' or 'quarterly', got {frequency!r}")

    cik10 = normalize_cik(company_facts["cik"])
    source_url = COMPANY_FACTS_URL_TMPL.format(cik10=cik10)
    stamp = retrieved_at or utc_now_iso()
    period_kind, unit_pref, candidates = METRIC_SPECS[metric]

    # Map end_date -> (tag_priority_rank, FactPoint)
    selected: Dict[str, Tuple[int, FactPoint]] = {}
    for rank, (taxonomy, tag) in enumerate(candidates):
        pts = _extract_raw_tag_points(
            company_facts=company_facts,
            metric=metric,
            taxonomy=taxonomy,
            tag=tag,
            unit_pref=unit_pref,
            period_kind=period_kind,
            frequency=frequency,
            source_url=source_url,
            retrieved_at=stamp,
            as_of=as_of,
        )
        for pt in pts:
            prev = selected.get(pt.end_date)
            if prev is None:
                selected[pt.end_date] = (rank, pt)
                continue
            prev_rank, prev_pt = prev
            # Higher-priority tag wins; for same tag priority, latest filed_date wins
            if rank < prev_rank or (
                rank == prev_rank and (pt.filed_date, pt.accession_number) > (prev_pt.filed_date, prev_pt.accession_number)
            ):
                selected[pt.end_date] = (rank, pt)

        # Derive missing standalone Q2 / Q3 from 6M / 9M YTD cash-flow or flow series
        if derive_ytd_quarters and frequency == "quarterly" and period_kind == "flow":
            ytd_raw = _extract_ytd_points(
                company_facts=company_facts,
                metric=metric,
                taxonomy=taxonomy,
                tag=tag,
                unit_pref=unit_pref,
                source_url=source_url,
                retrieved_at=stamp,
                as_of=as_of,
            )
            if ytd_raw:
                # Best standalone Q1 by start_date, and best 6M / 9M YTD by start_date
                q1_by_start: Dict[str, FactPoint] = {}
                for pt in pts:
                    if pt.start_date:
                        cur = q1_by_start.get(pt.start_date)
                        if cur is None or (pt.filed_date, pt.accession_number) > (cur.filed_date, cur.accession_number):
                            q1_by_start[pt.start_date] = pt
                ytd6_by_start: Dict[str, FactPoint] = {}
                ytd9_by_start: Dict[str, FactPoint] = {}
                for bucket, ypt in ytd_raw:
                    target = ytd6_by_start if bucket == 6 else ytd9_by_start
                    assert ypt.start_date is not None
                    cur = target.get(ypt.start_date)
                    if cur is None or (ypt.filed_date, ypt.accession_number) > (cur.filed_date, cur.accession_number):
                        target[ypt.start_date] = ypt

                derived_pts: List[FactPoint] = []
                for sd, y6 in ytd6_by_start.items():
                    q1 = q1_by_start.get(sd)
                    if q1 is not None and y6.end_date not in selected:
                        derived_pts.append(
                            FactPoint(
                                metric=metric,
                                value=y6.value - q1.value,
                                unit=y6.unit,
                                end_date=y6.end_date,
                                filed_date=y6.filed_date,
                                form=y6.form,
                                fiscal_year=y6.fiscal_year,
                                fiscal_period="Q2",
                                xbrl_taxonomy=y6.xbrl_taxonomy,
                                xbrl_tag=y6.xbrl_tag,
                                accession_number=y6.accession_number,
                                source_url=y6.source_url,
                                retrieved_at=y6.retrieved_at,
                                start_date=q1.end_date,
                            )
                        )
                for sd, y9 in ytd9_by_start.items():
                    y6 = ytd6_by_start.get(sd)
                    if y6 is not None and y9.end_date not in selected:
                        derived_pts.append(
                            FactPoint(
                                metric=metric,
                                value=y9.value - y6.value,
                                unit=y9.unit,
                                end_date=y9.end_date,
                                filed_date=y9.filed_date,
                                form=y9.form,
                                fiscal_year=y9.fiscal_year,
                                fiscal_period="Q3",
                                xbrl_taxonomy=y9.xbrl_taxonomy,
                                xbrl_tag=y9.xbrl_tag,
                                accession_number=y9.accession_number,
                                source_url=y9.source_url,
                                retrieved_at=y9.retrieved_at,
                                start_date=y6.end_date,
                            )
                        )
                for dpt in derived_pts:
                    prev = selected.get(dpt.end_date)
                    if prev is None or rank < prev[0]:
                        selected[dpt.end_date] = (rank, dpt)

    return [selected[k][1] for k in sorted(selected)]


def extract_financials(
    company_facts: Dict[str, Any],
    *,
    metrics: Optional[Sequence[str]] = None,
    frequency: str = "annual",
    as_of: Optional[str] = None,
    retrieved_at: Optional[str] = None,
) -> Dict[str, List[FactPoint]]:
    """Extract canonical corporate-finance series for a set of metrics."""
    stamp = retrieved_at or utc_now_iso()
    names = list(metrics) if metrics is not None else list(METRIC_SPECS.keys())
    return {
        name: extract_metric_series(
            company_facts,
            name,
            frequency=frequency,
            as_of=as_of,
            retrieved_at=stamp,
        )
        for name in names
    }


def latest_snapshot(
    series_map: Dict[str, List[FactPoint]],
) -> Dict[str, Optional[FactPoint]]:
    """Return the latest FactPoint for each metric in ``series_map``."""
    return {name: (pts[-1] if pts else None) for name, pts in series_map.items()}


def compute_derived_summary(
    snapshot: Dict[str, Optional[FactPoint]],
) -> Dict[str, Optional[float]]:
    """Compute core corporate-finance summary aggregates from a latest snapshot.

    Returns ``None`` for any aggregate whose required primary inputs are absent.
    Missing optional debt/lease sub-components default to 0.0 only when at least
    one debt or lease component is present.
    """

    def val(key: str) -> Optional[float]:
        pt = snapshot.get(key)
        return pt.value if pt is not None else None

    cash_pt = snapshot.get("cash_and_equivalents")
    cash = cash_pt.value if cash_pt is not None else None
    st_inv = val("short_term_investments")
    if cash_pt is not None and cash_pt.xbrl_tag == "CashCashEquivalentsAndShortTermInvestments":
        total_cash: Optional[float] = cash
    elif cash is not None or st_inv is not None:
        total_cash = (cash or 0.0) + (st_inv or 0.0)
    else:
        total_cash = None

    st_debt_pt = snapshot.get("short_term_debt")
    st_debt = st_debt_pt.value if st_debt_pt is not None else None
    lt_debt_pt = snapshot.get("long_term_debt")
    lt_debt = lt_debt_pt.value if lt_debt_pt is not None else None
    combined_debt_pt = snapshot.get("total_debt_combined")
    combined_debt = combined_debt_pt.value if combined_debt_pt is not None else None
    lt_includes_current = (
        lt_debt_pt is not None
        and lt_debt_pt.xbrl_tag in ("LongTermDebt", "LongTermDebtAndCapitalLeaseObligations")
    )
    lt_includes_leases = (
        lt_debt_pt is not None
        and lt_debt_pt.xbrl_tag == "LongTermDebtAndCapitalLeaseObligations"
    )

    # Guard against stale ST+LT debt overriding a strictly newer DebtInstrumentCarryingAmount / combined tag
    st_lt_latest_end = max(
        (pt.end_date for pt in (st_debt_pt, lt_debt_pt) if pt is not None),
        default="",
    )
    combined_is_newer = (
        combined_debt_pt is not None
        and st_lt_latest_end != ""
        and combined_debt_pt.end_date > st_lt_latest_end
    )

    if combined_is_newer and combined_debt is not None:
        total_debt: Optional[float] = combined_debt
    elif st_debt is not None and lt_debt is not None and not lt_includes_current:
        total_debt = st_debt + lt_debt
    elif combined_debt is not None:
        total_debt = combined_debt
    elif lt_debt is not None:
        total_debt = lt_debt
    elif st_debt is not None:
        total_debt = st_debt
    else:
        total_debt = None

    lease_keys = (
        "operating_lease_liability_current",
        "operating_lease_liability_noncurrent",
        "finance_lease_liability_current",
        "finance_lease_liability_noncurrent",
    )
    lease_vals = [val(k) for k in lease_keys]
    total_leases = (
        sum(v for v in lease_vals if v is not None)
        if any(v is not None for v in lease_vals)
        else None
    )
    if lt_includes_leases and total_leases is not None:
        # Guard against double-counting finance/capital leases already inside total_debt
        fin_leases = (val("finance_lease_liability_current") or 0.0) + (
            val("finance_lease_liability_noncurrent") or 0.0
        )
        total_leases = max(0.0, total_leases - fin_leases)

    net_debt = (
        total_debt - total_cash
        if (total_debt is not None and total_cash is not None)
        else None
    )

    ebit = val("operating_income")
    da = val("depreciation_amortization")
    ebitda = ebit + da if (ebit is not None and da is not None) else None

    ocf = val("operating_cash_flow")
    capex = val("capex")
    free_cash_flow = ocf - capex if (ocf is not None and capex is not None) else None
    sbc = val("stock_based_compensation")
    fcf_less_sbc = (
        free_cash_flow - sbc
        if (free_cash_flow is not None and sbc is not None)
        else None
    )

    tax_exp = val("income_tax_expense")
    pretax = val("pretax_income")
    effective_tax_rate = (
        tax_exp / pretax
        if (tax_exp is not None and pretax is not None and pretax > 0.0)
        else None
    )

    return {
        "total_cash": total_cash,
        "total_debt": total_debt,
        "total_leases": total_leases,
        "net_debt": net_debt,
        "ebitda": ebitda,
        "free_cash_flow": free_cash_flow,
        "fcf_less_sbc": fcf_less_sbc,
        "stock_based_compensation": sbc,
        "rnd_expense": val("rnd_expense"),
        "rpo": val("remaining_performance_obligations"),
        "effective_tax_rate": effective_tax_rate,
    }


def check_snapshot_alignment(
    snapshot: Dict[str, Optional[FactPoint]],
    *,
    reference_metric: str = "revenue",
) -> List[str]:
    """Return human-readable warnings when balance-sheet or cash-flow end dates lag ``reference_metric``."""
    ref_pt = snapshot.get(reference_metric)
    if ref_pt is None:
        return []
    ref_end = ref_pt.end_date
    warnings_out: List[str] = []
    for key in ("cash_and_equivalents", "short_term_debt", "long_term_debt", "total_debt_combined", "operating_cash_flow", "capex"):
        pt = snapshot.get(key)
        if pt is not None and pt.end_date < ref_end:
            warnings_out.append(
                f"{key} end_date ({pt.end_date}, {pt.xbrl_tag}) lags {reference_metric} ({ref_end})"
            )
    return warnings_out
