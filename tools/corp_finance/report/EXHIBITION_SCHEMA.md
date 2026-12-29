# Apollo Exhibition Packet — JSON Schema Reference

An exhibition packet is one JSON file, `<ticker>_exhibition_packet.json`, that holds **all**
company-specific content for the 8-page animated HTML exhibition. The template
(`templates/exhibition_shell.html`) contains no company data; `python -m tools.corp_finance.report.exhibition`
injects the packet into `const DATA = /*__EXHIBITION_DATA__*/ {};`.

Declarative study config reference: `skills/corporate-credit-equity-analysis/study_config.template.json`
(generates a validated packet programmatically via `payload_to_exhibition_packet()` and `python -m tools.corp_finance.report.run_study`).

## Conventions

- **Rich text:** any field ending in `_html`, and most titles/labels, may contain inline HTML
  (`<strong>`, `<br/>`). Write literal symbols as HTML entities where the approved deck does
  (`&amp;`, `&gt;`, `&lt;`). Do not put a raw `"` inside text that lands in an HTML attribute
  unless needed; the renderer escapes attribute quotes, but plain text is safer.
- **Numbers** are JSON numbers (not strings) wherever the page formats or computes them
  (chart series, anchors, spreads). Display-only figures that are pre-rounded in prose
  (e.g. `"$413 – $1,300"`) are strings and are shown verbatim.
- **Colors** are CSS theme tokens: `var(--blue)`, `var(--yellow)`, `var(--green)`,
  `var(--coral)`, `var(--sub)`, `var(--neutral-bar)`. Accent names `blue|yellow|green|coral`
  are also accepted in `accent` / `tone` fields.
- **Units:** `_b` = USD billions, `_bps` = basis points, `_pct` = percent, `ps` = per share.
- Never put internal file paths, external URLs (`http://`, `https://`), or `<script>` blocks in copy.

## Top-level keys (all required)

| Key | Page | Purpose |
|---|---|---|
| `meta` | all | Title, brand, chapter names, UI labels, market reference prices |
| `puzzle` | 1 | Plain-English opening, 4 KPIs, segment bars, skepticism cards |
| `historical` | 2 | 3-tab historical explorer (annual / quarterly / market) |
| `credit` | 3 | Credit gap: KPIs, spread ladder, balance-sheet bars |
| `signposts` | 4 | Three falsifiable signposts |
| `determinants` | 5 | Flow diagram + five clickable first-principle determinants |
| `scenarios` | 6 | Scenario switcher, cash-flow trajectory, value bridge, comparison table, ROIC/g sensitivity |
| `stresses` | 7 | Stress chart + stress table |
| `limitations` | 7 | Five theoretical limitations |
| `belief_mixer` | 8 | Conclusion: sliders, presets, heatmap (Panel A), Panel C, note, research-only footer |
| `i18n` | all | Optional localization overlays. `i18n.zh` holds Simplified Chinese copy only |

Approved page order: (1) plain-English puzzle + 4 KPIs, (2) historical trends with tabs,
(3) credit gap, (4) signposts, (5) five first-principle determinants, (6) trajectory / DCF
comparison / sensitivity, (7) stresses + limitations, (8) Belief Mixer as the Conclusion.

The HTML shell defaults to English. A top-bar `中文` / `EN` toggle switches `document.documentElement.lang`
between `en` and `zh-CN` and re-renders chrome plus packet copy. Missing Chinese fields fall back to English.

---

## `meta`

