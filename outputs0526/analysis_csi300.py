"""
analysis_csi300.py
------------------
Full factor analysis restricted to a CSI 300 proxy universe.

Universe construction: each month, select the 300 stocks with the lowest
month-end ILLIQ_20D value (= most liquid / largest-cap stocks), which
approximates the CSI 300 investable universe.

Covers all 19 price-volume factors.  Overwrites all figures, CSVs, and the
factor_ic_summary in outputs0526/.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from pathlib import Path
import warnings

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 150, "font.size": 10})

BASE       = Path(__file__).parent.parent
FACTOR_DIR = BASE / "factors"
OUT_DIR    = Path(__file__).parent
FIG_DIR    = OUT_DIR / "figures"
TBL_DIR    = OUT_DIR / "tables"

START        = "2016-01-01"
END          = "2025-12-31"

# ── factor catalogue ──────────────────────────────────────────────────────────
# (file_stem, short_name, label, style, direction)
# direction = +1 : larger → better (keep sign)
#           = -1 : smaller → better (flip sign, so reported IC > 0 = correct)
FACTORS = [
    ("Bias_20D",               "bias_20d",           "20D Price Bias",           "Reversal",    -1),
    ("ILLIQ_20D",              "illiq_20d",           "Amihud Illiquidity 20D",   "Liquidity",   +1),
    ("IVFF_20D",               "ivff_20d",            "Idiosync. Vol (FF) 20D",   "Volatility",  -1),
    ("MaxReturn_20D",          "maxreturn_20d",       "Max Return 20D",           "Lottery",     -1),
    ("RTN_1D",                 "rtn_1d",              "1D Return (Momentum)",     "Momentum",    +1),
    ("RealizedSkewness_60D",   "realized_skew_60d",   "Realized Skewness 60D",    "Skewness",    -1),
    ("Turnover_20D_Avg",       "turnover_20d_avg",    "Avg Turnover 20D",         "Liquidity",   -1),
    ("Turnover_Close_20D_Corr","turnover_close_corr", "Turnover-Close Corr 20D",  "Liquidity",   -1),
    ("Vol_20D_CV",             "vol_20d_cv",          "Volatility CV 20D",        "Volatility",  -1),
    ("gmm_mean",               "gmm_mean",            "GMM Mean",                 "Alternative", +1),
    ("nos_gs",                 "nos_gs",              "NOS GS",                   "Alternative", +1),
    ("real_skew",              "real_skew",           "Realized Skew",            "Skewness",    +1),
    ("cutVol_entropy",         "cutvol_entropy",      "CutVol Entropy",           "Volatility",  +1),
    ("flashCrashProb",         "flash_crash_prob",    "Flash Crash Prob",         "Risk",        +1),
    ("gmm_meandif",            "gmm_meandif",         "GMM Mean Dif",             "Alternative", +1),
    ("te_v2r",                 "te_v2r",              "TE V2R",                   "Alternative", +1),
    ("vol_entropy",            "vol_entropy",         "Vol Entropy",              "Volatility",  +1),
    ("vol_maxmean",            "vol_maxmean",         "Vol Max/Mean",             "Volatility",  +1),
    ("vsa_ratio",              "vsa_ratio",           "VSA Ratio",                "Alternative", +1),
    # ── 6 new factors ────────────────────────────────────────────────────────
    ("BuyMinusSell_5D_Amount", "buy_sell_flow_5d",    "Buy-Sell Flow 5D",         "Flow",        +1),
    ("Close2MaxClose_240D",    "close2max_240d",       "Close/MaxClose 240D",      "Reversal",    -1),
    ("IVR_20D",                "ivr_20d",              "IV Rank 20D",              "Volatility",  +1),
    ("RealizedKurtosis_60D",   "realized_kurt_60d",    "Realized Kurtosis 60D",    "Lottery",     -1),
    ("RealizedVolatility_60D", "realized_vol_60d",     "Realized Volatility 60D",  "Volatility",  +1),
    ("rv_umd",                 "rv_umd",               "RV UMD",                   "Alternative", -1),
]

# ─────────────────────────────────────────────────────────────────────────────
# Step 1 — load actual CSI 300 universe
# ─────────────────────────────────────────────────────────────────────────────
print("=" * 60)
print("Step 1: loading CSI 300 universe from csi300_universe.parquet …")
universe = pd.read_parquet(BASE / "csi300_universe.parquet")
universe["date"] = pd.to_datetime(universe["date"])
# 'date' column is already month-end; rename to factor_month for merging
universe = universe.rename(columns={"date": "factor_month"})
print(f"  Universe months: {universe['factor_month'].nunique()}")
print(f"  Avg stocks/month: {universe.groupby('factor_month').size().mean():.0f}")

# ─────────────────────────────────────────────────────────────────────────────
# Step 2 — monthly returns from RTN_1D
# ─────────────────────────────────────────────────────────────────────────────
print("\nStep 2: computing monthly returns from RTN_1D …")
rtn = pd.read_parquet(FACTOR_DIR / "RTN_1D.parquet")
rtn["date"] = pd.to_datetime(rtn["date"])
rtn = rtn[(rtn["date"] >= START) & (rtn["date"] <= END)].copy()
rtn["month_end"] = rtn["date"] + pd.offsets.MonthEnd(0)
rtn["gross"] = 1.0 + rtn["alpha"]
monthly_rtn = (
    rtn.groupby(["stock_cd", "month_end"])["gross"]
    .prod().sub(1).reset_index()
    .rename(columns={"gross": "monthly_return"})
)
monthly_rtn["factor_month"] = monthly_rtn["month_end"] - pd.offsets.MonthEnd(1)
print(f"  {len(monthly_rtn):,} stock-month rows, {monthly_rtn['month_end'].nunique()} months")

# ─────────────────────────────────────────────────────────────────────────────
# helpers
# ─────────────────────────────────────────────────────────────────────────────

def compute_ic(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for month, grp in df.groupby("factor_month"):
        valid = grp[["signal", "monthly_return"]].dropna()
        if len(valid) < 20:
            continue
        ic, _ = stats.spearmanr(valid["signal"], valid["monthly_return"])
        rows.append({"month_end": month, "IC": ic})
    return pd.DataFrame(rows).set_index("month_end").sort_index()


def compute_decile_returns(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    rows = []
    for month, grp in df.groupby("factor_month"):
        valid = grp[["signal", "monthly_return"]].dropna()
        if len(valid) < n * 3:
            continue
        valid = valid.copy()
        valid["decile"] = pd.qcut(valid["signal"], n, labels=False, duplicates="drop") + 1
        dec_ret = valid.groupby("decile")["monthly_return"].mean()
        row = {"month_end": month}
        for d in range(1, n + 1):
            row[f"P{d}"] = dec_ret.get(d, np.nan)
        row["long"]       = dec_ret.get(n, np.nan)
        row["short"]      = dec_ret.get(1, np.nan)
        row["long_short"] = row["long"] - row["short"]
        rows.append(row)
    return pd.DataFrame(rows).set_index("month_end").sort_index()


def plot_ic(ic_df: pd.DataFrame, label: str, out_path: Path) -> tuple:
    fig, (ax_main, ax_tbl) = plt.subplots(
        1, 2, figsize=(14, 5), gridspec_kw={"width_ratios": [3, 1]}
    )
    ax2 = ax_main.twinx()
    months  = ic_df.index
    ic_vals = ic_df["IC"].values
    colors  = ["green" if v >= 0 else "red" for v in ic_vals]
    ax_main.bar(months, ic_vals, width=20, alpha=0.6, color=colors, label="Monthly Rank IC")
    ax2.plot(months, ic_vals.cumsum(), color="steelblue", lw=1.8, label="Cumulative IC")
    ax_main.axhline(0, color="black", lw=0.8)
    ax_main.set_ylabel("Rank IC")
    ax2.set_ylabel("Cumulative IC", color="steelblue")
    ax2.tick_params(axis="y", colors="steelblue")
    ax_main.set_title(f"{label} Rank IC  [CSI 300 universe]")
    h1, l1 = ax_main.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax_main.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
    ax_main.grid(alpha=0.3)
    mean_ic  = float(ic_vals.mean())
    icir     = mean_ic / float(ic_vals.std()) * np.sqrt(12) if ic_vals.std() > 0 else 0.0
    win_rate = float((ic_vals > 0).mean())
    n        = len(ic_vals)
    ax_tbl.axis("off")
    ax_tbl.set_title("IC Summary", fontsize=12, fontweight="bold", pad=15)
    tdata = [
        ["Mean Rank IC",    f"{mean_ic:.4f}"],
        ["Annualized ICIR", f"{icir:.2f}"],
        ["IC Win Rate",     f"{win_rate:.1%}"],
        ["Months",          str(n)],
    ]
    tbl = ax_tbl.table(
        cellText=tdata, colLabels=["Metric", "Value"],
        cellLoc="center", loc="center", bbox=[0, 0.25, 1, 0.55]
    )
    tbl.auto_set_font_size(False); tbl.set_fontsize(10)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("lightgray")
        if r == 0:
            cell.set_facecolor("#e8e8e8")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return mean_ic, icir, win_rate, n


def plot_decile(dec_df: pd.DataFrame, label: str, out_path: Path) -> None:
    fig, (ax_bar, ax_cum) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(f"{label} Decile Returns  [CSI 300]", fontweight="bold", fontsize=13)
    dec_cols   = [f"P{i}" for i in range(1, 11)]
    avg_ann    = dec_df[dec_cols].mean() * 12
    bar_colors = ["red"] + ["gray"] * 8 + ["steelblue"]
    ax_bar.bar(range(1, 11), avg_ann.values * 100, color=bar_colors)
    ax_bar.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax_bar.set_xlabel("Signal Decile (1=short side, 10=long side)")
    ax_bar.set_title("Decile Equal-Weight Return (Annualized)")
    ax_bar.set_xticks(range(1, 11))
    ax_bar.axhline(0, color="black", lw=0.8)
    ax_bar.grid(alpha=0.3, axis="y")
    cum_ls   = (1 + dec_df["long_short"]).cumprod()
    cum_long = (1 + dec_df["long"]).cumprod()
    cum_shrt = (1 + dec_df["short"]).cumprod()
    ax_cum.plot(dec_df.index, cum_ls,   color="black",     lw=1.8, label="Long-Short")
    ax_cum.plot(dec_df.index, cum_long, color="steelblue", lw=1.8, label="Long")
    ax_cum.plot(dec_df.index, cum_shrt, color="red",       lw=1.8, label="Short")
    ax_cum.axhline(1, color="black", lw=0.8, ls="--")
    ax_cum.set_title("Cumulative Long/Short Performance")
    ax_cum.set_xlabel("month_end")
    ax_cum.legend(); ax_cum.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

# ─────────────────────────────────────────────────────────────────────────────
# Step 3 — loop over factors
# ─────────────────────────────────────────────────────────────────────────────
print("\nStep 3: processing factors (CSI 300 universe) …")
summary_rows = []

for file_stem, short_name, label, style, direction in FACTORS:
    fpath = FACTOR_DIR / f"{file_stem}.parquet"
    if not fpath.exists():
        print(f"  SKIP {file_stem} — not found")
        continue

    print(f"\n  [{file_stem}]")
    fdf = pd.read_parquet(fpath)
    fdf["date"] = pd.to_datetime(fdf["date"])
    fdf = fdf[(fdf["date"] >= START) & (fdf["date"] <= END)].copy()
    fdf["month_end"] = fdf["date"] + pd.offsets.MonthEnd(0)

    monthly_sig = (
        fdf.sort_values("date")
        .groupby(["stock_cd", "month_end"])["alpha"]
        .last().reset_index()
        .rename(columns={"month_end": "factor_month", "alpha": "signal"})
    )
    monthly_sig["signal"] *= direction

    # filter to CSI 300 universe (use factor_month = the month the signal is observed)
    merged = (
        monthly_sig
        .merge(universe[["factor_month", "stock_cd"]], on=["stock_cd", "factor_month"], how="inner")
        .merge(monthly_rtn[["stock_cd", "factor_month", "monthly_return"]],
               on=["stock_cd", "factor_month"], how="inner")
    )

    n_pairs = len(merged)
    n_mo    = merged["factor_month"].nunique()
    avg_cs  = n_pairs / n_mo if n_mo > 0 else 0
    print(f"    pairs={n_pairs:,}  months={n_mo}  avg_cross-section={avg_cs:.0f}")

    if avg_cs < 20:
        print(f"    WARNING: avg cross-section {avg_cs:.0f} < 20, skipping.")
        continue

    # IC
    ic_df = compute_ic(merged)
    ic_df.reset_index().to_csv(TBL_DIR / f"{short_name}_monthly_ic.csv", index=False)
    mean_ic, icir, win_rate, n_ic = plot_ic(ic_df, label, FIG_DIR / f"{short_name}_ic.png")
    print(f"    IC={mean_ic:.4f}  ICIR={icir:.2f}  WR={win_rate:.1%}  N={n_ic}")

    # Decile
    dec_df = compute_decile_returns(merged)
    dec_df.reset_index().to_csv(TBL_DIR / f"{short_name}_decile_returns.csv", index=False)
    plot_decile(dec_df, label, FIG_DIR / f"{short_name}_decile.png")

    summary_rows.append({
        "factor":          short_name,
        "mean_rank_ic":    round(mean_ic, 4),
        "icir_annualized": round(icir, 2),
        "win_rate":        round(win_rate, 4),
        "n_months":        n_ic,
        "label":           label,
        "style":           style,
        "direction":       "larger better" if direction == 1 else "smaller better (sign flipped)",
    })

# ─────────────────────────────────────────────────────────────────────────────
# Step 4 — comparison chart + summary CSV
# ─────────────────────────────────────────────────────────────────────────────
print("\nStep 4: generating comparison chart and summary …")
summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(TBL_DIR / "factor_ic_summary.csv", index=False)

_cmp_configs = [
    ("mean_rank_ic",    "steelblue",    "Mean Rank IC",    None,  "factor_ic_comparison_mean_ic.png"),
    ("icir_annualized", "green",        "Annualized ICIR", None,  "factor_ic_comparison_icir.png"),
    ("win_rate",        "mediumpurple", "IC Win Rate",     "pct", "factor_ic_comparison_winrate.png"),
]
for col, color, title, fmt, fname in _cmp_configs:
    fig, ax = plt.subplots(figsize=(7, 6))
    sdf = summary_df.sort_values(col)
    y   = range(len(sdf))
    ax.barh(y, sdf[col].tolist(), color=color, alpha=0.85)
    ax.set_yticks(y)
    ax.set_yticklabels(sdf["label"].tolist(), fontsize=9)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title(f"Xingzheng Factors — {title}\nCSI 300 Universe (2016–2025)",
                 fontsize=12, fontweight="bold")
    ax.grid(alpha=0.3, axis="x")
    if fmt == "pct":
        ax.xaxis.set_major_formatter(mtick.PercentFormatter(xmax=1))
        ax.axvline(0.5, color="black", lw=0.8, ls="--")
    plt.tight_layout()
    fig.savefig(FIG_DIR / fname, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved {fname}")

# ─────────────────────────────────────────────────────────────────────────────
# Summary printout
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 70)
print("FACTOR IC SUMMARY — CSI 300 UNIVERSE")
print("=" * 70)
disp = summary_df.sort_values("mean_rank_ic", ascending=False)
print(disp[["label", "mean_rank_ic", "icir_annualized", "win_rate", "n_months"]].to_string(index=False))
print(f"\nAll outputs saved to: {OUT_DIR}")
