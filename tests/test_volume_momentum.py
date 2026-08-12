from app.data.mt5_connector import MT5Connector
from app.volume_engine.momentum import VolumeMomentumEngine


connector = MT5Connector()
engine = VolumeMomentumEngine()


print("\nFOREX TRADING PRO v11.0.5")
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
        count=300,
    )

    result = engine.analyze(
        candles
    )

    print("\n" + "-" * 65)
    print(
        f"TIMEFRAME: {timeframe}"
    )

    print(
        "STATE:",
        result.get("state"),
    )

    print(
        "SCORE:",
        result.get("score"),
    )

    volume = result.get(
        "volume",
        {},
    )

    print(
        "RVOL:",
        volume.get("rvol"),
    )

    print(
        "VOLUME STATE:",
        volume.get("state"),
    )

    print(
        "BUYER / SELLER:",
        round(
            volume.get(
                "buyer_pressure_pct",
                0,
            ),
            1,
        ),
        "/",
        round(
            volume.get(
                "seller_pressure_pct",
                0,
            ),
            1,
        ),
    )

    momentum = result.get(
        "momentum",
        {},
    )

    print(
        "EMA ALIGNMENT:",
        momentum.get(
            "ema_alignment"
        ),
    )

    print(
        "RSI:",
        round(
            momentum.get(
                "rsi",
                0,
            ),
            2,
        ),
    )

    print(
        "BODY RATIO:",
        round(
            momentum.get(
                "body_ratio",
                0,
            ),
            2,
        ),
    )

    print(
        "DISPLACEMENT ATR:",
        round(
            momentum.get(
                "displacement_atr",
                0,
            ),
            2,
        ),
    )

    print(
        "STREAK:",
        momentum.get(
            "streak_direction"
        ),
        momentum.get(
            "streak_count"
        ),
    )


connector.disconnect()

print("\nTEST COMPLETE")