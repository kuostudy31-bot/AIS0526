# -*- coding:utf-8 -*-
import sys, io, posixpath, stat, paramiko, time, os
import pandas as pd
import pyarrow.parquet as pq

user_name = 'sftp15902193814'
passwd = 'xy888888'
host = '47.103.215.251'
SAVE_DIR = r'c:\Users\USER\Desktop\XINGZHENG\factors'

FACTORS = [
    'IVR_20D',
    'Close2MaxClose_240D',
    'BuyMinusSell_5D_Amount',
    'RealizedKurtosis_60D',
    'RealizedVolatility_60D',
    'rv_umd',
]

def find_files_by_name(sftp, filename, wd_dir='/StockManagement/signal'):
    matches = []
    def walk(dirpath):
        try:
            for entry in sftp.listdir_attr(dirpath):
                name = entry.filename
                if name in ('.', '..'): continue
                full = posixpath.join(dirpath, name)
                if stat.S_ISDIR(entry.st_mode):
                    walk(full)
                elif filename in name:
                    matches.append(full)
        except IOError:
            return
    walk(wd_dir)
    return sorted(matches)

def download_factor(factor):
    save_path = os.path.join(SAVE_DIR, f'{factor}.parquet')
    if os.path.exists(save_path):
        print(f'[{factor}] 已存在，跳過')
        return

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname=host, port=22, username=user_name, password=passwd, timeout=30)
    sftp = client.open_sftp()

    files = find_files_by_name(sftp, f'{factor}.parquet')
    if not files:
        print(f'[{factor}] 找不到檔案！')
        sftp.close(); client.close()
        return

    # 選擇新架（完整歷史），排除上架-2026
    target = files[-1]
    print(f'[{factor}] 下載: {target}')

    bio = io.BytesIO()
    start = time.perf_counter()
    with sftp.open(target, 'rb') as rf:
        while True:
            chunk = rf.read(32 * 1024)
            if not chunk: break
            bio.write(chunk)
    sftp.close(); client.close()

    elapsed = time.perf_counter() - start
    size_mb = bio.tell() / 1024 / 1024

    bio.seek(0)
    df = pq.read_table(bio).to_pandas().reset_index()
    df['date'] = pd.to_datetime(df['date'])
    df.to_parquet(save_path, index=False)

    print(f'[{factor}] 完成 | {size_mb:.1f} MB | {elapsed:.1f}s | {df["date"].min().date()} ~ {df["date"].max().date()} | {len(df):,} 筆')

total_start = time.perf_counter()
for i, factor in enumerate(FACTORS, 1):
    print(f'\n--- ({i}/{len(FACTORS)}) {factor} ---')
    try:
        download_factor(factor)
    except Exception as e:
        print(f'[{factor}] 錯誤: {e}')

total_elapsed = time.perf_counter() - total_start
print(f'\n全部完成，總耗時: {total_elapsed:.1f}s')
