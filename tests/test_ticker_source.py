from tw_stock.ticker_source import parse_top_tickers

SAMPLE_CSV = (
    '111年01月01日 大盤統計資訊\n'
    '\n'
    '"證券代號","證券名稱","成交股數","成交筆數","成交金額","開盤價","最高價","最低價","收盤價","漲跌(+/-)","漲跌價差","最後揭示買價","最後揭示買量","最後揭示賣價","最後揭示賣量","本益比"\n'
    '"2330","台積電","10,000","100","5,000,000,000","500","510","495","505","+","5.00","505","10","506","10","20.5"\n'
    '"2317","鴻海","8,000","80","1,000,000,000","100","105","98","102","+","2.00","102","5","103","5","10.2"\n'
    '"ABCDE","非四碼代號","1,000","10","100,000,000","10","11","9","10","+","0.10","10","1","11","1","5.0"\n'
)


def test_parses_and_sorts_by_trading_value():
    tickers = parse_top_tickers(SAMPLE_CSV, top_n=150)
    assert tickers == ["2330.TW", "2317.TW"]


def test_respects_top_n_limit():
    tickers = parse_top_tickers(SAMPLE_CSV, top_n=1)
    assert tickers == ["2330.TW"]


def test_filters_out_non_four_digit_codes():
    tickers = parse_top_tickers(SAMPLE_CSV, top_n=150)
    assert "ABCDE.TW" not in tickers
