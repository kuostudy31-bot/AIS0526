# -*- coding:utf-8 -*-
import sys
import io
import posixpath
import stat
import paramiko
import time
from datetime import datetime
from typing import List, Union
import pandas as pd


def list_ftp_files(user: str, passwd: str, host: str = "47.103.215.251", path: str = '/',
                   port: int = 22, timeout: int = 30, recursive: bool = True,
                   include_dirs: bool = False, full_path: bool = True) -> List[str]:
    """
    使用 SFTP 列出目录下文件。
    默认会递归遍历下级目录并返回远程完整路径。
    参数:
      - recursive: 是否递归遍历下级目录（默认 True）
      - include_dirs: 是否把目录也包含在结果中（默认 False）
      - full_path: 是否返回完整远程路径（默认 True）；如果为 False 则返回相对于 `path` 的相对路径
    """
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname=host, port=port, username=user, password=passwd, timeout=timeout)
        sftp = client.open_sftp()
    except Exception as e:
        raise ConnectionError(f"SFTP 连接或登录失败: {e}")

    results: List[str] = []
    root = path.rstrip('/') if path != '/' else path  # 规范化根路径用于相对路径计算

    def add_item(base: str, name: str, is_dir: bool):
        if is_dir and not include_dirs:
            return
        remote = posixpath.join(base, name)
        if full_path:
            item = remote
        else:
            # 计算相对于初始 path 的相对路径，去掉前导 './'
            try:
                rel = posixpath.relpath(remote, start=root)
            except Exception:
                rel = remote
            item = rel
        results.append(item)

    def walk(base: str):
        try:
            for name in sftp.listdir(base):
                if name in ('.', '..'):
                    continue
                full = posixpath.join(base, name)
                try:
                    st = sftp.stat(full)
                    is_dir = stat.S_ISDIR(st.st_mode)
                except IOError:
                    # 无法 stat 时，假定为文件
                    is_dir = False
                if is_dir:
                    add_item(base, name, is_dir=True)
                    if recursive:
                        walk(posixpath.join(base, name))
                else:
                    add_item(base, name, is_dir=False)
        except IOError as e:
            raise FileNotFoundError(f"无法列出目录 {base}: {e}")

    try:
        walk(path)
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        try:
            client.close()
        except Exception:
            pass

    return sorted(results)


def find_files_by_name(user: str,
                       passwd: str,
                       filename: str,
                       wd_dir: str,
                       host: str = "47.103.215.251",
                       port: int = 22,
                       timeout: int = 30,
                       recursive: bool = True) -> List[str]:
    """
    在远程 `wd_dir` 下查找文件名包含 `filename` 的所有文件，返回完整远程路径列表。
    参数:
      - user, passwd: SFTP 登录信息
      - filename: 要匹配的子串（大小写区分）
      - wd_dir: 远程起始目录（应为远程路径，如 `/path/to/dir`）
      - recursive: 是否递归遍历子目录（默认 True）
    返回:
      - 按字典序排序的完整远程路径列表
    """
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname=host, port=port, username=user, password=passwd, timeout=timeout)
        sftp = client.open_sftp()
    except Exception as e:
        raise ConnectionError(f"SFTP 连接或登录失败: {e}")

    matches: List[str] = []

    def walk(dirpath: str):
        try:
            for entry in sftp.listdir_attr(dirpath):
                name = entry.filename
                if name in ('.', '..'):
                    continue
                full = posixpath.join(dirpath, name)
                is_dir = stat.S_ISDIR(entry.st_mode)
                if is_dir:
                    if recursive:
                        walk(full)
                else:
                    if filename in name:
                        matches.append(full)
        except IOError:
            # 无法列出或读该目录时，跳过
            return

    try:
        walk(wd_dir)
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        try:
            client.close()
        except Exception:
            pass

    return sorted(matches)


