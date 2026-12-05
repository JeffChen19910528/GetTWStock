"""Fetches per-stock data from Yahoo Finance and combines the scoring modules."""
import logging

import yfinance as yf

from . import config
from .fundamentals import score_fundamentals, to_finite
from .news_scorer import score_news
from .throttle import RateLimiter, ScanAborted, call_with_retry

logger = logging.getLogger(__name__)


def configure_yfinance() -> None:
    """讓 yfinance 拋出錯誤（以便重試/記錄），並指定繁中新聞地區。"""
    yf.config.debug.hide_exceptions = False
    yf.config.locale.lang = config.NEWS_LANG
    yf.config.locale.region = config.NEWS_REGION


def build_result(symbol: str, growth: float, roe: float | None, pe: float | None,
                 news_bonus: int, news_summary: str, missing: tuple[str, ...] = ()) -> dict:
    """組合單一股票的分析結果字典。"""
    total_score = score_fundamentals(growth, roe, pe) + news_bonus
    return {
        "代號": symbol,
        "10年漲幅": f"{growth:.2%}",
        "ROE": f"{roe:.2%}" if roe is not None else "N/A",
        "本益比": round(pe, 2) if pe is not None else "N/A",
        "新聞加成": news_bonus,
        "綜合評分": total_score,
        "最新動態": news_summary,
        "資料缺漏": "、".join(missing),
    }


def compute_growth(history) -> float | None:
    """期間漲幅；資料不足或價格異常時回傳 None。"""
    if history is None or history.empty:
        return None
    closes = history["Close"].dropna()
    if len(closes) < config.MIN_HISTORY_POINTS:
        return None
    first, last = to_finite(closes.iloc[0]), to_finite(closes.iloc[-1])
    if first is None or last is None or first <= 0:
        return None
    return last / first - 1


def analyze_stock(symbol: str, limiter: RateLimiter | None = None,
                  ticker_factory=None) -> dict | None:
    """分析單一股票。股價為必要資料；基本面或新聞失敗只標記缺漏，不丟棄整檔。"""
    limiter = limiter or RateLimiter()
    factory = ticker_factory or yf.Ticker
    try:
        stock = factory(symbol)
        history = call_with_retry(
            lambda: stock.history(period=config.HISTORY_PERIOD,
                                  timeout=config.HISTORY_TIMEOUT_SECONDS), limiter)
        growth = compute_growth(history)
    except ScanAborted:
        raise
    except Exception as error:
        logger.warning("%s 股價抓取失敗：%s", symbol, type(error).__name__)
        return None
    if growth is None:
        logger.warning("%s 股價資料不足，略過", symbol)
        return None

    missing: list[str] = []

    def optional(label, fetch, default):
        try:
            return call_with_retry(fetch, limiter)
        except ScanAborted:
            missing.append(label)
        except Exception as error:
            logger.warning("%s %s抓取失敗：%s", symbol, label, type(error).__name__)
            missing.append(label)
        return default

    # 重試時建立新的 Ticker：yfinance 會在實例內快取失敗後的空結果
    info = optional("基本面", lambda: factory(symbol).info, {}) or {}
    if not info and "基本面" not in missing:
        missing.append("基本面")
    news = optional("新聞", lambda: factory(symbol).news, [])

    news_bonus, news_summary = score_news(news)
    return build_result(symbol, growth, to_finite(info.get("returnOnEquity")),
                        to_finite(info.get("forwardPE")), news_bonus, news_summary,
                        tuple(missing))