| Field | Type | Notes |
|---|---|---|
| `document_title` | string | Browser tab title |
| `brand_name`, `brand_mark` | string | e.g. `"Apollo Research"`, `"A"` |
| `company_name`, `ticker` | string | Informational |
| `brand_sub` | string (HTML ok) | Header subtitle, e.g. company + ticker + as-of date |
| `as_of` | string | Informational |
| `chapters` | string[8] | Exactly 8 short chapter-pill names |
| `ui` | object | `prev_label`, `next_label`, `end_label`, `page_counter_template` (`"Page {n} of {total}"`), `nav_hint`, `theme_light_icon`, `theme_light_label`, `theme_dark_icon`, `theme_dark_label` |
| `market.close_price` | number | Reference close; used by sensitivity gap, stress close line, mixer, Panel C |
| `market.after_hours_price` | number | After-hours reference |
| `market.market_cap_b`, `market.shares_diluted_b`, `market.vol_252d` | number | Informational reference values |

## `puzzle` (Page 1)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | Page header |
| `lead_html` | string (HTML) | Plain-English lead paragraph |
| `kpis` | array of 4 | `{label, accent, value, detail, count, prefix, suffix, decimals}`. If `count` is a number, the value counts up from 0 (`prefix`/`suffix`/`decimals` control formatting); use `count: null` for a static value such as a range |
| `segments_title` | string | Left card title |
| `segments_scale_max_b` | number | Bar scale maximum |
| `segments` | array | `{name, rev_b, gm_pct}` |
| `segment_value_template`, `segment_gm_template` | string | e.g. `"${rev}B"`, `"({gm}% GM)"` |
| `skepticism_title` | string | Right card title |
| `skepticism_items_html` | string[] | Numbered insight boxes |

## `historical` (Page 2)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `tabs` | array of 3 | `{id, label}` with ids `annual`, `quarterly`, `market` (in that order) |
| `annual.rows` | array | `{p, rev, gm, om, ocf, capex, fcf, net_cash}` |
| `quarterly.rows` | array | `{p, rev, gm, fcf, cash, debt, deposits}`; `deposits: null` when not reported |
| `market.rows` | array | `{m, px, v63, v252, bbb, ig}`; volatility may be `null` before the window fills |
| `*.left`, `*.right` | object | Chart `title`, `subtitle`, `aria`, axis domains (`[lo, hi]`), tick arrays, `legends` |
| `legends[]` | array | `{kind: "bar"|"line"|"dash"|"dot", x, label, color, opacity?, line_len?, text_dx?, sw?, dash?}`; `x` is the offset from the left plot edge |
| `market.x_tick_indices` | int[] | Indices of monthly rows labelled on the x-axis |
| `market.left.reference_line` | object | `{value, label}` dashed reference (optional) |
| `market.left.peak_annotation` | object | `{index, label}` (optional) |
| `market.left.price_tip_label` | string | Tooltip label for the price |
| `market.right.model_line` | object | `{value, label}` (optional) |
| `market.right.live_points` | array | `{value, color, tip_html}` dots at the latest month |
| `market.right.live_label`, `live_label_anchor_value` | string, number | Label placed above the live dots |
| `*.footnote_html` | string (HTML) | Accounting note under the charts; `""` for none |
| `*.kpis` | array of 4 | `{value, label, detail}` |

## `credit` (Page 3)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `kpis` | array of 4 | `{label, accent, value, detail}` (static values) |
| `spread_title`, `spread_scale_max_bps` | string, number | |
| `spread_bars` | array | `{label, value, meta, color, highlight?}` in display order |
| `balance_title`, `balance_scale_max_b`, `balance_viewbox_height` | | Balance-sheet bar chart |
| `balance_items` | array | `{label, value_b, color}` |
| `balance_notes_html` | string[] | Notes under the bars |
| `callout_html` | string (HTML) | Warning callout |

## `signposts` (Page 4)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `items` | array of 3 | `{badge, title, body_html, bull_html, bear_html}` — bull = green threshold, bear = coral threshold |
| `callout_html` | string (HTML) | |

