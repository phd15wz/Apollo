"""Canonical FirmProfile schema bridging Apollo data tools to valuation engines.

Every component carries provenance aligned with ``docs/data-source-reliability.md``
(Grade A ``official``, Grade B ``secondary-confirmed``, Grade C ``unverified``).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

GRADE_RANK: Dict[str, int] = {"A": 3, "B": 2, "C": 1}
VALID_GRADES = frozenset(GRADE_RANK.keys())
VALID_STATUSES = frozenset({"official", "secondary-confirmed", "unverified", "pending"})


def weakest_grade(grades: List[str]) -> str:
    """Apply weakest-link rule (docs/data-source-reliability.md Rule 1)."""
    valid = [g.strip().upper() for g in grades if g and g.strip().upper() in GRADE_RANK]
    if not valid:
        return "C"
    return min(valid, key=lambda g: GRADE_RANK[g])


@dataclass(frozen=True)
class Provenance:
    source_name: str
    source_url: str
    retrieved_at: str
    grade: str = "A"
    status: str = "official"
    as_of: Optional[str] = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.grade not in VALID_GRADES:
            raise ValueError(f"Invalid reliability grade: {self.grade!r}")
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Invalid reliability status: {self.status!r}")


@dataclass(frozen=True)
class DebtTranche:
    """Single debt instrument or ring-fenced SPV facility from 10-K footnotes."""

    label: str
    principal_usd: float
    coupon_rate: float               # Annual decimal (e.g. 0.055 for 5.50%)
    maturity_years: float            # Remaining maturity in years
    seniority: str = "senior_unsecured"
    ring_fenced_spv: bool = False
    collateral_type: Optional[str] = None
    collateral_half_life_years: Optional[float] = None
    market_yield: Optional[float] = None
    provenance: Optional[Provenance] = None


@dataclass(frozen=True)
class BacklogCommitment:
    """Contracted backlog (RPO), off-balance-sheet leases, and customer concentration."""

    total_rpo_usd: Optional[float] = None
    top_customer_share: Optional[float] = None
    avg_contract_years: Optional[float] = None
    off_balance_sheet_leases_usd: Optional[float] = None
    provenance: Optional[Provenance] = None


@dataclass(frozen=True)
class FinancialSnapshot:
    """Canonical Grade A accounting snapshot (USD)."""

    fiscal_period_end: Optional[str] = None
    filed_date: Optional[str] = None
    revenue: Optional[float] = None
    operating_income: Optional[float] = None
    depreciation_amortization: Optional[float] = None
    ebitda: Optional[float] = None
    interest_expense: Optional[float] = None
    operating_cash_flow: Optional[float] = None
    capex: Optional[float] = None
    free_cash_flow: Optional[float] = None
    total_cash: Optional[float] = None
    total_debt: Optional[float] = None
    total_leases: Optional[float] = None
    net_debt: Optional[float] = None
    total_assets: Optional[float] = None
    stockholders_equity: Optional[float] = None
    shares_outstanding: Optional[float] = None
    effective_tax_rate: Optional[float] = None
    provenance: Optional[Provenance] = None


@dataclass(frozen=True)
class MarketQuotes:
    """Equity market snapshot and daily market-cap series for structural MLE."""

    latest_date: Optional[str] = None
    equity_price: Optional[float] = None
    shares_outstanding: Optional[float] = None
    market_cap_usd: Optional[float] = None
    realized_vol_63d: Optional[float] = None
    realized_vol_252d: Optional[float] = None
    dividend_yield: Optional[float] = None
    cds_5y_bps: Optional[float] = None
    equity_mle_series: List[Tuple[str, float]] = field(default_factory=list)
    provenance: Optional[Provenance] = None


@dataclass(frozen=True)
class MacroSnapshot:
    """Treasury yield curve, corporate OAS, and macro regime indicators."""

    latest_spread_date: Optional[str] = None
    treasury_curve: Dict[str, float] = field(default_factory=dict)
    ig_oas_bps: Optional[float] = None
    bbb_oas_bps: Optional[float] = None
    hy_oas_bps: Optional[float] = None
    fallen_angel_jump_bps: Optional[float] = None
    vix: Optional[float] = None
    t10y2y_pct: Optional[float] = None
    regime: Optional[str] = None
    provenance: Optional[Provenance] = None


@dataclass(frozen=True)
class FirmProfile:
    """Unified corporate snapshot consumed by DCF and structural credit models."""

    ticker: str
    entity_name: str
    cik: Optional[str]
    as_of: str
    assembled_at: str
    overall_grade: str
    financials: FinancialSnapshot
    market: MarketQuotes
    macro: MacroSnapshot
    debt_tranches: List[DebtTranche] = field(default_factory=list)
    backlog: Optional[BacklogCommitment] = None
    staleness_warnings: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def total_tranche_principal(self) -> float:
        return sum(t.principal_usd for t in self.debt_tranches)

    def weighted_avg_debt_maturity(self) -> Optional[float]:
        total = self.total_tranche_principal()
        if total <= 0.0:
            return None
        return sum(t.principal_usd * t.maturity_years for t in self.debt_tranches) / total

    def weighted_avg_coupon(self) -> Optional[float]:
        total = self.total_tranche_principal()
        if total <= 0.0:
            return None
        return sum(t.principal_usd * t.coupon_rate for t in self.debt_tranches) / total

    def spv_debt_share(self) -> Optional[float]:
        total = self.total_tranche_principal()
        if total <= 0.0:
            return None
        spv = sum(t.principal_usd for t in self.debt_tranches if t.ring_fenced_spv)
        return spv / total

    def effective_debt_plus_leases(self) -> Optional[float]:
        base_debt = (
            self.total_tranche_principal()
            if self.debt_tranches
            else self.financials.total_debt
        )
        if base_debt is None:
            return None
        on_bs_leases = self.financials.total_leases or 0.0
        off_bs_leases = (
            self.backlog.off_balance_sheet_leases_usd
            if (self.backlog and self.backlog.off_balance_sheet_leases_usd)
            else 0.0
        )
        return base_debt + on_bs_leases + off_bs_leases

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FirmProfile":
        def _prov(raw: Optional[Dict[str, Any]]) -> Optional[Provenance]:
            return Provenance(**raw) if raw is not None else None

        fin_raw = dict(data["financials"])
        fin_raw["provenance"] = _prov(fin_raw.get("provenance"))

        mkt_raw = dict(data["market"])
        mkt_raw["provenance"] = _prov(mkt_raw.get("provenance"))
        mkt_raw["equity_mle_series"] = [
            (str(d), float(v)) for d, v in mkt_raw.get("equity_mle_series", [])
        ]

        mac_raw = dict(data["macro"])
        mac_raw["provenance"] = _prov(mac_raw.get("provenance"))

        tranches: List[DebtTranche] = []
        for t in data.get("debt_tranches", []):
            td = dict(t)
            td["provenance"] = _prov(td.get("provenance"))
            tranches.append(DebtTranche(**td))

        backlog_raw = data.get("backlog")
        backlog_obj: Optional[BacklogCommitment] = None
        if backlog_raw is not None:
            bd = dict(backlog_raw)
            bd["provenance"] = _prov(bd.get("provenance"))
            backlog_obj = BacklogCommitment(**bd)

        return cls(
            ticker=data["ticker"],
            entity_name=data["entity_name"],
            cik=data.get("cik"),
            as_of=data["as_of"],
            assembled_at=data["assembled_at"],
            overall_grade=data["overall_grade"],
            financials=FinancialSnapshot(**fin_raw),
            market=MarketQuotes(**mkt_raw),
            macro=MacroSnapshot(**mac_raw),
            debt_tranches=tranches,
            backlog=backlog_obj,
            staleness_warnings=list(data.get("staleness_warnings", [])),
            notes=list(data.get("notes", [])),
        )
