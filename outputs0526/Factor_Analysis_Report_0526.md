# Xingzheng Quantitative Factor Library — Single-Factor Analysis Report

**Date:** 2026-05-26  
**Analysis Window:** 2016-01-01 — 2025-11-30 (119 calendar months)  
**Investment Universe:** CSI 300 constituents (source: `csi300_universe.parquet`, exactly 300 stocks/month, covering 2016-01 through 2025-11)  
**Excluded Factors:** `RealizedVolatility_20D` (data ends 2024-03-29), `SmallTradeFlow_1D` (data ends 2021-09-10)  
**Universe Note:** Official CSI 300 monthly constituent lists are joined on `factor_month` (month-end date) to eliminate selection bias that would arise from constructing the universe from the factor itself.

---

## 1. IC Methodology

Each month, **Spearman Rank IC** is computed cross-sectionally across CSI 300 constituents:

```
RankIC_t = corr(rank(signal_i,t), rank(return_i,t+1))
```

- `signal_i,t`: factor value of stock i on the last trading day of month t (month-end snapshot)
- `return_i,t+1`: compounded return of stock i in month t+1, derived from daily RTN_1D: `∏(1+r_daily) − 1`
- For "smaller-is-better" factors, the signal is pre-multiplied by −1 so that a positive IC always indicates the correct factor direction
- IC bar charts: **green** bars for positive IC months, **red** bars for negative; blue line = cumulative IC

---

## 2. Single-Factor IC Summary — CSI 300 Universe (25 Factors)

Sorted by mean Rank IC (descending):

| Factor | Style | Direction | Mean Rank IC | Ann. ICIR | IC Win Rate |
|---|---|:---:|---:|---:|---:|
| Close/MaxClose 240D | Reversal | smaller better | **0.4157** | 6.19 | 93.3% |
| RV UMD | Alternative | smaller better | **0.3939** | **11.69** | **99.2%** |
| Buy-Sell Flow 5D | Flow | larger better | **0.2992** | 7.59 | **98.3%** |
| IV Rank 20D | Volatility | larger better | 0.1358 | 2.72 | 82.4% |
| Avg Turnover 20D | Liquidity | smaller better | 0.0767 | 1.16 | 64.7% |
| Idiosync. Vol (FF) 20D | Volatility | smaller better | 0.0676 | 1.26 | 63.9% |
| Max Return 20D | Lottery | smaller better | 0.0487 | 0.92 | 59.7% |
| Turnover-Close Corr 20D | Liquidity | smaller better | 0.0477 | 1.15 | 63.9% |
| GMM Mean | Alternative | larger better | 0.0435 | 1.70 | 70.6% |
| Volatility CV 20D | Volatility | smaller better | 0.0375 | 1.10 | 60.5% |
| GMM Mean Dif | Alternative | larger better | 0.0353 | 1.29 | 68.1% |
| Vol Max/Mean | Volatility | larger better | 0.0316 | 0.82 | 57.1% |
| NOS GS | Alternative | larger better | 0.0309 | 0.65 | 53.8% |
| Realized Skewness 60D | Skewness | smaller better | 0.0286 | 0.78 | 61.3% |
| TE V2R | Alternative | larger better | 0.0223 | 0.55 | 58.0% |
| Realized Volatility 60D | Volatility | larger better | 0.0194 | 0.25 | 48.7% |
| Realized Skew | Skewness | larger better | 0.0198 | 0.73 | 51.3% |
| Realized Kurtosis 60D | Lottery | smaller better | 0.0172 | 0.43 | 54.6% |
| Vol Entropy | Volatility | larger better | 0.0149 | 0.67 | 57.1% |
| 20D Price Bias | Reversal | smaller better | 0.0105 | 0.20 | 49.6% |
| Flash Crash Prob | Risk | larger better | 0.0093 | 0.32 | 52.1% |
| VSA Ratio | Alternative | larger better | 0.0084 | 0.21 | 52.1% |
| CutVol Entropy | Volatility | larger better | 0.0003 | 0.01 | 49.6% |
| Amihud Illiquidity 20D | Liquidity | larger better | −0.0162 | −0.41 | 46.2% |
| 1D Return (Momentum) | Momentum | larger better | −0.0207 | −0.44 | 45.4% |

