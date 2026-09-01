# Market Pulse

A stock & crypto price tracker built with Flask. Search Indian stocks (NSE),
foreign stocks, or crypto, add them to a personal watchlist kept in three
clearly separated sections, and drill into a detail page with a historical
price chart.

## Features

- Live-ish quotes for Indian stocks (NSE, via `yfinance`'s `.NS` tickers),
  foreign/global stocks (via `yfinance`), and crypto (via the free CoinGecko
  API) — no API keys required
- Watchlist is split into three sections — Indian Stocks, Foreign Stocks,
  Crypto — each with its own search tab, so the three markets never mix
- Prices render in the right currency automatically (₹ for NSE stocks, $ for
  everything else)
- Personal watchlist backed by SQLite, add/remove assets
- Autocomplete search, scoped per market tab
- Detail page per asset with a price history chart and switchable time
  ranges (1D/5D/1M/3M/1Y etc.)
- Scrolling ticker tape across the whole watchlist
- Defensive data layer: if an upstream API is slow or down, pages still
  render with a clear "unavailable" state instead of crashing
- Custom SVG logo, no external image dependency

## Project structure

```
stock-crypto-tracker/
├── app.py                  # Flask app factory + routes
├── config.py                # App configuration
├── extensions.py             # SQLAlchemy instance
├── models.py                 # WatchlistItem model
├── services/
│   ├── cache.py               # Tiny in-process TTL cache
│   ├── stocks.py              # yfinance data access
│   └── crypto.py              # CoinGecko data access
├── templates/                # Jinja2 templates
├── static/
│   ├── css/style.css          # Design system
│   └── js/                    # Search + chart behavior
└── requirements.txt
```

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

The app will be available at `http://127.0.0.1:5000`. A SQLite database is
created automatically at `instance/market_pulse.db` on first run.

## Notes on the data sources

- **Stocks** use `yfinance`, an unofficial wrapper around Yahoo Finance's
  public endpoints. It requires no API key but is rate-limited by Yahoo —
  the app caches quotes for 30 seconds and history for 5 minutes to stay
  well under typical limits.
- **Crypto** uses CoinGecko's free public API (`/coins/markets`,
  `/coins/{id}/market_chart`), also unauthenticated and cached the same way.
- **Indian stocks** are just Yahoo Finance tickers with the NSE suffix
  (`RELIANCE.NS`, `TCS.NS`, etc.) — same `yfinance` library, no separate
  integration needed. BSE-suffixed (`.BO`) tickers also work if you search
  for them directly.
- Because these are free, unauthenticated APIs, treat prices as **delayed /
  best-effort**, not suitable for real trading decisions.

## Extending it

Ideas if you want to keep building:
- Add user accounts so multiple people can have separate watchlists
  (currently single-user/local)
- Add price alerts (e.g. email/webhook when a threshold is crossed) via a
  background scheduler like APScheduler
- Add a portfolio mode that tracks quantity + cost basis, not just price
- Swap SQLite for Postgres if you deploy this beyond local use
