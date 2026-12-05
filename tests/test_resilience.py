"""限流、重試、部分失敗與報告寫出的穩定性測試（不需連網）。"""
import os

import pandas as pd
import pytest
from yfinance.exceptions import YFRateLimitError

from tw_stock import config, report
from tw_stock.fundamentals import to_finite
from tw_stock.news_scorer import score_news
from tw_stock.stock_analyzer import analyze_stock
from tw_stock.throttle import RateLimiter, ScanAborted, call_with_retry


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def make_limiter(**kwargs):
    clock = Clock()
    return RateLimiter(clock=clock, sleep=clock.sleep, **kwargs), clock


class FakeTicker:
    history_value = pd.DataFrame({"Close": [10.0] * 19 + [30.0]})
    info_value = {"returnOnEquity": 0.2, "forwardPE": 10}
    news_value = [{"content": {"title": "營收創新高"}}]

    def __init__(self, symbol):
        pass

    def _value(self, value):
        if isinstance(value, Exception):
            raise value
        return value

    def history(self, **kwargs):
        return self._value(self.history_value)

    info = property(lambda self: self._value(self.info_value))
    news = property(lambda self: self._value(self.news_value))


def test_new_yfinance_news_format_is_scored():
    assert score_news(FakeTicker.news_value) == (5, "營收創新高")


def test_full_analysis():
    result = analyze_stock("2330.TW", make_limiter()[0], FakeTicker)
    assert result["綜合評分"] == 40 + 30 + 10 + 5 and result["資料缺漏"] == ""


def test_news_or_info_failure_keeps_the_stock():
    class Broken(FakeTicker):
        info_value = ValueError("bad")
        news_value = ValueError("down")

    result = analyze_stock("2330.TW", make_limiter()[0], Broken)
    assert result["綜合評分"] == 10 and result["資料缺漏"] == "基本面、新聞"


@pytest.mark.parametrize("value", [None, "Infinity", float("nan"), "abc", [], True])
def test_non_finite_metrics_are_ignored(value):
    assert to_finite(value) is None


@pytest.mark.parametrize("closes", [[], [1.0] * 19, [0.0] * 20, [float("nan")] * 30])
def test_unusable_history_is_skipped(closes):
    class Bad(FakeTicker):
        history_value = pd.DataFrame({"Close": closes}, dtype=float)

    assert analyze_stock("2330.TW", make_limiter()[0], Bad) is None


def test_limiter_spaces_requests():
    limiter, clock = make_limiter(interval=0.5)
    for _ in range(5):
        limiter.acquire()
    assert clock.now == pytest.approx(2.0)


def test_rate_limit_retries_after_cooldown():
    limiter, clock = make_limiter(cooldown=5)
    outcomes = [YFRateLimitError(), "ok"]

    def fn():
        value = outcomes.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    assert call_with_retry(fn, limiter) == "ok"
    assert clock.now >= 5


def test_persistent_rate_limit_trips_circuit_breaker():
    limiter, clock = make_limiter()

    def fn():
        raise YFRateLimitError()

    with pytest.raises(ScanAborted):
        call_with_retry(fn, limiter)
    assert limiter.aborted and clock.now < 120


def test_transient_error_retries_but_programming_error_does_not():
    calls = []

    def flaky():
        calls.append(1)
        raise TimeoutError()

    with pytest.raises(TimeoutError):
        call_with_retry(flaky, make_limiter()[0], sleep=lambda _: None)
    assert len(calls) == config.MAX_TRANSIENT_ATTEMPTS

    calls.clear()

    def bug():
        calls.append(1)
        raise KeyError()

    with pytest.raises(KeyError):
        call_with_retry(bug, make_limiter()[0])
    assert len(calls) == 1


def test_scan_preserves_order_and_isolates_failures():
    def analyzer(ticker, limiter):
        if ticker == "B":
            raise RuntimeError()
        return None if ticker == "C" else {"代號": ticker}

    results = report.scan_tickers(list("ABCD"), analyzer=analyzer)
    assert [r["代號"] for r in results] == ["A", "D"]


def test_empty_results_do_not_crash_or_overwrite_old_report(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / config.OUTPUT_CSV_PATH).write_text("old", encoding="utf-8")
    monkeypatch.setattr(report, "configure_yfinance", lambda: None)
    monkeypatch.setattr(report, "get_dynamic_top_tickers", lambda: ["A"])
    monkeypatch.setattr(report, "scan_tickers", lambda tickers: [])
    assert report.run().empty
    assert (tmp_path / config.OUTPUT_CSV_PATH).read_text(encoding="utf-8") == "old"


def test_locked_output_file_falls_back_to_new_name(tmp_path, monkeypatch):
    target = str(tmp_path / "out.csv")
    real_replace = os.replace

    def replace(src, dst):
        if dst == target:
            raise PermissionError()
        real_replace(src, dst)

    monkeypatch.setattr(report.os, "replace", replace)
    path = report.write_csv(report.build_report([]), target)
    assert path != target and os.path.exists(path)
    assert not list(tmp_path.glob("*.tmp"))
