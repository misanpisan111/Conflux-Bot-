import requests
import time

DISCORD_WEBHOOK = "https://discord.com/api/webhooks/1402977491429097603/0vlRfzY0aV1zTJEjuj0Q03G9FLueATE5-SmPXGtwRbxLL8fVNd_1UiMNOgAJQL8xINXt"

def get_altcoin_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        'vs_currency': 'usd',
        'order': 'market_cap_desc',
        'per_page': 100,
        'page': 1,
        'sparkline': False,
        'price_change_percentage': '1h,24h'
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Failed to fetch data: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print("❌ Exception fetching altcoin data:", e)
        return []

def find_top_mover(coins, min_change_1h=5, min_volume=1_000_000):
    # Filter coins by criteria and return the one with the highest 1h % increase
    filtered = [
        coin for coin in coins
        if (coin.get("price_change_percentage_1h_in_currency") or 0) > min_change_1h
        and (coin.get("total_volume") or 0) > min_volume
        and coin.get("symbol", "").lower() not in ["btc", "eth", "usdt", "usdc"]
    ]
    if not filtered:
        return None
    # Sort by 1h change descending
    top = sorted(filtered, key=lambda c: c.get("price_change_percentage_1h_in_currency", 0), reverse=True)[0]
    return {
        "name": top["name"],
        "symbol": top["symbol"].upper(),
        "price": top["current_price"],
        "change_1h": round(top["price_change_percentage_1h_in_currency"], 2)
    }

def send_discord_alert(coin):
    if coin:
        message = (
            f"🔥 **{coin['name']} ({coin['symbol']})** is trending right now!\n"
            f"📈 It has increased by **+{coin['change_1h']}%** in the last hour.\n"
            f"💸 Current price: ${coin['price']}\n"
            f"🚀 Invest in it now and ride the wave! 💰✨"
        )
    else:
        message = "⚠️ No altcoins are trending with strong gains right now. Stay tuned! ⏳"

    try:
        response = requests.post(DISCORD_WEBHOOK, json={"content": message})
        if response.status_code != 204:
            print(f"⚠️ Discord webhook failed: {response.status_code} - {response.text}")
        else:
            print("📩 Alert sent to Discord.")
    except Exception as e:
        print("❌ Failed to send Discord alert:", e)

if __name__ == "__main__":
    while True:
        try:
            print("🔍 Checking for trending altcoins...")
            coins = get_altcoin_data()
            top_coin = find_top_mover(coins)
            send_discord_alert(top_coin)
        except Exception as e:
            print("❌ Error:", e)
        time.sleep(300)  # wait 5 minutes before next check
