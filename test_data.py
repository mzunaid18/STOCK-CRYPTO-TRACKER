#!/usr/bin/env python
"""Quick test to verify all data is loaded correctly."""

from services import stocks, crypto

print('✓ Imports successful')
print(f'✓ Indian tickers: {len(stocks.POPULAR_INDIAN_TICKERS)} stocks')
print(f'✓ International tickers: {len(stocks.POPULAR_TICKERS)} stocks')
print(f'✓ Crypto coins: {len(crypto.POPULAR_COINS)} cryptocurrencies')
print()

print('Sample Indian stocks:')
for t in stocks.POPULAR_INDIAN_TICKERS[:5]:
    print(f'  - {t["symbol"]}: {t["name"]}')
print()

print('Sample International stocks:')
for t in stocks.POPULAR_TICKERS[:8]:
    print(f'  - {t["symbol"]}: {t["name"]}')
print()

print('Sample Crypto:')
for c in crypto.POPULAR_COINS[:10]:
    print(f'  - {c["id"]}: {c["symbol"]} - {c["name"]}')
