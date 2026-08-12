from app.data.mt5_connector import MT5Connector
from app.liquidity_engine.liquidity import LiquidityEngine


connector = MT5Connector()
engine = LiquidityEngine()


print("\nFOREX TRADING PRO v11.0.3")
print("=" * 60)

if not connector.connect():
    print("MT5 CONNECTION: FAILED")
    raise SystemExit(1)

symbol = connector.find_symbol(
    "XAUUSD"
)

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

    result = engine.analyze(
        candles
    )

    print("\n" + "-" * 60)

    print(
        f"TIMEFRAME: {timeframe}"
    )

    print(
        "EQH:",
        result.get("eqh"),
    )

    print(
        "EQL:",
        result.get("eql"),
    )

    print(
        "BUY-SIDE LIQUIDITY:",
        result.get(
            "buy_side_liquidity"
        ),
    )

    print(
        "SELL-SIDE LIQUIDITY:",
        result.get(
            "sell_side_liquidity"
        ),
    )

    print(
        "SWEEP:",
        result.get("sweep"),
    )

    print(
        "NEAREST TARGET:",
        result.get(
            "nearest_target"
        ),
    )


connector.disconnect()

print("\nTEST COMPLETE")