def download_alpha_parquet(user_name: str, passwd: str, remote_path: str,
                           host: str = "47.103.215.251", port: int = 22, timeout: int = 30,
                           progress_interval: float = 5.0) -> pd.Series:
    """
    使用 SFTP 下载 `save_nm.parquet` 并返回 pd.Series（MultiIndex: date, stock_cd）。
    """
    assert (sys.version_info.major >= 3) and (sys.version_info.minor >= 8), "请使用 Python 3.8+"

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname=host, port=port, username=user_name, password=passwd, timeout=timeout)
        sftp = client.open_sftp()
    except Exception as e:
        raise ConnectionError(f"SFTP 连接或登录失败: {e}")


    bio = io.BytesIO()
    start_clock = time.perf_counter()
    start_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"开始下载，开始时间: {start_ts}")

    bytes_downloaded = 0
    last_print = start_clock
    chunk_size = 32 * 1024

    try:
        with sftp.open(remote_path, "rb") as rf:
            while True:
                chunk = rf.read(chunk_size)
                if not chunk:
                    break
                bio.write(chunk)
                bytes_downloaded += len(chunk)
                now = time.perf_counter()
                if now - last_print >= progress_interval:
                    elapsed = now - start_clock
                    print(f"正在下载， 已下载 {bytes_downloaded} bytes，耗时: {elapsed:.2f}s")
                    last_print = now
    except IOError as e:
        try:
            sftp.close()
        except Exception:
            pass
        try:
            client.close()
        except Exception:
            pass
        raise FileNotFoundError(f"无法从 SFTP 下载文件 {remote_path}: {e}")
    finally:
        try:
            sftp.close()
        except Exception:
            pass
        try:
            client.close()
        except Exception:
            pass

    end_clock = time.perf_counter()
    end_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    elapsed = end_clock - start_clock
    print(f"下载完成，结束时间: {end_ts}，总字节: {bytes_downloaded}，耗时: {elapsed:.2f}s")

    bio.seek(0)
    # 读取 parquet：优先使用 pyarrow，再退回 pandas.read_parquet
    try:
        import pyarrow.parquet as pq
        table = pq.read_table(bio)
        df = table.to_pandas()
    except Exception:
        bio.seek(0)
        try:
            df = pd.read_parquet(bio, engine="pyarrow")
        except Exception as e:
            raise RuntimeError("读取 parquet 失败，请确保安装了 pyarrow 或 parquet 文件格式正确") from e
    df = df.reset_index()
    if 'date' not in df.columns or 'stock_cd' not in df.columns:
        raise ValueError("parquet 文件缺少必要的 `date` 或 `stock_cd` 列")
    df['date'] = pd.to_datetime(df['date'])
    val_col = [col for col in df.columns if col not in ('date', 'stock_cd', 'index')]
    if not val_col:
        raise ValueError("parquet 文件缺少数据列")
    return df


