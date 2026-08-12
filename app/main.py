from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.data.mt5_connector import MT5Connector
from app.market_engine.structure import MarketStructureEngine
from app.liquidity_engine.liquidity import LiquidityEngine
from app.institutional_engine.price_location import InstitutionalPriceEngine
from app.volume_engine.momentum import VolumeMomentumEngine
from app.ai_brain.confluence import ConfluenceBrain
from app.execution_engine.execution import ExecutionEngine


VERSION = "11.1.0"


BASE_DIR = Path(__file__).resolve().parent.parent

FRONTEND_DIR = BASE_DIR / "frontend"


app = FastAPI(
    title="Forex Trading Pro",
    version=VERSION,
    description=(
        "Forex Trading Pro — "
        "live MT5 analysis and execution planning dashboard."
    ),
)


# ============================================================
# ENGINES
# ============================================================

connector = MT5Connector()

structure_engine = MarketStructureEngine()

liquidity_engine = LiquidityEngine()

institutional_engine = InstitutionalPriceEngine()

volume_engine = VolumeMomentumEngine()

brain = ConfluenceBrain()

execution_engine = ExecutionEngine()


# ============================================================
# TIMEFRAMES
# ============================================================

SUPPORTED_TIMEFRAMES = (
    "M1",
    "M5",
    "M15",
    "M30",
    "H1",
    "H4",
    "D1",
)


# ============================================================
# STATIC FRONTEND
# ============================================================

if FRONTEND_DIR.exists():

    app.mount(
        "/static",
        StaticFiles(
            directory=str(
                FRONTEND_DIR
            )
        ),
        name="static",
    )


# ============================================================
# HELPERS
# ============================================================

def ensure_connection() -> None:

    if connector.connect():
        return

    raise HTTPException(
        status_code=503,
        detail="MT5 connection failed",
    )


def get_gold_symbol() -> str:

    ensure_connection()

    symbol = connector.find_symbol(
        "XAUUSD"
    )

    if not symbol:

        raise HTTPException(
            status_code=404,
            detail="Gold symbol not found",
        )

    return symbol


def load_market_data(
    count: int = 400,
):

    symbol = get_gold_symbol()

    frames = (
        connector.get_all_timeframes(
            symbol=symbol,
            count=count,
        )
    )

    if not frames:

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to retrieve MT5 market data"
            ),
        )

    return symbol, frames


def build_analysis(
    frames,
):

    structure = {}

    liquidity = {}

    institutional = {}

    volume = {}

    for timeframe in SUPPORTED_TIMEFRAMES:

        candles = frames.get(
            timeframe
        )

        if candles is None:
            continue

        if candles.empty:
            continue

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

    return {
        "structure": structure,
        "liquidity": liquidity,
        "institutional": institutional,
        "volume": volume,
    }


def build_timeframe_summary(
    structure,
    liquidity,
    institutional,
    volume,
):

    result = {}

    for timeframe in SUPPORTED_TIMEFRAMES:

        structure_data = (
            structure.get(
                timeframe,
                {},
            )
        )

        liquidity_data = (
            liquidity.get(
                timeframe,
                {},
            )
        )

        institutional_data = (
            institutional.get(
                timeframe,
                {},
            )
        )

        volume_data = (
            volume.get(
                timeframe,
                {},
            )
        )

        inner_volume = (
            volume_data.get(
                "volume",
                {},
            )
        )

        result[
            timeframe
        ] = {

            "trend": (
                structure_data.get(
                    "trend"
                )
            ),

            "structure": (
                structure_data.get(
                    "structure"
                )
            ),

            "market_state": (
                structure_data.get(
                    "market_state",
                    {}
                ).get(
                    "state"
                )
            ),

            "momentum": (
                volume_data.get(
                    "state"
                )
            ),

            "rvol": (
                inner_volume.get(
                    "rvol"
                )
            ),

            "buyer_pressure": (
                inner_volume.get(
                    "buyer_pressure_pct"
                )
            ),

            "seller_pressure": (
                inner_volume.get(
                    "seller_pressure_pct"
                )
            ),

            "volume_state": (
                inner_volume.get(
                    "state"
                )
            ),

            "price_location": (
                institutional_data.get(
                    "price_location",
                    {}
                ).get(
                    "zone"
                )
            ),

            "liquidity_sweep": (
                liquidity_data.get(
                    "sweep",
                    {}
                ).get(
                    "type"
                )
            ),

            "support": (
                structure_data.get(
                    "support"
                )
            ),

            "resistance": (
                structure_data.get(
                    "resistance"
                )
            ),
        }

    return result