> Ann. ICIR = mean(IC) / std(IC) × √12; Win Rate = fraction of months with IC > 0.

---

## 3. Factor Descriptions

### 3.1 Reversal / Lottery

#### Close/MaxClose 240D — *smaller better* ★ Highest Mean IC
- **Economic Rationale:** Ratio of current closing price to the maximum closing price over the past 240 trading days. A lower value indicates the stock is trading far below its recent peak — a strong mean-reversion signal.
- **CSI 300 Results:** Mean IC = 0.4157, Ann. ICIR = 6.19, Win Rate = 93.3%. The strongest factor by absolute mean IC in this library.
- **Intuition:** Blue-chip stocks that have significantly underperformed over the past year exhibit persistent mean reversion at the monthly frequency; the 240-day window captures medium-term oversold conditions.

#### Max Return 20D — *smaller better*
- **Economic Rationale:** Maximum single-day return over the past 20 trading days; measures lottery-stock characteristics (lottery demand, Bali et al. 2011).
- **CSI 300 Results:** Mean IC = 0.0487, Ann. ICIR = 0.92, Win Rate = 59.7%.

#### Realized Kurtosis 60D — *smaller better*
- **Economic Rationale:** Realized kurtosis of daily returns over the past 60 days. High kurtosis implies frequent extreme tail events, analogous to lottery-like payoffs.
- **CSI 300 Results:** Mean IC = 0.0172, Ann. ICIR = 0.43, Win Rate = 54.6%. Marginally effective.

#### 20D Price Bias — *smaller better*
- **Economic Rationale:** (Price − MA20) / MA20; measures short-term overbought/oversold deviation.
- **CSI 300 Results:** Mean IC = 0.0105, Ann. ICIR = 0.20, Win Rate = 49.6%. Essentially ineffective at the monthly horizon.

---

### 3.2 Capital Flow

#### Buy-Sell Flow 5D — *larger better* ★ 2nd Highest ICIR
- **Economic Rationale:** Net difference between active buy and active sell volume (in RMB) over the past 5 trading days; captures the directional behavior of institutional and large-order flows.
- **CSI 300 Results:** Mean IC = 0.2992, Ann. ICIR = 7.59, Win Rate = 98.3%. Effective in almost every month — the second-highest win rate in the library.
- **Intuition:** Strong net inflow into large-cap stocks persists and predicts positive forward returns, reflecting the growing institutionalization of A-share markets.

---

### 3.3 Momentum

#### 1D Return (Momentum) — *larger better* ⚠️ Negative IC
- **Economic Rationale:** Single-day return on the last trading day of the month.
- **CSI 300 Results:** Mean IC = −0.0207, Ann. ICIR = −0.44, Win Rate = 45.4%. No predictive power at monthly frequency (neither momentum nor reversal); recommend exclusion from monthly factor sets.

---

### 3.4 Liquidity / Turnover

#### Avg Turnover 20D — *smaller better*
- **Economic Rationale:** Average daily turnover rate over the past 20 days; measures investor attention and speculative intensity.
- **CSI 300 Results:** Mean IC = 0.0767, Ann. ICIR = 1.16, Win Rate = 64.7%. Attention-driven overpricing persists in large-cap stocks.

#### Turnover-Close Corr 20D — *smaller better*
- **Economic Rationale:** Pearson correlation between daily turnover and closing price over the past 20 days; measures volume-price divergence.
- **CSI 300 Results:** Mean IC = 0.0477, Ann. ICIR = 1.15, Win Rate = 63.9%.

