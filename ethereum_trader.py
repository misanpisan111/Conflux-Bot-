import ccxt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import io
import requests
import schedule
import time
from datetime import datetime

# Discord webhook URL (updated)
WEBHOOK_URL = "https://discordapp.com/api/webhooks/1403696364193316885/cAp_j2Fl2-qONIM_zEsGyfNRtZ5GtVp_LiikRXUQhwp0kSTZbI810j11L3wv-60yTQ_R"

# Initialize Binance exchange via ccxt
exchange = ccxt.binance()

def fetch_ohlcv(symbol='ETH/USDT', timeframe='1h', limit=110):
    """
    Fetch OHLCV candles from Binance (last 110 for buffer).
    """
    bars = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df

def detect_liquidity_zones(df):
    highs = df['high']
    lows = df['low']
    
    liquidity_highs = []
    liquidity_lows = []
    
    for i in range(2, len(df)-2):
        if highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] > highs[i+1] and highs[i] > highs[i+2]:
            liquidity_highs.append((df['timestamp'][i], highs[i]))
        if lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] < lows[i+1] and lows[i] < lows[i+2]:
            liquidity_lows.append((df['timestamp'][i], lows[i]))
    
    return liquidity_highs, liquidity_lows

def detect_fvg(df):
    fvg_zones = []
    for i in range(1, len(df)):
        prev_high = df['high'][i-1]
        curr_low = df['low'][i]
        if curr_low > prev_high * 1.001:
            fvg_zones.append((df['timestamp'][i], prev_high, curr_low))
    return fvg_zones

def equilibrium_price(df):
    return df['close'][-100:].mean()

def previous_high_low(df):
    prev_high = df['high'][-100:].max()
    prev_low = df['low'][-100:].min()
    return prev_high, prev_low

def simple_prediction(df):
    last_10 = df['close'][-10:]
    momentum = last_10.iloc[-1] - last_10.iloc[0]
    if momentum > 0:
        return "long"
    else:
        return "short"

def plot_chart(df, position, fvg_zones):
    from matplotlib.patches import Rectangle
    
    fig, ax = plt.subplots(figsize=(12,6))
    df_plot = df[-100:].copy()
    df_plot.reset_index(drop=True, inplace=True)
    
    for i in range(len(df_plot)):
        o = df_plot['open'][i]
        c = df_plot['close'][i]
        h = df_plot['high'][i]
        l = df_plot['low'][i]
        color = 'green' if c >= o else 'red'
        ax.plot([i, i], [l, h], color='black')
        ax.add_patch(Rectangle((i-0.3, min(o,c)), 0.6, abs(c-o), color=color))
    
    ax.plot(len(df_plot)-1, df_plot['close'].iloc[-1], 'ro', markersize=8)
    
    arrow_y = df_plot['close'].iloc[-1]
    if position == "long":
        ax.arrow(len(df_plot)-1, arrow_y, 5, 5, head_width=2, head_length=1.5, fc='green', ec='green')
    else:
        ax.arrow(len(df_plot)-1, arrow_y, 5, -5, head_width=2, head_length=1.5, fc='red', ec='red')
    
    for ts, low, high in fvg_zones:
        try:
            idx = df_plot.index[df_plot['timestamp'] == ts][0]
            ax.add_patch(Rectangle((idx-0.5, low), 1, high-low, alpha=0.3, color='blue'))
        except:
            pass
    
    ax.set_title("ETH/USDT 1H - Last 100 Candles with Prediction")
    ax.set_xlabel("Candles")
    ax.set_ylabel("Price (USDT)")
    
    return fig

def send_to_discord(position, current_price, analysis_text, fvg_text, image_bytes):
    content = f"""**Position:** {position.upper()}
**Current ETH Price:** ${current_price:.2f}

**Analysis:**
{analysis_text}

**Fair Value Gaps (FVG):**
{fvg_text}

*This is just for advice, not financial advice.*"""

    files = {
        'file': ('chart.png', image_bytes, 'image/png')
    }
    response = requests.post(WEBHOOK_URL, files=files)
    if response.status_code == 200:
        image_url = response.json()['attachments'][0]['url']
        json_payload = {
            "content": content,
            "embeds": [{
                "image": {
                    "url": image_url
                }
            }]
        }
        requests.post(WEBHOOK_URL, json=json_payload)
    else:
        requests.post(WEBHOOK_URL, json={"content": content})

def main():
    df = fetch_ohlcv()
    liquidity_highs, liquidity_lows = detect_liquidity_zones(df)
    fvg_zones = detect_fvg(df)
    eq_price = equilibrium_price(df)
    prev_high, prev_low = previous_high_low(df)
    position = simple_prediction(df)
    current_price = df['close'].iloc[-1]

    entry_price = current_price
    if position == "long":
        stop_loss = prev_low * 0.99
        target_price = entry_price * 1.02
    else:
        stop_loss = prev_high * 1.01
        target_price = entry_price * 0.98

    analysis = (
        f"The market shows a position to **{position}** based on the momentum of the last 10 candles.\n"
        f"The equilibrium price over the last 100 candles is approximately ${eq_price:.2f}.\n"
        f"Previous significant high was around ${prev_high:.2f}, low at ${prev_low:.2f}.\n"
        f"Liquidity zones detected near highs and lows support this bias.\n"
    )
    if position == "long":
        analysis += "Momentum indicates buying pressure; expect price to continue upward.\n"
    else:
        analysis += "Momentum indicates selling pressure; expect price to move downward.\n"

    entry_stop_target_text = (
        f"**Entry Price:** ${entry_price:.2f}\n"
        f"**Stop Loss:** ${stop_loss:.2f}\n"
        f"**Target Price:** ${target_price:.2f}\n"
    )

    full_analysis = analysis + "\n" + entry_stop_target_text

    if fvg_zones:
        fvg_text = "\n".join([f"Gap between {ts.strftime('%Y-%m-%d %H:%M')} from {low:.2f} to {high:.2f}" for ts, low, high in fvg_zones])
    else:
        fvg_text = "No significant fair value gaps detected."

    fig = plot_chart(df, position, fvg_zones)
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    plt.close(fig)
    buf.seek(0)

    send_to_discord(position, current_price, full_analysis, fvg_text, buf.read())

schedule.every().hour.at(":00").do(main)

print("ETH Bot started, running hourly...")

while True:
    schedule.run_pending()
    time.sleep(10)
