# -*- coding:utf-8 -*-
import sys, io, posixpath, stat, paramiko, time
import pandas as pd
import pyarrow.parquet as pq

user_name = 'sftp15902193814'
passwd = 'xy888888'
host = '47.103.215.251'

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

def get_date_range(remote_path):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname=host, port=22, username=user_name, password=passwd, timeout=30)
    sftp = client.open_sftp()
    bio = io.BytesIO()
    with sftp.open(remote_path, 'rb') as rf:
        while True:
            chunk = rf.read(32 * 1024)
            if not chunk: break
            bio.write(chunk)
    sftp.close(); client.close()
    bio.seek(0)
    df = pq.read_table(bio).to_pandas().reset_index()
    df['date'] = pd.to_datetime(df['date'])
    return df['date'].min(), df['date'].max(), len(df)

factor = 'BP_LR'
print(f'搜尋 {factor}.parquet ...')
files = find_files_by_name(f'{factor}.parquet')
print(f'找到 {len(files)} 個檔案: {files}')

for f in files:
    print(f'\n下載: {f}')
    d_min, d_max, rows = get_date_range(f)
    print(f'  日期範圍: {d_min.date()} ~ {d_max.date()}')
    print(f'  總筆數: {rows:,}')
