"""壓力測試：以模擬的 Yahoo 資料源測試吞吐量、容錯與記憶體用量（完全不連網）。

    python tools/stress_test.py            # 預設延遲以 1/5 時間縮放
    python tools/stress_test.py --scale 1  # 使用接近實際的延遲
"""
import argparse
import contextlib
import io
import logging
import os
import random
import sys
import threading
import time
import tracemalloc
from collections import deque
from functools import partial

import pandas as pd
from yfinance.exceptions import YFRateLimitError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tw_stock import config  # noqa: E402
from tw_stock.report import build_report, scan_tickers  # noqa: E402
from tw_stock.stock_analyzer import analyze_stock  # noqa: E402
from tw_stock.throttle import RateLimiter, call_with_retry  # noqa: E402
from tw_stock.ticker_source import parse_top_tickers  # noqa: E402

# 依 2026-12 實測的單次請求延遲（秒）
LATENCY = {"history": 1.5, "info": 0.5, "news": 0.5}


class Server:
    """模擬上游：可設定每秒請求上限、隨機網路錯誤與故障端點。"""

    def __init__(self, scale, max_rps=None, error_rate=0.0, down=(), blocked=False):
        self.scale, self.max_rps, self.error_rate = scale, max_rps, error_rate
        self.down, self.blocked = set(down), blocked
        self.requests = self.rejected = 0
        self._recent = deque()
        self._lock = threading.Lock()
        self._random = random.Random(1)

    def call(self, kind, value):
        with self._lock:
            self.requests += 1
            now = time.monotonic()
            while self._recent and now - self._recent[0] > self.scale:
                self._recent.popleft()
            limited = self.blocked or (self.max_rps and len(self._recent) >= self.max_rps)
            if limited:
                self.rejected += 1
            else:
                self._recent.append(now)
            broken = self._random.random() < self.error_rate
        time.sleep(LATENCY[kind] * self.scale * (0.05 if limited else 1))
        if limited:
            raise YFRateLimitError()
        if broken or kind in self.down:
            raise TimeoutError()
        return value()


class FakeTicker:
    def __init__(self, server, symbol):
        self.server = server

    def history(self, **kwargs):
        return self.server.call("history", lambda: pd.DataFrame(
            {"Close": [100.0 + i * 0.1 for i in range(2430)]}))

    @property
    def info(self):
        return self.server.call("info", lambda: {"returnOnEquity": 0.2, "forwardPE": 12})

    @property
    def news(self):
        return self.server.call("news", lambda: [{"content": {"title": "營收創新高 訂單成長"}}] * 10)


def run_scan(name, count, scale, workers=config.MAX_WORKERS, **faults):
    server = Server(scale, **faults)
    limiter = RateLimiter(interval=config.MIN_REQUEST_INTERVAL_SECONDS * scale,
                          max_interval=config.MAX_REQUEST_INTERVAL_SECONDS * scale,
                          cooldown=config.RATE_LIMIT_COOLDOWN_SECONDS * scale)
    analyzer = partial(analyze_stock, ticker_factory=partial(FakeTicker, server))
    tickers = [f"{i:04d}.TW" for i in range(count)]
    tracemalloc.start()
    started = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        results = scan_tickers(tickers, workers, limiter, lambda t, lim: analyzer(t, lim))
    elapsed = (time.perf_counter() - started) / scale
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    partial_rows = sum(bool(r["資料缺漏"]) for r in results)
    print(f"{name:<26}{count:>6}{workers:>4}{elapsed:>10.1f}{len(results):>7}{partial_rows:>7}"
          f"{server.requests:>8}{server.rejected:>6}{peak:>8.1f}  {'斷路' if limiter.aborted else ''}")


def synthetic_csv(rows):
    header = '"證券代號","證券名稱","成交金額",\r\n'
    etf = '="0050","x","1",\r\n'  # 真實資料含 ="代號" 格式
    return header + etf + "".join(f'"{i % 9000 + 1000}","x","{random.randrange(10**9):,}",\r\n'
                            for i in range(rows))


def main():
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=float, default=0.2)
    scale = parser.parse_args().scale
    logging.disable(logging.CRITICAL)
    # 重試退避時間同步縮放
    call_with_retry.__defaults__ = (config.TRANSIENT_BACKOFF_SECONDS * scale, time.sleep)

    print(f"{'情境':<24}{'檔數':>4}{'併發':>2}{'換算秒數':>6}{'成功':>5}{'缺漏':>5}{'請求':>6}{'拒絕':>4}{'峰值MB':>5}")
    for workers in (1, 3, 6, 12):
        run_scan("併發數比較", 150, scale, workers)
    run_scan("3 倍負載", 450, scale)
    run_scan("10 倍負載", 1500, scale)
    run_scan("5% 網路錯誤", 150, scale, error_rate=0.05)
    run_scan("30% 網路錯誤", 150, scale, error_rate=0.30)
    run_scan("新聞端點全掛", 150, scale, down=("news",))
    run_scan("上游限 4 req/s", 150, scale, max_rps=4)
    run_scan("上游完全封鎖", 150, scale, blocked=True)

    print("\nCPU 運算（解析 + 取前 150 名）")
    for rows in (1_000, 10_000, 100_000, 500_000):
        text = synthetic_csv(rows)
        started = time.perf_counter()
        parse_top_tickers(text)
        print(f"  {rows:>7} 列: {(time.perf_counter() - started) * 1000:8.1f} ms")
    row = {"代號": "x", "綜合評分": 1, "資料缺漏": ""}
    started = time.perf_counter()
    build_report([row] * 100_000)
    print(f"  排序 100000 筆報告: {(time.perf_counter() - started) * 1000:.1f} ms")


if __name__ == "__main__":
    main()
