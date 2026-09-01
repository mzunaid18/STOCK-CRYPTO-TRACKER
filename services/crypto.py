"""Crypto market data access, backed by the free CoinGecko public API.

Same defensive philosophy as services/stocks.py: never raise on upstream
failure, always return an empty/None result the templates already know how
to render as an empty state.
"""

import logging

import requests

from config import Config
from services.cache import cache

logger = logging.getLogger(__name__)

BASE_URL = Config.COINGECKO_BASE_URL
QUOTE_TTL = 30
HISTORY_TTL = 300
COIN_LIST_TTL = 3600
REQUEST_TIMEOUT = 8


def _get(path, params=None):
    url = f"{BASE_URL}{path}"
    response = requests.get(url, params=params or {}, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def get_coin_list():
    """Return the full list of supported coins as [{id, symbol, name}]."""
    cache_key = "coin_list"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        coins = _get("/coins/list")
    except Exception:
        logger.exception("Failed to fetch CoinGecko coin list")
        coins = []

    cache.set(cache_key, coins, COIN_LIST_TTL)
    return coins


def search_coins(query):
    """Search coins by name or symbol substring match."""
    query = (query or "").strip().lower()
    if not query:
        return []

    all_coins = get_coin_list()
    matches = [
        c for c in all_coins
        if query == c.get("symbol", "").lower() or query in c.get("name", "").lower()
    ]

    # Exact symbol matches first, then alphabetical, capped for a clean dropdown
    matches.sort(key=lambda c: (c.get("symbol", "").lower() != query, c.get("name", "")))
    return matches[:8]


def get_quote(coin_id):
    """Return current quote data for a single coin, or None on failure."""
    coin_id = (coin_id or "").strip().lower()
    if not coin_id:
        return None

    cache_key = f"quote:{coin_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        data = _get(
            "/coins/markets",
            params={"vs_currency": "usd", "ids": coin_id, "price_change_percentage": "24h"},
        )
        if not data:
            return None
        row = data[0]
        quote = {
            "id": row.get("id"),
            "symbol": (row.get("symbol") or "").upper(),
            "name": row.get("name"),
            "price": row.get("current_price"),
            "change": row.get("price_change_24h"),
            "change_pct": row.get("price_change_percentage_24h"),
            "day_high": row.get("high_24h"),
            "day_low": row.get("low_24h"),
            "volume": row.get("total_volume"),
            "market_cap": row.get("market_cap"),
            "image": row.get("image"),
            "currency": "USD",
        }
    except Exception:
        logger.exception("Failed to fetch quote for coin_id=%r", coin_id)
        return None

    cache.set(cache_key, quote, QUOTE_TTL)
    return quote


def get_quotes(coin_ids):
    """Return quotes for multiple coins in a single upstream request."""
    coin_ids = [c.strip().lower() for c in coin_ids if c and c.strip()]
    if not coin_ids:
        return []

    cache_key = f"quotes:{','.join(sorted(coin_ids))}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        data = _get(
            "/coins/markets",
            params={
                "vs_currency": "usd",
                "ids": ",".join(coin_ids),
                "price_change_percentage": "24h",
            },
        )
        quotes = [
            {
                "id": row.get("id"),
                "symbol": (row.get("symbol") or "").upper(),
                "name": row.get("name"),
                "price": row.get("current_price"),
                "change": row.get("price_change_24h"),
                "change_pct": row.get("price_change_percentage_24h"),
                "day_high": row.get("high_24h"),
                "day_low": row.get("low_24h"),
                "volume": row.get("total_volume"),
                "market_cap": row.get("market_cap"),
                "image": row.get("image"),
                "currency": "USD",
            }
            for row in data
        ]
    except Exception:
        logger.exception("Failed to fetch quotes for coin_ids=%r", coin_ids)
        quotes = []

    cache.set(cache_key, quotes, QUOTE_TTL)
    return quotes


def get_history(coin_id, days=30):
    """Return [{date, close}] price history for charting."""
    coin_id = (coin_id or "").strip().lower()
    cache_key = f"history:{coin_id}:{days}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    points = []
    try:
        data = _get(f"/coins/{coin_id}/market_chart", params={"vs_currency": "usd", "days": days})
        for timestamp_ms, price in data.get("prices", []):
            from datetime import datetime, timezone

            dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
            fmt = "%Y-%m-%d %H:%M" if days <= 2 else "%Y-%m-%d"
            points.append({"date": dt.strftime(fmt), "close": round(price, 6)})
    except Exception:
        logger.exception("Failed to fetch history for coin_id=%r", coin_id)
        points = []

    cache.set(cache_key, points, HISTORY_TTL)
    return points


# A small curated set for the dashboard's "trending" rail — avoids an extra
# network call to /search/trending on every page load.
POPULAR_COINS = [
    # Bitcoin & Ethereum
    {"id": "bitcoin", "symbol": "BTC", "name": "Bitcoin"},
    {"id": "ethereum", "symbol": "ETH", "name": "Ethereum"},
    # Layer 2 & Scaling
    {"id": "solana", "symbol": "SOL", "name": "Solana"},
    {"id": "polygon", "symbol": "MATIC", "name": "Polygon"},
    {"id": "arbitrum", "symbol": "ARB", "name": "Arbitrum"},
    # Stablecoin
    {"id": "tether", "symbol": "USDT", "name": "Tether"},
    {"id": "usd-coin", "symbol": "USDC", "name": "USD Coin"},
    # DeFi & Tokens
    {"id": "ripple", "symbol": "XRP", "name": "XRP"},
    {"id": "cardano", "symbol": "ADA", "name": "Cardano"},
    {"id": "polkadot", "symbol": "DOT", "name": "Polkadot"},
    # Meme & Community
    {"id": "dogecoin", "symbol": "DOGE", "name": "Dogecoin"},
    {"id": "shiba-inu", "symbol": "SHIB", "name": "Shiba Inu"},
    # AI & Machine Learning
    {"id": "fetch-ai", "symbol": "FET", "name": "Fetch.ai"},
    {"id": "render-token", "symbol": "RNDR", "name": "Render Token"},
    # Privacy Coins
    {"id": "monero", "symbol": "XMR", "name": "Monero"},
    {"id": "zcash", "symbol": "ZEC", "name": "Zcash"},
    # Exchange Tokens
    {"id": "binancecoin", "symbol": "BNB", "name": "Binance Coin"},
    {"id": "uniswap", "symbol": "UNI", "name": "Uniswap"},
    {"id": "aave", "symbol": "AAVE", "name": "Aave"},
    # Layer 1 Alternatives
    {"id": "cosmos", "symbol": "ATOM", "name": "Cosmos"},
    {"id": "near", "symbol": "NEAR", "name": "Near Protocol"},
    {"id": "avalanche-2", "symbol": "AVAX", "name": "Avalanche"},
]
