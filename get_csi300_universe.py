# -*- coding: utf-8 -*-
"""
取得 CSI 300（滬深300）2016-01 ~ 2025-12 各截面月成分股清單
輸出：csi300_universe.parquet  (columns: date, stock_cd)
"""

import baostock as bs
import pandas as pd
from datetime import date
import sys

# ── 1. 生成所有截面月的月末日期 ──────────────────────────────────────
def month_end_dates(start='2016-01', end='2025-12'):
    dates = pd.date_range(start=start, end=end, freq='M')  # month-end
    return [d.strftime('%Y-%m-%d') for d in dates]

all_dates = month_end_dates()
print(f'共 {len(all_dates)} 個月末日期 ({all_dates[0]} ~ {all_dates[-1]})')

# ── 2. 登入 BaoStock ──────────────────────────────────────────────────
lg = bs.login()
if lg.error_code != '0':
    print(f'Login failed: {lg.error_msg}')
    sys.exit(1)

# ── 3. 逐月查詢 CSI 300 成分股 ────────────────────────────────────────
records = []
failed = []

for i, dt in enumerate(all_dates, 1):
    rs = bs.query_hs300_stocks(date=dt)
    if rs.error_code != '0':
        print(f'  [{i:03d}] {dt}  ERROR: {rs.error_msg}')
        failed.append(dt)
        continue

    data = rs.get_data()
    if data.empty:
        print(f'  [{i:03d}] {dt}  EMPTY')
        failed.append(dt)
        continue

    # BaoStock 回傳 sh.600000 / sz.000001 格式 → 轉成 600000.SH / 000001.SZ
    data['stock_cd'] = data['code'].apply(
        lambda x: x.split('.')[1] + '.' + x.split('.')[0].upper()
    )
    data['date'] = dt
    records.append(data[['date', 'stock_cd', 'code_name']].copy())

    if i % 12 == 0 or i == len(all_dates):
        pct = i / len(all_dates) * 100
        print(f'  [{i:03d}/{len(all_dates)}] {dt}  stocks={len(data)}  ({pct:.0f}%)')

bs.logout()

# ── 4. 整合 & 儲存 ────────────────────────────────────────────────────
if not records:
    print('無資料，請檢查網路連線')
    sys.exit(1)

df = pd.concat(records, ignore_index=True)
df['date'] = pd.to_datetime(df['date'])

valid_months = df['date'].nunique()
print(f'\n有效截面月數：{valid_months}（共查詢 {len(all_dates)} 個月，失敗 {len(failed)} 個）')
print(f'總筆數：{len(df):,}  |  平均每月 {len(df)/valid_months:.0f} 支')

if failed:
    print(f'失敗月份：{failed}')

# 僅保留 date, stock_cd（分析用）
out = df[['date', 'stock_cd']].drop_duplicates().sort_values(['date', 'stock_cd']).reset_index(drop=True)
out_path = r'C:\Users\USER\Desktop\XINGZHENG\csi300_universe.parquet'
out.to_parquet(out_path, index=False)
print(f'\n已儲存：{out_path}')
print(out.head(10).to_string())