#### Amihud Illiquidity 20D — *larger better* ⚠️ Negative IC
- **Economic Rationale:** Amihud (2002) illiquidity ratio = |daily return| / trading volume; measures price impact per unit of volume.
- **CSI 300 Results:** Mean IC = −0.0162, Ann. ICIR = −0.41, Win Rate = 46.2%.
- **Important Note:** The positive IC (ICIR = 1.32) reported under the full-market universe was entirely a selection-bias artifact: constructing the universe as "the 300 least liquid stocks" mechanically imposed a positive correlation between ILLIQ and forward returns. Switching to the official CSI 300 list eliminates this bias and reveals the true (near-zero, slightly negative) relationship.

---

### 3.5 Volatility

#### IV Rank 20D — *larger better*
- **Economic Rationale:** Implied volatility percentile rank over the past 20 days (IV Rank). A high rank means current IV is elevated relative to recent history, often coinciding with market uncertainty spikes.
- **CSI 300 Results:** Mean IC = 0.1358, Ann. ICIR = 2.72, Win Rate = 82.4%. Strong and stable signal; high-IV-rank large-caps significantly outperform going forward.

#### Idiosync. Vol (FF) 20D — *smaller better*
- **Economic Rationale:** Idiosyncratic volatility estimated from Fama-French three-factor residuals (low-volatility anomaly, Ang et al. 2006).
- **CSI 300 Results:** Mean IC = 0.0676, Ann. ICIR = 1.26, Win Rate = 63.9%.

#### Volatility CV 20D — *smaller better*
- **Economic Rationale:** Coefficient of variation (std/mean) of daily volatility over the past 20 days; measures relative dispersion of the volatility process itself.
- **CSI 300 Results:** Mean IC = 0.0375, Ann. ICIR = 1.10, Win Rate = 60.5%.

#### Vol Max/Mean — *larger better*
- **CSI 300 Results:** Mean IC = 0.0316, Ann. ICIR = 0.82, Win Rate = 57.1%. Weakly effective.

#### Vol Entropy — *larger better*
- **CSI 300 Results:** Mean IC = 0.0149, Ann. ICIR = 0.67, Win Rate = 57.1%. Marginally effective.

#### Realized Volatility 60D — *larger better*
- **Economic Rationale:** Annualized realized volatility computed over the past 60 trading days.
- **CSI 300 Results:** Mean IC = 0.0194, Ann. ICIR = 0.25, Win Rate = 48.7%. Essentially ineffective.

#### CutVol Entropy — *larger better* ⚠️ Essentially zero
- **CSI 300 Results:** Mean IC = 0.0003, Ann. ICIR = 0.01, Win Rate = 49.6%. Indistinguishable from random; recommend exclusion.

---

### 3.6 Skewness

#### Realized Skewness 60D — *smaller better*
- **Economic Rationale:** Realized skewness of daily returns over the past 60 days. Right-skewed stocks are overpriced due to lottery demand (Harvey & Siddique 2000).
- **CSI 300 Results:** Mean IC = 0.0286, Ann. ICIR = 0.78, Win Rate = 61.3%.

#### Realized Skew — *larger better*
- **CSI 300 Results:** Mean IC = 0.0198, Ann. ICIR = 0.73, Win Rate = 51.3%. Weak signal (uses a different skewness convention from Realized Skewness 60D).

---

### 3.7 Alternative / Statistical

#### RV UMD — *smaller better* ★ Highest ICIR (11.69)
- **Economic Rationale:** Upside Realized Volatility minus Downside Realized Volatility (Up Minus Down RV); measures asymmetry of the volatility process. Stocks with lower RV UMD (downside vol > upside vol) earn higher subsequent returns, potentially reflecting systematic underpricing driven by risk-aversion-induced selling.
- **CSI 300 Results:** Mean IC = 0.3939, Ann. ICIR = **11.69**, Win Rate = **99.2%**. The strongest factor in the library by ICIR — only 1 out of 119 months had a negative IC. Exceptionally stable.

