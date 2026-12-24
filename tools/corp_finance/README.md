# Corporate Finance Valuation & Reporting Engine (`tools/corp_finance`)

Promoted from `projects/dynamic-corp-finance/dcf-structural-bridge/` under Apollo's Rule of Two after reuse across Oracle (`ORCL`) and Micron (`MU`). Zero external dependencies (Python 3.11+ standard library only).

## Components

- `dcf_engine.py` — Auditable FCFF/FCFE + ROIC–$g$ value-driver DCF engine with Kogan & Papanikolaou (2014) two-factor discount rates ($r_{\text{AiP}}$ vs. $r_{\text{Growth}}$), exact `ROIC_inf == r_term` and constant-leverage invariants, 2D sensitivity grids, and Monte Carlo bands.
- `structural_bridge.py` — Anti-double-counting APV bridge reading `tools.firm_profile.FirmProfile`, matched-maturity FRED risk-free rates, credit-spread attribution, and stress scenarios.
- `report/` — `AnalysisReportPayload v1.0` stack (`U1`–`U16`, `V1`–`V15`; spec in `ANALYSIS_REPORT_TEMPLATE_V1.md`):
  - `solver.py` — Shared `solve_structural_at_V()` (aligned LT96 + CK09 + DH21), broad-obligations counterfactual, and primitive-shock stress matrix.
  - `belief.py` — 2-regime implied probability, 3-regime simplex & clipped iso-lines, break-even mixes, MC equity mapping, and ascending scenario strip.
  - `payload.py` — Credit spread ladder, sensitivity equity grid, signposts, L1–L5 limitations, full payload assembly, and `V1`–`V15` validation (including `V13` MLE bound-hit gating).
  - `render.py` — Deterministic Tier 1 + Tier 2 Markdown report renderer.

## Running Tests

```bash
python -m unittest discover -s tools/corp_finance/tests -v
```
