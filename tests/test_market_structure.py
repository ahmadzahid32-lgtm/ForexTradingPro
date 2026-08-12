from app.data.mt5_connector import MT5Connector
from app.market_engine.structure import MarketStructureEngine


connector = MT5Connector()
engine = MarketStructureEngine()


print("\nFOREX TRADING PRO v11.0.2")
print("=" * 60)

if not connector.connect():
    print("MT5 CONNECTION: FAILED")
    raise SystemExit(1)

symbol = connector.find_symbol("XAUUSD")

if not symbol:
    print("GOLD SYMBOL: NOT FOUND")
    connector.disconnect()
    raise SystemExit(1)

print(f"GOLD SYMBOL: {symbol}")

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
        symbol=symbol,
        timeframe=timeframe,
        count=300,
    )

    result = engine.analyze(candles)

    print("\n" + "-" * 60)
    print(f"TIMEFRAME: {timeframe}")
    print(f"TREND: {result.get('trend')}")
    print(
        "MARKET STATE:",
        result.get("market_state", {}).get("state"),
    )
    print("SUPPORT:", result.get("support"))
    print("RESISTANCE:", result.get("resistance"))

    structure = result.get("structure", {})

    print(
        "STRUCTURE:",
        structure.get("last_high_label"),
        structure.get("last_low_label"),
    )

    bos_choch = result.get("bos_choch", {})

    print(
        "BOS/CHOCH:",
        bos_choch,
    )

connector.disconnect()

print("\nTEST COMPLETE")