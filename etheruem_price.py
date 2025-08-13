import requests
import time

# ✅ Your ETH Discord webhook URL
ETH_DISCORD_WEBHOOK = "https://discordapp.com/api/webhooks/1403034165448020079/egXgJzwvS2A5oDBJVKHXSXXqD28KQZkj_cNAh8I7hboSgAcwyBDJ_18KgOiU60PyM7Jx"

def get_eth_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        'vs_currency': 'usd',
        'ids': 'ethereum',
        'price_change_percentage': '1h,24h'
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            return response.json()[0]  # Only ETH data
        else:
            print(f"❌ API Error: {response.status_code} - {response.text}")
    except Exception as e:
        print("❌ Failed to fetch ETH data:", e)
    return None

def send_eth_update(eth_data):
    price = eth_data['current_price']
    change_1h = eth_data['price_change_percentage_1h_in_currency']
    change_24h = eth_data['price_change_percentage_24h_in_currency']
    market_cap = eth_data.get('market_cap', 0)
    volume_24h = eth_data.get('total_volume', 0)

    trend_emoji = "🚀📈" if change_1h > 0 else "⚠️📉"
    sentiment = "Bullish vibes! Time to HODL or add more! 💪🔥" if change_1h > 0 else "Bear alert! Be cautious and watch your stops! 🐻⚡"

    message = (
        f"**🟣 Ethereum Market Update**\n\n"
        f"{trend_emoji} **1h Change:** {round(change_1h, 2)}%\n"
        f"📊 **24h Change:** {round(change_24h, 2)}%\n"
        f"💰 **Current Price:** ${price:,.2f}\n"
        f"🏦 **Market Cap:** ${market_cap:,.0f}\n"
        f"🔄 **24h Volume:** ${volume_24h:,.0f}\n\n"
        f"{sentiment}"
    )

    try:
        response = requests.post(ETH_DISCORD_WEBHOOK, json={"content": message})
        if response.status_code != 204:
            print(f"⚠️ Discord webhook error: {response.status_code} - {response.text}")
        else:
            print("📤 ETH update sent to Discord.")
    except Exception as e:
        print("❌ Discord post failed:", e)

if __name__ == "__main__":
    while True:
        print("🔎 Checking ETH market...")
        eth = get_eth_data()
        if eth:
            send_eth_update(eth)
        time.sleep(1200)  # 20 minutes
