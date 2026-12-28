# Corporate Credit & Equity Analysis Workflow

End-to-end, reproducible multi-agent workflow for analyzing any publicly traded company's equity valuation and structural credit risk using Apollo's zero-dependency corporate finance toolkit (`tools/edgar`, `tools/market_data`, `tools/fred_credit`, `tools/firm_profile`, and `tools/corp_finance`).

## Architecture & Handoff Flow

```mermaid
flowchart LR
    A["1. Data Pull & Freshness Audit\n(edgar + market_data + fred_credit)"] --> B["2. Footnote & Debt Architecture\n(SPVs, maturity wall, leases, RPO, dilution)"]
    B --> C["3. Analyst Alignment Gate\n(Confirm 3 regimes + 3 signposts)"]
    C --> D["4. Dual-View Engine\n(View A ER05 MLE + View B KP14 DCF\n+ LT96/CK09/DH21/HM12)"]
    D --> E["5. Hard Quality Gates\n(V1-V15 + V13 bound + 6 base + forbid HTML checks)"]
    E --> F["6. Deliverables\n(firm_profile.json, payload.json,\nreport.md, exhibition.html)"]
```

## Stage-by-Stage Specification

### Stage 1 — Live Data Pull & Freshness Audit
- **SEC EDGAR (Grade A `official`):** Pull XBRL `companyfacts` via `tools/edgar` (`SEC_USER_AGENT` required). Run `extract_financials()` (both `annual` and `quarterly`, with automatic YTD-to-standalone differencing for Q2/Q3 cash flows) and `check_snapshot_alignment()`.
  - Verify that `DebtInstrumentCarryingAmount` / `total_debt_combined` is not overridden by stale `short_term_debt + long_term_debt`.
- **Equity Market Data (Grade B `secondary-confirmed`):** Pull 2-year daily bars via `tools/market_data` for latest close, 63d/252d realized volatility, and the 252-day equity market-cap series for View A MLE.
- **Macro Curve & Credit Spreads (Grade A `official`, Grade B fallback):** Pull Treasury curve (`DGS1`–`DGS30`) and ICE BofA IG/BBB/HY OAS via `tools/fred_credit`. If live FRED times out, `fallback_to_cache=True` reuses cached FRED with explicit staleness warnings, or `yahoo_fallback=True` pulls live `^FVX`/`^TNX`/`^TYX`/`^VIX` and automatically downgrades provenance to Grade `B`.
- **Provenance Rule:** Follow `docs/data-source-reliability.md` (weakest-link grade across all inputs; never label Grade B/C inputs as Grade A).

### Stage 2 — Footnote & Debt Architecture Verification
Before modeling, verify the following items from the latest Form 10-K / 10-Q footnotes and secondary bond quotes:
1. **Debt Maturity Ladder:** Principal repayments by year → compute exact weighted-average maturity `w_mat` and flag any 12–24 month maturity wall.
2. **Structural Subordination:** Separate ring-fenced / non-recourse SPV or secured facilities from parent senior unsecured notes (for optional Hackbarth & Mauer 2012 2-tier pricing via `solve_two_tier_subordination()`).
3. **Quasi-Debt Obligations:** Operating & finance lease liabilities, customer contract liabilities (deferred revenue / prepayments), and non-cancelable purchase commitments (for `compute_broad_obligations_stress()`).
4. **Share Count & Dilution Overhang:** Basic vs. diluted shares, plus any `AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount` excluded under GAAP net loss (for `compute_dilution_adjusted_anchors()`).
5. **Live Credit Benchmarks:** At least one observed secondary bond spread (G-spread / Z-spread) or 5Y CDS quote for the Credit Spread Ladder.

### Stage 3 — Analyst Alignment Gate (Mandatory)
Automation enforces clean math, provenance, and chart rendering, **not** economic judgment on operating trajectories. Before finalizing outputs, present to the analyst (or document explicitly in the study README):
- Verified balance-sheet & market anchors (`as_of`, debt, cash, leases, RPO, share count).
- Proposed 3-regime DCF assumptions (`lower`, `base`, `upper`: 5-year revenue growth, EBIT margins, CapEx intensity, `ROIC_inf`, `g_inf`, and KP 2014 two-factor discount rates).
- Proposed 3–4 falsifiable signposts covering all three canonical categories (`earnings_margin_durability`, `demand_prepayment_durability`, `capital_allocation_liquidity_guardrail`) with dated numeric triggers.

### Stage 4 — Dual-View Structural & DCF Execution
1. **View A — Market-Implied Structural MLE (`ericsson_reneby_2005.py`):**
   - Run `estimate_lt_ml()` with wide `sigma_bounds=(0.04, 3.0)` and `n_grid=24`.
   - Never silently accept a clipped boundary estimate (`hit_bound=True` automatically fails invariant `V13`).
2. **View B — KP (2014) Two-Factor DCF + Structural Credit Bridge:**
   - Run `python -m tools.corp_finance.report.run_study --config <ticker>_config.json --out-dir outputs/ --forbid <PrevTicker>` (or a custom runner importing `tools.corp_finance.report`).
   - Every stress scenario must re-solve endogenous default barriers, tax shields, bankruptcy costs, and credit spreads from primitives (`run_primitive_stress_matrix()`).
   - Include `solve_two_tier_subordination()` whenever secured/SPV debt sits structurally senior to parent unsecured bonds.
   - Include `compute_dilution_adjusted_anchors()` whenever anti-dilutive overhang exceeds 5% of basic shares.

### Stage 5 — Hard Quality Gates (Zero-Exception Ship Criteria)
An agent must **not** deliver final outputs until all gates pass:
1. **Payload Invariants (`V1`–`V15`):** `payload["audit"]["validation"]["passed"] == True` (`15/15`), including `V13` (`hit_bound == False`), `V10` (descending credit ladder), `V12` (spread identities), and `V14` (L1–L5 + 3 canonical signpost categories).
2. **Offline HTML Exhibition (`verify_exhibition_html()`):** **All 6 base checks + every `--forbid` check** passed (total checks = `6 + len(forbid)`):
   - `node --check` inline script syntax OK (when Node.js is installed)
   - All 8 pages present (`data-page="0"`..`"7"`)
   - Data placeholder injected
   - Zero internal paths (`/workspace`, `/home/box`)
   - Zero external URLs (`http://`, `https://`) — 100% offline
   - Forbidden carry-over company names absent (`--forbid`)
   - Runtime chart metadata & finite anchors verified (Page 2 `annual`/`quarterly`/`market` domains, ticks, legends; Page 1 `gm_pct`; Page 8 finite anchors).

### Stage 6 — Storage & Public-Repo Hygiene
- Keep per-company case studies local under `projects/dynamic-corp-finance/<ticker>-credit-equity-<year>/` (do **not** commit company-specific packets, decks, or licensed/proprietary data into `tools/`).
- Reusable code improvements belong in `tools/` under Apollo's Rule of Two, verified with `python -m unittest discover` across all `tools/` packages.

## Related Skill & Template
- Executable agent skill: `skills/corporate-credit-equity-analysis/SKILL.md`
- Config template: `skills/corporate-credit-equity-analysis/study_config.template.json`
- Payload schema spec: `tools/corp_finance/report/ANALYSIS_REPORT_TEMPLATE_V1.md`
- Exhibition schema spec: `tools/corp_finance/report/EXHIBITION_SCHEMA.md`
