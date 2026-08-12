from app.data.mt5_connector import MT5Connector
from app.market_engine.structure import (
    MarketStructureEngine,
)
from app.liquidity_engine.liquidity import (
    LiquidityEngine,
)
from app.institutional_engine.price_location import (
    InstitutionalPriceEngine,
)
from app.volume_engine.momentum import (
    VolumeMomentumEngine,
)
from app.ai_brain.confluence import (
    ConfluenceBrain,
)


connector = MT5Connector()

structure_engine = MarketStructureEngine()
liquidity_engine = LiquidityEngine()
institutional_engine = InstitutionalPriceEngine()
volume_engine = VolumeMomentumEngine()
brain = ConfluenceBrain()


print("\nFOREX TRADING PRO v11.0.6")
print("=" * 70)


if not connector.connect():
    print("MT5 CONNECTION FAILED")
    raise SystemExit(1)


symbol = connector.find_symbol(
    "XAUUSD"
)


if not symbol:
    print("GOLD NOT FOUND")
    connector.disconnect()
    raise SystemExit(1)


frames = connector.get_all_timeframes(
    symbol=symbol,
    count=400,
)


structure = {}
liquidity = {}
institutional = {}
volume = {}


for timeframe, candles in frames.items():

    structure[timeframe] = (
        structure_engine.analyze(
            candles
        )
    )

    liquidity[timeframe] = (
        liquidity_engine.analyze(
            candles
        )
    )

    institutional[timeframe] = (
        institutional_engine.analyze(
            candles
        )
    )

    volume[timeframe] = (
        volume_engine.analyze(
            candles
        )
    )


decision = brain.analyze(
    structure=structure,
    liquidity=liquidity,
    institutional=institutional,
    volume=volume,
)


print("\nAI TRADER BRAIN")
print("-" * 70)

print(
    "STATE:",
    decision["state"],
)

print(
    "CONFIDENCE:",
    decision["confidence"],
)

print(
    "DIRECTION:",
    decision["direction"],
)

print(
    "ENTRY QUALITY:",
    decision["entry_quality"],
)

print(
    "RAW SCORES:",
    decision["raw_scores"],
)

print(
    "EXECUTION TRIGGER:",
    decision[
        "execution_trigger"
    ],
)

print("\nREASONS")

for reason in decision["reasons"]:
    print(
        " +",
        reason,
    )

print("\nMISSING")

for item in decision["missing"]:
    print(
        " -",
        item,
    )

print("\nINVALIDATION")

for item in decision["invalidation"]:
    print(
        " !",
        item,
    )


connector.disconnect()

print("\nTEST COMPLETE")