## `determinants` (Page 5)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `flow.inputs_label`, `flow.inputs_html[]`, `flow.inputs_note_html` | | Left flow box |
| `flow.engines_label`, `flow.engines` | array of 5 | `{name, metric, tone: "blue"|"amber"}`; first three on the top row |
| `flow.outputs_label`, `flow.outputs` | array | `{name, metric}` |
| `cards` | array of 5 | `{tag, tone, role, value, sub, visual, body, citation}` in the same order as `flow.engines` (clicking a pill or card highlights both) |
| `cards[].visual` | object | One of: `{type:"pair_bars", rows:[{label,width_pct,color}]}`, `{type:"labeled_bar", left, right, width_pct, color}`, `{type:"stacked", segments:[{width_pct,color,tip,label}]}`, `{type:"bar_caption", width_pct, color, left, right}` |

The flow diagram is built from native HTML/CSS cards (not a standalone SVG), so text stays readable in dark mode.

## `scenarios` (Page 6)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `case_order` | string[] | e.g. `["down", "mid", "super"]` |
| `default_case` | string | Initially selected case |
| `cases.<key>` | object | `{tab_label, label, ev_b, aip_leg_b, pvgo_leg_b, eq_b, ps, baseline_bps, dilution_bps, narrative_html, years}`; cases with a yearly forecast also carry `pv_explicit_b`, `pv_tv_b`, `tv_share_pct` |
| `cases.<key>.years` | array or null | `{fy, rev_b, ebit_b, capex_b, fcff_b}`. If `null`, the case shows `cushion_chart` instead |
| `cases.<key>.cushion_chart` | object | `{title, subtitle, scale_max_b, items:[{label, value_b, color}]}` |
| `trajectory_chart` | object | `{title_template ("{label}"), subtitle_template ("{pv}", "{share}"), domain, ticks}` |
| `bridge_chart` | object | `{title, subtitle_template ("{label}", "{ps}", "{shares}", "{close}"), shares_display, close_display, cash_b, market_cap_b, min_axis_max, ticks, labels:{existing,growth,cash,equity,market}}` |
| `comparison_title`, `comparison_columns` | | First column is the metric name; others are right-aligned |
| `comparison_rows` | array | `{cells:[...], tones?:[""|"warn"|"good"|"bad", ...]}`; cells may contain inline HTML |
| `sensitivity` | object | `{title, note, roic_options[], g_options[], default_roic, default_g, roic_button_prefix, g_button_prefix, cells, output_template_html}` |
| `sensitivity.cells` | object | Keys `"<roic>_<g>"` (e.g. `"18%_3.5%"`), values `{ev_b, ps}` |
| `sensitivity.output_template_html` | string | Placeholders `{roic}`, `{g}`, `{ps}`, `{ev}`, `{gap}` (gap vs. close, signed, 1 decimal) |

## `stresses` (Page 7)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `chart` | object | `{title, subtitle, domain:[lo,hi], ticks[], close_line_label, green_at_or_above, coral_below, warn_spread_at_or_above}` |
| `table_columns` | string[7] | |
| `rows` | array | `{name, ev_b, debt_b, ps, diff_jump_bps, dilution_bps, total_bps}` |

## `limitations` (Page 7)

| Field | Type | Notes |
|---|---|---|
| `title` | string | |
| `items` | array | `{badge, title, body}` — typically five |

## `belief_mixer` (Page 8, Conclusion)

| Field | Type | Notes |
|---|---|---|
| `eyebrow`, `title`, `subtitle` | string | |
| `controls_title`, `slider_super_label`, `slider_down_label`, `mid_label` | string | |
| `slider_super_aria`, `slider_down_aria` | string | Optional accessible names |
| `initial_super_pct`, `initial_down_pct` | int | Starting slider positions (0–100) |
| `presets` | array | `{label, super_pct, down_pct}` |
| `anchors` | object | `{down, mid, super, spread_down_bps, spread_mid_bps, spread_super_bps, formula_super_display, formula_mid_display, formula_down_display}` — the three re-solved scenario anchors |
| `implied_label`, `vs_label`, `vs_close_suffix`, `vs_ah_template` | string | `vs_ah_template` uses `{pct}` |
| `spread_label`, `spread_detail` | string | |
| `heatmap` | object | `{title, subtitle, close_legend, ah_legend, x_axis, y_axis, regime_names:{super,mid,down}}` |
| `panel_c` | object | `{title, subtitle_template ("{mix}"), domain, ticks, close_label, ah_label, rows}` |
| `panel_c.rows[]` | array | `{label, value, kind: "model"|"market"}` or `{label, kind: "range", low, high, median, low_label, high_label}` |
| `note` | string | Methodology note under Panel C |
| `footer` | object | `{title, body, sources[]}` — research-only footer |

