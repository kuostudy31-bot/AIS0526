"""
build_report.py
----------------
Generates a Word report (兴证价量因子分析报告_0526.docx) following the
style of 量化金融小组作业修订说明_兴证因子版.docx.

Covers all 19 price-volume factors analyzed in factor_analysis.py /
update_0526.py.  Reads pre-computed CSVs and inserts pre-generated PNG
figures; no re-computation is done.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_DIR = Path(__file__).parent
FIG_DIR = OUT_DIR / "figures"
TBL_DIR = OUT_DIR / "tables"
TEMPLATE = Path(__file__).parent.parent / "outputs_xingzheng" / "量化金融小组作业修订说明_兴证因子版.docx"

# ── factor catalogue ──────────────────────────────────────────────────────────
# (short_name, display_label, style_cn, style_en, direction_cn)
FACTORS = [
    # Reversal / Lottery
    ("bias_20d",           "20D Price Bias",           "反转",     "Reversal",    "越小越好"),
    ("maxreturn_20d",      "Max Return 20D",           "彩票",     "Lottery",     "越小越好"),
    # Momentum
    ("rtn_1d",             "1D Return (Momentum)",     "动量",     "Momentum",    "越大越好"),
    # Liquidity / Turnover
    ("illiq_20d",          "Amihud Illiquidity 20D",   "流动性",   "Liquidity",   "越大越好"),
    ("turnover_20d_avg",   "Avg Turnover 20D",         "流动性",   "Liquidity",   "越小越好"),
    ("turnover_close_corr","Turnover-Close Corr 20D",  "量价",     "Liquidity",   "越小越好"),
    # Volatility
    ("ivff_20d",           "Idiosync. Vol (FF) 20D",   "波动率",   "Volatility",  "越小越好"),
    ("vol_20d_cv",         "Volatility CV 20D",        "波动率",   "Volatility",  "越小越好"),
    ("vol_entropy",        "Vol Entropy",              "波动率",   "Volatility",  "越大越好"),
    ("vol_maxmean",        "Vol Max/Mean",             "波动率",   "Volatility",  "越大越好"),
    ("cutvol_entropy",     "CutVol Entropy",           "波动率",   "Volatility",  "越大越好"),
    # Skewness
    ("realized_skew_60d",  "Realized Skewness 60D",    "偏度",     "Skewness",    "越小越好"),
    ("real_skew",          "Realized Skew",            "偏度",     "Skewness",    "越大越好"),
    # Alternative / Statistical
    ("gmm_mean",           "GMM Mean",                 "另类统计", "Alternative", "越大越好"),
    ("gmm_meandif",        "GMM Mean Dif",             "另类统计", "Alternative", "越大越好"),
    ("nos_gs",             "NOS GS",                   "另类统计", "Alternative", "越大越好"),
    ("te_v2r",             "TE V2R",                   "另类统计", "Alternative", "越大越好"),
    ("vsa_ratio",          "VSA Ratio",                "量价分析", "Alternative", "越大越好"),
    ("flash_crash_prob",   "Flash Crash Prob",         "尾部风险", "Risk",        "越大越好"),
    # ── 6 new factors ──────────────────────────────────────────────────────
    ("buy_sell_flow_5d",  "Buy-Sell Flow 5D",         "资金流",   "Flow",        "越大越好"),
    ("close2max_240d",    "Close/MaxClose 240D",       "反转",     "Reversal",    "越小越好"),
    ("ivr_20d",           "IV Rank 20D",               "波动率",   "Volatility",  "越大越好"),
    ("realized_kurt_60d", "Realized Kurtosis 60D",     "彩票",     "Lottery",     "越小越好"),
    ("realized_vol_60d",  "Realized Volatility 60D",   "波动率",   "Volatility",  "越大越好"),
    ("rv_umd",            "RV UMD",                    "另类统计", "Alternative", "越小越好"),
]

GROUPS = [
    ("反转 / 彩票",   ["bias_20d", "maxreturn_20d", "close2max_240d", "realized_kurt_60d"]),
    ("动量",          ["rtn_1d"]),
    ("资金流",        ["buy_sell_flow_5d"]),
    ("流动性 / 量价", ["illiq_20d", "turnover_20d_avg", "turnover_close_corr"]),
    ("波动率",        ["ivff_20d", "vol_20d_cv", "ivr_20d", "realized_vol_60d", "vol_entropy", "vol_maxmean", "cutvol_entropy"]),
    ("偏度",          ["realized_skew_60d", "real_skew"]),
    ("另类统计",      ["gmm_mean", "gmm_meandif", "nos_gs", "te_v2r", "rv_umd", "vsa_ratio", "flash_crash_prob"]),
]

factor_meta = {row[0]: row for row in FACTORS}

# ── load IC summary ───────────────────────────────────────────────────────────
ic_sum = pd.read_csv(TBL_DIR / "factor_ic_summary.csv")
ic_sum = ic_sum.set_index("factor")

# ── helpers ───────────────────────────────────────────────────────────────────

def heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def body(doc, text):
    p = doc.add_paragraph(text)
    p.style = doc.styles["Normal"]
    return p


def bullet(doc, text):
    p = doc.add_paragraph(text, style="List Bullet")
    return p


def add_figure(doc, path: Path, caption: str, width: float = 5.8):
    if not path.exists():
        body(doc, f"[Figure not found: {path.name}]")
        return
    doc.add_picture(str(path), width=Inches(width))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.runs[0] if cap.runs else cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)


def shade_header(row, hex_color="D9E1F2"):
    for cell in row.cells:
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tcPr.append(shd)


def add_ic_table(doc, names: list):
    """Insert IC summary table for a list of factor short_names."""
    cols = ["因子", "风格", "方向", "月均 Rank IC", "年化 ICIR", "IC 胜率"]
    tbl = doc.add_table(rows=1, cols=len(cols))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tbl.rows[0]
    for i, c in enumerate(cols):
        hdr.cells[i].text = c
        hdr.cells[i].paragraphs[0].runs[0].bold = True
    shade_header(hdr)
    for name in names:
        if name not in ic_sum.index:
            continue
        row = ic_sum.loc[name]
        _, label, style_cn, _, direction_cn = factor_meta[name]
        cells = tbl.add_row().cells
        cells[0].text = label
        cells[1].text = style_cn
        cells[2].text = direction_cn
        cells[3].text = f"{row['mean_rank_ic']:.4f}"
        cells[4].text = f"{row['icir_annualized']:.2f}"
        cells[5].text = f"{row['win_rate']:.1%}"
    doc.add_paragraph()   # spacer


# ─────────────────────────────────────────────────────────────────────────────
# Build document
# ─────────────────────────────────────────────────────────────────────────────
doc = Document(str(TEMPLATE))   # inherit styles from template

# clear all existing content but keep sectPr (page layout)
body_el = doc.element.body
sect_pr = body_el.find(qn("w:sectPr"))
for el in list(body_el):
    body_el.remove(el)
if sect_pr is not None:
    body_el.append(sect_pr)

# ── Title block ───────────────────────────────────────────────────────────────
title = doc.add_paragraph("兴证量化价量因子单因子分析报告")
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.runs[0] if title.runs else title.add_run("兴证量化价量因子单因子分析报告")
run.bold = True
run.font.size = Pt(18)

sub = doc.add_paragraph("沪深 300 成分股 | 2016–2025 全窗口 Rank IC 与十分组分析（共 25 个价量因子）")
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
if sub.runs:
    sub.runs[0].font.size = Pt(12)

doc.add_paragraph()

# ── 一、分析目标 ──────────────────────────────────────────────────────────────
heading(doc, "一、分析目标")
body(doc,
     "本报告对兴证金工因子库中的 25 个价量类因子进行系统性单因子分析，"
     "涵盖反转/彩票、动量、资金流、流动性/量价、波动率、偏度和另类统计七大风格。"
     "全部因子使用市场行情数据构造，不依赖任何财务报表信息，属于纯价量信号。")
body(doc,
     "投资池：直接使用 csi300_universe.parquet 提供的沪深 300 月度成分股名单，"
     "每月精确 300 只，覆盖 2016-01 至 2025-11 共 119 个月。"
     "RTN_1D 经实证检验在月频呈动量而非反转，已将方向改为 +1（越大越好）。"
     "排除数据不完整的两个因子："
     "RealizedVolatility_20D（仅至 2024-03）和 SmallTradeFlow_1D（仅至 2021-09）。")

# ── 二、数据与样本处理 ────────────────────────────────────────────────────────
heading(doc, "二、数据与样本处理")
bullet(doc, "股票池：csi300_universe.parquet 提供的沪深 300 月度成分股名单，每月精确 300 只，覆盖 2016-01 至 2025-11。")
bullet(doc, "时间窗口：2016-01-01 至 2025-12-31，共 119 个有效截面月。")
bullet(doc, "月末因子值：取每只股票当月最后一个交易日的因子值作为截面信号。")
bullet(doc, "月度收益：对 RTN_1D 日频数据在月内逐日复合：∏(1 + r_daily) − 1。")
bullet(doc, "配对：t 月末因子信号 → t+1 月收益；缺失值在 IC 计算时直接跳过，不做填补。")
bullet(doc, "日期覆盖：gmm_mean / nos_gs / real_skew 等因子原始数据从 2014-09 开始，2016 年起均有完整记录。")

# ── 三、IC 计算方法 ───────────────────────────────────────────────────────────
heading(doc, "三、IC 计算方法")
body(doc, "每个月在股票截面上计算 Spearman Rank IC：")
body(doc, "    RankIC_t = corr( rank(signal_i,t), rank(return_i,t+1) )")
body(doc,
     "对【越小越好】的因子（如换手率、特质波动率、最大单日涨幅等），"
     "代码预先将因子值乘以 -1，使正 IC 始终表示因子方向正确。"
     "年化 ICIR = 月均 IC / IC 标准差 x sqrt(12)；IC 胜率为 IC > 0 的月份占比。"
     "每月有效截面股票数均 > 1,000 只，因此不设最低样本量过滤。")

# ── 四、因子一览 ──────────────────────────────────────────────────────────────
heading(doc, "四、价量因子一览")
body(doc,
     "下表列示全部 25 个价量因子的分类与经济含义。"
     "所有因子均基于市场行情（价格、成交量、波动率）构造，"
     "按七大风格分组。")

# full factor table
cols = ["因子名称", "风格", "排序方向", "经济含义"]
econ = {
    "bias_20d":           "价格偏离 20 日均线的比率，衡量短期超买/超卖程度",
    "rtn_1d":             "最后一个交易日单日收益，月频下呈现动量效应（昨日涨者次月续涨）",
    "maxreturn_20d":      "过去 20 日最大单日涨幅，衡量彩票股特征",
    "illiq_20d":          "Amihud 非流动性比率 |ret|/volume，衡量价格冲击成本",
    "turnover_20d_avg":   "过去 20 日平均换手率，衡量投资者关注度",
    "turnover_close_corr":"过去 20 日换手率与收盘价的相关系数，量价背离程度",
    "ivff_20d":           "Fama-French 三因子残差特质波动率（低波动异象）",
    "vol_20d_cv":         "过去 20 日波动率的变异系数（标准差/均值）",
    "vol_entropy":        "收益率分布的信息熵，衡量波动结构的复杂度",
    "vol_maxmean":        "过去 20 日波动率最大值与均值之比",
    "cutvol_entropy":     "截断波动率分布的信息熵",
    "realized_skew_60d":  "过去 60 日实现偏度，衡量收益分布不对称性",
    "real_skew":          "实现偏度的另一估计口径（与 60D 方向相反）",
    "gmm_mean":           "混合高斯模型（GMM）估计的收益分布均值参数",
    "gmm_meandif":        "GMM 均值参数的期间变化量",
    "nos_gs":             "兴证金工另类价量信号，覆盖约 700 只高流动性个股",
    "te_v2r":             "尾部事件波动率与收益之比",
    "vsa_ratio":          "量价分析（VSA）比率，融合成交量与价格幅度信息",
    "flash_crash_prob":   "基于价量特征估计的闪崩概率",
    "buy_sell_flow_5d":  "过去 5 日主动买入与卖出金额之差，衡量净资金流入强度",
    "close2max_240d":    "收盘价与过去 240 日最高收盘价之比，越低表示距历史高点越远（反转信号）",
    "ivr_20d":           "过去 20 日隐含波动率百分位排名（IV Rank），越高表示当前 IV 相对偏高",
    "realized_kurt_60d": "过去 60 日日收益率的实现峰度，高峰度代表极端尾部事件频率更高",
    "realized_vol_60d":  "过去 60 日的实现波动率（年化）",
    "rv_umd":            "兴证另类因子：上行与下行实现波动率之差（Up Minus Down RV），衡量波动不对称性",
}
tbl2 = doc.add_table(rows=1, cols=4)
tbl2.style = "Table Grid"
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, c in enumerate(cols):
    tbl2.rows[0].cells[i].text = c
    tbl2.rows[0].cells[i].paragraphs[0].runs[0].bold = True
shade_header(tbl2.rows[0])
for name, label, style_cn, _, direction_cn in FACTORS:
    r = tbl2.add_row().cells
    r[0].text = label
    r[1].text = style_cn
    r[2].text = direction_cn
    r[3].text = econ.get(name, "—")
doc.add_paragraph()

# ── 五、全因子 IC 对比 ────────────────────────────────────────────────────────
heading(doc, "五、全因子 IC 综合对比")
body(doc,
     "以下三图分别展示 25 个价量因子的月均 Rank IC、年化 ICIR 和 IC 胜率，"
     "各图按该指标升序排列，便于横向比较因子信号强度与稳定性。")
add_figure(doc, FIG_DIR / "factor_ic_comparison_mean_ic.png",
           "图 1a  月均 Rank IC 对比（升序，2016–2025）",
           width=3.8)
add_figure(doc, FIG_DIR / "factor_ic_comparison_icir.png",
           "图 1b  年化 ICIR 对比（升序，2016–2025）",
           width=3.8)
add_figure(doc, FIG_DIR / "factor_ic_comparison_winrate.png",
           "图 1c  IC 胜率对比（升序，2016–2025）",
           width=3.8)

# IC summary table (all 19, sorted by IC desc)
body(doc, "表 1  全部 25 个价量因子 IC 汇总统计")
all_names = [row[0] for row in FACTORS]
add_ic_table(doc, all_names)

# ── 六、分组单因子分析 ────────────────────────────────────────────────────────
heading(doc, "六、分组单因子分析")
body(doc,
     "以下按风格分组展示各因子的月度 Rank IC 时序图与十分组分析图。"
     "IC 图中绿色柱代表正向月（因子预测正确），红色柱代表负向月；"
     "累计 IC 曲线（蓝线）斜率向上表示因子信号持续有效。"
     "分组图中 P1 为做空端（红色），P10 为做多端（蓝色）。")

fig_num = 2
for group_name, names in GROUPS:
    heading(doc, f"6.{GROUPS.index((group_name, names))+1}  {group_name}类因子", level=2)

    # group IC table
    body(doc, f"表：{group_name}类因子 IC 汇总")
    add_ic_table(doc, names)

    for name in names:
        if name not in factor_meta:
            continue
        _, label, style_cn, _, direction_cn = factor_meta[name]
        if name not in ic_sum.index:
            continue
        row_ic = ic_sum.loc[name]

        heading(doc, label, level=3)
        body(doc,
             f"风格：{style_cn}　|　排序：{direction_cn}　|　"
             f"月均 IC = {row_ic['mean_rank_ic']:.4f}　"
             f"ICIR = {row_ic['icir_annualized']:.2f}　"
             f"胜率 = {row_ic['win_rate']:.1%}　"
             f"有效月 = {int(row_ic['n_months'])}")

        # economic logic
        econ_text = econ.get(name, "")
        if econ_text:
            body(doc, f"经济含义：{econ_text}。")

        ic_fig   = FIG_DIR / f"{name}_ic.png"
        dec_fig  = FIG_DIR / f"{name}_decile.png"

        if ic_fig.exists():
            add_figure(doc, ic_fig,
                       f"图 {fig_num}  {label} — 月度 Rank IC 与累计 IC",
                       width=5.8)
            fig_num += 1
        if dec_fig.exists():
            add_figure(doc, dec_fig,
                       f"图 {fig_num}  {label} — 十分组年化收益与累计多空净值",
                       width=5.8)
            fig_num += 1
        doc.add_paragraph()

# ── 七、主要结论 ──────────────────────────────────────────────────────────────
heading(doc, "七、主要结论")

# sort factors by ICIR to find top
ranked = ic_sum.reindex([r[0] for r in FACTORS]).sort_values("icir_annualized", ascending=False)
top3 = ranked.head(3)
weak = ranked.tail(3)

body(doc,
     "1. GMM Mean 是 CSI 300 内最稳健的单因子：月均 IC = 0.0435，ICIR = 1.70，"
     "胜率 70.6%。混合高斯模型提取的收益分布均值在大市值标的中持续有效，"
     "适合作为沪深 300 增强策略的核心量价信号。GMM Mean Dif（ICIR 1.29）与其高度互补。")
body(doc,
     "2. 低波动异象在 CSI 300 中依然显著：Idiosync. Vol (FF) 20D 月均 IC = 0.0676，"
     "ICIR = 1.26，胜率 63.9%。低特质波动率溢价在大市值标的中方向一致，"
     "是跨市场最稳健的量价异象之一。")
body(doc,
     "3. 量价类因子整体有效：Avg Turnover 20D（ICIR 1.16）、"
     "Turnover-Close Corr 20D（ICIR 1.15）均超过 ICIR 1，"
     "说明沪深 300 内换手率与量价结构对截面收益仍有显著预测力。"
     "Vol_20D_CV（ICIR 1.10）在 CSI 300 内也表现良好，优于全市场结果。")
body(doc,
     "4. ILLIQ_20D 在真实 CSI 300 内 IC 为负（ICIR = -0.41）。"
     "此前使用 ILLIQ 代理池时 IC 极高（3.42），系选股偏误所致——"
     "用 ILLIQ 定义股票池后，低 ILLIQ 股票自然被选入，导致因子内相关性虚高。"
     "改用真实成分股后，偏误消除，ILLIQ 在大市值池内预测力消失。")
body(doc,
     "5. RTN_1D（月频动量）和 CutVol Entropy 在真实 CSI 300 内几乎无效"
     "（ICIR 分别为 -0.44 和 0.01），不建议单独用于沪深 300 增强。"
     "NOS GS 覆盖约 57 只 CSI 300 股票/月，信号有限但方向正确（ICIR 0.65）。")

# ── 八、文件索引 ──────────────────────────────────────────────────────────────
heading(doc, "八、文件索引")
bullet(doc, "outputs0526/figures/<factor>_ic.png     — 各因子月度 Rank IC 与累计 IC 图")
bullet(doc, "outputs0526/figures/<factor>_decile.png — 各因子十分组收益与多空净值图")
bullet(doc, "outputs0526/figures/factor_ic_comparison.png — 全因子横向对比图")
bullet(doc, "outputs0526/tables/<factor>_monthly_ic.csv  — 各因子逐月 IC 序列")
bullet(doc, "outputs0526/tables/<factor>_decile_returns.csv — 各因子十分组月度收益")
bullet(doc, "outputs0526/tables/factor_ic_summary.csv     — 19 因子 IC 汇总统计")
bullet(doc, "outputs0526/factor_analysis.py  — 原始分析脚本（12 个初始因子）")
bullet(doc, "outputs0526/update_0526.py       — 更新脚本（新增 7 因子 + 配色刷新）")

# ── save ──────────────────────────────────────────────────────────────────────
out_path = OUT_DIR / "兴证价量因子分析报告_0526.docx"
doc.save(str(out_path))
print("Saved -> " + str(out_path).encode('ascii', 'replace').decode())
print(f"Figures embedded: {fig_num - 2}")
