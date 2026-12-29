# Corporate Finance Valuation & Reporting Engine (`tools/corp_finance`)

Promoted from `projects/dynamic-corp-finance/dcf-structural-bridge/` under Apollo's Rule of Two after reuse across Oracle (`ORCL`) and Micron (`MU`). Zero external dependencies (Python 3.11+ standard library only).

## Components

- `dcf_engine.py` — Auditable FCFF/FCFE + ROIC–$g$ value-driver DCF engine with Kogan & Papanikolaou (2014) two-factor discount rates ($r_{\text{AiP}}$ vs. $r_{\text{Growth}}$), exact `ROIC_inf == r_term` and constant-leverage invariants, 2D sensitivity grids, and Monte Carlo bands.
- `structural_bridge.py` — Anti-double-counting APV bridge reading `tools.firm_profile.FirmProfile`, matched-maturity FRED risk-free rates, credit-spread attribution, and stress scenarios.
- `report/` — `AnalysisReportPayload v1.0` stack (`U1`–`U16`, `V1`–`V15`; spec in `ANALYSIS_REPORT_TEMPLATE_V1.md`):
  - `solver.py` — Shared `solve_structural_at_V()` (aligned LT96 + CK09 + DH21), `solve_two_tier_subordination()` (Hackbarth & Mauer 2012 senior-SPV vs. junior-unsecured APR waterfall), broad-obligations counterfactual, and primitive-shock stress matrix.
  - `belief.py` — 2-regime implied probability, 3-regime simplex & clipped iso-lines, break-even mixes, MC equity mapping, ascending scenario strip, and `compute_dilution_adjusted_anchors()` for state-contingent anti-dilutive overhangs.
  - `payload.py` — Credit spread ladder, sensitivity equity grid, signposts, L1–L5 limitations, full payload assembly, and `V1`–`V15` validation (including `V13` MLE bound-hit gating).
  - `render.py` — Deterministic Tier 1 + Tier 2 Markdown report renderer.
  - `exhibition.py` + `templates/exhibition_shell.html` (`EXHIBITION_SCHEMA.md`) — Standalone offline 8-page animated HTML exhibition builder & runtime verifier, `build_historical_series()` Page 2 aggregator (`edgar` + `market_data` + `fred_credit`), and `payload_to_exhibition_packet()` programmatic adapter from `AnalysisReportPayload v1.0`. The shell includes an offline English / Simplified Chinese toggle; auto-generated packets carry an `i18n.zh` overlay.
  - `run_study.py` — Declarative single-command runner (`python -m tools.corp_finance.report.run_study --config study.json --out-dir outputs/`).

## Building an Offline HTML Exhibition

```bash
python -m tools.corp_finance.report.exhibition \
    --input packet.json --output deck.html --verify --forbid PreviousCo
```

## Running Tests

```bash
python -m unittest discover -s tools/corp_finance/tests -v
```
