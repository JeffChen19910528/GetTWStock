from tw_stock.stock_analyzer import build_result


def test_build_result_formats_fields_and_totals_score():
    result = build_result(
        symbol="2330.TW",
        growth=1.2,
        roe=0.18,
        pe=12,
        news_bonus=5,
        news_summary="台積電擴產",
    )
    assert result["代號"] == "2330.TW"
    assert result["10年漲幅"] == "120.00%"
    assert result["ROE"] == "18.00%"
    assert result["本益比"] == 12
    assert result["新聞加成"] == 5
    assert result["最新動態"] == "台積電擴產"
    assert result["綜合評分"] == 40 + 30 + 10 + 5


def test_build_result_handles_missing_roe_and_pe():
    result = build_result(
        symbol="2317.TW", growth=0.1, roe=None, pe=None, news_bonus=0, news_summary="",
    )
    assert result["ROE"] == "N/A"
    assert result["本益比"] == "N/A"
    assert result["綜合評分"] == 0
