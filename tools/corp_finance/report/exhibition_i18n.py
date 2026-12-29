"""Simplified Chinese overlay builder for Apollo exhibition packets.

Auto-generated decks keep English as the source packet and attach a sparse
``i18n.zh`` overlay of translatable copy. Numeric series, tickers, and verified
figures stay single-sourced on the English packet. Unknown company-specific
strings fall back to English at render time.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

# Keys whose string values are eligible for translation when walking a packet.
_TRANSLATE_KEYS = frozenset(
    {
        "document_title",
        "brand_name",
        "brand_sub",
        "chapters",
        "prev_label",
        "next_label",
        "end_label",
        "page_counter_template",
        "nav_hint",
        "theme_light_label",
        "theme_dark_label",
        "eyebrow",
        "title",
        "subtitle",
        "lead_html",
        "label",
        "detail",
        "value",
        "suffix",
        "segments_title",
        "segment_value_template",
        "segment_gm_template",
        "skepticism_title",
        "skepticism_items_html",
        "aria",
        "footnote_html",
        "price_tip_label",
        "live_label",
        "tip_html",
        "spread_title",
        "balance_title",
        "balance_notes_html",
        "callout_html",
        "meta",
        "body_html",
        "bull_html",
        "bear_html",
        "inputs_label",
        "inputs_html",
        "inputs_note_html",
        "engines_label",
        "outputs_label",
        "name",
        "metric",
        "role",
        "sub",
        "body",
        "citation",
        "left",
        "right",
        "tip",
        "tab_label",
        "narrative_html",
        "title_template",
        "subtitle_template",
        "comparison_title",
        "comparison_columns",
        "note",
        "roic_button_prefix",
        "g_button_prefix",
        "output_template_html",
        "close_line_label",
        "table_columns",
        "controls_title",
        "slider_super_label",
        "slider_down_label",
        "mid_label",
        "slider_super_aria",
        "slider_down_aria",
        "implied_label",
        "vs_label",
        "vs_close_suffix",
        "vs_ah_template",
        "spread_label",
        "spread_detail",
        "close_legend",
        "ah_legend",
        "x_axis",
        "y_axis",
        "close_label",
        "ah_label",
        "low_label",
        "high_label",
        "sources",
        "existing",
        "growth",
        "cash",
        "equity",
        "market",
        "super",
        "mid",
        "down",
        "cells",
    }
)

# Identity / numeric leaves that must stay single-sourced on the English packet.
_SKIP_KEYS = frozenset(
    {
        "years",
        "anchors",
        "domain",
        "ticks",
        "rev_domain",
        "rev_ticks",
        "margin_domain",
        "margin_ticks",
        "gm_domain",
        "gm_ticks",
        "price_domain",
        "price_ticks",
        "vol_domain",
        "vol_ticks",
        "x_tick_indices",
        "case_order",
        "default_case",
        "roic_options",
        "g_options",
        "default_roic",
        "default_g",
        "ticker",
        "company_name",
        "brand_mark",
        "as_of",
        "accent",
        "tone",
        "color",
        "id",
        "kind",
        "type",
        "count",
        "prefix",
        "decimals",
        "highlight",
        "opacity",
        "x",
        "sw",
        "dash",
        "line_len",
        "text_dx",
        "width_pct",
        "index",
        "ev_b",
        "aip_leg_b",
        "pvgo_leg_b",
        "eq_b",
        "ps",
        "baseline_bps",
        "dilution_bps",
        "pv_explicit_b",
        "pv_tv_b",
        "tv_share_pct",
        "scale_max_b",
        "value_b",
        "shares_display",
        "close_display",
        "cash_b",
        "market_cap_b",
        "min_axis_max",
        "spread_scale_max_bps",
        "balance_scale_max_b",
        "balance_viewbox_height",
        "segments_scale_max_b",
        "green_at_or_above",
        "coral_below",
        "warn_spread_at_or_above",
        "initial_super_pct",
        "initial_down_pct",
        "super_pct",
        "down_pct",
        "formula_super_display",
        "formula_mid_display",
        "formula_down_display",
        "spread_down_bps",
        "spread_mid_bps",
        "spread_super_bps",
        "low",
        "high",
        "median",
        "live_label_anchor_value",
        "close_price",
        "after_hours_price",
        "shares_diluted_b",
        "vol_252d",
        "rev_b",
        "gm_pct",
        "i18n",
        "fy",
        "p",
        "m",
        "rev",
        "gm",
        "om",
        "ocf",
        "capex",
        "fcf",
        "net_cash",
        "deposits",
        "px",
        "v63",
        "v252",
        "bbb",
        "ig",
        "ebit_b",
        "fcff_b",
        "debt_b",
        "diff_jump_bps",
        "total_bps",
        "badge",
        "tag",
    }
)

_EXACT: Dict[str, str] = {
    "Apollo Research": "Apollo 研究",
    "Puzzle": "谜题",
    "History": "历史",
    "Credit": "信用",
    "Signposts": "路标",
    "Drivers": "驱动",
    "Valuation": "估值",
    "Stress": "压力",
    "Beliefs": "信念",
    "Previous": "上一页",
    "Next": "下一页",
    "Conclusion": "结论",
    "Page {n} of {total}": "第 {n} 页 / 共 {total} 页",
    "Use arrow keys or chapter pills": "使用方向键或章节按钮切换",
    "Light": "浅色",
    "Dark": "深色",
    "Live Price": "现价",
    "Implied Upper Belief": "隐含上行信念",
    "Model Equity Range": "模型股权价值区间",
    "Credit Spread Gap": "信用利差缺口",
    "Key Operating Segments": "主要经营分部",
    "({gm}% GM)": "（毛利率 {gm}%）",
    "Observable Evidence": "可观察证据",
    "Chapter 2 of 8 &middot; Historical Context": "第 2 章 / 共 8 章 · 历史背景",
    "Annual fundamentals, quarterly trajectory, and equity volatility vs. credit spread regime": "年度基本面、季度轨迹，以及股权波动率与信用利差环境",
    "Annual Fundamentals": "年度基本面",
    "Quarterly Trajectory": "季度轨迹",
    "Market &amp; Credit": "市场与信用",
    "Annual Revenue ($B) &amp; Margins (%)": "年度营收（十亿美元）与利润率（%）",
    "Revenue ($B)": "营收（十亿美元）",
    "Gross/Op margin %": "毛利率/营业利润率 %",
    "Op. margin % (right)": "营业利润率 %（右轴）",
    "Cash Generation &amp; Net Cash / Debt ($B)": "现金创造与净现金/债务（十亿美元）",
    "Operating cash flow, CapEx intensity, FCF, and net cash balance": "经营现金流、资本开支强度、自由现金流与净现金余额",
    "OCF": "经营现金流",
    "CapEx": "资本开支",
    "FCF": "自由现金流",
    "Net Cash": "净现金",
    "Quarterly Revenue ($B)": "季度营收（十亿美元）",
    "Margin % (right)": "利润率 %（右轴）",
    "Quarterly Cash, Debt &amp; FCF ($B)": "季度现金、债务与自由现金流（十亿美元）",
    "Balance-sheet cash vs. total debt carrying amount and quarterly FCF": "资产负债表现金、债务账面金额与季度自由现金流",
    "Cash": "现金",
    "Debt": "债务",
    "252d vol %": "252日波动率 %",
    "63d vol % (right)": "63日波动率 %（右轴）",
    "FRED BBB OAS": "FRED BBB OAS",
    "FRED IG OAS": "FRED IG OAS",
    "252d Realized Volatility": "252日已实现波动率",
    "Live Bond Spread": "实时债券利差",
    "FRED BBB / IG OAS": "FRED BBB / IG OAS",
    "Benchmark corporate credit regime": "基准公司信用环境",
    "N/A": "暂无",
    " bps": " 基点",
    "Base LT96+CK09+Macro": "基准 LT96+CK09+宏观",
    "View A LT96+CK09+Macro": "视角 A LT96+CK09+宏观",
    "DH21 base": "DH21 基准",
    "Broad obligations counterfactual": "广义义务反事实",
    "Operating cash flow less CapEx": "经营现金流减去资本开支",
    "Next-Quarter Revenue & Operating Margin": "下季营收与营业利润率",
    "Backlog / RPO & Customer Prepayments": "在手订单 / 剩余履约义务与客户预付款",
    "Net Leverage & CapEx-to-Revenue Intensity": "净杠杆与资本开支占营收比重",
    "Operating Margin": "营业利润率",
    "Credit Pricing": "信用定价",
    "Credit Spread Ladder & Gap": "信用利差阶梯与缺口",
    "Live Spread": "实时利差",
    "Observed bond": "观察到的债券报价",
    "Baseline Model": "基准模型",
    "LT96 + CK09 + Macro": "LT96 + CK09 + 宏观",
    "Live - Model Gap": "实时 − 模型缺口",
    "Unmodeled risk / liquidity": "未建模风险 / 流动性",
    "View A Asset Vol": "视角 A 资产波动率",
    "Ranked Credit Spread Ladder (bps)": "信用利差阶梯（基点，降序）",
    "Balance Sheet Cushion ($B)": "资产负债表缓冲（十亿美元）",
    "Base Consolidated Model (LT96+CK09+Macro)": "基准合并模型（LT96+CK09+宏观）",
    "2-Tier Junior Unsecured Model (APR)": "双层劣后无担保模型（APR）",
    "2-Tier Senior SPV Model (APR)": "双层优先 SPV 模型（APR）",
    "Falsifiability": "可证伪性",
    "Belief-Shift Signposts": "信念切换路标",
    "Dated, numeric triggers set before the catalyst": "在催化剂之前设定的、带日期的数值触发条件",
    "All triggers are pre-committed to official filings and guidance.": "全部触发条件均预先锚定于正式披露文件与业绩指引。",
    "Deep Dive": "深入分析",
    "Five First-Principle Determinants": "五项第一性原理决定因素",
    "Dynamic corporate finance lenses powering the valuation": "支撑估值的动态公司金融分析透镜",
    "Verified Inputs": "已核验输入",
    "Structural Engines": "结构引擎",
    "Outputs": "输出",
    "Base Equity": "基准股权价值",
    "Base Spread": "基准利差",
    "Active": "启用",
    "Growth options & investment": "增长期权与投资",
    "Firm value splits into assets in place and growth options; IST shocks price growth options differently.": "企业价值分为在位资产与增长期权；投资专项技术冲击对增长期权的定价不同于在位资产。",
    "Intangibles & economic rents": "无形资产与经济租金",
    "Capitalizing R&D/SG&A separates unbooked intangible investment from durable market-power rents.": "将研发与销售管理费用资本化，可区分未入账的无形投资与持久的市场势力租金。",
    "Market-implied asset value": "市场隐含资产价值",
    "Back out unobserved firm asset value and asset volatility from the equity price path via transformed-data MLE.": "通过变换数据极大似然估计，从股权价格路径反推不可观测的企业资产价值与资产波动率。",
    "Structural credit spreads & maturity": "结构化信用利差与期限",
    "Diffusion default risk, downward jumps, macro regimes, and maturity-driven bad-state deleveraging.": "扩散违约风险、向下跳跃、宏观状态，以及由期限驱动的不利状态下的去杠杆。",
    "No-commitment leverage": "无承诺杠杆",
    "Firms that cannot commit to future leverage issue debt that dilutes existing creditors.": "无法承诺未来杠杆的企业所发行的债务会稀释现有债权人。",
    "Liquidity, credit lines & covenants": "流动性、信贷额度与契约",
    "Cash is not negative debt when external finance is costly and covenants/collateral freeze credit lines in downturns.": "当外部融资成本高昂、且契约或抵押在下行期冻结信贷额度时，现金并不等于负债务。",
    "Scenarios, Trajectory & Sensitivity": "情景、轨迹与敏感性",
    "KP (2014) two-factor DCF bridged with LT96 & DH21": "KP（2014）双因子现金流折现，并以 LT96 与 DH21 完成桥接",
    "Downside Asset Cushion": "下行资产缓冲",
    "Unlevered EV vs. Equity Value ($B)": "无杠杆企业价值与股权价值（十亿美元）",
    "Unlevered EV": "无杠杆企业价值",
    "LT96 Equity": "LT96 股权价值",
    "{label} 5-Year Trajectory": "{label} 五年轨迹",
    "PV explicit ${pv}B (TV {share}%)": "显性期现值 ${pv}B（终值占比 {share}%）",
    "Enterprise to Equity Bridge": "企业价值到股权价值桥接",
    "{label}: ${ps}/sh ({shares}B diluted vs ${close} close)": "{label}：${ps}/股（稀释后 {shares}B 股，对照收盘价 ${close}）",
    "AiP": "在位资产",
    "PVGO": "增长期权",
    "Net Cash/Debt": "净现金/债务",
    "Model Equity": "模型股权价值",
    "Market Cap": "市值",
    "View A vs. View B Comparison": "视角 A 与视角 B 对照",
    "Metric": "指标",
    "View A (MLE)": "视角 A（极大似然）",
    "View B (Base)": "视角 B（基准）",
    "View B (Upper)": "视角 B（上行）",
    "Live Market": "实时市场",
    "Terminal ROIC x g Sensitivity (Base)": "终值 ROIC × g 敏感性（基准）",
    "ROIC ": "ROIC ",
    "g ": "g ",
    "At ROIC {roic} &amp; g {g}: EV <strong>${ev}B</strong>, Equity <strong>${ps}/sh</strong> ({gap}% vs close).": "在 ROIC {roic}、g {g} 时：企业价值 <strong>${ev}B</strong>，股权 <strong>${ps}/股</strong>（相对收盘价 {gap}%）。",
    "Stress Tests": "压力测试",
    "Re-Solved Structural Stress Matrix": "重新求解的结构化压力矩阵",
    "Every barrier, tax shield, and spread re-solved from primitives": "每一道违约边界、税盾与利差均从基本要素重新求解",
    "Equity Value Under Primitive Shocks ($/diluted sh)": "基本要素冲击下的股权价值（美元/稀释后每股）",
    "Dashed line marks live close": "虚线标示实时收盘价",
    "Scenario": "情景",
    "EV ($B)": "企业价值（十亿美元）",
    "Debt ($B)": "债务（十亿美元）",
    "LT $/sh": "LT 美元/股",
    "LT+CK (bps)": "LT+CK（基点）",
    "DH21 (bps)": "DH21（基点）",
    "Total (bps)": "合计（基点）",
    "Standardized Theoretical Limitations (L1-L5)": "标准化理论局限（L1–L5）",
    "Cyclical mean reversion": "周期性均值回归",
    "Cash fungibility & liquidity spreads": "现金可挪用性与流动性利差",
    "Irreversible CapEx & time-to-build": "不可逆资本开支与建设时滞",
    "State-dependent asset volatility / operating leverage": "状态依赖的资产波动率 / 经营杠杆",
    "Quasi-debt obligations": "准债务义务",
    "Firm SEC filings": "公司 SEC 申报文件",
    "Interactive Belief Mixer": "交互式信念混合器",
    "Regime Probabilities": "情景概率",
    "Market-Implied (2-Regime)": "市场隐含（双情景）",
    "Base Case (100% Mid)": "基准情形（100% 中间情景）",
    "Stress Hedge (30% Down)": "压力对冲（30% 下行）",
    "Implied Equity Value": "隐含股权价值",
    "vs. Close": "相对收盘价",
    "vs. close": "相对收盘价",
    "{pct}% vs. after-hours": "{pct}% 相对盘后价",
    "Blended Model Spread": "混合模型利差",
    "3-Regime Probability Simplex": "三情景概率单纯形",
    "Market iso-line clipped at simplex boundary": "市场等值线在单纯形边界处截断",
    "Scenario Valuation Strip": "情景估值条带",
    "Current mix: {mix}": "当前混合：{mix}",
    "Research-Only Disclosure": "仅供研究之披露",
    "Base Monte Carlo (P10-P90)": "基准蒙特卡洛（P10–P90）",
    "Market Close": "市场收盘价",
    "Market After-Hours": "市场盘后价",
    "MC Base P10": "基准蒙特卡洛 P10",
    "MC Base P50": "基准蒙特卡洛 P50",
    "MC Base P90": "基准蒙特卡洛 P90",
    "Upside Bull": "上行乐观",
    "Normalized Base": "常态基准",
    "Downcycle Bear": "下行悲观",
    "Supercycle": "超级周期",
    "Normalized mid-cycle": "常态中周期",
    "Downcycle": "下行周期",
    "Bull": "乐观",
    "Base": "基准",
    "Bear": "悲观",
}

_Pattern = Tuple[re.Pattern[str], Union[str, Callable[[re.Match[str]], str]]]

_PATTERNS: List[_Pattern] = [
    (re.compile(r"^(.+) \((.+)\) — Apollo Research Exhibition$"), r"\1（\2）— Apollo 研究展览"),
    (re.compile(r"^(.+) \((.+)\) &middot; (.+) &middot; (.+)$"), r"\1（\2）· \3 · \4"),
    (re.compile(r"^(.+) &middot; (.+)$"), r"\1 · \2"),
    (re.compile(r"^(.+): Market Puzzle$"), r"\1：市场谜题"),
    (re.compile(r"^Mkt Cap \$(.+)B$"), r"市值 $\1B"),
    (re.compile(r"^Base \$(.+)/sh \(diluted\)$"), r"基准 $\1/股（稀释后）"),
    (re.compile(r"^Live (.+) vs Model (.+)$"), r"实时 \1 对照模型 \2"),
    (re.compile(r"^(.+): Financial &amp; Market History$"), r"\1：财务与市场历史"),
    (re.compile(r"^(.+) multi-year revenue scale and operating margin trajectory$"), r"\1 多年营收规模与营业利润率轨迹"),
    (re.compile(r"^(.+) annual revenue and margins$"), r"\1 年度营收与利润率"),
    (re.compile(r"^(.+) annual cash flow and net cash$"), r"\1 年度现金流与净现金"),
    (re.compile(r"^Recent (\d+) quarters from SEC EDGAR XBRL filings$"), r"来自 SEC EDGAR XBRL 申报的近 \1 个季度"),
    (re.compile(r"^(.+) quarterly revenue$"), r"\1 季度营收"),
    (re.compile(r"^(.+) quarterly balance sheet$"), r"\1 季度资产负债表"),
    (re.compile(r"^(.+) Stock Price \(\$/sh\) &amp; Realized Volatility \(%\)$"), r"\1 股价（美元/股）与已实现波动率（%）"),
    (re.compile(r"^Rolling 63d/252d equity vol vs\. ER05 implied asset vol \((.+)%\)$"), r"滚动 63 日/252 日股权波动率对照 ER05 隐含资产波动率（\1%）"),
    (re.compile(r"^(.+) stock price and realized volatility$"), r"\1 股价与已实现波动率"),
    (re.compile(r"^(.+) Close$"), r"\1 收盘价"),
    (re.compile(r"^(.+) Close \(\$\)$"), r"\1 收盘价（美元）"),
    (re.compile(r"^ER05 σV = (.+)%$"), r"ER05 σV = \1%"),
    (re.compile(r"^Credit Spread Regime: Benchmarks vs\. Live (.+) &amp; Model \(bps\)$"), r"信用利差环境：基准对照实时 \1 与模型（基点）"),
    (re.compile(r"^Live primary spread (.+) bps vs\. consolidated model (.+) bps$"), r"实时主利差 \1 基点，对照合并模型 \2 基点"),
    (re.compile(r"^(.+) credit spread regime$"), r"\1 信用利差环境"),
    (re.compile(r"^Baseline structural model: (.+) bps$"), r"基准结构模型：\1 基点"),
    (re.compile(r"^Live (.+): (.+) bps$"), r"实时 \1：\2 基点"),
    (re.compile(r"^Live (.+) \((.+) bps\)$"), r"实时 \1（\2 基点）"),
    (re.compile(r"^Annual Revenue \((.+)-(.+)\)$"), r"年度营收（\1–\2）"),
    (re.compile(r"^Latest (.+) revenue \$(.+)B$"), r"最新 \1 营收 $\2B"),
    (re.compile(r"^(.+) Operating Margin$"), r"\1 营业利润率"),
    (re.compile(r"^From (.+)% in (.+)$"), r"自 \2 的 \1%"),
    (re.compile(r"^(.+) Free Cash Flow$"), r"\1 自由现金流"),
    (re.compile(r"^OCF \$(.+)B vs\. CapEx \$(.+)B$"), r"经营现金流 $\1B，对照资本开支 $\2B"),
    (re.compile(r"^(.+) Net Cash / \(Debt\)$"), r"\1 净现金 /（债务）"),
    (re.compile(r"^From \$(.+)B in (.+)$"), r"自 \2 的 $\1B"),
    (re.compile(r"^Quarterly Revenue \((\d+)Q\)$"), r"季度营收（\1 个季度）"),
    (re.compile(r"^(.+) to (.+)$"), r"\1 至 \2"),
    (re.compile(r"^Cash \((.+)\)$"), r"现金（\1）"),
    (re.compile(r"^Total Debt \((.+)\)$"), r"总债务（\1）"),
    (re.compile(r"^Quarterly FCF \((.+)\)$"), r"季度自由现金流（\1）"),
    (re.compile(r"^(.+) Price Arc \((\d+)M\)$"), r"\1 价格轨迹（\2 个月）"),
    (re.compile(r"^Peak \$(.+) \((.+)\)$"), r"峰值 $\1（\2）"),
    (re.compile(r"^63d vol (.+) \| ER05 σV (.+)%$"), r"63 日波动率 \1 | ER05 σV \2%"),
    (re.compile(r"^vs\. (.+) bps consolidated model$"), r"对照合并模型 \1 基点"),
    (re.compile(r"^Live primary spread (.+) bps vs\. baseline model (.+) bps$"), r"实时主利差 \1 基点，对照基准模型 \2 基点"),
    (re.compile(r"^hit_bound=False$"), "触及边界=否"),
    (re.compile(r"^hit_bound=True$"), "触及边界=是"),
    (re.compile(r"^hit_bound=(.+)$"), r"触及边界=\1"),
    (re.compile(r"^DH21 no-commitment gap vs\. live spread: <strong>(.+) bps</strong>\.$"), r"DH21 无承诺缺口对照实时利差：<strong>\1 基点</strong>。"),
    (re.compile(r"^Observed on <strong>(.+)</strong> \(baseline (.+); source: (.+)\)\.$"), r"观察日 <strong>\1</strong>（基线 \2；来源：\3）。"),
    (re.compile(r"^Upper shift: (.+)$"), r"上行切换：\1"),
    (re.compile(r"^Lower shift: (.+)$"), r"下行切换：\1"),
    (re.compile(r"^Overall grade: <strong>(.+)</strong>$"), r"综合评级：<strong>\1</strong>"),
    (re.compile(r"^(.+) \(Grade (.+)\)$"), r"\1（\2 级）"),
    (re.compile(r"^(.+): unlevered EV <strong>\$(.+)B</strong>, equity <strong>\$(.+)/sh</strong> \(diluted\), baseline spread <strong>(.+) bps</strong>\.$"),
     r"\1：无杠杆企业价值 <strong>$\2B</strong>，股权 <strong>$\3/股</strong>（稀释后），基准利差 <strong>\4 基点</strong>。"),
    (re.compile(r"^Terminal discount rate r_term = (.+)%$"), r"终值贴现率 r_term = \1%"),
    (re.compile(r"^Close \$(.+)$"), r"收盘价 $\1"),
    (re.compile(r"^Close \(\$(.+)\)$"), r"收盘价（$\1）"),
    (re.compile(r"^AH \$(.+)$"), r"盘后 $\1"),
    (re.compile(r"^After-hours \(\$(.+)\)$"), r"盘后（$\1）"),
    (re.compile(r"^p\((.+)\) %$"), lambda m: f"p（{translate_zh(m.group(1))}）%"),
    (re.compile(r"^Explore regime weights over (.+)$"), r"围绕 \1 探索情景权重"),
    (re.compile(r"^As of (.+)\. Research-only valuation and structural credit analysis; not investment advice and not an order or trade instruction\.$"),
     r"截至 \1。本页仅为研究用途的估值与结构化信用分析，不构成投资建议，也不是下单或交易指令。"),
    (re.compile(r"^<strong>(.+)</strong><br/>(.+) bps \((.+)\)$"), r"<strong>\1</strong><br/>\2 基点（\3）"),
    (re.compile(r"^(.+) bps$"), r"\1 基点"),
    (re.compile(r"^([+-]?\d+(?:\.\d+)?) bps$"), r"\1 基点"),
]


def translate_zh(text: Any) -> Any:
    """Translate a generated English string to Simplified Chinese, else return it unchanged."""
    if not isinstance(text, str) or not text:
        return text
    if text in _EXACT:
        return _EXACT[text]
    if text.strip() == "bps":
        return text.replace("bps", "基点")
    for pat, repl in _PATTERNS:
        m = pat.match(text)
        if m:
            return m.expand(repl) if isinstance(repl, str) else repl(m)
    # Display values such as "126.5 bps" / "+12.3 bps"
    bps = re.fullmatch(r"([+-]?\d+(?:\.\d+)?) bps", text)
    if bps:
        return f"{bps.group(1)} 基点"
    return text


def merge_i18n_overlay(base: Any, overlay: Any) -> Any:
    """Deep-merge ``overlay`` onto ``base``. Overlay wins; missing keys keep ``base``."""
    if overlay is None:
        return copy.deepcopy(base)
    if isinstance(base, dict) and isinstance(overlay, dict):
        out = copy.deepcopy(base)
        for key, val in overlay.items():
            if key in out:
                out[key] = merge_i18n_overlay(out[key], val)
            else:
                out[key] = copy.deepcopy(val)
        return out
    if isinstance(base, list) and isinstance(overlay, list):
        out_list = copy.deepcopy(base)
        for i, item in enumerate(overlay):
            if i < len(out_list):
                out_list[i] = merge_i18n_overlay(out_list[i], item)
            else:
                out_list.append(copy.deepcopy(item))
        return out_list
    return copy.deepcopy(overlay)


def _overlay_from_english(node: Any, key: Optional[str] = None) -> Any:
    """Build a sparse Chinese overlay by translating eligible English copy."""
    if isinstance(node, dict):
        out: Dict[str, Any] = {}
        for child_key, child_val in node.items():
            if child_key in _SKIP_KEYS:
                continue
            nested = _overlay_from_english(child_val, child_key)
            if nested not in (None, {}, []):
                out[child_key] = nested
        return out
    if isinstance(node, list):
        items = [_overlay_from_english(item, key) for item in node]
        if all(item in (None, {}, []) for item in items):
            return []
        return items
    if isinstance(node, str) and (key in _TRANSLATE_KEYS or key is None):
        return translate_zh(node)
    return None


def _strip_unchanged(en_node: Any, zh_node: Any) -> Any:
    """Drop overlay leaves that are identical to English (runtime falls back)."""
    if isinstance(en_node, dict) and isinstance(zh_node, dict):
        out: Dict[str, Any] = {}
        for key, zh_val in zh_node.items():
            stripped = _strip_unchanged(en_node.get(key), zh_val)
            if stripped not in (None, {}, []):
                out[key] = stripped
        return out
    if isinstance(en_node, list) and isinstance(zh_node, list):
        out_list = []
        changed = False
        for i, zh_val in enumerate(zh_node):
            en_val = en_node[i] if i < len(en_node) else None
            stripped = _strip_unchanged(en_val, zh_val)
            out_list.append({} if stripped in (None, {}, []) and isinstance(zh_val, dict) else stripped)
            if stripped not in (None, {}, []) and stripped != en_val:
                changed = True
        return out_list if changed else []
    if zh_node == en_node:
        return None
    return zh_node


def build_zh_overlay(packet: Dict[str, Any]) -> Dict[str, Any]:
    """Return a Simplified Chinese overlay for an English exhibition packet."""
    raw = _overlay_from_english(packet)
    if not isinstance(raw, dict):
        return {}
    stripped = _strip_unchanged(packet, raw)
    overlay = stripped if isinstance(stripped, dict) else {}
    # Prefer translated tab labels on charts when the English case label is a machine id.
    en_cases = ((packet.get("scenarios") or {}).get("cases") or {})
    zh_cases = ((overlay.get("scenarios") or {}).get("cases") or {})
    if isinstance(en_cases, dict) and isinstance(zh_cases, dict):
        for key, zh_case in zh_cases.items():
            en_case = en_cases.get(key) if isinstance(en_cases.get(key), dict) else {}
            if not isinstance(zh_case, dict):
                continue
            en_label = str(en_case.get("label") or "")
            tab = zh_case.get("tab_label") or translate_zh(en_case.get("tab_label"))
            if tab and en_label and ("_" in en_label or en_label.islower()) and "label" not in zh_case:
                zh_case["label"] = tab
            narrative = zh_case.get("narrative_html") or en_case.get("narrative_html")
            zh_label = zh_case.get("label") or tab or en_label
            if isinstance(narrative, str) and en_label and zh_label:
                for sep in (":", "："):
                    prefix = en_label + sep
                    if narrative.startswith(prefix):
                        zh_case["narrative_html"] = zh_label + "：" + narrative[len(prefix):]
                        break
    return overlay


def attach_zh_i18n(
    packet: Dict[str, Any],
    i18n_overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Attach ``packet['i18n']['zh']``, merging optional custom Chinese overrides."""
    overlay = build_zh_overlay(packet)
    custom = None
    if isinstance(i18n_overrides, dict):
        if isinstance(i18n_overrides.get("zh"), dict):
            custom = i18n_overrides["zh"]
        elif isinstance(i18n_overrides.get("zh-CN"), dict):
            custom = i18n_overrides["zh-CN"]
        elif i18n_overrides and "zh" not in i18n_overrides and "zh-CN" not in i18n_overrides:
            # Allow callers to pass the zh overlay object directly.
            custom = i18n_overrides
    if custom:
        overlay = merge_i18n_overlay(overlay, custom)
    packet["i18n"] = {"zh": overlay}
    return packet


def zh_chrome_probe_strings() -> Sequence[str]:
    """Strings the HTML verifier can look for to confirm the built-in zh dictionary."""
    return ("langToggle", "zh-CN", "中文")
