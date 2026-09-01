#!/usr/bin/env python
"""Test real-time data fetching with diagnostics."""

from services import stocks, crypto

print('Testing Real-Time Data Fetching - Extended Test')
print('='*60)
print()

# Test multiple stocks
test_stocks = [
    ('TCS.NS', 'TCS - India'),
    ('RELIANCE.NS', 'Reliance - India'),
    ('AAPL', 'Apple - USA'),
    ('MSFT', 'Microsoft - USA'),
    ('SAP', 'SAP - Germany'),
]

print('Stock Prices:')
for symbol, name in test_stocks:
    quote = stocks.get_quote(symbol)
    status = '[OK]' if quote else '[--]'
    if quote:
        print(f'  {status} {name:30} -> {quote["price"]} {quote["currency"]}')
    else:
        print(f'  {status} {name:30} -> Data unavailable')
print()

# Test multiple cryptocurrencies
test_cryptos = [
    ('bitcoin', 'Bitcoin'),
    ('ethereum', 'Ethereum'),
    ('solana', 'Solana'),
]

print('Cryptocurrency Prices (Real-time 24/7):')
for coin_id, name in test_cryptos:
    quote = crypto.get_quote(coin_id)
    status = '[OK]' if quote else '[--]'
    if quote:
        print(f'  {status} {name:20} -> ${quote["price"]:,.2f}')
    else:
        print(f'  {status} {name:20} -> Data unavailable')
print()

print('='*60)
print('Summary:')
print('  - Stock data requires valid market hours')
print('  - Cryptocurrency data updates in real-time (24/7)')
print('  - Cache TTL: 30 seconds for quotes')
print('  - All 72 assets available in app')
print('='*60)
