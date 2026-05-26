# AIS0526 — Quantitative Equity Factor Analysis

CSI 300 universe factor research using price-volume signals sourced from Xingzheng Securities (兴证金工).

---

## Repository Structure

```
AIS0526/
│
├── factors_full/                  # Full factor library (27 parquet files, ~100–130 MB each)
├── factors_effective/             # 13 adopted factors (subset of factors_full)
│
├── outputs0526/                   # ★ Latest research (2026-05-26)
│   ├── analysis_csi300.py         # Main factor analysis script
│   ├── run_new_factors.py         # Runner for new factor batch
│   ├── build_report.py            # Report generation script
│   ├── figures/                   # IC bar charts & decile return plots
│   ├── tables/                    # Per-factor monthly IC, decile returns, summary CSV
│   ├── Factor_Analysis_Report_0526.md
│   └── Xingzheng_Factor_Analysis_Report_0526.docx
│
├── outputs0522/                   # Prior week's research (2026-05-22)
│   ├── figures/
│   ├── tables/
│   ├── Meeting_Agenda / Meeting_Minutes (.docx)
│   └── Quant_Equity_Project_Revision_Xingzheng_Factors_EN.docx
│
├── 【兴证金工】sftp因子数据下载/    # Download scripts & factor data dictionary from Xingzheng
│
├── download_factor.py             # Single-factor downloader
├── download_batch.py              # Batch downloader
├── get_csi300_universe.py         # CSI 300 constituent universe builder
├── check_factor_daterange.py      # Verify factor date coverage
├── csi300_universe.parquet        # CSI 300 universe (cached)
└── factor_list.txt                # Full candidate factor list
```

> **Note:** `factors_full/` and `factors_effective/` are excluded from git (`.gitignore`) due to file size (each parquet > 100 MB).

---

## Factor Selection

25 price-volume factors were evaluated on the CSI 300 universe (119 monthly periods).  
13 factors were adopted based on IC, ICIR, and win rate criteria.

### Adopted Factors (13)

| Factor | Style | Mean Rank IC | Ann. ICIR | Win Rate |
|--------|-------|:------------:|:---------:|:--------:|
| Buy-Sell Flow 5D | Flow | 0.2992 | 7.59 | 98.3% |
| Close/MaxClose 240D | Reversal | 0.4157 | 6.19 | 93.3% |
| RV UMD | Alternative | 0.3939 | 11.69 | 99.2% |
| IV Rank 20D | Volatility | 0.1358 | 2.72 | 82.4% |
| GMM Mean | Alternative | 0.0435 | 1.70 | 70.6% |
| GMM Mean Dif | Alternative | 0.0353 | 1.29 | 68.1% |
| Idiosync. Vol (FF) 20D | Volatility | 0.0676 | 1.26 | 63.9% |
| Avg Turnover 20D | Liquidity | 0.0767 | 1.16 | 64.7% |
| Turnover-Close Corr 20D | Liquidity | 0.0477 | 1.15 | 63.9% |
| Volatility CV 20D | Volatility | 0.0375 | 1.10 | 60.5% |
| Max Return 20D | Lottery | 0.0487 | 0.92 | 59.7% |
| Realized Skewness 60D | Skewness | 0.0286 | 0.78 | 61.3% |
| Vol Entropy | Volatility | 0.0149 | 0.67 | 57.1% |

### Non-Adopted Factors (12)

| Factor | Style | Mean Rank IC | Ann. ICIR | Win Rate |
|--------|-------|:------------:|:---------:|:--------:|
| 20D Price Bias | Reversal | 0.0105 | 0.20 | 49.6% |
| VSA Ratio | Alternative | 0.0084 | 0.21 | 52.1% |
| Flash Crash Prob | Risk | 0.0093 | 0.32 | 52.1% |
| Amihud Illiquidity 20D | Liquidity | −0.0162 | −0.41 | 46.2% |
| 1D Return (Momentum) | Momentum | −0.0207 | −0.44 | 45.4% |
| Realized Kurtosis 60D | Lottery | 0.0172 | 0.43 | 54.6% |
| Realized Skew | Skewness | 0.0198 | 0.73 | 51.3% |
| TE V2R | Alternative | 0.0223 | 0.55 | 58.0% |
| NOS GS | Alternative | 0.0309 | 0.65 | 53.8% |
| Vol Max/Mean | Volatility | 0.0316 | 0.82 | 57.1% |
| CutVol Entropy | Volatility | 0.0003 | 0.01 | 49.6% |
| Realized Volatility 60D | Volatility | 0.0194 | 0.25 | 48.7% |

---

## Data Source

Factor data downloaded via SFTP from **Xingzheng Securities (兴证金工)**.  
See `【兴证金工】sftp因子数据下载/` for download scripts and the official factor data dictionary.