# ============================================================
# DASHBOARD
# ============================================================

@app.get("/")
def dashboard():

    dashboard_file = (
        FRONTEND_DIR
        / "index.html"
    )

    if not dashboard_file.exists():

        return {
            "name": (
                "Forex Trading Pro"
            ),

            "version": VERSION,

            "status": "running",

            "message": (
                "Frontend not found"
            ),
        }

    return FileResponse(
        str(
            dashboard_file
        )
    )


# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health():

    connected = connector.connect()

    return {
        "status": (
            "ok"
            if connected
            else "mt5_disconnected"
        ),

        "version": VERSION,

        "mt5_connected": (
            connected
        ),
    }


# ============================================================
# ACCOUNT
# ============================================================

@app.get("/api/account")
def account():

    ensure_connection()

    status = connector.status()

    account_data = (
        status.get(
            "account"
        )
    )

    if not account_data:

        raise HTTPException(
            status_code=503,
            detail=(
                "MT5 account information unavailable"
            ),
        )

    return {

        "login": (
            account_data.get(
                "login"
            )
        ),

        "server": (
            account_data.get(
                "server"
            )
        ),

        "currency": (
            account_data.get(
                "currency"
            )
        ),

        "balance": (
            account_data.get(
                "balance"
            )
        ),

        "equity": (
            account_data.get(
                "equity"
            )
        ),

        "profit": (
            account_data.get(
                "profit"
            )
        ),

        "margin": (
            account_data.get(
                "margin"
            )
        ),

        "margin_free": (
            account_data.get(
                "margin_free"
            )
        ),

        "margin_level": (
            account_data.get(
                "margin_level"
            )
        ),
    }


# ============================================================
# MARKET
# ============================================================

@app.get("/api/market")
def market():

    symbol, frames = (
        load_market_data(
            count=100
        )
    )

    tick = connector.get_tick(
        symbol
    )

    timeframe_summary = {}

    for timeframe in SUPPORTED_TIMEFRAMES:

        candles = frames.get(
            timeframe
        )

        if candles is None:
            continue

        if candles.empty:
            continue

        latest = candles.iloc[-1]

        timeframe_summary[
            timeframe
        ] = {

            "count": len(
                candles
            ),

            "time": (
                latest[
                    "time"
                ].isoformat()
            ),

            "open": float(
                latest["open"]
            ),

            "high": float(
                latest["high"]
            ),

            "low": float(
                latest["low"]
            ),

            "close": float(
                latest["close"]
            ),

            "tick_volume": int(
                latest[
                    "tick_volume"
                ]
            ),
        }

    return {

        "symbol": symbol,

        "version": VERSION,

        "tick": tick,

        "timeframes": (
            timeframe_summary
        ),
    }


# ============================================================
# EXECUTION
# ============================================================

