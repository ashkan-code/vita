import os, time, requests
from datetime import datetime, timezone

BIN = "https://data-api.binance.vision/api/v3"
XT = "https://fapi.xt.com/future/market/v1/public/q"
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
session = requests.Session()

def get(url, **params):
    r = session.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()

def ema(values, n):
    e = values[0]
    a = 2/(n+1)
    for x in values[1:]:
        e += a*(x-e)
    return e

def candles(symbol, interval, limit=90):
    return get(BIN+"/klines", symbol=symbol, interval=interval, limit=limit)

def trend(symbol, interval):
    c = candles(symbol, interval, 90)
    closes = [float(x[4]) for x in c[:-1]]
    e9, e21 = ema(closes[-40:], 9), ema(closes[-40:], 21)
    last = closes[-1]
    return "LONG" if last > e9 > e21 else "SHORT" if last < e9 < e21 else "NEUTRAL"

def send(text):
    session.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                 data={"chat_id": CHAT_ID, "text": text}, timeout=15).raise_for_status()

def main():
    xt_rows = get(XT+"/tickers").get("result", [])
    xt_symbols = {x["s"].replace("_","").upper() for x in xt_rows
                  if x.get("s","").lower().endswith("_usdt")}
    info = get(BIN+"/exchangeInfo")["symbols"]
    spot = {x["symbol"] for x in info if x["status"]=="TRADING" and x["quoteAsset"]=="USDT"}
    tickers = get(BIN+"/ticker/24hr")
    top = sorted((x for x in tickers if x["symbol"] in spot and x["symbol"] in xt_symbols),
                 key=lambda x: float(x.get("quoteVolume",0)), reverse=True)[:200]
    btc = trend("BTCUSDT", "15m")
    signals = []
    for t in top:
        s = t["symbol"]
        try:
            c = candles(s, "15m", 5)
            # c[-1] is the still-open candle; p is label candle, k is the last closed candle.
            p, k = c[-3], c[-2]
            po, ph, pl, pc = map(float, p[1:5])
            ko, kh, kl, kc = map(float, k[1:5])
            direction = "LONG" if pl == po < pc and kl < pl and kc > pl else "SHORT" if ph == po > pc and kh > ph and kc < ph else None
            if direction and direction == btc and trend(s, "15m") == direction:
                signals.append(f"{s.replace('USDT','_USDT')} {direction}\nlabel level: {pl if direction=='LONG' else ph:g}\nsweep: {kl if direction=='LONG' else kh:g}\nclose: {kc:g}")
        except Exception:
            continue
    if signals:
        send("CONFIRMED 15m\nBTC trend: "+btc+"\n\n"+"\n\n".join(signals))
    print(datetime.now(timezone.utc).isoformat(), "BTC", btc, "signals", len(signals))

if __name__ == "__main__":
    main()
