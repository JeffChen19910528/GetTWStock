"""Centralized configuration and scoring constants."""

TWSE_URL = "https://www.twse.com.tw/exchangeReport/MI_INDEX?response=csv&date=&type=ALLBUT0999"
TWSE_ALLOWED_HOST = "twse.com.tw"
TWSE_ENCODING = "cp950"
TWSE_TIMEOUT_SECONDS = 15          # 單次連線/讀取逾時
TWSE_TOTAL_TIMEOUT_SECONDS = 60    # 整份下載的總時限（防慢速回應拖住程式）
TWSE_MAX_BYTES = 10 * 1024 * 1024  # 正常約 200 KB
TWSE_MAX_ATTEMPTS = 3
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0"}
TOP_N = 150
FALLBACK_TICKERS = ["2330.TW", "2317.TW", "2454.TW", "2308.TW", "2881.TW"]

# --- Yahoo Finance 抓取：併發與節流 ---
MAX_WORKERS = 6                       # 同時分析的股票數
MIN_REQUEST_INTERVAL_SECONDS = 0.15   # 全域請求間隔（約每秒 6~7 個請求）
MAX_REQUEST_INTERVAL_SECONDS = 1.0    # 被限流後最多放慢到此間隔
RATE_LIMIT_COOLDOWN_SECONDS = 5.0     # 被限流時全體暫停秒數（每次加倍）
MAX_RATE_LIMIT_STRIKES = 4            # 連續限流超過此次數即中止，保留已完成結果
MAX_ATTEMPTS = 6                      # 單一請求遇限流的最多嘗試次數
MAX_TRANSIENT_ATTEMPTS = 3            # 單一請求遇網路錯誤的最多嘗試次數
TRANSIENT_BACKOFF_SECONDS = 1.0
HISTORY_TIMEOUT_SECONDS = 15

HISTORY_PERIOD = "10y"
MIN_HISTORY_POINTS = 20
NEWS_LANG = "zh-Hant-TW"   # 取得繁體中文新聞，關鍵字評分才比對得到
NEWS_REGION = "TW"
NEWS_HEADLINES_TO_SCAN = 5
NEWS_HEADLINES_IN_SUMMARY = 2
MAX_TITLE_LENGTH = 200

POSITIVE_KEYWORDS = ('新高', '擴產', '成長', '利多', '優於預期', '轉盈', '訂單', '漲價', '布局')
NEGATIVE_KEYWORDS = ('衰退', '下滑', '虧損', '利空', '砍單', '警訊', '低於預期', '調降', '壓力')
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
