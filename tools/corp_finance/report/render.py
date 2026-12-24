"""Deterministic Markdown renderer for AnalysisReportPayload v1.0 (U16)."""

from __future__ import annotations

from typing import Any, Dict, List


def render_report_markdown(payload: Dict[str, Any]) -> str:
    """U16: Render Tier 1 (2.1-2.5) and Tier 2 (2.6-2.10) in exact Section 2 order."""
    md = payload["metadata"]
    prim = payload["primitive"]
    ex = payload["executive"]
    dd = payload["deep_dive"]
    au = payload["audit"]
    lp = ex["kpis"]["live_price"]
    ib = ex["kpis"]["implied_belief"]
    rg = ex["kpis"]["model_equity_range_ps"]
    cg = ex["kpis"]["credit_gap"]
    bs = ex["belief_space"]

    lines: List[str] = []
    lines.append(f"# {md['entity_name']} ({md['ticker']}) — Equity & Credit Analysis Report")
    lines.append("")
    lines.append("## TIER 1 — Executive Decision & Belief Layer")
    lines.append("")
    lines.append("### 2.1 Metadata & Freshness")
    lines.append(f"- **Entity:** {md['entity_name']} (`{md['ticker']}`, CIK `{md.get('cik')}`)")
    lines.append(f"- **As of:** `{md['as_of']}` (`{md.get('price_session', 'close')}`) | **Fiscal period:** {md['fiscal_period']}")
    if md.get("next_catalyst"):
        nc = md["next_catalyst"]
        lines.append(f"- **Next catalyst:** {nc['label']} (`{nc['date']}`, {nc['source']})")
    lines.append(f"- **Overall provenance grade:** `{md['overall_grade']}` | **Scope:** Research-only (not investment advice)")
    if md.get("staleness_warnings"):
        lines.append(f"- **Staleness warnings:** {', '.join(md['staleness_warnings'])}")
    lines.append("")

    lines.append("### 2.2 Market Puzzle & 4 Core KPIs")
    lines.append(ex["market_puzzle"])
    lines.append("")
    lines.append("| KPI | Value |")
    lines.append("| :--- | :--- |")
    ah_txt = f" (After-hours: \\${lp['after_hours_price_ps']:.2f})" if "after_hours_price_ps" in lp else ""
    lines.append(f"| K1 Live price & market cap | \\${lp['close_price_ps']:.2f}/sh{ah_txt}; \\${lp['market_cap_b']:.2f}B (basic shares {lp['shares_basic_b']:.3f}B) |")
    lines.append(f"| K2 Market-implied primitive belief ({prim['name']}) | {ib['p_implied_upper_pct_close']:.2f}% upper-regime probability at close |")
    lines.append(f"| K3 Model equity range (diluted) | \\${rg['lower']:.2f} / \\${rg['base']:.2f} / \\${rg['upper']:.2f} per share |")
    lines.append(f"| K4 Live vs. baseline credit spread | {cg['live_primary_spread_bps']:.1f} bps live vs. {cg['baseline_model_spread_bps']:.1f} bps model (gap {cg['gap_bps']:+.1f} bps) |")
    lines.append("")

    lines.append("### 2.3 Belief-Space Valuation & Implied Probability Layer")
    lines.append("| Anchor | Label | Equity (\\$/diluted sh) | Model Spread (bps) |")
    lines.append("| :--- | :--- | :---: | :---: |")
    for key in ("upper", "base", "lower"):
        a = bs["anchors"][key]
        lines.append(f"| `{key}` | {a['label']} | \\${a['equity_ps_diluted']:.2f} | {a['model_spread_bps']:.2f} |")
    lines.append("")
    lines.append(f"- **Simplex iso-line slope** ($dp_{{\\text{{upper}}}}/dp_{{\\text{{lower}}}}$): `{bs['simplex']['slope_dp_upper_dp_lower']:.5f}`")
    lines.append(f"- *{bs['simplex'].get('spread_grid_note', '')}*")
    lines.append("")

    for bm in bs["breakeven_mixes"]:
        lines.append(f"**Break-even belief mixes ({bm['price_label']}, \\${bm['price_ps']:.2f}):**")
        lines.append("| $p_{\\text{lower}}$ | $p_{\\text{upper}}^{\\text{BE}}$ | $p_{\\text{base}}^{\\text{BE}}$ |")
        lines.append("| :---: | :---: | :---: |")
        for r in bm["rows"]:
            lines.append(f"| {r['p_lower_pct']:.0f}% | {r['p_upper_pct']:.2f}% | {r['p_base_pct']:.2f}% |")
        lines.append("")

    lines.append("### 2.4 Credit Pricing Gap Decomposition")
    lines.append("| Label | Spread (bps) | Category | Source | As Of |")
    lines.append("| :--- | :---: | :--- | :--- | :--- |")
    for r in ex["credit_ladder"]["rows"]:
        lines.append(f"| {r['label']} | {r['spread_bps']:.2f} | `{r['category']}` | {r['source']} | {r['as_of']} |")
    lines.append("")

    lines.append("### 2.5 Falsifiable Belief-Shift Signposts")
    for sp in ex["signposts"]:
        lines.append(
            f"- **{sp['id']} ({sp['category']}):** {sp['metric']} on `{sp['observation_date']}` "
            f"(baseline {sp['baseline']['value']} {sp['baseline']['unit']}; "
            f"upper `{sp['upper_trigger']['operator']} {sp['upper_trigger']['value']}`, "
            f"lower `{sp['lower_trigger']['operator']} {sp['lower_trigger']['value']}`; source: {sp['source']})"
        )
    lines.append("")

    lines.append("## TIER 2 — Analytical Deep Dive")
    lines.append("")
    lines.append("### 2.6 Active Analytical Lenses")
    lines.append("| Lens | Mechanism | Citations |")
    lines.append("| :--- | :--- | :--- |")
    for ln in dd["lenses"]:
        lines.append(f"| {ln['lens']} | {ln['mechanism']} | {', '.join(ln['citations'])} |")
    lines.append("")

    lines.append("### 2.7 Explicit 5-Year Operating & Cash Flow Trajectories")
    for rkey in ("base", "upper"):
        tr = dd["trajectories"][rkey]
        lines.append(f"**{rkey.title()} regime** (EV \\${tr['ev_unlevered_b']:.2f}B, PV explicit \\${tr['pv_explicit_b']:.2f}B, PV TV \\${tr['pv_terminal_b']:.2f}B, TV share {tr['tv_pct_of_ev']:.1f}%):")
        lines.append("| Year | Rev (\\$B) | EBIT (\\$B) | NOPAT (\\$B) | CapEx (\\$B) | FCFF (\\$B) | PV FCFF (\\$B) |")
        lines.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for y in tr["years"]:
            lines.append(
                f"| {y['fiscal_label']} | {y['rev_b']:.2f} | {y['ebit_b']:.2f} | {y['nopat_b']:.2f} | "
                f"{y['capex_b']:.2f} | {y['fcff_b']:.2f} | {y['pv_fcff_b']:.2f} |"
            )
        lines.append("")

    lines.append("### 2.8 View A vs. View B Comparison & Terminal Sensitivity Grid")
    sc = dd["comparison"]["share_counts"]
    lines.append(f"*Share counts: basic = {sc['shares_basic_b']:.3f}B (market cap), diluted = {sc['shares_diluted_b']:.3f}B (DCF per share).*")
    lines.append("")

    lines.append("### 2.9 Re-Solved Stress Scenarios Matrix")
    lines.append("| Scenario | EV (\\$B) | $\\sigma_V$ | Debt (\\$B) | LT \\$/sh | LT Spread | CK Jump | Macro | Total (bps) | DH21 (bps) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for row in dd["stress_matrix"]:
        lines.append(
            f"| {row['scenario']} | {row['ev_b']:.2f} | {row['sigma_v']:.3f} | {row['debt_b']:.2f} | "
            f"\\${row['ps_lt_diluted']:.2f} | {row['lt_spread_bps']:.2f} | {row['ck_jump_bps']:.2f} | "
            f"{row['macro_bps']:.1f} | {row['total_model_spread_bps']:.2f} | {row['dh_spread_bps']:.2f} |"
        )
    lines.append("")

    lines.append("### 2.10 Standardized Theoretical Limitations")
    for lim in dd["limitations"]:
        lines.append(f"- **{lim['id']} — {lim['title']}:** {lim['firm_detail']} *({', '.join(lim['citations'])})*")
    lines.append("")
    lines.append(f"---")
    lines.append(f"*Validation status: `passed={au['validation']['passed']}` | `mle_hit_bound={au['view_a_mle'].get('hit_bound')}`*")
    return "\n".join(lines)
