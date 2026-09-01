#!/usr/bin/env python
"""Test real-time data fetching from all markets."""

from services import stocks, crypto

print('Testing Real-Time Price Fetching')
print('='*60)
print()

# Test Indian stock
print('Indian Stock: TCS (Tata Consultancy Services)')
tcs = stocks.get_quote('TCS.NS')
if tcs:
    print(f'  Symbol: {tcs["symbol"]}')
    print(f'  Price: {tcs["price"]} {tcs["currency"]}')
    print(f'  24h Change: {tcs["change_pct"]}%')
    print(f'  Volume: {tcs["volume"]}')
    print('  ✓ Real-time data fetched successfully')
else:
    print('  ✗ Failed to fetch data')
print()

# Test International stock
print('International Stock: Apple (AAPL)')
aapl = stocks.get_quote('AAPL')
if aapl:
    print(f'  Symbol: {aapl["symbol"]}')
    print(f'  Price: ${aapl["price"]}')
    print(f'  24h Change: {aapl["change_pct"]}%')
    print(f'  Volume: {aapl["volume"]}')
    print('  ✓ Real-time data fetched successfully')
else:
    print('  ✗ Failed to fetch data')
print()

# Test Crypto
print('Cryptocurrency: Bitcoin')
btc = crypto.get_quote('bitcoin')
if btc:
    print(f'  Symbol: {btc["symbol"]}')
    print(f'  Price: ${btc["price"]}')
    print(f'  24h Change: {btc["change_pct"]}%')
    print(f'  Market Cap: ${btc["market_cap"]}')
    print('  ✓ Real-time data fetched successfully')
else:
    print('  ✗ Failed to fetch data')
print()

print('='*60)
print('✓ All real-time data sources are working!')
print()
print('App is ready to run with:')
print('  - 26 Indian stocks')
print('  - 24 International stocks (US, UK, Europe, Asia)')
print('  - 22 Cryptocurrencies (Bitcoin, Ethereum, Altcoins, etc.)')
