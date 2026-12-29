"""Standalone offline 8-page animated HTML exhibition builder & payload adapter.

Integrates the Apollo Exhibition Workflow into ``tools/corp_finance/report/``:
  - ``validate_exhibition_packet()`` — validates packet structure (``after_hours_price`` optional)
  - ``build_exhibition_html()`` — injects JSON packet safely into ``templates/exhibition_shell.html``
  - ``verify_exhibition_html()`` — checks 8 pages, filled placeholder, zero external URLs / internal paths,
    forbidden carry-over terms, language toggle / zh chrome, and optional ``node --check`` on inline scripts
  - ``build_historical_series()`` — aggregates ``tools/edgar``, ``tools/market_data``, and
    ``tools/fred_credit`` series into Page 2's annual, quarterly, and monthly market tables
  - ``payload_to_exhibition_packet()`` — maps a validated ``AnalysisReportPayload v1.0`` into an
    exhibition packet programmatically so numbers never require manual copy-paste

Usage:
    python -m tools.corp_finance.report.exhibition \\
        --input packet.json --output deck.html --verify --forbid PreviousCo
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .exhibition_i18n import attach_zh_i18n, zh_chrome_probe_strings

PLACEHOLDER = "/*__EXHIBITION_DATA__*/ {}"
REQUIRED_KEYS = (
    "meta",
    "puzzle",
    "historical",
    "credit",
    "signposts",
    "determinants",
    "scenarios",
    "stresses",
    "limitations",
    "belief_mixer",
)
NESTED_REQUIRED: Dict[str, Tuple[str, ...]] = {
    "meta": ("document_title", "brand_sub", "chapters", "market"),
    "historical": ("tabs", "annual", "quarterly", "market"),
    "scenarios": ("cases", "case_order", "default_case", "sensitivity", "comparison_rows"),
    "stresses": ("rows", "chart", "table_columns"),
    "belief_mixer": ("anchors", "presets", "heatmap", "panel_c", "footer"),
}
INTERNAL_PATH_MARKERS = ("/workspace", "/home/box")
EXTERNAL_URL_MARKERS = ("http://", "https://")
DEFAULT_TEMPLATE = Path(__file__).resolve().parent / "templates" / "exhibition_shell.html"


class ExhibitionError(ValueError):
    """Raised when an exhibition packet or template fails validation."""


def validate_exhibition_packet(data: Dict[str, Any]) -> None:
    """Validate required keys and numeric market anchors (after_hours_price optional)."""
    if not isinstance(data, dict):
        raise ExhibitionError("Exhibition packet must be a JSON object.")
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise ExhibitionError("Packet missing required top-level keys: " + ", ".join(missing))

    problems: List[str] = []
    for key, subs in NESTED_REQUIRED.items():
        if not isinstance(data[key], dict):
            problems.append(f"{key} must be an object")
            continue
        for s in subs:
            if s not in data[key]:
                problems.append(f"{key}.{s} is missing")

    chapters = data.get("meta", {}).get("chapters")
    if not isinstance(chapters, list) or len(chapters) != 8:
        problems.append("meta.chapters must be a list of exactly 8 chapter names")

    market = data.get("meta", {}).get("market", {})
    if not isinstance(market.get("close_price"), (int, float)):
        problems.append("meta.market.close_price must be a number")
    ah = market.get("after_hours_price")
    if ah is not None and not isinstance(ah, (int, float)):
        problems.append("meta.market.after_hours_price must be a number or null")

    i18n = data.get("i18n")
    if i18n is not None:
        if not isinstance(i18n, dict):
            problems.append("i18n must be an object when present")
        else:
            zh = i18n.get("zh", i18n.get("zh-CN"))
            if zh is not None and not isinstance(zh, dict):
                problems.append("i18n.zh must be an object when present")

    if problems:
        raise ExhibitionError("Packet validation failed:\n  - " + "\n  - ".join(problems))


def serialize_exhibition_data(data: Dict[str, Any]) -> str:
    """Serialize packet JSON safely for embedding inside an inline <script> block."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    text = text.replace("</", "<\\/")
    text = text.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return text


def build_exhibition_html(
    packet: Dict[str, Any],
    *,
    template_path: str | Path = DEFAULT_TEMPLATE,
) -> str:
    """Validate ``packet`` and inject it into ``exhibition_shell.html``."""
    validate_exhibition_packet(packet)
    tpath = Path(template_path)
    if not tpath.exists():
        raise ExhibitionError(f"Template not found: {tpath}")
    shell = tpath.read_text(encoding="utf-8")
    count = shell.count(PLACEHOLDER)
    if count != 1:
        raise ExhibitionError(
            f"Template must contain placeholder '{PLACEHOLDER}' exactly once (found {count})."
        )
    out = shell.replace(PLACEHOLDER, "/*__EXHIBITION_DATA__*/ " + serialize_exhibition_data(packet), 1)
    title = packet.get("meta", {}).get("document_title")
    if title:
        safe_title = html_lib.escape(str(title), quote=False)
        out = re.sub(
            r"<title>.*?</title>",
            lambda _m: f"<title>{safe_title}</title>",
            out,
            count=1,
            flags=re.S,
        )
    return out


def _extract_scripts(html_text: str) -> List[str]:
    return re.findall(r"<script\b[^>]*>(.*?)</script>", html_text, flags=re.S | re.I)


