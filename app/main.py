from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.data.mt5_connector import MT5Connector
from app.market_engine.structure import MarketStructureEngine
from app.liquidity_engine.liquidity import LiquidityEngine
from app.institutional_engine.price_location import InstitutionalPriceEngine
from app.volume_engine.momentum import VolumeMomentumEngine


VERSION = "11.0.5"

app = FastAPI(
    title="Forex Trading Pro API",
    version=VERSION,
    description=(
        "Live MT5 market analysis API with structure, liquidity, "
        "institutional price-location, volume and momentum engines"
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


connector = MT5Connector()
structure_engine = MarketStructureEngine()
liquidity_engine = LiquidityEngine()
institutional_engine = InstitutionalPriceEngine()
volume_engine = VolumeMomentumEngine()


ALLOWED_TIMEFRAMES = [
    "M1",
    "M5",
    "M15",
    "M30",
    "H1",
    "H4",
    "D1",
]


# ============================================================
# STARTUP / SHUTDOWN
# ============================================================

@app.on_event("startup")
def startup_event() -> None:
    if not connector.connect():
        print("WARNING: MT5 connection failed on startup.")


@app.on_event("shutdown")
def shutdown_event() -> None:
    connector.disconnect()


# ============================================================
# HELPERS
# ============================================================

def get_gold_symbol() -> str:
    symbol = connector.find_symbol("XAUUSD")

    if not symbol:
        raise HTTPException(
            status_code=404,
            detail="Gold symbol not found",
        )

    return symbol


def validate_timeframe(timeframe: str) -> str:
    timeframe = timeframe.upper()

    if timeframe not in ALLOWED_TIMEFRAMES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported timeframe: {timeframe}. "
                f"Allowed: {ALLOWED_TIMEFRAMES}"
            ),
        )

    return timeframe


def get_candles(
    symbol: str,
    timeframe: str,
    count: int,
):
    candles = connector.get_candles(
        symbol=symbol,
        timeframe=timeframe,
        count=count,
    )

    if candles.empty:
        raise HTTPException(
            status_code=503,
            detail=(
                f"No candle data available for "
                f"{symbol} {timeframe}"
            ),
        )

    return candles


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root() -> dict:
    return {
        "app": "Forex Trading Pro",
        "version": VERSION,
        "status": "running",
        "mode": "read-only",
        "modules": [
            "MT5 Live Core",
            "Multi-Timeframe Market Data",
            "Market Structure Engine",
            "Liquidity Engine",
            "Institutional Price-Location Engine",
            "Volume + Momentum Engine",
        ],
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health() -> dict:
    status = connector.status()

    return {
        "api": "online",
        "version": VERSION,
        "mt5_connected": status["connected"],
    }


# ============================================================
# ACCOUNT
# ============================================================

@app.get("/api/account")
def account() -> dict:
    status = connector.status()

    account_data = status.get("account")

    if not account_data:
        raise HTTPException(
            status_code=503,
            detail="MT5 account information unavailable",
        )

    return {
        "login": account_data.get("login"),
        "server": account_data.get("server"),
        "currency": account_data.get("currency"),

        "balance": account_data.get("balance"),
        "equity": account_data.get("equity"),
        "profit": account_data.get("profit"),

        "margin": account_data.get("margin"),
        "margin_free": account_data.get("margin_free"),
        "margin_level": account_data.get("margin_level"),
    }


# ============================================================
# GOLD LIVE QUOTE
# ============================================================

@app.get("/api/gold")
def gold() -> dict:
    symbol = get_gold_symbol()

    tick = connector.get_tick(symbol)

    if not tick:
        raise HTTPException(
            status_code=503,
            detail="Gold tick unavailable",
        )

    return tick


# ============================================================
# GOLD ALL TIMEFRAMES
# ============================================================

@app.get("/api/gold/all-timeframes")
def gold_all_timeframes(
    count: int = 100,
) -> dict:

    symbol = get_gold_symbol()

    count = max(
        10,
        min(count, 500),
    )

    frames = connector.get_all_timeframes(
        symbol=symbol,
        count=count,
    )

    result = {}

    for timeframe, candles in frames.items():

        if candles.empty:
            result[timeframe] = {
                "count": 0,
                "latest": None,
            }
            continue

        latest = candles.iloc[-1]

        result[timeframe] = {
            "count": len(candles),

            "latest": {
                "time": latest["time"].isoformat(),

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
                    latest["tick_volume"]
                ),
            },
        }

    return {
        "symbol": symbol,
        "requested_candles": count,
        "timeframes": result,
    }


# ============================================================
# STRUCTURE ALL
# ============================================================

