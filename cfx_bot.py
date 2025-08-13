# conflux_hourly_dm_bot.py
# pip install -U discord.py aiohttp python-dotenv matplotlib mplfinance pandas

import os
import asyncio
import logging
import aiohttp
import discord
from dotenv import load_dotenv
import mplfinance as mpf
import pandas as pd
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

TOKEN = os.getenv("TOKEN")
USER_ID_STR = os.getenv("USER_ID")

if TOKEN is None:
    raise ValueError("TOKEN is not set in .env file")

if USER_ID_STR is None:
    raise ValueError("USER_ID is not set in .env file")

try:
    USER_ID = int(USER_ID_STR)
except ValueError:
    raise ValueError("USER_ID in .env must be a valid integer")

INTERVAL_SECONDS = 3600  # 1 hour
COINGECKO_ID = "conflux-token"
VS_CURRENCY = "usd"

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("conflux-bot")

intents = discord.Intents.default()
client = discord.Client(intents=intents)

# === Data Fetch Functions ===
async def fetch_coin_data(session):
    url = f"https://api.coingecko.com/api/v3/coins/{COINGECKO_ID}"
    params = {
        "localization": "false",
        "tickers": "false",
        "market_data": "true",
        "community_data": "false",
        "developer_data": "false",
        "sparkline": "false"
    }
    async with session.get(url, params=params) as resp:
        return await resp.json()

async def fetch_market_chart(session, days=2):
    url = f"https://api.coingecko.com/api/v3/coins/{COINGECKO_ID}/market_chart"
    params = {"vs_currency": VS_CURRENCY, "days": days}
    async with session.get(url, params=params) as resp:
        return await resp.json()

async def fetch_binance_candles():
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": "CFXUSDT", "interval": "15m", "limit": 60}  # last 60 * 15 min = 15 hours
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            data = await resp.json()

    # Convert to DataFrame
    df = pd.DataFrame(data, columns=[
        "time", "open", "high", "low", "close",
        "volume", "close_time", "quote_asset_volume",
        "trades", "taker_base_volume", "taker_quote_volume", "ignore"
    ])

    # Convert correct columns
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    df[["open", "high", "low", "close"]] = df[["open", "high", "low", "close"]].astype(float)

    return df[["time", "open", "high", "low", "close"]]

def plot_dark_candlestick_chart(df, filename):
    df = df.set_index("time")
    df.index.name = "Date"  # Needed to prevent gaps in mplfinance
    mpf.plot(
        df,
        type="candle",
        style=mpf.make_mpf_style(
            base_mpf_style="nightclouds",
            marketcolors=mpf.make_marketcolors(
                up="green", down="red", wick="white", edge="inherit"
            ),
            facecolor="black",
            gridcolor="gray",
            gridstyle="--"
        ),
        title="Conflux (CFX) - 15m Candles",
        ylabel="Price (USD)",
        show_nontrading=False,  # removes spaces
        savefig=dict(fname=filename, dpi=150, bbox_inches="tight")
    )


def plot_dark_candlestick_chart(df, filename):
    df = df.set_index("time")
    mpf.plot(
        df,
        type="candle",
        style=mpf.make_mpf_style(
            base_mpf_style="nightclouds",
            marketcolors=mpf.make_marketcolors(
                up="green", down="red", wick="white", edge="inherit"
            ),
            facecolor="black",
            gridcolor="gray",
            gridstyle="--"
        ),
        title="Conflux (CFX) - Last Hour (1m candles)",
        ylabel="Price (USD)",
        savefig=dict(fname=filename, dpi=150, bbox_inches="tight")
    )

def compute_volume_trend(market_chart):
    vols = market_chart.get("total_volumes", [])
    if not vols:
        return None
    values = [v[1] for v in vols]
    half = len(values) // 2
    older, newer = values[:half], values[half:]
    avg_old = sum(older) / len(older)
    avg_new = sum(newer) / len(newer)
    if avg_old == 0:
        return None
    return ((avg_new - avg_old) / avg_old) * 100

def fmt_usd(amount):
    return f"${amount:,.4f}" if amount < 1 else f"${amount:,.2f}"

# === Discord Bot Events ===
@client.event
async def on_ready():
    log.info(f"Logged in as {client.user}")
    user = await client.fetch_user(USER_ID)

    async with aiohttp.ClientSession() as session:
        while True:
            try:
                data = await fetch_coin_data(session)
                market_chart = await fetch_market_chart(session)
                candles_df = await fetch_binance_candles()

                price = data["market_data"]["current_price"]["usd"]
                change_24h = data["market_data"]["price_change_percentage_24h"]
                market_cap_change = data["market_data"]["market_cap_change_percentage_24h"]
                vol_trend = compute_volume_trend(market_chart)

                msg = (
                    f"📊 **Conflux (CFX) Update**\n"
                    f"💰 Current Price: {fmt_usd(price)}\n"
                    f"📈 24h Change: {change_24h:.2f}%\n"
                    f"🏦 Market Cap Change (24h): {market_cap_change:.2f}%\n"
                    f"📊 Trading Volume Trend: {vol_trend:.2f}% vs prev 24h"
                )

                if not candles_df.empty:
                    chart_file = "conflux_last_hour.png"
                    plot_dark_candlestick_chart(candles_df, chart_file)
                    await user.send(msg, file=discord.File(chart_file))
                else:
                    await user.send(msg)

                log.info("Update sent.")
            except Exception as e:
                log.error(f"Error sending update: {e}")

            await asyncio.sleep(INTERVAL_SECONDS)  # wait 1 hour

# Run bot
client.run(TOKEN)
