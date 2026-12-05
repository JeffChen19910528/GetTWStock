"""Runs the full scan across tickers and produces the CSV report."""
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from . import config
from .sanitize import neutralize_formula
from .stock_analyzer import analyze_stock, configure_yfinance
from .throttle import RateLimiter, ScanAborted
from .ticker_source import get_dynamic_top_tickers

COLUMNS = ["代號", "10年漲幅", "ROE", "本益比", "新聞加成", "綜合評分", "最新動態", "資料缺漏"]
_UNTRUSTED_COLUMNS = ("代號", "最新動態")


def scan_tickers(tickers: list[str], max_workers: int = config.MAX_WORKERS,
                 limiter: RateLimiter | None = None, analyzer=analyze_stock) -> list[dict]:
    """併發分析所有股票（共用節流器），依輸入順序回傳成功的結果。"""
    limiter = limiter or RateLimiter()
    total = len(tickers)
    results: list[dict | None] = [None] * total
    print(f"🚀 啟動自動化分析 (目標: {total} 檔, 併發: {max_workers})...")
    pool = ThreadPoolExecutor(max_workers=max(1, max_workers))
    try:
        futures = {pool.submit(analyzer, t, limiter): i for i, t in enumerate(tickers)}
        for done, future in enumerate(as_completed(futures), 1):
            index = futures[future]
            try:
                results[index] = future.result()
                status = "完成" if results[index] else "略過"
            except ScanAborted:
                status = "中止"
            except Exception as error:  # 單一股票的非預期錯誤不可拖垮整批
                status = f"失敗 ({type(error).__name__})"
            print(f"[{done}/{total}] {tickers[index]} {status}")
    except KeyboardInterrupt:
        limiter.abort()
        raise
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    if limiter.aborted:
        print("⚠️ Yahoo 持續限流，掃描已提前中止；以下僅為部分結果。")
    return [r for r in results if r]


def build_report(results: list[dict]) -> pd.DataFrame:
    """將結果依綜合評分排序為 DataFrame（同分維持成交金額順序）。"""
    df = pd.DataFrame(results, columns=None if results else COLUMNS)
    return df.sort_values(by="綜合評分", ascending=False, kind="stable")


def write_csv(df: pd.DataFrame, path: str = config.OUTPUT_CSV_PATH) -> str:
    """安全寫出 CSV：中和公式注入、原子性取代；目標被鎖定時改存新檔名。回傳實際路徑。"""
    safe = df.copy()
    for column in _UNTRUSTED_COLUMNS:
        if column in safe:
            safe[column] = safe[column].map(neutralize_formula)
    directory = os.path.dirname(os.path.abspath(path))
    handle, temp_path = tempfile.mkstemp(suffix=".tmp", dir=directory)
    os.close(handle)
    try:
        safe.to_csv(temp_path, index=False, encoding="utf-8-sig")
        try:
            os.replace(temp_path, path)
        except PermissionError:  # 常見於檔案正被 Excel 開啟
            stem, ext = os.path.splitext(path)
            path = f"{stem}_{time.strftime('%Y%m%d_%H%M%S')}{ext}"
            os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
    return path


def print_summary(df: pd.DataFrame, path: str = config.OUTPUT_CSV_PATH) -> None:
    print("\n" + "=" * 50)
    print("🎯 自動化分析完成！以下為『基本面優+新聞利多』的推薦標的：")
    top = df[df['綜合評分'] >= config.RECOMMENDATION_MIN_SCORE].head(config.RECOMMENDATION_TOP_N)
    if not top.empty:
        print(top[['代號', '綜合評分', '10年漲幅', 'ROE', '最新動態']])
    else:
        print("今日暫無高分標的。")
    incomplete = int((df["資料缺漏"] != "").sum()) if "資料缺漏" in df else 0
    if incomplete:
        print(f"⚠️ {incomplete} 檔有資料缺漏（見 CSV『資料缺漏』欄），分數可能偏低。")
    print("=" * 50 + f"\n詳細報告已存至: {path}")


def run() -> pd.DataFrame:
    """主流程：取得清單、掃描、輸出報告。沒有任何結果時保留舊報告不覆蓋。"""
    configure_yfinance()
    started = time.monotonic()
    tickers = get_dynamic_top_tickers()
    df = build_report(scan_tickers(tickers))
    if df.empty:
        print("❌ 沒有任何股票取得資料，未寫出報告。請檢查網路或更新 yfinance。")
        return df
    path = write_csv(df)
    print_summary(df, path)
    print(f"成功 {len(df)}/{len(tickers)} 檔，耗時 {time.monotonic() - started:.1f} 秒")
    return df