@app.get("/api/execution")
def execution():

    symbol, frames = (
        load_market_data(
            count=400
        )
    )

    missing = [

        timeframe

        for timeframe
        in SUPPORTED_TIMEFRAMES

        if timeframe
        not in frames

        or frames[
            timeframe
        ].empty
    ]

    if missing:

        raise HTTPException(
            status_code=503,
            detail={

                "message": (
                    "Required market data missing"
                ),

                "timeframes": missing,
            },
        )

    analysis = build_analysis(
        frames
    )

    structure = (
        analysis[
            "structure"
        ]
    )

    liquidity = (
        analysis[
            "liquidity"
        ]
    )

    institutional = (
        analysis[
            "institutional"
        ]
    )

    volume = (
        analysis[
            "volume"
        ]
    )

    decision = brain.analyze(

        structure=structure,

        liquidity=liquidity,

        institutional=(
            institutional
        ),

        volume=volume,
    )

    direction = decision.get(
        "direction"
    )

    execution_plan = None

    if direction in (
        "BUY",
        "SELL",
    ):

        execution_plan = (
            execution_engine.analyze(

                direction=direction,

                brain_state=(
                    decision.get(
                        "state",
                        "NO TRADE",
                    )
                ),

                confidence=(
                    decision.get(
                        "confidence",
                        0,
                    )
                ),

                m1=frames["M1"],

                m5=frames["M5"],

                structure=structure,

                liquidity=liquidity,

                institutional=(
                    institutional
                ),

                volume=volume,
            )
        )

    else:

        execution_plan = {

            "status": "no_direction",

            "version": (
                execution_engine.VERSION
            ),

            "entry_status": "WAIT",

            "entry_quality": (
                "NO_SETUP"
            ),

            "reason": (
                "No clear directional edge"
            ),

            "instruction": (
                "WAIT"
            ),

            "do_not_chase": True,
        }

    tick = connector.get_tick(
        symbol
    )

    timeframe_summary = (
        build_timeframe_summary(

            structure=structure,

            liquidity=liquidity,

            institutional=(
                institutional
            ),

            volume=volume,
        )
    )

    return {

        "status": "ok",

        "version": VERSION,

        "mode": "ANALYSIS_ONLY",

        "symbol": symbol,

        "market": {

            "bid": (
                tick.get(
                    "bid"
                )
                if tick
                else None
            ),

            "ask": (
                tick.get(
                    "ask"
                )
                if tick
                else None
            ),

            "spread": (
                tick.get(
                    "spread"
                )
                if tick
                else None
            ),

            "time": (
                tick.get(
                    "time"
                )
                if tick
                else None
            ),
        },

        "decision": decision,

        "execution": (
            execution_plan
        ),

        "timeframe_summary": (
            timeframe_summary
        ),
    }


# ============================================================
# FULL ANALYSIS DEBUG
# ============================================================

@app.get("/api/analysis/full")
def full_analysis():

    symbol, frames = (
        load_market_data(
            count=400
        )
    )

    analysis = build_analysis(
        frames
    )

    return {

        "status": "ok",

        "version": VERSION,

        "symbol": symbol,

        **analysis,
    }


# ============================================================
# RAW CANDLES FOR DASHBOARD
# ============================================================

@app.get(
    "/api/candles/{timeframe}"
)
def candles(
    timeframe: str,
    count: int = 150,
):

    timeframe = (
        timeframe.upper()
    )

    if timeframe not in (
        SUPPORTED_TIMEFRAMES
    ):

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported timeframe"
            ),
        )

    symbol = get_gold_symbol()

    count = max(
        50,
        min(
            count,
            500,
        ),
    )

    frame = (
        connector.get_candles(
            symbol=symbol,
            timeframe=timeframe,
            count=count,
        )
    )

    if frame.empty:

        raise HTTPException(
            status_code=503,
            detail=(
                "No candle data"
            ),
        )

    result = []

    for row in (
        frame.itertuples()
    ):

        result.append(
            {

                "time": (
                    row.time.isoformat()
                ),

                "open": float(
                    row.open
                ),

                "high": float(
                    row.high
                ),

                "low": float(
                    row.low
                ),

                "close": float(
                    row.close
                ),

                "volume": int(
                    row.tick_volume
                ),
            }
        )

    return {

        "symbol": symbol,

        "timeframe": timeframe,

        "count": len(
            result
        ),

        "candles": result,
    }