def download_parquet_partial_by_date(user_name: str,
                                    passwd: str,
                                    remote_path: str,
                                    date_from=None,
                                    date_to=None,
                                    host: str = "47.103.215.251",
                                    port: int = 22,
                                    timeout: int = 30) -> pd.Series:
    """
    在远程 `filename`（单个 parquet 文件）上按 row-group 元数据筛选并只下载需要的 row-groups。
    date_from / date_to: None | 'YYYY-MM-DD' | 'YYYYMMDD' | pd.Timestamp
    返回: pd.Series (index: date, stock_cd)
    """
    try:
        import pyarrow.parquet as pq
    except Exception as e:
        raise RuntimeError("需要安装 pyarrow: pip install pyarrow") from e

    def _to_ts(v):
        if v is None:
            return None
        if isinstance(v, pd.Timestamp):
            return v.normalize()
        return pd.to_datetime(str(v), errors="raise").normalize()

    start_dt = _to_ts(date_from)
    end_dt = _to_ts(date_to)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname=host, port=port, username=user_name, password=passwd, timeout=timeout)
        sftp = client.open_sftp()
    except Exception as e:
        raise ConnectionError(f"SFTP 连接失败: {e}")

    dfs = []
    rf = None
    try:
        # 打开远程文件作为可随机访问文件对象
        try:
            rf = sftp.open(remote_path, "rb")
        except IOError as e:
            raise FileNotFoundError(f"无法打开远程文件 `{remote_path}`: {e}")

        # 仅读取 metadata
        try:
            pf = pq.ParquetFile(rf)
        except Exception as e:
            raise RuntimeError(f"读取 parquet metadata 失败: {e}")

        schema_names = [n for n in pf.schema_arrow.names]
        if 'date' not in schema_names:
            raise ValueError("parquet 不包含 `date` 列，无法按日期筛选")

        date_col = 'date'
        # 约定: 第二列为 stock_cd，最后一列为目标 value（与原逻辑一致）
        if len(schema_names) < 3:
            raise ValueError("parquet 列数不足，预期至少包含 `date`, `stock_cd`, `<value>`")
        # 1) 找 date 列（精确或包含）
        stock_idx = None
        for i, n in enumerate(schema_names):
            if n == 'stock_cd':
                stock_idx = i
                break
        stock_col = schema_names[stock_idx] if stock_idx is not None else schema_names[1]
        val_idx = None
        for i, n in enumerate(schema_names):
            if n == 'alpha' or n == 'weight':
                val_idx = i
                break
        val_col = schema_names[val_idx] if val_idx is not None else schema_names[-1]

        n_rg = pf.metadata.num_row_groups
        # print(f"文件包含 {n_rg} 个 row-group，开始按 row-group 筛选...")

        for i in range(n_rg):
            # 尝试从 metadata 中读取该 row-group 的 date 列统计
            meta_rg = pf.metadata.row_group(i)
            col_idx = schema_names.index(date_col)
            stats_min, stats_max = None, None
            try:
                col_chunk = meta_rg.column(col_idx)
                stats = col_chunk.statistics
                if stats is not None:
                    stats_min = stats.min
                    stats_max = stats.max
                    # 可能为 bytes，使用 pandas 解析
                    stats_min = pd.to_datetime(stats_min, errors="coerce")
                    stats_max = pd.to_datetime(stats_max, errors="coerce")
            except Exception:
                stats_min, stats_max = None, None

            need_read = False
            if stats_min is not None and not pd.isna(stats_min) and stats_max is not None and not pd.isna(stats_max):
                file_min = pd.to_datetime(stats_min).normalize()
                file_max = pd.to_datetime(stats_max).normalize()
                if start_dt is not None and file_max < start_dt:
                    need_read = False
                elif end_dt is not None and file_min > end_dt:
                    need_read = False
                else:
                    need_read = True
            else:
                # metadata 不足，回退读取该 row-group 的 date 列以决定
                try:
                    tbl_date = pf.read_row_group(i, columns=[date_col])
                    df_date = tbl_date.to_pandas()
                    if df_date.empty:
                        need_read = False
                    else:
                        df_date[date_col] = pd.to_datetime(df_date[date_col])
                        file_min = df_date[date_col].min().normalize()
                        file_max = df_date[date_col].max().normalize()
                        if start_dt is not None and file_max < start_dt:
                            need_read = False
                        elif end_dt is not None and file_min > end_dt:
                            need_read = False
                        else:
                            need_read = True
                except Exception:
                    # 读取失败则保守处理为需要下载该 row-group
                    need_read = True

            if not need_read:
                # print(f"row-group {i} 与日期范围无交集，跳过")
                continue

            # 只读取必要列以降低 IO：date, stock_col, val_col
            print(f"读取 row-group {i}（包含与时间段交集）...")
            try:
                tbl = pf.read_row_group(i)
                df = tbl.to_pandas()
            except Exception as e:
                raise RuntimeError(f"读取 row-group {i} 失败: {e}")
            if df.empty:
                continue

            # 过滤行级 date 范围
            df = df.reset_index()
            df = df[[date_col, stock_col, val_col]]
            df[date_col] = pd.to_datetime(df[date_col])
            mask = pd.Series(True, index=df.index)
            if start_dt is not None:
                mask &= (df[date_col].dt.normalize() >= start_dt)
            if end_dt is not None:
                mask &= (df[date_col].dt.normalize() <= end_dt)
            df = df.loc[mask]
            if df.empty:
                continue

            dfs.append(df)

        if not dfs:
            raise FileNotFoundError("没有在指定日期范围内的数据（按 row-group 筛选后为空）")

        df_all = pd.concat(dfs, ignore_index=True)
        if date_col not in df_all.columns or df_all.shape[1] < 3:
            raise ValueError("合并后的数据格式不符合预期，应包含 `date` 列和其他列")

        df_all[date_col] = pd.to_datetime(df_all[date_col])

        return df_all

    finally:
        try:
            if rf is not None:
                rf.close()
        except Exception:
            pass
        try:
            sftp.close()
        except Exception:
            pass
        try:
            client.close()
        except Exception:
            pass

