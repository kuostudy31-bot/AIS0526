"""
run_new_factors.py — process 6 new factors and update all outputs.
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
FIG_DIR    = Path(__file__).parent / "figures"
TBL_DIR    = Path(__file__).parent / "tables"
START, END = "2016-01-01", "2025-12-31"

NEW_FACTORS = [
    ("BuyMinusSell_5D_Amount", "buy_sell_flow_5d",  "Buy-Sell Flow 5D",        "Flow",        +1),
    ("Close2MaxClose_240D",    "close2max_240d",     "Close/MaxClose 240D",     "Reversal",    -1),
    ("IVR_20D",                "ivr_20d",            "IV Rank 20D",             "Volatility",  +1),
    ("RealizedKurtosis_60D",   "realized_kurt_60d",  "Realized Kurtosis 60D",   "Lottery",     -1),
    ("RealizedVolatility_60D", "realized_vol_60d",   "Realized Volatility 60D", "Volatility",  +1),
    ("rv_umd",                 "rv_umd",             "RV UMD",                  "Alternative", -1),
]

# ── universe ──────────────────────────────────────────────────────────────────
print("Loading CSI 300 universe ...")
universe = pd.read_parquet(BASE / "csi300_universe.parquet")
universe["date"] = pd.to_datetime(universe["date"])
universe = universe.rename(columns={"date": "factor_month"})

# ── monthly returns ───────────────────────────────────────────────────────────
print("Building monthly returns ...")
rtn = pd.read_parquet(FACTOR_DIR / "RTN_1D.parquet")
rtn["date"] = pd.to_datetime(rtn["date"])
rtn = rtn[(rtn["date"] >= START) & (rtn["date"] <= END)].copy()
rtn["month_end"] = rtn["date"] + pd.offsets.MonthEnd(0)
rtn["gross"] = 1.0 + rtn["alpha"]
monthly_rtn = (
    rtn.groupby(["stock_cd", "month_end"])["gross"]
    .prod().sub(1).reset_index()
    .rename(columns={"gross": "monthly_return", "month_end": "factor_month"})
)

# ── helpers ───────────────────────────────────────────────────────────────────
def compute_ic(merged):
    rows = []
    for month, grp in merged.groupby("factor_month"):
        v = grp[["signal", "monthly_return"]].dropna()
        if len(v) < 30:
            continue
        ic, _ = stats.spearmanr(v["signal"], v["monthly_return"])
        rows.append({"month_end": month, "IC": ic})
    return pd.DataFrame(rows).set_index("month_end").sort_index()

def plot_ic(ic_df, label, out_path):
    ic_vals  = ic_df["IC"].values
    mean_ic  = float(ic_vals.mean())
    icir     = mean_ic / float(ic_vals.std()) * np.sqrt(12) if ic_vals.std() > 0 else 0.0
    win_rate = float((ic_vals > 0).mean())
    n        = len(ic_vals)
    fig, (ax_main, ax_tbl) = plt.subplots(1, 2, figsize=(14, 5),
                                           gridspec_kw={"width_ratios": [3, 1]})
    ax2 = ax_main.twinx()
    months = ic_df.index
    colors = ["green" if v >= 0 else "red" for v in ic_vals]
    ax_main.bar(months, ic_vals, width=20, alpha=0.6, color=colors, label="Monthly Rank IC")
    ax2.plot(months, ic_vals.cumsum(), color="steelblue", lw=1.8, label="Cumulative IC")
    ax_main.axhline(0, color="black", lw=0.8)
    ax_main.set_ylabel("Rank IC")
    ax2.set_ylabel("Cumulative IC", color="steelblue")
    ax2.tick_params(axis="y", colors="steelblue")
    ax_main.set_title(f"{label} Rank IC")
    h1, l1 = ax_main.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax_main.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
    ax_main.grid(alpha=0.3)
    ax_tbl.axis("off")
    ax_tbl.set_title("IC Summary", fontsize=12, fontweight="bold", pad=15)
    tdata = [
        ["Mean Rank IC",    f"{mean_ic:.4f}"],
        ["Annualized ICIR", f"{icir:.2f}"],
        ["IC Win Rate",     f"{win_rate:.1%}"],
        ["Months",          str(n)],
    ]
    tbl = ax_tbl.table(cellText=tdata, colLabels=["Metric", "Value"],
                       cellLoc="center", loc="center", bbox=[0, 0.25, 1, 0.55])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("lightgray")
        if r == 0:
            cell.set_facecolor("#e8e8e8")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return mean_ic, icir, win_rate, n

def compute_decile(merged):
    rows = []
    for month, grp in merged.groupby("factor_month"):
        v = grp[["signal", "monthly_return"]].dropna()
        if len(v) < 50:
            continue
        v = v.copy()
        v["decile"] = pd.qcut(v["signal"], 10, labels=False, duplicates="drop") + 1
        dr = v.groupby("decile")["monthly_return"].mean()
        row = {"month_end": month}
        for d in range(1, 11):
            row[f"P{d}"] = dr.get(d, np.nan)
        row["long"]       = dr.get(10, np.nan)
        row["short"]      = dr.get(1, np.nan)
        row["long_short"] = row["long"] - row["short"]
        rows.append(row)
    return pd.DataFrame(rows).set_index("month_end").sort_index()

def plot_decile(dec_df, label, out_path):
    fig, (ax_bar, ax_cum) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(f"{label} Decile Returns", fontweight="bold", fontsize=13)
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
    ax_cum.legend()
    ax_cum.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

# ── process each new factor ───────────────────────────────────────────────────
new_rows = []
for file_stem, short_name, label, style, direction in NEW_FACTORS:
    print(f"\n[{file_stem}]")
    fdf = pd.read_parquet(FACTOR_DIR / f"{file_stem}.parquet")
    fdf["date"] = pd.to_datetime(fdf["date"])
    fdf = fdf[(fdf["date"] >= START) & (fdf["date"] <= END)].copy()
    fdf["month_end"] = fdf["date"] + pd.offsets.MonthEnd(0)
    sig = (
        fdf.sort_values("date")
        .groupby(["stock_cd", "month_end"])["alpha"]
        .last().reset_index()
        .rename(columns={"month_end": "factor_month", "alpha": "signal"})
    )
    sig["signal"] *= direction

    merged = (
        sig.merge(universe[["factor_month", "stock_cd"]], on=["stock_cd", "factor_month"], how="inner")
           .merge(monthly_rtn[["stock_cd", "factor_month", "monthly_return"]], on=["stock_cd", "factor_month"], how="inner")
    )
    avg_cs = len(merged) / merged["factor_month"].nunique()
    print(f"  avg cross-section={avg_cs:.0f}")

    ic_df = compute_ic(merged)
    ic_df.reset_index().to_csv(TBL_DIR / f"{short_name}_monthly_ic.csv", index=False)
    mean_ic, icir, win_rate, n = plot_ic(ic_df, label, FIG_DIR / f"{short_name}_ic.png")
    print(f"  IC={mean_ic:.4f}  ICIR={icir:.2f}  WR={win_rate:.1%}  N={n}")

    dec_df = compute_decile(merged)
    dec_df.reset_index().to_csv(TBL_DIR / f"{short_name}_decile_returns.csv", index=False)
    plot_decile(dec_df, label, FIG_DIR / f"{short_name}_decile.png")

    new_rows.append({
        "factor":          short_name,
        "mean_rank_ic":    round(mean_ic, 4),
        "icir_annualized": round(icir, 2),
        "win_rate":        round(win_rate, 4),
        "n_months":        n,
        "label":           label,
        "style":           style,
        "direction":       "larger better" if direction == 1 else "smaller better (sign flipped)",
    })

# ── append to summary CSV ─────────────────────────────────────────────────────
print("\nUpdating factor_ic_summary.csv ...")
summ = pd.read_csv(TBL_DIR / "factor_ic_summary.csv")
new_df = pd.DataFrame(new_rows)
summ = pd.concat([summ, new_df], ignore_index=True)
summ.to_csv(TBL_DIR / "factor_ic_summary.csv", index=False)
print(f"  Total factors: {len(summ)}")

# ── regenerate comparison charts ──────────────────────────────────────────────
print("\nRegenerating comparison charts ...")
_cmp_configs = [
    ("mean_rank_ic",    "steelblue",    "Mean Rank IC",    None,  "factor_ic_comparison_mean_ic.png"),
    ("icir_annualized", "green",        "Annualized ICIR", None,  "factor_ic_comparison_icir.png"),
    ("win_rate",        "mediumpurple", "IC Win Rate",     "pct", "factor_ic_comparison_winrate.png"),
]
for col, color, title, fmt, fname in _cmp_configs:
    fig, ax = plt.subplots(figsize=(7, 7))
    sdf = summ.sort_values(col)
    y   = range(len(sdf))
    ax.barh(y, sdf[col].tolist(), color=color, alpha=0.85)
    ax.set_yticks(y)
    ax.set_yticklabels(sdf["label"].tolist(), fontsize=8.5)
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

print("\nDone.")
