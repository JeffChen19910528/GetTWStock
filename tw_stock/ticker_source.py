"""Fetches the list of tickers to analyze from TWSE."""
import csv
import heapq
import logging
import re
import time
from urllib.parse import urlsplit

import requests

from . import config

logger = logging.getLogger(__name__)

# 代號會被組進 Yahoo 的 API 網址，只接受 4 位半形數字
_CODE_PATTERN = re.compile(r"[0-9]{4}")


def _iter_rows(csv_text: str):
    """逐列解析主表，產生 (成交金額, 代號)。格式異常的列直接略過。"""
    lines = iter(csv_text.splitlines())
    for line in lines:
        if line.startswith('"證券代號"'):
            header = next(csv.reader([line]))
            break
    else:
        return
    if "成交金額" not in header:
        return
    code_at, value_at = header.index("證券代號"), header.index("成交金額")
    for line in lines:
        try:
            row = next(csv.reader([line]))
            code = row[code_at].replace('"', "").strip()
            if _CODE_PATTERN.fullmatch(code):
                yield float(row[value_at].replace(",", "")), code
        except (csv.Error, IndexError, ValueError, StopIteration):
            continue


def parse_top_tickers(csv_text: str, top_n: int = config.TOP_N) -> list[str]:
    """依成交金額取前 N 檔。單次掃描 + 大小為 N 的堆積：O(列數 × log N)。"""
    values: dict[str, float] = {}
    for value, code in _iter_rows(csv_text):
        if value == value and value > values.get(code, -1.0):  # 排除 NaN 並去重
            values[code] = value
    return [f"{code}.TW" for code in heapq.nlargest(top_n, values, key=values.__getitem__)]


def _is_trusted_url(url: str) -> bool:
    parts = urlsplit(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and (
        host == config.TWSE_ALLOWED_HOST or host.endswith("." + config.TWSE_ALLOWED_HOST))


def download_twse_csv() -> str:
    """下載 TWSE 日報：有逾時、HTTP 狀態檢查、網域檢查與大小上限。"""
    deadline = time.monotonic() + config.TWSE_TOTAL_TIMEOUT_SECONDS
    with requests.get(config.TWSE_URL, headers=config.REQUEST_HEADERS,
                      timeout=config.TWSE_TIMEOUT_SECONDS, stream=True) as resp:
        resp.raise_for_status()
        if not _is_trusted_url(resp.url):
            raise ValueError("TWSE 回應被導向非預期的網址")
        body = bytearray()
        for chunk in resp.iter_content(chunk_size=16 * 1024):
            body += chunk
            if len(body) > config.TWSE_MAX_BYTES:
                raise ValueError("TWSE 回應超過大小上限")
            if time.monotonic() > deadline:
                raise TimeoutError("TWSE 下載超過總時限")
    return body.decode(config.TWSE_ENCODING, errors="replace")


def get_dynamic_top_tickers(top_n: int = config.TOP_N, sleep=time.sleep) -> list[str]:
    """從證交所抓取當前最活躍(依成交額排序)的清單；失敗時明確警告並使用備援清單。"""
    print("正在獲取最新台股權值清單...")
    for attempt in range(1, config.TWSE_MAX_ATTEMPTS + 1):
        try:
            tickers = parse_top_tickers(download_twse_csv(), top_n)
            if tickers:
                return tickers
            logger.warning("TWSE 回應中沒有可用的股票資料")
            break
        except (requests.RequestException, OSError, ValueError) as error:
            logger.warning("TWSE 清單抓取失敗（第 %d 次）：%s", attempt, type(error).__name__)
            if attempt < config.TWSE_MAX_ATTEMPTS:
                sleep(2 ** (attempt - 1))
    print(f"⚠️ 無法取得 TWSE 清單，改用備援清單（僅 {len(config.FALLBACK_TICKERS)} 檔）")
    return list(config.FALLBACK_TICKERS)[:top_n]