@app.get("/api/analysis/structure/all")
def structure_all_timeframes(
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    count = max(
        50,
        min(count, 1000),
    )

    frames = connector.get_all_timeframes(
        symbol=symbol,
        count=count,
    )

    results = {}

    for timeframe, candles in frames.items():

        if candles.empty:
            results[timeframe] = {
                "status": "no_data",
            }

            continue

        results[timeframe] = (
            structure_engine.analyze(
                candles
            )
        )

    return {
        "symbol": symbol,
        "version": VERSION,
        "timeframes": results,
    }


# ============================================================
# LIQUIDITY ALL
# ============================================================

@app.get("/api/analysis/liquidity/all")
def liquidity_all_timeframes(
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    count = max(
        50,
        min(count, 1000),
    )

    frames = connector.get_all_timeframes(
        symbol=symbol,
        count=count,
    )

    results = {}

    for timeframe, candles in frames.items():

        if candles.empty:
            results[timeframe] = {
                "status": "no_data",
            }

            continue

        results[timeframe] = (
            liquidity_engine.analyze(
                candles
            )
        )

    return {
        "symbol": symbol,
        "version": VERSION,
        "timeframes": results,
    }


# ============================================================
# INSTITUTIONAL ALL
# ============================================================

@app.get("/api/analysis/institutional/all")
def institutional_all_timeframes(
    count: int = 400,
) -> dict:

    symbol = get_gold_symbol()

    count = max(
        100,
        min(count, 1200),
    )

    frames = connector.get_all_timeframes(
        symbol=symbol,
        count=count,
    )

    results = {}

    for timeframe, candles in frames.items():

        if candles.empty:
            results[timeframe] = {
                "status": "no_data",
            }

            continue

        results[timeframe] = (
            institutional_engine.analyze(
                candles
            )
        )

    return {
        "symbol": symbol,
        "version": VERSION,
        "timeframes": results,
    }


# ============================================================
# VOLUME + MOMENTUM ALL
# ============================================================

@app.get("/api/analysis/volume/all")
def volume_all_timeframes(
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    count = max(
        100,
        min(count, 1000),
    )

    frames = connector.get_all_timeframes(
        symbol=symbol,
        count=count,
    )

    results = {}

    for timeframe, candles in frames.items():

        if candles.empty:
            results[timeframe] = {
                "status": "no_data",
            }

            continue

        results[timeframe] = (
            volume_engine.analyze(
                candles
            )
        )

    return {
        "symbol": symbol,
        "version": VERSION,
        "timeframes": results,
    }


# ============================================================
# STRUCTURE SINGLE TF
# ============================================================

@app.get("/api/analysis/structure/{timeframe}")
def structure_timeframe(
    timeframe: str,
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    timeframe = validate_timeframe(
        timeframe
    )

    count = max(
        50,
        min(count, 1000),
    )

    candles = get_candles(
        symbol,
        timeframe,
        count,
    )

    result = (
        structure_engine.analyze(
            candles
        )
    )

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "version": VERSION,
        "analysis": result,
    }


# ============================================================
# LIQUIDITY SINGLE TF
# ============================================================

@app.get("/api/analysis/liquidity/{timeframe}")
def liquidity_timeframe(
    timeframe: str,
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    timeframe = validate_timeframe(
        timeframe
    )

    count = max(
        50,
        min(count, 1000),
    )

    candles = get_candles(
        symbol,
        timeframe,
        count,
    )

    result = (
        liquidity_engine.analyze(
            candles
        )
    )

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "version": VERSION,
        "analysis": result,
    }


# ============================================================
# INSTITUTIONAL SINGLE TF
# ============================================================

@app.get("/api/analysis/institutional/{timeframe}")
def institutional_timeframe(
    timeframe: str,
    count: int = 400,
) -> dict:

    symbol = get_gold_symbol()

    timeframe = validate_timeframe(
        timeframe
    )

    count = max(
        100,
        min(count, 1200),
    )

    candles = get_candles(
        symbol,
        timeframe,
        count,
    )

    result = (
        institutional_engine.analyze(
            candles
        )
    )

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "version": VERSION,
        "analysis": result,
    }


# ============================================================
# VOLUME + MOMENTUM SINGLE TF
# ============================================================

@app.get("/api/analysis/volume/{timeframe}")
def volume_timeframe(
    timeframe: str,
    count: int = 300,
) -> dict:

    symbol = get_gold_symbol()

    timeframe = validate_timeframe(
        timeframe
    )

    count = max(
        100,
        min(count, 1000),
    )

    candles = get_candles(
        symbol,
        timeframe,
        count,
    )

    result = (
        volume_engine.analyze(
            candles
        )
    )

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "version": VERSION,
        "analysis": result,
    }


# ============================================================
# RAW CANDLES
# ============================================================

@app.get("/api/gold/{timeframe}")
def gold_timeframe(
    timeframe: str,
    count: int = 200,
) -> dict:

    symbol = get_gold_symbol()

    timeframe = validate_timeframe(
        timeframe
    )

    count = max(
        10,
        min(count, 1000),
    )

    candles = get_candles(
        symbol,
        timeframe,
        count,
    )

    rows = []

    for row in candles.itertuples():

        rows.append(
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

                "tick_volume": int(
                    row.tick_volume
                ),

                "spread": int(
                    row.spread
                ),

                "real_volume": int(
                    row.real_volume
                ),
            }
        )

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "count": len(rows),
        "candles": rows,
    }