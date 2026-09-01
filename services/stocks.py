"""Stock market data access, backed by Yahoo Finance via yfinance.

All functions degrade gracefully: on any upstream failure they return None
(single quote) or an empty list (searches/history) rather than raising, so a
flaky third-party API never takes down a page render. Callers are expected
to handle the "no data" case in the template.
"""

import logging

import yfinance as yf

from services.cache import cache

logger = logging.getLogger(__name__)

QUOTE_TTL = 30
HISTORY_TTL = 300
SEARCH_TTL = 3600

# Curated fallback lists used when the free-text search endpoint is
# unreachable, and to power the "trending" rails on the dashboard without an
# extra network round trip. Indian tickers carry the ".NS" (NSE) suffix that
# yfinance/Yahoo Finance requires to resolve them.
POPULAR_TICKERS = [
    # US Tech Giants
    {"symbol": "AAPL", "name": "Apple Inc."},
    {"symbol": "MSFT", "name": "Microsoft Corporation"},
    {"symbol": "GOOGL", "name": "Alphabet Inc."},
    {"symbol": "AMZN", "name": "Amazon.com Inc."},
    {"symbol": "NVDA", "name": "NVIDIA Corporation"},
    {"symbol": "TSLA", "name": "Tesla Inc."},
    {"symbol": "META", "name": "Meta Platforms Inc."},
    # US Finance & Banking
    {"symbol": "JPM", "name": "JPMorgan Chase & Co."},
    {"symbol": "GS", "name": "Goldman Sachs Group Inc."},
    {"symbol": "BAC", "name": "Bank of America Corp."},
    # US Energy & Utilities
    {"symbol": "XOM", "name": "Exxon Mobil Corporation"},
    {"symbol": "CVX", "name": "Chevron Corporation"},
    # UK & Europe
    {"symbol": "ASML", "name": "ASML Holding N.V. (Netherlands)"},
    {"symbol": "SAP", "name": "SAP SE (Germany)"},
    {"symbol": "NOVARTIS", "name": "Novartis AG (Switzerland)"},
    {"symbol": "ROCHE", "name": "Roche Holding AG (Switzerland)"},
    {"symbol": "LVMH", "name": "LVMH Moët Hennessy Louis Vuitton (France)"},
    # Hong Kong & China
    {"symbol": "0700.HK", "name": "Tencent Holdings Ltd. (Hong Kong)"},
    {"symbol": "BABA", "name": "Alibaba Group Holding Ltd. (China)"},
    {"symbol": "0939.HK", "name": "China Construction Bank (Hong Kong)"},
    # Japan & South Korea
    {"symbol": "SONY", "name": "Sony Group Corporation (Japan)"},
    {"symbol": "SAMSUNG.KS", "name": "Samsung Electronics (South Korea)"},
    # Canada & Australia
    {"symbol": "RY", "name": "Royal Bank of Canada"},
    {"symbol": "BHP", "name": "BHP Group Limited (Australia)"},
]

POPULAR_INDIAN_TICKERS = [
    # Top tier - largest market cap
    {"symbol": "RELIANCE.NS", "name": "Reliance Industries Ltd."},
    {"symbol": "TCS.NS", "name": "Tata Consultancy Services Ltd."},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank Ltd."},
    {"symbol": "INFY.NS", "name": "Infosys Ltd."},
    {"symbol": "ICICIBANK.NS", "name": "ICICI Bank Ltd."},
    # IT & Software
    {"symbol": "WIPRO.NS", "name": "Wipro Ltd."},
    {"symbol": "TECHM.NS", "name": "Tech Mahindra Ltd."},
    {"symbol": "LTIM.NS", "name": "LTIMindtree Ltd."},
    # Auto & Manufacturing
    {"symbol": "TATAMOTORS.NS", "name": "Tata Motors Ltd."},
    {"symbol": "MARUTI.NS", "name": "Maruti Suzuki India Ltd."},
    {"symbol": "BAJAJFINSV.NS", "name": "Bajaj Finserv Ltd."},
    # Banking & Finance
    {"symbol": "SBIN.NS", "name": "State Bank of India"},
    {"symbol": "AXISBANK.NS", "name": "Axis Bank Ltd."},
    {"symbol": "KOTAKBANK.NS", "name": "Kotak Mahindra Bank Ltd."},
    {"symbol": "HDFC.NS", "name": "Housing Development Finance Corporation Ltd."},
    # Energy & Infrastructure
    {"symbol": "POWERGRID.NS", "name": "Power Grid Corporation of India Ltd."},
    {"symbol": "NTPC.NS", "name": "National Thermal Power Corporation Ltd."},
    {"symbol": "IOC.NS", "name": "Indian Oil Corporation Ltd."},
    {"symbol": "GAIL.NS", "name": "Gail (India) Ltd."},
    # Pharma & Healthcare
    {"symbol": "SUNPHARMA.NS", "name": "Sun Pharmaceutical Industries Ltd."},
    {"symbol": "DRREDDY.NS", "name": "Dr. Reddy's Laboratories Ltd."},
    {"symbol": "CIPLA.NS", "name": "Cipla Ltd."},
    # Consumer & Retail
    {"symbol": "ITC.NS", "name": "ITC Ltd."},
    {"symbol": "NESTLEIND.NS", "name": "Nestlé India Ltd."},
    # Telecom
    {"symbol": "JIOTOWERS.NS", "name": "Jio Financial Communication Ltd."},
    {"symbol": "BHARTIARTL.NS", "name": "Bharti Airtel Ltd."},
]

