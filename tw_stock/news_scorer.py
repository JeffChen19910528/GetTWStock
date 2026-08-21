"""Keyword-based sentiment scoring for news headlines."""
from . import config


def score_news(news_data: list[dict] | None) -> tuple[int, str]:
    """專家系統：分析新聞標題關鍵字，回傳 (分數, 標題摘要)。"""
    if not news_data:
        return 0, ""

    score = 0
    titles = []
    for item in news_data[:config.NEWS_HEADLINES_TO_SCAN]:
        title = item.get('title', '')
        titles.append(title)
        for word in config.POSITIVE_KEYWORDS:
            if word in title:
                score += config.KEYWORD_SCORE_DELTA
        for word in config.NEGATIVE_KEYWORDS:
            if word in title:
                score -= config.KEYWORD_SCORE_DELTA

    summary = " | ".join(titles[:config.NEWS_HEADLINES_IN_SUMMARY])
    return score, summary
