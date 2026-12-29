"""AnalysisReportPayload v1.0 reporting & belief-space stack (U1-U16, V1-V15)."""

from .belief import (
    build_regime_anchors,
    build_scenario_strip,
    compute_belief_simplex,
    compute_breakeven_mixes,
    compute_dilution_adjusted_anchors,
    compute_implied_probability,
    map_mc_ev_to_equity_ps,
)
from .exhibition import (
    DEFAULT_TEMPLATE,
    ExhibitionError,
    apply_editorial_overrides,
    build_exhibition_html,
    build_historical_series,
    payload_to_exhibition_packet,
    serialize_exhibition_data,
    validate_exhibition_packet,
    verify_exhibition_html,
)
from .exhibition_i18n import attach_zh_i18n, build_zh_overlay, merge_i18n_overlay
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
from .run_study import run_study_from_config
from .solver import (
    StressScenarioSpec,
    compute_broad_obligations_stress,
    run_primitive_stress_matrix,
    solve_structural_at_V,
    solve_two_tier_subordination,
)

__all__ = [
    "DEFAULT_LENSES",
    "DEFAULT_TEMPLATE",
    "ExhibitionError",
    "StressScenarioSpec",
    "apply_editorial_overrides",
    "attach_zh_i18n",
    "build_analysis_report_payload",
    "build_zh_overlay",
    "build_exhibition_html",
    "build_historical_series",
    "build_limitations_block",
    "build_regime_anchors",
    "build_scenario_strip",
    "build_sensitivity_equity_grid",
    "build_signposts",
    "compute_belief_simplex",
    "compute_breakeven_mixes",
    "compute_broad_obligations_stress",
    "compute_dilution_adjusted_anchors",
    "compute_credit_ladder",
    "compute_implied_probability",
    "map_mc_ev_to_equity_ps",
    "merge_i18n_overlay",
    "payload_to_exhibition_packet",
    "render_report_markdown",
    "run_primitive_stress_matrix",
    "run_study_from_config",
    "serialize_exhibition_data",
    "solve_structural_at_V",
    "solve_two_tier_subordination",
    "validate_exhibition_packet",
    "validate_report_payload",
    "verify_exhibition_html",
]
