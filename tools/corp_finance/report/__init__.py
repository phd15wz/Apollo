"""AnalysisReportPayload v1.0 reporting & belief-space stack (U1-U16, V1-V15)."""

from .belief import (
    build_regime_anchors,
    build_scenario_strip,
    compute_belief_simplex,
    compute_breakeven_mixes,
    compute_implied_probability,
    map_mc_ev_to_equity_ps,
)
from .payload import (
    DEFAULT_LENSES,
    build_analysis_report_payload,
    build_limitations_block,
    build_sensitivity_equity_grid,
    build_signposts,
    compute_credit_ladder,
    validate_report_payload,
)
from .render import render_report_markdown
from .solver import (
    StressScenarioSpec,
    compute_broad_obligations_stress,
    run_primitive_stress_matrix,
    solve_structural_at_V,
)

__all__ = [
    "DEFAULT_LENSES",
    "StressScenarioSpec",
    "build_analysis_report_payload",
    "build_limitations_block",
    "build_regime_anchors",
    "build_scenario_strip",
    "build_sensitivity_equity_grid",
    "build_signposts",
    "compute_belief_simplex",
    "compute_breakeven_mixes",
    "compute_broad_obligations_stress",
    "compute_credit_ladder",
    "compute_implied_probability",
    "map_mc_ev_to_equity_ps",
    "render_report_markdown",
    "run_primitive_stress_matrix",
    "solve_structural_at_V",
    "validate_report_payload",
]
