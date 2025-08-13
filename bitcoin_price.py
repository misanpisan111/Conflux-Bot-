import requests
import time

# ✅ Your BTC Discord webhook URL
BTC_DISCORD_WEBHOOK = "https://discordapp.com/api/webhooks/1403029252819128493/JZt4-wSQxP2Fm1EMs1LQ3ALhRE2hELs1UulL7m2P_Z6rpo9mP4LDbVSx3VmJRyLF9Yuc"

def get_btc_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        'vs_currency': 'usd',
        'ids': 'bitcoin',
        'price_change_percentage': '1h,24h'
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            return response.json()[0]  # Only one coin: BTC
        else:
            print(f"❌ API Error: {response.status_code} - {response.text}")
    except Exception as e:
        print("❌ Failed to fetch BTC data:", e)
    return None

def send_btc_update(btc_data):
    price = btc_data['current_price']
    change_1h = btc_data['price_change_percentage_1h_in_currency']
    change_24h = btc_data['price_change_percentage_24h_in_currency']
    market_cap = btc_data.get('market_cap', 0)
    volume_24h = btc_data.get('total_volume', 0)

    trend_emoji = "🚀📈" if change_1h > 0 else "⚠️📉"
    sentiment = "Bullish vibes! Time to HODL or buy more! 💪🔥" if change_1h > 0 else "Bear alert! Stay cautious and watch your stops! 🐻⚡"

    message = (
        f"**🟡 Bitcoin Market Update**\n\n"
        f"{trend_emoji} **1h Change:** {round(change_1h, 2)}%\n"
        f"📊 **24h Change:** {round(change_24h, 2)}%\n"
        f"💰 **Current Price:** ${price:,.2f}\n"
        f"🏦 **Market Cap:** ${market_cap:,.0f}\n"
        f"🔄 **24h Volume:** ${volume_24h:,.0f}\n\n"
        f"{sentiment}"
    )

    try:
        response = requests.post(BTC_DISCORD_WEBHOOK, json={"content": message})
        if response.status_code != 204:
            print(f"⚠️ Discord webhook error: {response.status_code} - {response.text}")
        else:
            print("📤 BTC update sent to Discord.")
    except Exception as e:
        print("❌ Discord post failed:", e)

if __name__ == "__main__":
    while True:
        print("🔎 Checking BTC market...")
        btc = get_btc_data()
        if btc:
            send_btc_update(btc)
        time.sleep(1200)  # 20 minutes
