---
name: corporate-credit-equity-analysis
description: Run a reproducible, dual-view corporate credit and equity valuation analysis (EDGAR + Yahoo + FRED -> KP 2014 DCF + LT96/CK09/DH21/HM12 structural bridge -> validated AnalysisReportPayload v1.0 Markdown report and offline 8-page HTML exhibition).
---

# Corporate Credit & Equity Analysis Skill

Use this skill whenever the user asks to analyze a publicly traded company's equity valuation, credit spreads, capital structure, debt maturity wall, or structural subordination in Apollo.

Full multi-agent workflow specification and flow diagram: `workflows/corporate-credit-equity-analysis.md`.

## Prerequisites
- Python 3.11+ standard library only (zero third-party dependencies required).
- `SEC_USER_AGENT` set in the environment for live SEC EDGAR pulls.
- Local cache directories outside `tools/` (e.g., `data/research/edgar`, `data/research/market_data`, `data/research/fred_credit`).

## Step-by-Step Procedure

### 1. Pull Live Data & Audit Freshness
Run the three data connectors (caching under `data/research/`):
```bash
python -m tools.edgar.cli --ticker <TICKER> --frequency quarterly --refresh
python -m tools.market_data.cli --ticker <TICKER> --range 2y --refresh
python -m tools.fred_credit.cli --start 2024-01-01 --refresh
```
- Inspect `extract_financials()` and `check_snapshot_alignment()` from `tools.edgar.xbrl` to verify total debt (`DebtInstrumentCarryingAmount` vs. `short_term_debt + long_term_debt`), unrestricted vs. restricted cash, leases, RPO, and YTD-differenced quarterly cash flows.
- If live FRED times out, call `fetch_and_summarize(..., fallback_to_cache=True, yahoo_fallback=True)` from `tools.fred_credit.cli` and record Grade `B` provenance.

### 2. Verify Footnotes & Capital Structure
From the latest Form 10-K / 10-Q and secondary bond quotes, verify:
- Debt maturity schedule → weighted-average maturity `w_mat` and blended `coupon_rate`.
- Structural subordination split (`senior_debt_b` for secured/SPV facilities vs. `junior_debt_b` for parent unsecured notes).
- Quasi-debt obligations (operating + finance leases, customer prepayments, purchase commitments).
- Basic vs. diluted share count and any anti-dilutive share overhang (`antidilutive_shares_b`).
- Live bond spreads (G-spread / Z-spread) or 5Y CDS for the Credit Spread Ladder.

### 3. Analyst Alignment Gate
Before finalizing the deck, confirm (or explicitly document):
- Verified balance-sheet & market anchors (`as_of` with timezone offset).
- Three-regime DCF operating assumptions (`lower`, `base`, `upper`) and KP (2014) two-factor rates.
- Three falsifiable signposts covering `earnings_margin_durability`, `demand_prepayment_durability`, and `capital_allocation_liquidity_guardrail`.

### 4. Run Dual-View Model & Generate Outputs
1. Copy `skills/corporate-credit-equity-analysis/study_config.template.json` to `projects/dynamic-corp-finance/<ticker>-credit-equity-<year>/<ticker>_config.json` and populate verified inputs.
2. Run View A structural MLE (`projects/dynamic-corp-finance/2005-ericsson-reneby-structural-mle/scripts/ericsson_reneby_2005.py`) with `sigma_bounds=(0.04, 3.0)` and record `v0_mle_b`, `sigma_v_mle`, and `hit_bound`.
3. Execute the declarative study runner:
```bash
python -m tools.corp_finance.report.run_study \
    --config projects/dynamic-corp-finance/<ticker>-credit-equity-<year>/<ticker>_config.json \
    --out-dir projects/dynamic-corp-finance/<ticker>-credit-equity-<year>/outputs \
    --forbid PreviousCompany
```

### 5. Enforce Hard Quality Gates
Do **not** present results as final unless:
- `Validation V1-V15: PASS (15/15)` (including `V13` `hit_bound == False`).
- `Exhibition HTML: PASS` (**all base checks + every `--forbid` check**: `node --check`, 8 pages, filled placeholder, zero external URLs, zero internal paths, runtime chart metadata populated, language toggle + Simplified Chinese chrome dictionary present, and forbidden carry-over terms absent). Auto-generated decks include an `i18n.zh` overlay so the `中文` / `EN` toggle can switch the exhibition offline.

### 6. Hygiene Rules
- Keep per-company case studies under `projects/dynamic-corp-finance/<ticker>-credit-equity-<year>/` (local/uncommitted unless explicitly requested).
- Never commit company-specific packets, HTML decks, secrets, or copyrighted PDFs into `tools/`.
- Keep `tools/okx/` untouched and never import it into corporate-finance workflows.