Blend math (in the template): `price = pS·super + pM·mid + pD·down`, with `pM = 100 − pS − pD`; the blended spread uses the same weights on the spread anchors.

---

## Simplified Chinese overlay (`i18n.zh`)

`payload_to_exhibition_packet()` always attaches a complete auto-generated `i18n.zh` overlay so a newly
run study can switch the whole deck to Simplified Chinese offline. The overlay contains translatable
copy only: titles, labels, narratives, chart legends, presets, and disclosures. Numeric series, tickers,
sensitivity cells, Belief Mixer anchors, and verified figures stay on the English packet and are merged
at render time.

Custom Chinese copy can be supplied in two ways:

- Pass `i18n_overrides={"zh": {...}}` to `payload_to_exhibition_packet()`.
- Put the same object on the study config as `"i18n": {"zh": {...}}`; `run_study.py` forwards it.

The custom overlay deep-merges on top of the auto-generated Chinese. Any field omitted from `i18n.zh`
falls back to English. Hand-built English-only packets remain valid: the toggle still switches UI chrome,
and packet copy stays English until an overlay is added.

Company-specific verified prose (market puzzle, filing excerpts, citations, source names) is kept in the
source language unless `i18n.zh` supplies a translation.

## Editorial Overrides (`editorial_overrides`)

When building a packet via `payload_to_exhibition_packet(..., editorial_overrides=...)` or `run_study.py`, an optional `editorial_overrides` dictionary lets analysts customize narrative framing without touching any model-computed numbers (anchors, spreads, trajectories, sensitivity cells, or Belief Mixer math remain strictly locked to the validated `AnalysisReportPayload v1.0`):

- **Chapter headers:** `eyebrow`, `title`, `subtitle` on any of `puzzle`, `historical`, `credit`, `signposts`, `determinants`, `scenarios`, `stresses`, `belief_mixer` (plus `limitations.title`).
- **Page 1 opening (`puzzle`):** `lead_html`, `segments_title`, `skepticism_title`, `skepticism_items_html`.
- **Page 3 & 4 callouts (`credit`, `signposts`):** `callout_html`, `balance_notes_html`.
- **Page 5 determinant cards (`determinants.cards` & `determinants.flow.engines`):** per-card overrides by index (`0..4`) for `role`, `value`, `sub`, `body`, `tone`, `visual`, and per-engine `name`, `metric`, `tone`.

## Compliance rules

1. **Plain-English Page 1.** The opening states the core question and key numbers in everyday language, with no unexplained jargon.
2. **Accounting footnotes.** Keep basis notes (e.g. net vs. gross CapEx, GAAP vs. non-GAAP, diluted share count) verbatim from the verified Research Packet, in `historical.quarterly.footnote_html` or the relevant note.
3. **Citations.** Keep paper citations on determinant cards and limitations exactly as verified.
4. **Research-only footer.** `belief_mixer.footer` must state the as-of time and that the page is research only — not investment advice or a trade/order instruction.
5. **Offline and clean.** No external URLs, no CDN assets, no internal box paths (`/workspace`, `/home/box`). The build's `--verify` enforces all 6 base checks plus every `--forbid` check.
6. **No carry-over.** When adapting an existing config for another company, replace every prior-company string and pass `--forbid <PrevCompany>` to catch leftovers.
7. **Dark-mode readability.** Charts live inside `.chart-card` / `.card` containers; do not add standalone SVGs directly to a page section.
