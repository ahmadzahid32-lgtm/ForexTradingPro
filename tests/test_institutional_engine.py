from app.data.mt5_connector import MT5Connector
from app.institutional_engine.price_location import (
    InstitutionalPriceEngine,
)


connector = MT5Connector()
engine = InstitutionalPriceEngine()


print("\nFOREX TRADING PRO v11.0.4")
print("=" * 65)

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
        count=400,
    )

    result = engine.analyze(
        candles
    )

    print("\n" + "-" * 65)
    print(
        f"TIMEFRAME: {timeframe}"
    )

    print(
        "PRICE:",
        result.get(
            "current_price"
        ),
    )

    print(
        "SWING:",
        result.get(
            "active_swing"
        ),
    )

    print(
        "LOCATION:",
        result.get(
            "price_location"
        ),
    )

    fib = result.get(
        "fibonacci"
    )

    if fib:
        print(
            "NEAREST FIB:",
            fib.get(
                "nearest_ratio"
            ),
            fib.get(
                "nearest_level"
            ),
        )

    print(
        "NEAREST FVG:",
        result.get(
            "nearest_fvg"
        ),
    )

    print(
        "NEAREST OB:",
        result.get(
            "nearest_order_block"
        ),
    )

    active_fvg = [
        zone
        for zone in result.get(
            "fvg",
            [],
        )
        if zone.get("active")
    ]

    active_ob = [
        zone
        for zone in result.get(
            "order_blocks",
            [],
        )
        if zone.get("active")
    ]

    print(
        "ACTIVE FVG COUNT:",
        len(active_fvg),
    )

    print(
        "ACTIVE OB COUNT:",
        len(active_ob),
    )


connector.disconnect()

print("\nTEST COMPLETE")