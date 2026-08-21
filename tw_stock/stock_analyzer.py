"""Fetches per-stock data from Yahoo Finance and combines the scoring modules."""
import yfinance as yf

from . import config
from .fundamentals import score_fundamentals
from .news_scorer import score_news


def build_result(symbol: str, growth: float, roe: float | None, pe: float | None,
                  news_bonus: int, news_summary: str) -> dict:
    """組合單一股票的分析結果字典。"""
    total_score = score_fundamentals(growth, roe, pe) + news_bonus
    return {
        "代號": symbol,
        "10年漲幅": f"{growth:.2%}",
        "ROE": f"{roe:.2%}" if roe else "N/A",
        "本益比": round(pe, 2) if pe else "N/A",
        "新聞加成": news_bonus,
        "綜合評分": total_score,
        "最新動態": news_summary,
    }


def analyze_stock(symbol: str) -> dict | None:
    """全自動化分析單一股票：抓取歷史股價、基本面與新聞，回傳評分結果。"""
    try:
        stock = yf.Ticker(symbol)

        hist = stock.history(period=config.HISTORY_PERIOD)
        if hist.empty or len(hist) < config.MIN_HISTORY_POINTS:
            return None
        growth = (hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1

        info = stock.info
        roe = info.get('returnOnEquity', 0)
        pe = info.get('forwardPE', 0)

        news_bonus, news_summary = score_news(stock.news)

        return build_result(symbol, growth, roe, pe, news_bonus, news_summary)
    except Exception:
        return None
