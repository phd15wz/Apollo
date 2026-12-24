# Canonical Firm Profile Assembler (`tools/firm_profile`)

Local schema and assembler that merges outputs from:
1. `tools/edgar` (Grade A SEC XBRL financials & filings),
2. `tools/fred_credit` (Grade A Treasury curve, corporate OAS & macro regimes),
3. `tools/market_data` (Grade B daily equity prices, realized vol & MLE market-cap series), and
4. Per-company JSON footnote overrides (10-K debt tranche ladders, ring-fenced GPU SPV facilities, off-balance-sheet leases, RPO backlog, CDS/bond quotes)

into one provenance-tagged `FirmProfile` snapshot consumed by Apollo's DCF and structural credit valuation engines.

Enforces `docs/data-source-reliability.md` weakest-link reliability grading (`A` / `B` / `C`) and automatic staleness warnings. Zero external dependencies.

## Running Tests

```bash
python -m unittest discover -s tools/firm_profile/tests -v
```
