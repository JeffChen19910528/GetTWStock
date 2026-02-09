import yfinance as yf
import pandas as pd
import time
import requests
from io import StringIO

def get_dynamic_top_150():
    """從證交所抓取當前最活躍(成交額前150)的清單，實現動態更新"""
    print("正在獲取最新台股權值清單...")
    url = "https://www.twse.com.tw/exchangeReport/MI_INDEX?response=csv&date=&type=ALLBUT0999"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers)
        lines = resp.text.split('\n')
        start_idx = 0
        for i, line in enumerate(lines):
            if '"證券代號"' in line:
                start_idx = i
                break
        df = pd.read_csv(StringIO("\n".join(lines[start_idx:])))
        df['證券代號'] = df['證券代號'].str.replace('"', '').str.strip()
        df['成交金額'] = df['成交金額'].str.replace('"', '').str.replace(',', '').astype(float)
        top_150 = df[df['證券代號'].str.len() == 4].sort_values(by='成交金額', ascending=False).head(150)
        return [f"{code}.TW" for code in top_150['證券代號']]
    except:
        return ["2330.TW", "2317.TW", "2454.TW", "2308.TW", "2881.TW"]

def score_news(news_data):
    """專家系統：分析新聞標題關鍵字"""
    pos_words = ['新高', '擴產', '成長', '利多', '優於預期', '轉盈', '訂單', '漲價', '布局']
    neg_words = ['衰退', '下滑', '虧損', '利空', '砍單', '警訊', '低於預期', '調降', '壓力']
    
    score = 0
    titles = []
    if news_data:
        for n in news_data[:5]: # 檢查最近5則
            title = n.get('title', '')
            titles.append(title)
            for w in pos_words:
                if w in title: score += 5
            for w in neg_words:
                if w in title: score -= 5
    return score, " | ".join(titles[:2])

def analyze_stock(symbol):
    """全自動化分析單一股票"""
    try:
        stock = yf.Ticker(symbol)
        # 1. 抓取 10 年成長性
        hist = stock.history(period="10y")
        if hist.empty or len(hist) < 20: return None
        growth = (hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1
        
        # 2. 抓取基本面
        info = stock.info
        roe = info.get('returnOnEquity', 0)
        pe = info.get('forwardPE', 0)
        
        # 3. 新聞分析
        news_bonus, news_summary = score_news(stock.news)
        
        # 4. 計算綜合評分 (財務 70 + 新聞 30)
        f_score = 0
        if roe and roe > 0.15: f_score += 40
        if 0 < pe < 15: f_score += 30
        if growth > 1.0: f_score += 10 # 10年翻倍額外加分
        
        total_score = f_score + news_bonus
        
        return {
            "代號": symbol,
            "10年漲幅": f"{growth:.2%}",
            "ROE": f"{roe:.2%}" if roe else "N/A",
            "本益比": round(pe, 2) if pe else "N/A",
            "新聞加成": news_bonus,
            "綜合評分": total_score,
            "最新動態": news_summary
        }
    except:
        return None

def main():
    tickers = get_dynamic_top_150()
    results = []
    print(f"🚀 啟動自動化分析 (目標: {len(tickers)} 檔)...")
    
    for i, t in enumerate(tickers):
        print(f"[{i+1}/{len(tickers)}] 正在掃描: {t}")
        res = analyze_stock(t)
        if res: results.append(res)
        time.sleep(1.2) # 避免被 Yahoo 封鎖
        
    df = pd.DataFrame(results).sort_values(by="綜合評分", ascending=False)
    df.to_csv("taiwan_auto_analysis.csv", index=False, encoding="utf-8-sig")
    
    print("\n" + "="*50)
    print("🎯 自動化分析完成！以下為『基本面優+新聞利多』的推薦標的：")
    top_10 = df[df['綜合評分'] >= 50].head(10)
    if not top_10.empty:
        print(top_10[['代號', '綜合評分', '10年漲幅', 'ROE', '最新動態']])
    else:
        print("今日暫無高分標的。")
    print("="*50 + "\n詳細報告已存至: taiwan_auto_analysis.csv")

if __name__ == "__main__":
    main()