# -*- coding:utf-8 -*-
import sys, io, posixpath, stat, paramiko, time
import pandas as pd
import pyarrow.parquet as pq

user_name = 'sftp15902193814'
passwd = 'xy888888'
host = '47.103.215.251'
SAVE_DIR = r'c:\Users\USER\Desktop\XINGZHENG\factors'

def find_files_by_name(filename, wd_dir='/StockManagement/signal'):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname=host, port=22, username=user_name, password=passwd, timeout=30)
    sftp = client.open_sftp()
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
    sftp.close(); client.close()
    return sorted(matches)

def download_and_save(remote_path, save_path):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname=host, port=22, username=user_name, password=passwd, timeout=30)
    sftp = client.open_sftp()
    bio = io.BytesIO()
    start = time.perf_counter()
    bytes_dl = 0
    last_print = start
    with sftp.open(remote_path, 'rb') as rf:
        while True:
            chunk = rf.read(32 * 1024)
            if not chunk: break
            bio.write(chunk)
            bytes_dl += len(chunk)
            now = time.perf_counter()
            if now - last_print >= 5:
                print(f'  已下載 {bytes_dl/1024/1024:.1f} MB，耗時 {now-start:.1f}s')
                last_print = now
    sftp.close(); client.close()
    elapsed = time.perf_counter() - start
    print(f'  下載完成，{bytes_dl/1024/1024:.1f} MB，耗時 {elapsed:.1f}s')
    bio.seek(0)
    df = pq.read_table(bio).to_pandas().reset_index()
    df['date'] = pd.to_datetime(df['date'])
    df.to_parquet(save_path, index=False)
    print(f'  已儲存至: {save_path}')
    print(f'  日期範圍: {df["date"].min().date()} ~ {df["date"].max().date()}')
    print(f'  總筆數: {len(df):,}')
    return df

factor = 'RTN_1D'
print(f'搜尋 {factor}.parquet ...')
files = find_files_by_name(f'{factor}.parquet')
print(f'找到: {files}')

# 選擇新架（完整歷史）：sorted 後 新架 排在最後
target = files[-1]
print(f'\n下載完整歷史資料: {target}')

import os
save_path = os.path.join(SAVE_DIR, f'{factor}.parquet')
df = download_and_save(target, save_path)
print(f'\n完成！')
