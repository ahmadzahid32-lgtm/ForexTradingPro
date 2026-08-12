from app.data.mt5_connector import MT5Connector
from app.market_engine.structure import MarketStructureEngine
from app.liquidity_engine.liquidity import LiquidityEngine
from app.institutional_engine.price_location import InstitutionalPriceEngine
from app.volume_engine.momentum import VolumeMomentumEngine
from app.ai_brain.confluence import ConfluenceBrain
from app.execution_engine.execution import ExecutionEngine


connector = MT5Connector()

structure_engine = MarketStructureEngine()
liquidity_engine = LiquidityEngine()
institutional_engine = InstitutionalPriceEngine()
volume_engine = VolumeMomentumEngine()
brain = ConfluenceBrain()
execution_engine = ExecutionEngine()


print("\nFOREX TRADING PRO v11.0.12")
print("=" * 72)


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


execution = execution_engine.analyze(

    direction=decision.get(
        "direction",
        "BUY",
    ),

    brain_state=decision.get(
        "state",
        "NO TRADE",
    ),

    confidence=decision.get(
        "confidence",
        0,
    ),

    m1=frames["M1"],

    m5=frames["M5"],

    structure=structure,

    liquidity=liquidity,

    institutional=institutional,

    volume=volume,
)


print("\nAI BRAIN")
print("-" * 72)

print(
    "STATE:",
    decision.get("state"),
)

print(
    "CONFIDENCE:",
    decision.get("confidence"),
)

print(
    "DIRECTION:",
    decision.get("direction"),
)


print("\nINTEGRATED EXECUTION PLAN")
print("-" * 72)

print(
    "ENTRY STATUS:",
    execution.get("entry_status"),
)

print(
    "ENTRY QUALITY:",
    execution.get("entry_quality"),
)

print(
    "REASON:",
    execution.get("reason"),
)

print(
    "CURRENT:",
    execution.get("current_price"),
)

print(
    "ENTRY ZONE:",
    execution.get("entry_zone"),
)

print(
    "STOP LOSS:",
    execution.get("stop_loss"),
)

print(
    "TRIGGER:",
    execution.get("trigger"),
)

print(
    "FRESHNESS:",
    execution.get(
        "trigger_freshness"
    ),
)

print(
    "DO NOT CHASE:",
    execution.get(
        "do_not_chase"
    ),
)


print("\nSTRUCTURAL TARGETS")
print("-" * 72)


for name, data in (
    execution.get(
        "structural_targets",
        {}
    ).items()
):

    print()

    print(name.upper())

    print(
        " PRICE:",
        data.get("price"),
    )

    print(
        " R:R:",
        data.get(
            "risk_reward"
        ),
    )

    print(
        " SOURCE:",
        data.get("source"),
    )

    print(
        " TIMEFRAME:",
        data.get(
            "timeframe"
        ),
    )

    print(
        " REASON:",
        data.get("reason"),
    )


print("\nTARGET STATUS")
print("-" * 72)

print(
    "PROGRESS:",
    execution.get(
        "target_progress"
    ),
)

print(
    "REMAINING R:R:",
    execution.get(
        "remaining_risk_reward"
    ),
)

print(
    "DISTANCE:",
    execution.get(
        "distance_from_entry"
    ),
)


print("\nWARNINGS")
print("-" * 72)

warnings = execution.get(
    "warnings",
    [],
)

if warnings:

    for warning in warnings:
        print(
            "!",
            warning,
        )

else:

    print("None")


print("\nTARGET ENGINE")
print("-" * 72)

print(
    execution.get(
        "target_engine"
    )
)


connector.disconnect()

print("\nTEST COMPLETE")