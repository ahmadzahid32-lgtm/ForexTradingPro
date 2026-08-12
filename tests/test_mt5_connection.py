from app.data.mt5_connector import MT5Connector


connector = MT5Connector()

print("\nFOREX TRADING PRO v11.0.0")
print("=" * 50)

if not connector.connect():
    print("MT5 CONNECTION: FAILED")
    raise SystemExit(1)

print("MT5 CONNECTION: OK")

symbol = connector.find_symbol("XAUUSD")

if not symbol:
    print("XAUUSD: NOT FOUND")
    connector.disconnect()
    raise SystemExit(1)

print(f"GOLD SYMBOL: {symbol}")

tick = connector.get_tick(symbol)

if tick:
    print(f"BID: {tick['bid']}")
    print(f"ASK: {tick['ask']}")
    print(f"SPREAD: {tick['spread']}")

print("\nTIMEFRAME DATA")
print("-" * 50)

for timeframe in [
    "M1",
    "M5",
    "M15",
    "M30",
    "H1",
    "H4",
    "D1",
]:
    candles = connector.get_candles(
        symbol,
        timeframe,
        100,
    )

    print(
        f"{timeframe:<4} "
        f"{len(candles):>4} candles"
    )

connector.disconnect()

print("\nTEST COMPLETE")