# Exchange codes Yahoo Finance uses for Indian listings
_INDIAN_EXCHANGES = {"NSI", "BSE"}


def _strip_indian_suffix(symbol):
    """RELIANCE.NS -> RELIANCE, for a cleaner display symbol."""
    return symbol.split(".")[0]


def search_symbols(query, market="US"):
    """Search Yahoo Finance for tickers matching a free-text query.

    `market` is "IN" for NSE/BSE-listed stocks or "US" for everything else
    (US and other global exchanges). Results are filtered to match.
    """
    query = (query or "").strip()
    if not query:
        return []

    cache_key = f"search:{market}:{query.lower()}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    results = []
    try:
        raw = yf.Search(query, max_results=15).quotes
        for item in raw:
            symbol = item.get("symbol")
            exchange = item.get("exchange", "")
            if not symbol:
                continue
            is_indian = exchange in _INDIAN_EXCHANGES or symbol.endswith((".NS", ".BO"))
            if market == "IN" and not is_indian:
                continue
            if market == "US" and is_indian:
                continue
            results.append(
                {
                    "symbol": symbol,
                    "display_symbol": _strip_indian_suffix(symbol) if is_indian else symbol,
                    "name": item.get("shortname") or item.get("longname") or symbol,
                    "exchange": exchange,
                }
            )
    except Exception:
        logger.exception("Stock search failed for query=%r market=%r", query, market)

    if not results:
        fallback_pool = POPULAR_INDIAN_TICKERS if market == "IN" else POPULAR_TICKERS
        results = [
            {
                "symbol": t["symbol"],
                "display_symbol": _strip_indian_suffix(t["symbol"]) if market == "IN" else t["symbol"],
                "name": t["name"],
                "exchange": "",
            }
            for t in fallback_pool
            if query.upper() in t["symbol"].upper() or query.lower() in t["name"].lower()
        ]

    cache.set(cache_key, results, SEARCH_TTL)
    return results[:8]


def get_quote(symbol):
    """Return current quote data for a single ticker, or None on failure."""
    symbol = (symbol or "").upper().strip()
    if not symbol:
        return None

    cache_key = f"quote:{symbol}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        ticker = yf.Ticker(symbol)
        fast = ticker.fast_info
        price = fast.get("last_price")
        prev_close = fast.get("previous_close")

        if price is None:
            return None

        change = None
        change_pct = None
        if prev_close:
            change = price - prev_close
            change_pct = (change / prev_close) * 100

        info = {}
        try:
            info = ticker.get_info() or {}
        except Exception:
            pass

        quote = {
            "symbol": symbol,
            "name": info.get("shortName") or info.get("longName") or symbol,
            "price": round(price, 2) if price is not None else None,
            "previous_close": round(prev_close, 2) if prev_close else None,
            "change": round(change, 2) if change is not None else None,
            "change_pct": round(change_pct, 2) if change_pct is not None else None,
            "day_high": round(fast.get("day_high"), 2) if fast.get("day_high") else None,
            "day_low": round(fast.get("day_low"), 2) if fast.get("day_low") else None,
            "volume": fast.get("last_volume"),
            "market_cap": info.get("marketCap"),
            "currency": fast.get("currency", "USD"),
        }
    except Exception:
        logger.exception("Failed to fetch quote for symbol=%r", symbol)
        return None

    cache.set(cache_key, quote, QUOTE_TTL)
    return quote


def get_quotes(symbols):
    """Return quotes for multiple tickers, skipping any that fail."""
    quotes = []
    for symbol in symbols:
        quote = get_quote(symbol)
        if quote:
            quotes.append(quote)
    return quotes


def get_history(symbol, period="1mo", interval="1d"):
    """Return [{date, close}] price history for charting."""
    symbol = (symbol or "").upper().strip()
    cache_key = f"history:{symbol}:{period}:{interval}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    points = []
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period, interval=interval)
        for index, row in hist.iterrows():
            points.append(
                {
                    "date": index.strftime("%Y-%m-%d %H:%M") if interval.endswith("m") else index.strftime("%Y-%m-%d"),
                    "close": round(float(row["Close"]), 4),
                }
            )
    except Exception:
        logger.exception("Failed to fetch history for symbol=%r", symbol)
        points = []

    cache.set(cache_key, points, HISTORY_TTL)
    return points
