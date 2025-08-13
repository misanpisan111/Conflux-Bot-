import yfinance as yf
import pandas as pd
import requests
from ta.momentum import RSIIndicator
from datetime import datetime

# === CONFIGURATION ===
DISCORD_WEBHOOK_URL = "https://discordapp.com/api/webhooks/1403074674493100204/R_oeL4ostCf-Rrn5jNKBhLIklyYw9gxRctRDgWJG3GWoGKc-rXEzmTFzNke2LYRSUMp-"
SYMBOL = "BTC-USD"
INTERVAL = "1h"
LOOKBACK = "60d"

# === Send to Discord ===
def send_to_discord(message):
    payload = {"content": message}
    response = requests.post(DISCORD_WEBHOOK_URL, json=payload)
    if response.status_code != 204:
        print(f"❌ Failed to send message: {response.status_code}, {response.text}")

# === Fetch price data ===
def fetch_data():
    df = yf.download(SYMBOL, period=LOOKBACK, interval=INTERVAL, auto_adjust=False)
    df.dropna(inplace=True)
    return df

# === Strategy Logic ===
def analyze(df):
    df['sma50'] = df['Close'].rolling(window=50).mean()
    df['sma200'] = df['Close'].rolling(window=200).mean()
    close_series = df['Close'].astype(float).squeeze()
    df['rsi'] = RSIIndicator(close=close_series).rsi()
    df.dropna(inplace=True)

    if len(df) == 0:
        return None

    last = df.iloc[-1]

    try:
        sma50 = float(last['sma50'])
        sma200 = float(last['sma200'])
        rsi = float(last['rsi'])
        entry = float(last['Close'])
    except:
        return None

    signal = None
    sl = tp = direction = None

    if sma50 > sma200 and rsi < 70:
        signal = "LONG"
        sl = round(entry * 0.97, 2)
        tp = round(entry * 1.05, 2)
        direction = "Expecting upward movement"

    elif sma50 < sma200 and rsi > 30:
        signal = "SHORT"
        sl = round(entry * 1.03, 2)
        tp = round(entry * 0.95, 2)
        direction = "Expecting downward movement"

    if signal:
        return {
            "signal": signal,
            "entry": round(entry, 2),
            "sl": sl,
            "tp": tp,
            "direction": direction,
            "time": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        }

    return None

# === Main Bot Logic ===
def main():
    try:
        df = fetch_data()
        trade = analyze(df)

        if trade:
            msg = f"""
🚨 **BTC Trade Signal** ({trade['time']})
**Direction**: {trade['signal']}
**Entry Price**: ${trade['entry']}
**Stop Loss**: ${trade['sl']}
**Take Profit**: ${trade['tp']}
**Analysis**: {trade['direction']}
"""
            send_to_discord(msg)
            print("✅ Signal sent to Discord.")
        else:
            print("ℹ️ No valid trade signal at this time.")

    except Exception as e:
        print(f"❌ Error: {e}")

# === Run Bot ===
if __name__ == "__main__":
    main()
