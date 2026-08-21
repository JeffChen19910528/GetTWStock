from tw_stock.news_scorer import score_news


def test_no_news_returns_zero_and_empty_summary():
    assert score_news(None) == (0, "")
    assert score_news([]) == (0, "")


def test_positive_keyword_increases_score():
    score, summary = score_news([{"title": "台積電擴產迎接成長動能"}])
    assert score == 10  # 擴產 + 成長
    assert summary == "台積電擴產迎接成長動能"


def test_negative_keyword_decreases_score():
    score, _ = score_news([{"title": "遭砍單 產業陷入衰退"}])
    assert score == -10  # 砍單 + 衰退


def test_only_scans_first_five_headlines():
    news = [{"title": "成長"} for _ in range(10)]
    score, _ = score_news(news)
    assert score == 25  # 5 * 5


def test_summary_limited_to_two_headlines():
    news = [{"title": "A"}, {"title": "B"}, {"title": "C"}]
    _, summary = score_news(news)
    assert summary == "A | B"