#### GMM Mean — *larger better*
- **Economic Rationale:** Mean parameter of the Gaussian Mixture Model fitted to the daily return distribution; captures the location of the return distribution.
- **CSI 300 Results:** Mean IC = 0.0435, Ann. ICIR = 1.70, Win Rate = 70.6%.

#### GMM Mean Dif — *larger better*
- **Economic Rationale:** Period-over-period change in the GMM mean parameter; captures dynamic shifts in the return distribution.
- **CSI 300 Results:** Mean IC = 0.0353, Ann. ICIR = 1.29, Win Rate = 68.1%.

#### NOS GS — *larger better*
- **CSI 300 Results:** Mean IC = 0.0309, Ann. ICIR = 0.65, Win Rate = 53.8%. Low coverage within CSI 300 (~57 stocks/month) weakens the signal.

#### TE V2R — *larger better*
- **CSI 300 Results:** Mean IC = 0.0223, Ann. ICIR = 0.55, Win Rate = 58.0%. Borderline effective.

#### VSA Ratio — *larger better*
- **CSI 300 Results:** Mean IC = 0.0084, Ann. ICIR = 0.21, Win Rate = 52.1%. Essentially ineffective.

#### Flash Crash Prob — *larger better*
- **CSI 300 Results:** Mean IC = 0.0093, Ann. ICIR = 0.32, Win Rate = 52.1%. Very weak; limited cross-sectional variation among large-caps.

---

## 4. Key Findings

### 4.1 Effective Factors (Ann. ICIR > 1)

| Factor | Ann. ICIR | Mean IC | Win Rate |
|---|---:|---:|---:|
| RV UMD | **11.69** | 0.3939 | 99.2% |
| Buy-Sell Flow 5D | **7.59** | 0.2992 | 98.3% |
| Close/MaxClose 240D | 6.19 | 0.4157 | 93.3% |
| IV Rank 20D | 2.72 | 0.1358 | 82.4% |
| GMM Mean | 1.70 | 0.0435 | 70.6% |
| GMM Mean Dif | 1.29 | 0.0353 | 68.1% |
| Idiosync. Vol (FF) 20D | 1.26 | 0.0676 | 63.9% |
| Avg Turnover 20D | 1.16 | 0.0767 | 64.7% |
| Turnover-Close Corr 20D | 1.15 | 0.0477 | 63.9% |
| Volatility CV 20D | 1.10 | 0.0375 | 60.5% |

### 4.2 Weakly Effective Factors (0.5 ≤ Ann. ICIR < 1)

| Factor | Ann. ICIR | Mean IC | Win Rate |
|---|---:|---:|---:|
| Max Return 20D | 0.92 | 0.0487 | 59.7% |
| Vol Max/Mean | 0.82 | 0.0316 | 57.1% |
| Realized Skewness 60D | 0.78 | 0.0286 | 61.3% |
| Realized Skew | 0.73 | 0.0198 | 51.3% |
| Vol Entropy | 0.67 | 0.0149 | 57.1% |
| NOS GS | 0.65 | 0.0309 | 53.8% |
| TE V2R | 0.55 | 0.0223 | 58.0% |

### 4.3 Ineffective Factors (Ann. ICIR < 0.5 or negative)

| Factor | Ann. ICIR | Note |
|---|---:|---|
| Realized Kurtosis 60D | 0.43 | Weak |
| Flash Crash Prob | 0.32 | Very weak |
| Realized Volatility 60D | 0.25 | Essentially zero |
| VSA Ratio | 0.21 | Essentially zero |
| 20D Price Bias | 0.20 | Monthly reversal absent in large-caps |
| CutVol Entropy | 0.01 | Random — recommend exclusion |
| Amihud Illiquidity 20D | **−0.41** | Positive full-market IC was a selection-bias artifact |
| 1D Return (Momentum) | **−0.44** | No monthly predictability — recommend exclusion |

### 4.4 Summary