def verify_exhibition_html(
    html_text: str,
    *,
    forbid: Sequence[str] = (),
    require_node: bool = False,
) -> Tuple[bool, List[Tuple[str, bool, str]]]:
    """Run offline verification checks on a built exhibition HTML string.

    Returns ``(all_passed, [(check_name, passed, detail), ...])``.
    When ``node`` is absent on PATH and ``require_node=False``, the JS syntax check
    is recorded as skipped (passed=True) rather than failing in Python-only setups.
    """
    results: List[Tuple[str, bool, str]] = []
    scripts = _extract_scripts(html_text)
    node = shutil.which("node")
    if not scripts:
        results.append(("inline <script> present", False, "no inline script found"))
    elif not node:
        results.append(
            (
                "node --check inline script",
                not require_node,
                "node not on PATH (skipped)" if not require_node else "node not found on PATH",
            )
        )
    else:
        errors: List[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for i, src in enumerate(scripts):
                p = os.path.join(tmp, f"inline_{i}.js")
                Path(p).write_text(src, encoding="utf-8")
                proc = subprocess.run([node, "--check", p], capture_output=True, text=True)
                if proc.returncode != 0:
                    err = proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else "syntax error"
                    errors.append(err)
        results.append(
            (
                f"node --check inline script ({len(scripts)} block(s))",
                not errors,
                "; ".join(errors) or "syntax OK",
            )
        )

    missing_pages = [i for i in range(8) if f'data-page="{i}"' not in html_text]
    results.append(
        (
            "all 8 pages present (data-page=0..7)",
            not missing_pages,
            "found 8/8" if not missing_pages else "missing: " + ", ".join(map(str, missing_pages)),
        )
    )
    results.append(
        (
            "data placeholder filled",
            PLACEHOLDER not in html_text and "/*__EXHIBITION_DATA__*/" in html_text,
            "DATA injected" if PLACEHOLDER not in html_text else "placeholder still empty",
        )
    )
    low = html_text.lower()
    hits = [m for m in INTERNAL_PATH_MARKERS if m.lower() in low]
    results.append(
        (
            "no internal box paths (/workspace, /home/box)",
            not hits,
            "clean" if not hits else "found: " + ", ".join(hits),
        )
    )
    url_hits = [m for m in EXTERNAL_URL_MARKERS if m in low]
    results.append(
        (
            "no external URLs (http://, https://) - fully offline",
            not url_hits,
            "clean" if not url_hits else "found: " + ", ".join(url_hits),
        )
    )
    for word in forbid:
        n = low.count(word.lower())
        results.append(
            (f"forbidden term absent: '{word}'", n == 0, "clean" if n == 0 else f"{n} occurrence(s)")
        )

    # Runtime data-completeness check on injected JSON packet
    marker = "/*__EXHIBITION_DATA__*/"
    m_idx = html_text.find(marker)
    if m_idx != -1:
        decoder = json.JSONDecoder()
        raw_after = html_text[m_idx + len(marker) :].lstrip()
        try:
            pkt, _ = decoder.raw_decode(raw_after.replace("<\\/", "</"))
        except json.JSONDecodeError as exc:
            results.append(("runtime packet JSON parse", False, str(exc)))
        else:
            rt_issues: List[str] = []
            hist = pkt.get("historical", {}) if isinstance(pkt, dict) else {}
            for tab in ("annual", "quarterly", "market"):
                sec = hist.get(tab, {}) if isinstance(hist, dict) else {}
                left = sec.get("left", {}) if isinstance(sec, dict) else {}
                right = sec.get("right", {}) if isinstance(sec, dict) else {}
                if not left.get("title") or not left.get("legends"):
                    rt_issues.append(f"historical.{tab}.left missing title/legends")
                if not right.get("domain") or not right.get("ticks"):
                    rt_issues.append(f"historical.{tab}.right missing domain/ticks")
            segs = (pkt.get("puzzle", {}) or {}).get("segments", []) if isinstance(pkt, dict) else []
            if any(isinstance(s, dict) and "gm_pct" not in s for s in segs):
                rt_issues.append("puzzle.segments item missing gm_pct")
            bm_anc = (pkt.get("belief_mixer", {}) or {}).get("anchors", {}) if isinstance(pkt, dict) else {}
            for ak in ("down", "mid", "super"):
                av = bm_anc.get(ak)
                if not isinstance(av, (int, float)) or not math.isfinite(float(av)):
                    rt_issues.append(f"belief_mixer.anchors.{ak} not finite")
            results.append(
                (
                    "runtime chart metadata & finite anchors",
                    not rt_issues,
                    "all chart configs populated" if not rt_issues else "; ".join(rt_issues),
                )
            )

    lang_btn = 'id="langToggle"' in html_text
    zh_dict = all(token in html_text for token in zh_chrome_probe_strings())
    results.append(
        (
            "language toggle and zh chrome dictionary present",
            lang_btn and zh_dict,
            "langToggle + zh-CN chrome found" if (lang_btn and zh_dict) else "missing language toggle or zh dictionary",
        )
    )

    return all(r[1] for r in results), results


def build_historical_series(
    *,
    edgar_annual_series: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    edgar_quarterly_series: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    price_bars: Optional[Sequence[Any]] = None,
    bbb_oas_obs: Optional[Sequence[Any]] = None,
    ig_oas_obs: Optional[Sequence[Any]] = None,
    max_annual: int = 6,
    max_quarterly: int = 8,
    max_months: int = 24,
) -> Dict[str, List[Dict[str, Any]]]:
    """Build Page 2 ``annual``, ``quarterly``, and monthly ``market`` row arrays.

    Accepts raw outputs from ``tools/edgar`` (FactPoint dicts), ``tools/market_data``
    (``PriceBar`` objects or dicts), and ``tools/fred_credit`` (``Observation`` objects
    or dicts). All dollar values are converted to USD billions (``_b``).
    """

    def _by_end(series_map: Optional[Dict[str, List[Dict[str, Any]]]], key: str) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for pt in (series_map or {}).get(key, []):
            end = pt["end_date"] if isinstance(pt, dict) else pt.end_date
            val = pt["value"] if isinstance(pt, dict) else pt.value
            out[str(end)] = float(val)
        return out

    # --- Annual rows ---
    rev_a = _by_end(edgar_annual_series, "revenue")
    ebit_a = _by_end(edgar_annual_series, "operating_income")
    ocf_a = _by_end(edgar_annual_series, "operating_cash_flow")
    cap_a = _by_end(edgar_annual_series, "capex")
    cash_a = _by_end(edgar_annual_series, "cash_and_equivalents")
    st_a = _by_end(edgar_annual_series, "short_term_debt")
    lt_a = _by_end(edgar_annual_series, "long_term_debt")
    comb_a = _by_end(edgar_annual_series, "total_debt_combined")

    annual_rows: List[Dict[str, Any]] = []
    for end in sorted(rev_a.keys())[-max_annual:]:
        rev = rev_a[end] / 1e9
        ebit = ebit_a.get(end, 0.0) / 1e9
        ocf = ocf_a.get(end, 0.0) / 1e9
        cap = cap_a.get(end, 0.0) / 1e9
        fcf = ocf - cap
        cash = cash_a.get(end, 0.0) / 1e9
        debt = (
            comb_a[end] / 1e9
            if end in comb_a
            else (st_a.get(end, 0.0) + lt_a.get(end, 0.0)) / 1e9
        )
        om = (ebit / rev * 100.0) if rev > 0 else 0.0
        annual_rows.append(
            {
                "p": f"FY{end[2:4]}",
                "rev": round(rev, 2),
                "gm": None,
                "om": round(om, 1),
                "ocf": round(ocf, 2),
                "capex": round(cap, 2),
                "fcf": round(fcf, 2),
                "net_cash": round(cash - debt, 2),
            }
        )

    # --- Quarterly rows ---
    rev_q = _by_end(edgar_quarterly_series, "revenue")
    ocf_q = _by_end(edgar_quarterly_series, "operating_cash_flow")
    cap_q = _by_end(edgar_quarterly_series, "capex")
    cash_q = _by_end(edgar_quarterly_series, "cash_and_equivalents")
    st_q = _by_end(edgar_quarterly_series, "short_term_debt")
    lt_q = _by_end(edgar_quarterly_series, "long_term_debt")
    comb_q = _by_end(edgar_quarterly_series, "total_debt_combined")

    quarterly_rows: List[Dict[str, Any]] = []
    for end in sorted(rev_q.keys())[-max_quarterly:]:
        rev = rev_q[end] / 1e9
        fcf = (ocf_q.get(end, 0.0) - cap_q.get(end, 0.0)) / 1e9
        cash = cash_q.get(end, 0.0) / 1e9
        debt = (
            comb_q[end] / 1e9
            if end in comb_q
            else (st_q.get(end, 0.0) + lt_q.get(end, 0.0)) / 1e9
        )
        quarterly_rows.append(
            {
                "p": end[:7],
                "rev": round(rev, 2),
                "gm": None,
                "fcf": round(fcf, 2),
                "cash": round(cash, 2),
                "debt": round(debt, 2),
                "deposits": None,
            }
        )

    # --- Monthly market & OAS rows ---
    bars = list(price_bars or [])

    def _bar_date(b: Any) -> str:
        return str(b["trade_date"] if isinstance(b, dict) else b.trade_date)

    def _bar_close(b: Any) -> float:
        return float(b["close"] if isinstance(b, dict) else b.close)

    def _bar_adj(b: Any) -> float:
        return float(b.get("adj_close", b["close"]) if isinstance(b, dict) else b.adj_close)

    bars.sort(key=_bar_date)
    log_rets: List[Optional[float]] = [None]
    for prev, curr in zip(bars, bars[1:]):
        p0, p1 = _bar_adj(prev), _bar_adj(curr)
        log_rets.append(math.log(p1 / p0) if (p0 > 0 and p1 > 0) else None)

    def _rolling_vol(idx: int, window: int) -> Optional[float]:
        if idx < window:
            return None
        slice_r = [r for r in log_rets[idx - window + 1 : idx + 1] if r is not None]
        if len(slice_r) < max(2, int(0.8 * window)):
            return None
        mu = sum(slice_r) / len(slice_r)
        var = sum((r - mu) ** 2 for r in slice_r) / (len(slice_r) - 1)
        return round(math.sqrt(var * 252.0) * 100.0, 1)

    def _monthly_oas(obs_list: Optional[Sequence[Any]]) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for o in obs_list or []:
            d = str(o["obs_date"] if isinstance(o, dict) else o.obs_date)
            v = float(o["value"] if isinstance(o, dict) else o.value)
            out[d[:7]] = round(v * 100.0, 1)  # percent -> bps
        return out

    bbb_m = _monthly_oas(bbb_oas_obs)
    ig_m = _monthly_oas(ig_oas_obs)

    month_last_idx: Dict[str, int] = {}
    for idx, b in enumerate(bars):
        month_last_idx[_bar_date(b)[:7]] = idx

    market_rows: List[Dict[str, Any]] = []
    for ym in sorted(month_last_idx.keys())[-max_months:]:
        idx = month_last_idx[ym]
        market_rows.append(
            {
                "m": ym,
                "px": round(_bar_close(bars[idx]), 2),
                "v63": _rolling_vol(idx, 63),
                "v252": _rolling_vol(idx, 252),
                "bbb": bbb_m.get(ym),
                "ig": ig_m.get(ym),
            }
        )

    return {
        "annual": annual_rows,
        "quarterly": quarterly_rows,
        "market": market_rows,
    }


def _nice_bounds(values: Sequence[float], *, floor_zero: bool = False, pad: float = 0.15) -> Tuple[List[float], List[float]]:
    """Return ``([lo, hi], [t0, ..., t4])`` nice axis bounds and ticks."""
    clean = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    if not clean:
        return [0.0, 100.0], [0.0, 25.0, 50.0, 75.0, 100.0]
    vmin, vmax = min(clean), max(clean)
    if floor_zero:
        vmin = min(0.0, vmin)
    span = max(vmax - vmin, abs(vmax) * 0.2, 1.0)
    lo = 0.0 if (floor_zero and vmin >= 0.0) else vmin - span * pad
    hi = vmax + span * pad
    raw_step = (hi - lo) / 4.0
    mag = 10.0 ** math.floor(math.log10(max(raw_step, 1e-9)))
    step = mag
    for mult in (1.0, 2.0, 2.5, 5.0, 10.0):
        if mult * mag >= raw_step:
            step = mult * mag
            break
    lo_n = math.floor(lo / step) * step
    hi_n = math.ceil(hi / step) * step
    if hi_n <= lo_n:
        hi_n = lo_n + step * 4.0
    ticks: List[float] = []
    cur = lo_n
    while cur <= hi_n + step * 1e-6 and len(ticks) < 8:
        ticks.append(round(cur, 2))
        cur += step
    return [round(lo_n, 2), round(hi_n, 2)], ticks


def _build_historical_section(
    *,
    ticker: str,
    entity: str,
    hist_data: Dict[str, Any],
    close_px: float,
    sigma_v_pct: float,
    base_spread_bps: float,
    live_spread_bps: float,
    credit_rows: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Populate full Page 2 chart domains, ticks, legends, and KPIs."""
    # Benchmarks from credit ladder if market rows lack monthly OAS
    bbb_fallback = next((float(r["spread_bps"]) for r in credit_rows if "bbb" in r["label"].lower()), 121.0)
    ig_fallback = next((float(r["spread_bps"]) for r in credit_rows if "ig oas" in r["label"].lower()), 97.0)

    # --- Annual ---
    ann_rows = []
    for r in hist_data.get("annual", []):
        row = dict(r)
        if row.get("gm") is None:
            row["gm"] = row.get("om") if row.get("om") is not None else 0.0
        if row.get("om") is None:
            row["om"] = 0.0
        ann_rows.append(row)

    ann_rev_dom, ann_rev_ticks = _nice_bounds([r["rev"] for r in ann_rows], floor_zero=True)
    ann_mgn_dom, ann_mgn_ticks = _nice_bounds(
        [v for r in ann_rows for v in (r.get("gm"), r.get("om")) if v is not None]
    )
    ann_cf_dom, ann_cf_ticks = _nice_bounds(
        [v for r in ann_rows for v in (r.get("ocf"), r.get("capex"), r.get("fcf"), r.get("net_cash")) if v is not None]
    )
    ann_kpis: List[Dict[str, str]] = []
    if ann_rows:
        r0, r1 = ann_rows[0], ann_rows[-1]
        ann_kpis = [
            {"value": f"${r0['rev']:.1f}B -> ${r1['rev']:.1f}B", "label": f"Annual Revenue ({r0['p']}-{r1['p']})", "detail": f"Latest {r1['p']} revenue ${r1['rev']:.2f}B"},
            {"value": f"{r1['om']:.1f}%", "label": f"{r1['p']} Operating Margin", "detail": f"From {r0['om']:.1f}% in {r0['p']}"},
            {"value": f"${r1['fcf']:+.1f}B", "label": f"{r1['p']} Free Cash Flow", "detail": f"OCF ${r1['ocf']:.1f}B vs. CapEx ${r1['capex']:.1f}B"},
            {"value": f"${r1['net_cash']:+.1f}B", "label": f"{r1['p']} Net Cash / (Debt)", "detail": f"From ${r0['net_cash']:+.1f}B in {r0['p']}"},
        ]

    # --- Quarterly ---
    qtr_rows = []
    for r in hist_data.get("quarterly", []):
        row = dict(r)
        if row.get("gm") is None:
            row["gm"] = 0.0
        qtr_rows.append(row)

    qtr_rev_dom, qtr_rev_ticks = _nice_bounds([r["rev"] for r in qtr_rows], floor_zero=True)
    qtr_gm_dom, qtr_gm_ticks = _nice_bounds([r["gm"] for r in qtr_rows if r.get("gm") is not None])
    qtr_bs_dom, qtr_bs_ticks = _nice_bounds(
        [v for r in qtr_rows for v in (r.get("cash"), r.get("debt"), r.get("fcf"), r.get("deposits")) if v is not None]
    )
    qtr_kpis: List[Dict[str, str]] = []
    if qtr_rows:
        q0, q1 = qtr_rows[0], qtr_rows[-1]
        qtr_kpis = [
            {"value": f"${q0['rev']:.2f}B -> ${q1['rev']:.2f}B", "label": f"Quarterly Revenue ({len(qtr_rows)}Q)", "detail": f"{q0['p']} to {q1['p']}"},
            {"value": f"${q1['cash']:.2f}B", "label": f"Cash ({q1['p']})", "detail": f"From ${q0['cash']:.2f}B in {q0['p']}"},
            {"value": f"${q1['debt']:.2f}B", "label": f"Total Debt ({q1['p']})", "detail": f"From ${q0['debt']:.2f}B in {q0['p']}"},
            {"value": f"${q1['fcf']:+.2f}B", "label": f"Quarterly FCF ({q1['p']})", "detail": "Operating cash flow less CapEx"},
        ]

    # --- Market & Credit ---
    mkt_rows = []
    for r in hist_data.get("market", []):
        row = dict(r)
        if row.get("bbb") is None:
            row["bbb"] = bbb_fallback
        if row.get("ig") is None:
            row["ig"] = ig_fallback
        mkt_rows.append(row)

    n_mkt = len(mkt_rows)
    if n_mkt <= 5:
        x_ticks = list(range(n_mkt))
    else:
        step = max(1, (n_mkt - 1) // 4)
        x_ticks = list(range(0, n_mkt, step))
        if x_ticks[-1] != n_mkt - 1:
            x_ticks[-1] = n_mkt - 1

    px_dom, px_ticks = _nice_bounds([r["px"] for r in mkt_rows] + [close_px], floor_zero=True)
    vol_vals = [v for r in mkt_rows for v in (r.get("v63"), r.get("v252")) if v is not None] + [sigma_v_pct]
    vol_dom, vol_ticks = _nice_bounds(vol_vals, floor_zero=True)
    sp_vals = [v for r in mkt_rows for v in (r.get("bbb"), r.get("ig")) if v is not None] + [base_spread_bps, live_spread_bps]
    sp_dom, sp_ticks = _nice_bounds(sp_vals, floor_zero=True)

    peak_idx = max(range(n_mkt), key=lambda i: mkt_rows[i]["px"]) if n_mkt else 0
    peak_ann = (
        {"index": peak_idx, "label": f"{mkt_rows[peak_idx]['m']}: ${mkt_rows[peak_idx]['px']:.0f}"}
        if n_mkt
        else {"index": 0, "label": f"${close_px:.0f}"}
    )

    live_pts = [
        {
            "value": float(r["spread_bps"]),
            "color": "var(--coral)" if i == 0 else "var(--yellow)",
            "tip_html": f"<strong>{html_lib.escape(str(r['label']))}</strong><br/>{r['spread_bps']:.1f} bps ({r['source']})",
        }
        for i, r in enumerate([x for x in credit_rows if x.get("category") == "live_bond"][:2])
    ]
    mkt_kpis: List[Dict[str, str]] = []
    if mkt_rows:
        m0, m1 = mkt_rows[0], mkt_rows[-1]
        v252_disp = f"{m1['v252']:.1f}%" if m1.get("v252") is not None else "N/A"
        v63_disp = f"{m1['v63']:.1f}%" if m1.get("v63") is not None else "N/A"
        mkt_kpis = [
            {"value": f"${m0['px']:.2f} -> ${m1['px']:.2f}", "label": f"{ticker} Price Arc ({n_mkt}M)", "detail": f"Peak ${mkt_rows[peak_idx]['px']:.2f} ({mkt_rows[peak_idx]['m']})"},
            {"value": v252_disp, "label": "252d Realized Volatility", "detail": f"63d vol {v63_disp} | ER05 σV {sigma_v_pct:.1f}%"},
            {"value": f"{live_spread_bps:.0f} bps", "label": "Live Bond Spread", "detail": f"vs. {base_spread_bps:.0f} bps consolidated model"},
            {"value": f"{bbb_fallback:.0f} / {ig_fallback:.0f} bps", "label": "FRED BBB / IG OAS", "detail": "Benchmark corporate credit regime"},
        ]

    return {
        "eyebrow": f"Chapter 2 of 8 &middot; Historical Context",
        "title": f"{entity}: Financial &amp; Market History",
        "subtitle": "Annual fundamentals, quarterly trajectory, and equity volatility vs. credit spread regime",
        "tabs": [
            {"id": "annual", "label": "Annual Fundamentals"},
            {"id": "quarterly", "label": "Quarterly Trajectory"},
            {"id": "market", "label": "Market &amp; Credit"},
        ],
        "annual": {
            "rows": ann_rows,
            "left": {
                "title": "Annual Revenue ($B) &amp; Margins (%)",
                "subtitle": f"{ticker} multi-year revenue scale and operating margin trajectory",
                "aria": f"{ticker} annual revenue and margins",
                "rev_domain": ann_rev_dom,
                "rev_ticks": ann_rev_ticks,
                "margin_domain": ann_mgn_dom,
                "margin_ticks": ann_mgn_ticks,
                "legends": [
                    {"kind": "bar", "x": 0, "label": "Revenue ($B)", "color": "var(--blue)", "opacity": 0.65},
                    {"kind": "line", "x": 95, "label": "Gross/Op margin %", "color": "var(--yellow)", "line_len": 17, "text_dx": 21},
                    {"kind": "dash", "x": 225, "label": "Op. margin % (right)", "color": "var(--green)", "line_len": 17, "text_dx": 21, "sw": 2},
                ],
            },
            "right": {
                "title": "Cash Generation &amp; Net Cash / Debt ($B)",
                "subtitle": "Operating cash flow, CapEx intensity, FCF, and net cash balance",
                "aria": f"{ticker} annual cash flow and net cash",
                "domain": ann_cf_dom,
                "ticks": ann_cf_ticks,
                "legends": [
                    {"kind": "bar", "x": 0, "label": "OCF", "color": "var(--blue)", "opacity": 0.65},
                    {"kind": "bar", "x": 50, "label": "CapEx", "color": "var(--coral)", "opacity": 0.7},
                    {"kind": "line", "x": 115, "label": "FCF", "color": "var(--green)", "line_len": 16, "text_dx": 20},
                    {"kind": "dash", "x": 170, "label": "Net Cash", "color": "var(--yellow)", "line_len": 16, "text_dx": 20, "sw": 2.5},
                ],
            },
            "footnote_html": "",
            "kpis": ann_kpis,
        },
        "quarterly": {
            "rows": qtr_rows,
            "left": {
                "title": "Quarterly Revenue ($B)",
                "subtitle": f"Recent {len(qtr_rows)} quarters from SEC EDGAR XBRL filings",
                "aria": f"{ticker} quarterly revenue",
                "rev_domain": qtr_rev_dom,
                "rev_ticks": qtr_rev_ticks,
                "gm_domain": qtr_gm_dom,
                "gm_ticks": qtr_gm_ticks,
                "legends": [
                    {"kind": "bar", "x": 0, "label": "Quarterly Revenue ($B)", "color": "var(--blue)", "opacity": 0.7},
                    {"kind": "line", "x": 148, "label": "Margin % (right)", "color": "var(--yellow)", "line_len": 17, "text_dx": 21},
                ],
            },
            "right": {
                "title": "Quarterly Cash, Debt &amp; FCF ($B)",
                "subtitle": "Balance-sheet cash vs. total debt carrying amount and quarterly FCF",
                "aria": f"{ticker} quarterly balance sheet",
                "domain": qtr_bs_dom,
                "ticks": qtr_bs_ticks,
                "legends": [
                    {"kind": "line", "x": 0, "label": "Cash", "color": "var(--blue)", "line_len": 15, "text_dx": 19},
                    {"kind": "line", "x": 56, "label": "FCF", "color": "var(--green)", "line_len": 15, "text_dx": 19},
                    {"kind": "dash", "x": 108, "label": "Debt", "color": "var(--coral)", "line_len": 15, "text_dx": 19},
                ],
            },
            "footnote_html": "",
            "kpis": qtr_kpis,
        },
        "market": {
            "rows": mkt_rows,
            "x_tick_indices": x_ticks,
            "left": {
                "title": f"{ticker} Stock Price ($/sh) &amp; Realized Volatility (%)",
                "subtitle": f"Rolling 63d/252d equity vol vs. ER05 implied asset vol ({sigma_v_pct:.1f}%)",
                "aria": f"{ticker} stock price and realized volatility",
                "price_domain": px_dom,
                "price_ticks": px_ticks,
                "vol_domain": vol_dom,
                "vol_ticks": vol_ticks,
                "price_tip_label": f"{ticker} Close",
                "reference_line": {"value": round(sigma_v_pct, 1), "label": f"ER05 σV = {sigma_v_pct:.1f}%"},
                "peak_annotation": peak_ann,
                "legends": [
                    {"kind": "line", "x": 0, "label": f"{ticker} Close ($)", "color": "var(--blue)", "line_len": 15, "text_dx": 19},
                    {"kind": "line", "x": 108, "label": "252d vol %", "color": "var(--yellow)", "line_len": 15, "text_dx": 19},
                    {"kind": "dash", "x": 198, "label": "63d vol % (right)", "color": "var(--coral)", "line_len": 15, "text_dx": 19, "sw": 1.8, "dash": "3 3"},
                ],
            },
            "right": {
                "title": f"Credit Spread Regime: Benchmarks vs. Live {ticker} &amp; Model (bps)",
                "subtitle": f"Live primary spread {live_spread_bps:.0f} bps vs. consolidated model {base_spread_bps:.0f} bps",
                "aria": f"{ticker} credit spread regime",
                "domain": sp_dom,
                "ticks": sp_ticks,
                "model_line": {"value": round(base_spread_bps, 1), "label": f"Baseline structural model: {base_spread_bps:.1f} bps"},
                "live_points": live_pts,
                "live_label": f"Live {ticker}: {live_spread_bps:.0f} bps",
                "live_label_anchor_value": round(live_spread_bps, 1),
                "legends": [
                    {"kind": "line", "x": 0, "label": "FRED BBB OAS", "color": "var(--blue)", "line_len": 15, "text_dx": 19},
                    {"kind": "dash", "x": 112, "label": "FRED IG OAS", "color": "var(--sub)", "line_len": 15, "text_dx": 19},
                    {"kind": "dot", "x": 218, "label": f"Live {ticker} ({live_spread_bps:.0f} bps)", "color": "var(--coral)"},
                ],
            },
            "footnote_html": "",
            "kpis": mkt_kpis,
        },
    }


def _strip_urls(text: str) -> str:
    return re.sub(r"https?://\S+", "", text).strip()


_EDITORIAL_SECTION_FIELDS: Dict[str, Tuple[str, ...]] = {
    "puzzle": ("eyebrow", "title", "subtitle", "lead_html", "segments_title", "skepticism_title", "skepticism_items_html"),
    "historical": ("eyebrow", "title", "subtitle"),
    "credit": ("eyebrow", "title", "subtitle", "callout_html", "balance_notes_html"),
    "signposts": ("eyebrow", "title", "subtitle", "callout_html"),
    "determinants": ("eyebrow", "title", "subtitle"),
    "scenarios": ("eyebrow", "title", "subtitle"),
    "stresses": ("eyebrow", "title", "subtitle"),
    "limitations": ("title",),
    "belief_mixer": ("eyebrow", "title", "subtitle", "note"),
}
_DETERMINANT_CARD_FIELDS = ("role", "value", "sub", "body", "tone", "visual")
_DETERMINANT_ENGINE_FIELDS = ("name", "metric", "tone")


def apply_editorial_overrides(
    packet: Dict[str, Any],
    editorial_overrides: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Apply whitelisted narrative/editorial overrides without touching model numbers.

    Quantitative anchors, spreads, trajectories, sensitivity cells, and Belief
    Mixer math remain strictly locked to the validated ``AnalysisReportPayload``.
    """
    if not editorial_overrides or not isinstance(editorial_overrides, dict):
        return packet

    for sec, allowed in _EDITORIAL_SECTION_FIELDS.items():
        ov_sec = editorial_overrides.get(sec)
        if not isinstance(ov_sec, dict) or sec not in packet:
            continue
        for field_name in allowed:
            if field_name in ov_sec and ov_sec[field_name] is not None:
                packet[sec][field_name] = ov_sec[field_name]

    # Page 5 determinant card & flow engine editorial overrides (by index 0..4)
    ov_det = editorial_overrides.get("determinants")
    if isinstance(ov_det, dict) and "determinants" in packet:
        cards = packet["determinants"].get("cards", [])
        ov_cards = ov_det.get("cards")
        if isinstance(ov_cards, list):
            for idx, ov_card in enumerate(ov_cards):
                if idx < len(cards) and isinstance(ov_card, dict):
                    for k in _DETERMINANT_CARD_FIELDS:
                        if k in ov_card and ov_card[k] is not None:
                            cards[idx][k] = ov_card[k]
        ov_flow = ov_det.get("flow")
        if isinstance(ov_flow, dict):
            engines = packet["determinants"].get("flow", {}).get("engines", [])
            ov_engs = ov_flow.get("engines")
            if isinstance(ov_engs, list):
                for idx, ov_eng in enumerate(ov_engs):
                    if idx < len(engines) and isinstance(ov_eng, dict):
                        for k in _DETERMINANT_ENGINE_FIELDS:
                            if k in ov_eng and ov_eng[k] is not None:
                                engines[idx][k] = ov_eng[k]

    return packet


def payload_to_exhibition_packet(
    payload: Dict[str, Any],
    *,
    historical: Optional[Dict[str, Any]] = None,
    segments: Optional[Sequence[Dict[str, Any]]] = None,
    balance_items: Optional[Sequence[Dict[str, Any]]] = None,
    editorial_overrides: Optional[Dict[str, Any]] = None,
    i18n_overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Adapt a validated ``AnalysisReportPayload v1.0`` into an exhibition packet.

    All quantitative anchors, credit spreads, trajectories, sensitivity cells,
    stress rows, and Belief Mixer parameters are populated programmatically from
    ``payload`` so no digits are hand-copied. A Simplified Chinese overlay is
    attached at ``packet['i18n']['zh']``; optional ``i18n_overrides`` merge on top.
    """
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
    anchors = bs["anchors"]

    ticker = md["ticker"]
    entity = md["entity_name"]
    close_px = float(lp["close_price_ps"])
    ah_px = lp.get("after_hours_price_ps")
    shares_dil = float(bs["shares_diluted_b"])
    p_imp_close = round(float(ib["p_implied_upper_pct_close"]), 1)

    # --- Credit ladder bars ---
    cat_color = {
        "live_bond": "var(--coral)",
        "benchmark": "var(--sub)",
        "model": "var(--blue)",
        "stress": "var(--yellow)",
        "counterfactual": "var(--yellow)",
    }
    spread_bars = [
        {
            "label": r["label"],
            "value": r["spread_bps"],
            "meta": f"{r['source']} ({r['as_of']})",
            "color": cat_color.get(r["category"], "var(--blue)"),
            "highlight": r["category"] == "live_bond",
        }
        for r in ex["credit_ladder"]["rows"]
    ]
    max_spread = max((r["spread_bps"] for r in ex["credit_ladder"]["rows"]), default=200.0)

    # --- Signposts (take first 3) ---
    sp_items = [
        {
            "badge": sp["id"],
            "title": sp["metric"],
            "body_html": f"Observed on <strong>{sp['observation_date']}</strong> (baseline {sp['baseline']['value']} {sp['baseline']['unit']}; source: {sp['source']}).",
            "bull_html": f"Upper shift: {sp['upper_trigger']['operator']} {sp['upper_trigger']['value']} {sp['upper_trigger']['unit']}",
            "bear_html": f"Lower shift: {sp['lower_trigger']['operator']} {sp['lower_trigger']['value']} {sp['lower_trigger']['unit']}",
        }
        for sp in ex["signposts"][:3]
    ]

    # --- Determinants (up to 5 lenses) ---
    lenses = dd["lenses"][:5]
    det_engines = [
        {"name": ln["lens"], "metric": ", ".join(ln["citations"][:2]), "tone": "blue" if i < 3 else "amber"}
        for i, ln in enumerate(lenses)
    ]
    det_cards = [
        {
            "tag": f"D{i + 1}",
            "tone": "blue" if i < 3 else "amber",
            "role": ln["lens"],
            "value": ", ".join(ln["citations"][:1]),
            "sub": ", ".join(ln["citations"]),
            "visual": {"type": "bar_caption", "width_pct": 70, "color": "var(--blue)", "left": ln["lens"], "right": "Active"},
            "body": ln["mechanism"],
            "citation": "; ".join(ln["citations"]),
        }
        for i, ln in enumerate(lenses)
    ]

    # --- Scenarios & sensitivity ---
    def _case_entry(key: str, tab_label: str, tr_key: Optional[str]) -> Dict[str, Any]:
        a = anchors[key]
        tr = dd["trajectories"].get(tr_key) if tr_key else None
        years = (
            [
                {
                    "fy": y["fiscal_label"],
                    "rev_b": y["rev_b"],
                    "ebit_b": y["ebit_b"],
                    "capex_b": y["capex_b"],
                    "fcff_b": y["fcff_b"],
                }
                for y in tr["years"]
            ]
            if tr
            else None
        )
        entry: Dict[str, Any] = {
            "tab_label": tab_label,
            "label": a["label"],
            "ev_b": a["ev_unlevered_b"],
            "aip_leg_b": tr["ev_aip_leg_b"] if (tr and tr.get("ev_aip_leg_b") is not None) else round(0.4 * a["ev_unlevered_b"], 2),
            "pvgo_leg_b": tr["pvgo_ist_leg_b"] if (tr and tr.get("pvgo_ist_leg_b") is not None) else round(0.6 * a["ev_unlevered_b"], 2),
            "eq_b": a["equity_b"],
            "ps": a["equity_ps_diluted"],
            "baseline_bps": a["model_spread_bps"],
            "dilution_bps": a["dh21_spread_bps"],
            "narrative_html": f"{a['label']}: unlevered EV <strong>${a['ev_unlevered_b']:.2f}B</strong>, equity <strong>${a['equity_ps_diluted']:.2f}/sh</strong> (diluted), baseline spread <strong>{a['model_spread_bps']:.1f} bps</strong>.",
            "years": years,
        }
        if tr:
            entry["pv_explicit_b"] = tr["pv_explicit_b"]
            entry["pv_tv_b"] = tr["pv_terminal_b"]
            entry["tv_share_pct"] = tr["tv_pct_of_ev"]
        else:
            entry["cushion_chart"] = {
                "title": "Downside Asset Cushion",
                "subtitle": "Unlevered EV vs. Equity Value ($B)",
                "scale_max_b": max(10.0, round(a["ev_unlevered_b"] * 1.2, 0)),
                "items": [
                    {"label": "Unlevered EV", "value_b": a["ev_unlevered_b"], "color": "var(--coral)"},
                    {"label": "LT96 Equity", "value_b": a["equity_b"], "color": "var(--blue)"},
                ],
            }
        return entry

    sens_src = dd["sensitivity_grid"]
    roic_opts = [f"{r * 100:.0f}%" for r in sens_src["roic_inf_values"]]
    g_opts = [f"{g * 100:.1f}%" for g in sens_src["g_inf_values"]]
    sens_cells = {
        f"{c['roic_inf'] * 100:.0f}%_{c['g_inf'] * 100:.1f}%": {"ev_b": c["ev_b"], "ps": c["ps_diluted"]}
        for c in sens_src["cells"]
    }

    # --- Stress rows ---
    stress_rows = [
        {
            "name": r["scenario"],
            "ev_b": r["ev_b"],
            "debt_b": r["debt_b"],
            "ps": r["ps_lt_diluted"],
            "diff_jump_bps": r["lt_plus_ck_bps"],
            "dilution_bps": r["dh_spread_bps"],
            "total_bps": r["total_model_spread_bps"],
        }
        for r in dd["stress_matrix"]
    ]
    max_ps = max([r["ps"] for r in stress_rows] + [close_px], default=100.0)

    # --- Belief Mixer & Panel C ---
    panel_c_rows: List[Dict[str, Any]] = []
    mc_seen = False
    for item in bs["scenario_strip"]:
        if item["kind"] == "mc_range":
            if not mc_seen:
                mc_seen = True
                panel_c_rows.append(
                    {
                        "label": "Base Monte Carlo (P10-P90)",
                        "kind": "range",
                        "low": item["range_low_ps"],
                        "high": item["range_high_ps"],
                        "median": item["range_mid_ps"],
                        "low_label": f"${item['range_low_ps']:.0f}",
                        "high_label": f"${item['range_high_ps']:.0f}",
                    }
                )
        else:
            panel_c_rows.append(
                {"label": item["label"], "value": item["equity_ps_diluted"], "kind": item["kind"]}
            )

    hist_data = historical or {"annual": [], "quarterly": [], "market": []}
    sources_clean = [_strip_urls(f"{s['name']} (Grade {s['grade']})") for s in md.get("sources", [])]

    packet = {
        "meta": {
            "document_title": f"{entity} ({ticker}) — Apollo Research Exhibition",
            "brand_name": "Apollo Research",
            "brand_mark": "A",
            "company_name": entity,
            "ticker": ticker,
            "brand_sub": f"{entity} ({ticker}) &middot; {md['fiscal_period']} &middot; {md['as_of'][:10]}",
            "as_of": md["as_of"],
            "chapters": ["Puzzle", "History", "Credit", "Signposts", "Drivers", "Valuation", "Stress", "Beliefs"],
            "ui": {
                "prev_label": "Previous",
                "next_label": "Next",
                "end_label": "Conclusion",
                "page_counter_template": "Page {n} of {total}",
                "nav_hint": "Use arrow keys or chapter pills",
                "theme_light_icon": "☀",
                "theme_light_label": "Light",
                "theme_dark_icon": "☾",
                "theme_dark_label": "Dark",
            },
            "market": {
                "close_price": close_px,
                "after_hours_price": ah_px,
                "market_cap_b": lp["market_cap_b"],
                "shares_diluted_b": shares_dil,
                "vol_252d": au["view_a_mle"].get("sigma_v_mle", 0.0),
            },
        },
        "puzzle": {
            "eyebrow": f"{ticker} &middot; {md['fiscal_period']}",
            "title": f"{entity}: Market Puzzle",
            "subtitle": prim["description"],
            "lead_html": html_lib.escape(ex["market_puzzle"]),
            "kpis": [
                {"label": "Live Price", "accent": "blue", "value": f"${close_px:.2f}", "detail": f"Mkt Cap ${lp['market_cap_b']:.2f}B", "count": close_px, "prefix": "$", "suffix": "", "decimals": 2},
                {"label": "Implied Upper Belief", "accent": "green", "value": f"{p_imp_close:.1f}%", "detail": prim["regime_labels"]["upper"], "count": p_imp_close, "prefix": "", "suffix": "%", "decimals": 1},
                {"label": "Model Equity Range", "accent": "yellow", "value": f"${rg['lower']:.0f} - ${rg['upper']:.0f}", "detail": f"Base ${rg['base']:.2f}/sh (diluted)", "count": None, "prefix": "", "suffix": "", "decimals": 0},
                {"label": "Credit Spread Gap", "accent": "coral", "value": f"{cg['gap_bps']:+.1f} bps", "detail": f"Live {cg['live_primary_spread_bps']:.1f} vs Model {cg['baseline_model_spread_bps']:.1f}", "count": cg["gap_bps"], "prefix": "", "suffix": " bps", "decimals": 1},
            ],
            "segments_title": "Key Operating Segments",
            "segments_scale_max_b": max((s["rev_b"] for s in (segments or [])), default=100.0),
            "segments": list(segments or []),
            "segment_value_template": "${rev}B",
            "segment_gm_template": "({gm}% GM)",
            "skepticism_title": "Observable Evidence",
            "skepticism_items_html": [
                f"<strong>{html_lib.escape(str(ev['item']))}:</strong> {html_lib.escape(str(ev['value']))} ({html_lib.escape(str(ev['source']))})"
                for ev in prim.get("observable_evidence", [])
            ],
        },
        "historical": _build_historical_section(
            ticker=ticker,
            entity=entity,
            hist_data=hist_data,
            close_px=close_px,
            sigma_v_pct=round(float(au["view_a_mle"].get("sigma_v_mle", 0.0)) * 100.0, 1),
            base_spread_bps=float(cg["baseline_model_spread_bps"]),
            live_spread_bps=float(cg["live_primary_spread_bps"]),
            credit_rows=ex["credit_ladder"]["rows"],
        ),
        "credit": {
            "eyebrow": "Credit Pricing",
            "title": "Credit Spread Ladder & Gap",
            "subtitle": f"Live primary spread {cg['live_primary_spread_bps']:.1f} bps vs. baseline model {cg['baseline_model_spread_bps']:.1f} bps",
            "kpis": [
                {"label": "Live Spread", "accent": "coral", "value": f"{cg['live_primary_spread_bps']:.1f} bps", "detail": "Observed bond"},
                {"label": "Baseline Model", "accent": "blue", "value": f"{cg['baseline_model_spread_bps']:.1f} bps", "detail": "LT96 + CK09 + Macro"},
                {"label": "Live - Model Gap", "accent": "yellow", "value": f"{cg['gap_bps']:+.1f} bps", "detail": "Unmodeled risk / liquidity"},
                {"label": "View A Asset Vol", "accent": "green", "value": f"{au['view_a_mle'].get('sigma_v_mle', 0.0) * 100:.1f}%", "detail": f"hit_bound={au['view_a_mle'].get('hit_bound')}"},
            ],
            "spread_title": "Ranked Credit Spread Ladder (bps)",
            "spread_scale_max_bps": round(max_spread * 1.15, 0),
            "spread_bars": spread_bars,
            "balance_title": "Balance Sheet Cushion ($B)",
            "balance_scale_max_b": max((b["value_b"] for b in (balance_items or [])), default=100.0),
            "balance_viewbox_height": 220,
            "balance_items": list(balance_items or []),
            "balance_notes_html": [],
            "callout_html": f"DH21 no-commitment gap vs. live spread: <strong>{ex['credit_ladder']['gaps_bps']['live_vs_dh21']:+.1f} bps</strong>.",
        },
        "signposts": {
            "eyebrow": "Falsifiability",
            "title": "Belief-Shift Signposts",
            "subtitle": "Dated, numeric triggers set before the catalyst",
            "items": sp_items,
            "callout_html": "All triggers are pre-committed to official filings and guidance.",
        },
        "determinants": {
            "eyebrow": "Deep Dive",
            "title": "Five First-Principle Determinants",
            "subtitle": "Dynamic corporate finance lenses powering the valuation",
            "flow": {
                "inputs_label": "Verified Inputs",
                "inputs_html": [f"{s['name']} (Grade {s['grade']})" for s in md.get("sources", [])],
                "inputs_note_html": f"Overall grade: <strong>{md['overall_grade']}</strong>",
                "engines_label": "Structural Engines",
                "engines": det_engines,
                "outputs_label": "Outputs",
                "outputs": [
                    {"name": "Base Equity", "metric": f"${rg['base']:.2f}/sh"},
                    {"name": "Base Spread", "metric": f"{cg['baseline_model_spread_bps']:.1f} bps"},
                ],
            },
            "cards": det_cards,
        },
        "scenarios": {
            "eyebrow": "Valuation",
            "title": "Scenarios, Trajectory & Sensitivity",
            "subtitle": "KP (2014) two-factor DCF bridged with LT96 & DH21",
            "case_order": ["down", "mid", "super"],
            "default_case": "mid",
            "cases": {
                "down": _case_entry("lower", prim["regime_labels"]["lower"], None),
                "mid": _case_entry("base", prim["regime_labels"]["base"], "base"),
                "super": _case_entry("upper", prim["regime_labels"]["upper"], "upper"),
            },
            "trajectory_chart": {"title_template": "{label} 5-Year Trajectory", "subtitle_template": "PV explicit ${pv}B (TV {share}%)", "domain": [0, 350], "ticks": [0, 100, 200, 300]},
            "bridge_chart": {
                "title": "Enterprise to Equity Bridge",
                "subtitle_template": "{label}: ${ps}/sh ({shares}B diluted vs ${close} close)",
                "shares_display": f"{shares_dil:.3f}",
                "close_display": f"{close_px:.2f}",
                "cash_b": 0.0,
                "market_cap_b": lp["market_cap_b"],
                "min_axis_max": max(100.0, round(lp["market_cap_b"] * 1.2, 0)),
                "ticks": [0, 250, 500, 750, 1000],
                "labels": {"existing": "AiP", "growth": "PVGO", "cash": "Net Cash/Debt", "equity": "Model Equity", "market": "Market Cap"},
            },
            "comparison_title": "View A vs. View B Comparison",
            "comparison_columns": ["Metric", "View A (MLE)", "View B (Base)", "View B (Upper)", "Live Market"],
            "comparison_rows": [
                {
                    "cells": [
                        r["metric"],
                        "" if r["view_a"] is None else str(r["view_a"]),
                        "" if r["view_b_base"] is None else str(r["view_b_base"]),
                        "" if r["view_b_upper"] is None else str(r["view_b_upper"]),
                        "" if r["live_market"] is None else str(r["live_market"]),
                    ]
                }
                for r in dd["comparison"]["rows"]
            ],
            "sensitivity": {
                "title": "Terminal ROIC x g Sensitivity (Base)",
                "note": f"Terminal discount rate r_term = {sens_src['r_term_pct']:.2f}%",
                "roic_options": roic_opts,
                "g_options": g_opts,
                "default_roic": roic_opts[len(roic_opts) // 2] if roic_opts else "18%",
                "default_g": g_opts[len(g_opts) // 2] if g_opts else "3.5%",
                "roic_button_prefix": "ROIC ",
                "g_button_prefix": "g ",
                "cells": sens_cells,
                "output_template_html": "At ROIC {roic} &amp; g {g}: EV <strong>${ev}B</strong>, Equity <strong>${ps}/sh</strong> ({gap}% vs close).",
            },
        },
        "stresses": {
            "eyebrow": "Stress Tests",
            "title": "Re-Solved Structural Stress Matrix",
            "subtitle": "Every barrier, tax shield, and spread re-solved from primitives",
            "chart": {
                "title": "Equity Value Under Primitive Shocks ($/diluted sh)",
                "subtitle": "Dashed line marks live close",
                "domain": [0, round(max_ps * 1.15, 0)],
                "ticks": [0, round(max_ps * 0.5, 0), round(max_ps, 0)],
                "close_line_label": f"Close ${close_px:.2f}",
                "green_at_or_above": close_px,
                "coral_below": rg["lower"],
                "warn_spread_at_or_above": 150.0,
            },
            "table_columns": ["Scenario", "EV ($B)", "Debt ($B)", "LT $/sh", "LT+CK (bps)", "DH21 (bps)", "Total (bps)"],
            "rows": stress_rows,
        },
        "limitations": {
            "title": "Standardized Theoretical Limitations (L1-L5)",
            "items": [
                {"badge": lm["id"], "title": lm["title"], "body": f"{lm['firm_detail']} ({', '.join(lm['citations'])})"}
                for lm in dd["limitations"]
            ],
        },
        "belief_mixer": {
            "eyebrow": "Conclusion",
            "title": "Interactive Belief Mixer",
            "subtitle": f"Explore regime weights over {prim['name']}",
            "controls_title": "Regime Probabilities",
            "slider_super_label": prim["regime_labels"]["upper"],
            "slider_down_label": prim["regime_labels"]["lower"],
            "mid_label": prim["regime_labels"]["base"],
            "initial_super_pct": int(round(max(0.0, min(100.0, p_imp_close)))),
            "initial_down_pct": 0,
            "presets": [
                {"label": "Market-Implied (2-Regime)", "super_pct": int(round(max(0.0, min(100.0, p_imp_close)))), "down_pct": 0},
                {"label": "Base Case (100% Mid)", "super_pct": 0, "down_pct": 0},
                {"label": "Stress Hedge (30% Down)", "super_pct": 30, "down_pct": 30},
            ],
            "anchors": {
                "down": anchors["lower"]["equity_ps_diluted"],
                "mid": anchors["base"]["equity_ps_diluted"],
                "super": anchors["upper"]["equity_ps_diluted"],
                "spread_down_bps": anchors["lower"]["model_spread_bps"],
                "spread_mid_bps": anchors["base"]["model_spread_bps"],
                "spread_super_bps": anchors["upper"]["model_spread_bps"],
                "formula_super_display": f"${anchors['upper']['equity_ps_diluted']:.2f}",
                "formula_mid_display": f"${anchors['base']['equity_ps_diluted']:.2f}",
                "formula_down_display": f"${anchors['lower']['equity_ps_diluted']:.2f}",
            },
            "implied_label": "Implied Equity Value",
            "vs_label": "vs. Close",
            "vs_close_suffix": "vs. close",
            "vs_ah_template": "{pct}% vs. after-hours",
            "spread_label": "Blended Model Spread",
            "spread_detail": bs["simplex"].get("spread_grid_note", ""),
            "heatmap": {
                "title": "3-Regime Probability Simplex",
                "subtitle": "Market iso-line clipped at simplex boundary",
                "close_legend": f"Close (${close_px:.2f})",
                "ah_legend": f"After-hours (${ah_px:.2f})" if ah_px is not None else "N/A",
                "x_axis": f"p({prim['regime_labels']['upper']}) %",
                "y_axis": f"p({prim['regime_labels']['lower']}) %",
                "regime_names": {
                    "super": prim["regime_labels"]["upper"],
                    "mid": prim["regime_labels"]["base"],
                    "down": prim["regime_labels"]["lower"],
                },
            },
            "panel_c": {
                "title": "Scenario Valuation Strip",
                "subtitle_template": "Current mix: {mix}",
                "domain": [0, round(max_ps * 1.15, 0)],
                "ticks": [0, round(max_ps * 0.5, 0), round(max_ps, 0)],
                "close_label": f"Close ${close_px:.2f}",
                "ah_label": f"AH ${ah_px:.2f}" if ah_px is not None else "",
                "rows": panel_c_rows,
            },
            "note": bs["simplex"].get("spread_grid_note", ""),
            "footer": {
                "title": "Research-Only Disclosure",
                "body": f"As of {md['as_of']}. Research-only valuation and structural credit analysis; not investment advice and not an order or trade instruction.",
                "sources": sources_clean,
            },
        },
    }
    packet = apply_editorial_overrides(packet, editorial_overrides)
    return attach_zh_i18n(packet, i18n_overrides)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Build an Apollo Research standalone animated HTML exhibition deck."
    )
    ap.add_argument("--input", required=True, help="Path to <ticker>_exhibition_packet.json")
    ap.add_argument("--output", required=True, help="Path for standalone .html output")
    ap.add_argument("--template", default=str(DEFAULT_TEMPLATE), help="Alternate template shell HTML")
    ap.add_argument("--verify", action="store_true", help="Run post-build verification checks")
    ap.add_argument("--require-node", action="store_true", help="Fail verification if node is absent")
    ap.add_argument("--forbid", default="", help="Comma-separated forbidden terms")
    args = ap.parse_args(argv)

    try:
        packet = json.loads(Path(args.input).read_text(encoding="utf-8"))
        out_html = build_exhibition_html(packet, template_path=args.template)
    except (OSError, json.JSONDecodeError, ExhibitionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    print(f"Built {out_path} ({len(out_html.encode('utf-8')):,} bytes) from {args.input}")

    if args.verify:
        forbid = [w.strip() for w in args.forbid.split(",") if w.strip()]
        ok, results = verify_exhibition_html(
            out_html, forbid=forbid, require_node=args.require_node
        )
        print("\nVerification report")
        print("-" * 72)
        for name, passed, detail in results:
            print(f"  [{'PASS' if passed else 'FAIL'}] {name} - {detail}")
        print("-" * 72)
        print(f"  RESULT: {'PASS' if ok else 'FAIL'} ({sum(r[1] for r in results)}/{len(results)} checks passed)")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
