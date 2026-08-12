from app.data.mt5_connector import (
    MT5Connector,
)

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

from app.execution_engine.execution import (
    ExecutionEngine,
)

from app.execution_engine.targets import (
    StructuralTargetEngine,
)


connector = MT5Connector()

structure_engine = (
    MarketStructureEngine()
)

liquidity_engine = (
    LiquidityEngine()
)

institutional_engine = (
    InstitutionalPriceEngine()
)

volume_engine = (
    VolumeMomentumEngine()
)

brain = (
    ConfluenceBrain()
)

execution_engine = (
    ExecutionEngine()
)

target_engine = (
    StructuralTargetEngine()
)


print(
    "\nFOREX TRADING PRO v11.0.11"
)

print(
    "=" * 72
)


if not connector.connect():

    print(
        "MT5 CONNECTION FAILED"
    )

    raise SystemExit(1)


symbol = connector.find_symbol(
    "XAUUSD"
)


if not symbol:

    print(
        "GOLD NOT FOUND"
    )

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

    structure[
        timeframe
    ] = (
        structure_engine.analyze(
            candles
        )
    )

    liquidity[
        timeframe
    ] = (
        liquidity_engine.analyze(
            candles
        )
    )

    institutional[
        timeframe
    ] = (
        institutional_engine.analyze(
            candles
        )
    )

    volume[
        timeframe
    ] = (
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


execution = (
    execution_engine.analyze(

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
)


entry_zone = execution.get(
    "entry_zone",
    {},
)


entry_price = float(
    entry_zone.get(
        "mid",
        execution.get(
            "current_price",
            0,
        ),
    )
)


stop_loss = float(
    execution.get(
        "stop_loss",
        entry_price,
    )
)


atr = float(
    execution.get(
        "atr",
        1,
    )
)


targets = (
    target_engine.analyze(

        direction=decision.get(
            "direction",
            "BUY",
        ),

        entry_price=entry_price,

        stop_loss=stop_loss,

        atr=atr,

        structure=structure,

        liquidity=liquidity,

        institutional=institutional,
    )
)


print(
    "\nAI BRAIN"
)

print(
    "-" * 72
)

print(
    "STATE:",
    decision.get(
        "state"
    ),
)

print(
    "CONFIDENCE:",
    decision.get(
        "confidence"
    ),
)

print(
    "DIRECTION:",
    decision.get(
        "direction"
    ),
)


print(
    "\nEXECUTION"
)

print(
    "-" * 72
)

print(
    "ENTRY STATUS:",
    execution.get(
        "entry_status"
    ),
)

print(
    "CURRENT:",
    execution.get(
        "current_price"
    ),
)

print(
    "ENTRY ZONE:",
    execution.get(
        "entry_zone"
    ),
)

print(
    "STOP:",
    execution.get(
        "stop_loss"
    ),
)


print(
    "\nSTRUCTURAL TARGETS"
)

print(
    "-" * 72
)

print(
    "FALLBACK USED:",
    targets.get(
        "fallback_used"
    ),
)

print(
    "CANDIDATES:",
    targets.get(
        "candidate_count"
    ),
)


for name, data in (
    targets.get(
        "targets",
        {}
    ).items()
):

    print()

    print(
        name.upper()
    )

    print(
        " PRICE:",
        data.get(
            "price"
        ),
    )

    print(
        " R:R:",
        data.get(
            "risk_reward"
        ),
    )

    print(
        " SOURCE:",
        data.get(
            "source"
        ),
    )

    print(
        " TIMEFRAME:",
        data.get(
            "timeframe"
        ),
    )

    print(
        " REASON:",
        data.get(
            "reason"
        ),
    )


connector.disconnect()


print(
    "\nTEST COMPLETE"
)