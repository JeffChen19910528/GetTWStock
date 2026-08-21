"""Fetches the list of tickers to analyze from TWSE."""
import requests
import pandas as pd
from io import StringIO

from . import config


def parse_top_tickers(csv_text: str, top_n: int = config.TOP_N) -> list[str]:
    """Parse TWSE daily-report CSV text into the top-N tickers by trading value."""
    lines = csv_text.split('\n')
    start_idx = 0
    for i, line in enumerate(lines):
        if '"證券代號"' in line:
            start_idx = i
            break

    df = pd.read_csv(StringIO("\n".join(lines[start_idx:])))
    df['證券代號'] = df['證券代號'].str.replace('"', '').str.strip()
    df['成交金額'] = df['成交金額'].str.replace('"', '').str.replace(',', '').astype(float)
    top = df[df['證券代號'].str.len() == 4].sort_values(by='成交金額', ascending=False).head(top_n)
    return [f"{code}.TW" for code in top['證券代號']]


def get_dynamic_top_tickers(top_n: int = config.TOP_N) -> list[str]:
    """從證交所抓取當前最活躍(依成交額排序)的清單，實現動態更新。"""
    print("正在獲取最新台股權值清單...")
    try:
        resp = requests.get(config.TWSE_URL, headers=config.REQUEST_HEADERS)
        return parse_top_tickers(resp.text, top_n)
    except Exception:
        return list(config.FALLBACK_TICKERS)
