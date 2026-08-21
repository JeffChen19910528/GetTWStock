"""Runs the full scan across tickers and produces the CSV report."""
import time

import pandas as pd

from . import config
from .stock_analyzer import analyze_stock
from .ticker_source import get_dynamic_top_tickers


def scan_tickers(tickers: list[str], delay_seconds: float = config.REQUEST_DELAY_SECONDS) -> list[dict]:
    """逐一分析所有股票，回傳成功取得資料的結果清單。"""
    results = []
    print(f"🚀 啟動自動化分析 (目標: {len(tickers)} 檔)...")
    for i, ticker in enumerate(tickers):
        print(f"[{i + 1}/{len(tickers)}] 正在掃描: {ticker}")
        result = analyze_stock(ticker)
        if result:
            results.append(result)
        if i < len(tickers) - 1:
            time.sleep(delay_seconds)  # 避免被 Yahoo 封鎖
    return results


def build_report(results: list[dict]) -> pd.DataFrame:
    """將結果依綜合評分排序為 DataFrame。"""
    return pd.DataFrame(results).sort_values(by="綜合評分", ascending=False)


def print_summary(df: pd.DataFrame) -> None:
    print("\n" + "=" * 50)
    print("🎯 自動化分析完成！以下為『基本面優+新聞利多』的推薦標的：")
    top = df[df['綜合評分'] >= config.RECOMMENDATION_MIN_SCORE].head(config.RECOMMENDATION_TOP_N)
    if not top.empty:
        print(top[['代號', '綜合評分', '10年漲幅', 'ROE', '最新動態']])
    else:
        print("今日暫無高分標的。")
    print("=" * 50 + f"\n詳細報告已存至: {config.OUTPUT_CSV_PATH}")


def run() -> pd.DataFrame:
    """主流程：取得清單、掃描、輸出報告。"""
    tickers = get_dynamic_top_tickers()
    results = scan_tickers(tickers)
    df = build_report(results)
    df.to_csv(config.OUTPUT_CSV_PATH, index=False, encoding="utf-8-sig")
    print_summary(df)
    return df
