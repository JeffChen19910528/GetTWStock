"""Keyword-based sentiment scoring for news headlines."""
from . import config
from .sanitize import clean_text


def extract_title(item: object) -> str:
    """相容新版 yfinance（item['content']['title']）與舊版（item['title']）。"""
    if not isinstance(item, dict):
        return ""
    content = item.get("content")
    title = content.get("title") if isinstance(content, dict) else item.get("title")
    return clean_text(title, config.MAX_TITLE_LENGTH)


def score_news(news_data: list[dict] | None) -> tuple[int, str]:
    """專家系統：分析新聞標題關鍵字，回傳 (分數, 標題摘要)。

    時間複雜度 O(標題數 × 關鍵字數 × 標題長度)，三者皆有固定上限，等同常數時間。
    """
    if not news_data:
        return 0, ""

    titles = [t for t in map(extract_title, news_data[:config.NEWS_HEADLINES_TO_SCAN]) if t]
    hits = 0
    for title in titles:
        hits += sum(word in title for word in config.POSITIVE_KEYWORDS)
        hits -= sum(word in title for word in config.NEGATIVE_KEYWORDS)

    summary = " | ".join(titles[:config.NEWS_HEADLINES_IN_SUMMARY])
    return hits * config.KEYWORD_SCORE_DELTA, summary
