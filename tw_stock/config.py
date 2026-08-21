"""Centralized configuration and scoring constants."""

TWSE_URL = "https://www.twse.com.tw/exchangeReport/MI_INDEX?response=csv&date=&type=ALLBUT0999"
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0"}
TOP_N = 150
FALLBACK_TICKERS = ["2330.TW", "2317.TW", "2454.TW", "2308.TW", "2881.TW"]

REQUEST_DELAY_SECONDS = 1.2
HISTORY_PERIOD = "10y"
MIN_HISTORY_POINTS = 20
NEWS_HEADLINES_TO_SCAN = 5
NEWS_HEADLINES_IN_SUMMARY = 2

POSITIVE_KEYWORDS = ['新高', '擴產', '成長', '利多', '優於預期', '轉盈', '訂單', '漲價', '布局']
NEGATIVE_KEYWORDS = ['衰退', '下滑', '虧損', '利空', '砍單', '警訊', '低於預期', '調降', '壓力']
KEYWORD_SCORE_DELTA = 5

ROE_THRESHOLD = 0.15
ROE_SCORE = 40
PE_MAX_THRESHOLD = 15
PE_SCORE = 30
GROWTH_DOUBLE_THRESHOLD = 1.0
GROWTH_SCORE = 10

RECOMMENDATION_MIN_SCORE = 50
RECOMMENDATION_TOP_N = 10
OUTPUT_CSV_PATH = "taiwan_auto_analysis.csv"