# %% 设置登录信息

user_name = 'sftp15902193814' # 重要！！！替换为你的用户名，默认为手机号前缀加'sftp'，如sftp15659788888
passwd = 'xy888888' # 密码默认为 'xy888888'

# %% 列出因子文件列表

alphaList = list_ftp_files(user_name, passwd, path='/StockManagement/signal') # 列出因子文件
alphaList = list(set([f.split('/')[-1].replace('.parquet','') for f in alphaList if f.endswith('.parquet')]))  # 只保留 parquet 文件
print("因子文件列表:", alphaList)

# %% 下载特定因子的全量数据

fileName = 'vsa_ratio.parquet'
signalAlphaList = find_files_by_name(user_name, passwd, fileName, wd_dir='/StockManagement/signal')  # 查找特定因子文件
signalAll = pd.DataFrame()

for f in signalAlphaList:
    print("下载因子文件:", f)
    s = download_alpha_parquet(user_name, passwd, remote_path=f)
    signalAll = pd.concat([signalAll, s], axis=0)

signalAll = signalAll.sort_values(by=['date'], ascending=True).set_index(['date', 'stock_cd'])
print('下载完成，数据预览:')
print(signalAll.head())

# %% 按日期范围部分下载特定因子文件

fileName = 'vsa_ratio.parquet'
date_from='2025-12-01'
date_to='2026-01-31'
signalAlphaList = find_files_by_name(user_name, passwd, fileName, wd_dir='/StockManagement/signal')  # 查找特定因子文件
signalAll = pd.DataFrame()

start_time = time.perf_counter()
for f in signalAlphaList:
    print("下载因子文件:", f)
    s = download_parquet_partial_by_date(user_name, passwd, remote_path=f, date_from=date_from, date_to=date_to)
    signalAll = pd.concat([signalAll, s], axis=0)
end_time = time.perf_counter()
print(f"按日期范围下载完成，耗时: {end_time - start_time:.2f}s")

signalAll = signalAll.sort_values(by=['date'], ascending=True).set_index(['date', 'stock_cd'])
print('下载完成，数据预览:')
print(signalAll.head())

# %% 循环下载多个因子文件

alphaDict = {}
date_from='2025-12-01'
date_to='2026-01-31'

for alphaName in alphaList[:2]:
    print("下载因子:", alphaName)
    fileName = alphaName + '.parquet'
    signalAlphaList = find_files_by_name(user_name, passwd, fileName, wd_dir='/StockManagement/signal')  # 查找特定因子文件
    signalAll = pd.DataFrame()

    start_time = time.perf_counter()
    for f in signalAlphaList:
        print("下载因子文件:", f)
        s = download_parquet_partial_by_date(user_name, passwd, remote_path=f, date_from=date_from,date_to=date_to)
        signalAll = pd.concat([signalAll, s], axis=0)
    end_time = time.perf_counter()
    print(f"按日期范围下载完成，耗时: {end_time - start_time:.2f}s")

    signalAll = signalAll.sort_values(by=['date'], ascending=True).set_index(['date', 'stock_cd'])
    alphaDict[alphaName] = signalAll

print("下载完成，因子数据预览:")
for k, v in alphaDict.items():
    print(f"因子: {k}")
    print(v.head())