1. **Three new factors dominate the rankings**  
   RV UMD (ICIR = 11.69), Buy-Sell Flow 5D (ICIR = 7.59), and Close/MaxClose 240D (ICIR = 6.19) far outperform all previously analyzed factors. All three achieve win rates above 93% and are recommended as primary signals for monthly rebalancing strategies within CSI 300.

2. **RV UMD is the strongest single factor in this library**  
   IC positive in 118 out of 119 months (win rate 99.2%). Stocks where downside volatility consistently exceeds upside volatility are persistently underpriced within CSI 300, likely reflecting systematic risk-aversion-driven selling pressure.

3. **Capital flow (Buy-Sell Flow 5D) is a distinctive A-share alpha signal**  
   ICIR = 7.59 demonstrates that institutional order-flow direction has extremely strong and persistent monthly predictability, consistent with the rising institutionalization of A-share markets.

4. **GMM family and IV Rank remain effective secondary signals**  
   GMM Mean (ICIR = 1.70), GMM Mean Dif (ICIR = 1.29), and IV Rank 20D (ICIR = 2.72) all exceed the ICIR = 1 threshold and can serve as complementary weights in a multi-factor composite.

5. **ILLIQ and RTN_1D confirmed ineffective**  
   Both show negative ICIR. ILLIQ's positive full-market IC was entirely a selection-bias artifact; RTN_1D exhibits neither momentum nor reversal at the monthly horizon.

---

## 5. File Index

### figures/
| File | Content |
|---|---|
| `factor_ic_comparison_mean_ic.png` | Cross-factor mean Rank IC comparison (ascending) |
| `factor_ic_comparison_icir.png` | Cross-factor Ann. ICIR comparison (ascending) |
| `factor_ic_comparison_winrate.png` | Cross-factor IC Win Rate comparison (ascending) |
| `<factor>_ic.png` | Monthly Rank IC bar chart (green=positive, red=negative) + cumulative IC + summary table |
| `<factor>_decile.png` | Decile annualized returns bar chart + cumulative L/S/Long/Short NAV curves |

### tables/
| File | Content |
|---|---|
| `factor_ic_summary.csv` | IC summary statistics for all 25 factors (CSI 300 universe) |
| `<factor>_monthly_ic.csv` | Monthly Rank IC time series per factor |
| `<factor>_decile_returns.csv` | Monthly decile return series per factor (incl. long-short) |

### Scripts
| File | Content |
|---|---|
| `analysis_csi300.py` | **Main script**: CSI 300 universe, full 25-factor pipeline |
| `run_new_factors.py` | Incremental script: run new factors without re-running the full pipeline |
| `build_report.py` | Word report generator (outputs `兴证价量因子分析报告_0526.docx`) |
| `build_report_en.py` | English Word report generator (outputs `Xingzheng_Factor_Analysis_Report_0526.docx`) |

---

## 6. Methodology Notes

- **Universe:** `csi300_universe.parquet` (official CSI 300 monthly constituent lists, exactly 300 stocks/month); joined on `factor_month` (month-end date) to eliminate factor-driven selection bias.
- **Month-end signal:** Last valid trading day's factor value per stock per month (`last()` aggregation after sorting by date).
- **Monthly return:** Compounded daily RTN_1D within each calendar month: `∏(1+r_daily) − 1`; signal in month t predicts return in month t+1.
- **IC validity threshold:** Skip if cross-section < 30 stocks (never triggered — CSI 300 always provides ~300 observations/month).
- **Decile construction:** Equal-frequency deciles (`qcut`), equal-weighted within each decile; P1 = short side (lowest signal), P10 = long side (highest signal); minimum 50 valid observations required.
- **Analysis window:** 2016-01-01 to 2025-11-30, 119 months (constrained by CSI 300 constituent file coverage).
- **Direction convention:** "Smaller-is-better" factors are multiplied by −1 before IC computation; reported as `smaller better (sign flipped)` or `larger better` in all output tables.
