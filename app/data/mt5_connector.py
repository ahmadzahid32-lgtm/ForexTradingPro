from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import MetaTrader5 as mt5
import pandas as pd


# ============================================================
# FOREX TRADING PRO v11
# MT5 LIVE DATA CONNECTOR
# Read-only foundation
# ============================================================


TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
}


class MT5Connector:
    """Read-only MT5 market-data connector for Forex Trading Pro."""

    def __init__(self) -> None:
        self.connected = False

    # --------------------------------------------------------
    # CONNECTION
    # --------------------------------------------------------

    def connect(self) -> bool:
        """Connect to the currently running MT5 Desktop terminal."""

        if not mt5.initialize():
            self.connected = False
            print("MT5 initialize failed:", mt5.last_error())
            return False

        self.connected = True
        return True

    def disconnect(self) -> None:
        """Safely close the Python connection to MT5."""

        mt5.shutdown()
        self.connected = False

    # --------------------------------------------------------
    # STATUS
    # --------------------------------------------------------

    def status(self) -> dict[str, Any]:
        """Return terminal and account connection information."""

        terminal = mt5.terminal_info()
        account = mt5.account_info()

        return {
            "connected": bool(terminal and account),
            "terminal": terminal._asdict() if terminal else None,
            "account": account._asdict() if account else None,
        }

    # --------------------------------------------------------
    # SYMBOL DETECTION
    # --------------------------------------------------------

    def find_symbol(self, preferred: str = "XAUUSD") -> str | None:
        """
        Automatically locate the broker's Gold symbol.

        Supports names such as:
        XAUUSD
        XAUUSD.
        XAUUSD#
        GOLD
        GOLD.
        and similar broker-specific names.
        """

        symbols = mt5.symbols_get()

        if not symbols:
            print("No MT5 symbols returned.")
            return None

        names = [symbol.name for symbol in symbols]

        # Exact preferred symbol
        if preferred in names:
            print(f"Exact Gold symbol found: {preferred}")
            return preferred

        # Search likely Gold names
        gold_keywords = [
            preferred.upper(),
            "XAUUSD",
            "GOLD",
            "XAU",
        ]

        matches = [
            name
            for name in names
            if any(
                keyword in name.upper()
                for keyword in gold_keywords
            )
        ]

        if matches:
            print("Possible Gold symbols found:", matches)
            return matches[0]

        # Diagnostic output
        print("Gold symbol could not be automatically detected.")

        diagnostic_matches = [
            name
            for name in names
            if "XAU" in name.upper()
            or "GOLD" in name.upper()
        ]

        print("Possible Gold-related symbols:", diagnostic_matches)

        return None

    # --------------------------------------------------------
    # LIVE TICK
    # --------------------------------------------------------

    def get_tick(self, symbol: str) -> dict[str, Any] | None:
        """Return current bid, ask and spread."""

        if not mt5.symbol_select(symbol, True):
            print(f"Could not select symbol: {symbol}")
            return None

        tick = mt5.symbol_info_tick(symbol)

        if tick is None:
            print(f"No tick received for: {symbol}")
            return None

        spread = tick.ask - tick.bid

        return {
            "symbol": symbol,
            "bid": tick.bid,
            "ask": tick.ask,
            "spread": spread,
            "time": datetime.fromtimestamp(
                tick.time,
                tz=timezone.utc,
            ).isoformat(),
        }

    # --------------------------------------------------------
    # CANDLE DATA
    # --------------------------------------------------------

    def get_candles(
        self,
        symbol: str,
        timeframe: str,
        count: int = 500,
    ) -> pd.DataFrame:
        """Retrieve OHLC and tick-volume candles from MT5."""

        timeframe = timeframe.upper()

        tf = TIMEFRAMES.get(timeframe)

        if tf is None:
            raise ValueError(
                f"Unsupported timeframe: {timeframe}"
            )

        if not mt5.symbol_select(symbol, True):
            print(f"Could not select symbol: {symbol}")
            return pd.DataFrame()

        rates = mt5.copy_rates_from_pos(
            symbol,
            tf,
            0,
            count,
        )

        if rates is None:
            print(
                f"No candle data returned for "
                f"{symbol} {timeframe}"
            )
            return pd.DataFrame()

        df = pd.DataFrame(rates)

        if not df.empty:
            df["time"] = pd.to_datetime(
                df["time"],
                unit="s",
                utc=True,
            )

        return df

    # --------------------------------------------------------
    # MULTI-TIMEFRAME DATA
    # --------------------------------------------------------

    def get_all_timeframes(
        self,
        symbol: str,
        count: int = 500,
    ) -> dict[str, pd.DataFrame]:
        """Retrieve all Trading Pro analysis timeframes."""

        results: dict[str, pd.DataFrame] = {}

        for timeframe in TIMEFRAMES:
            results[timeframe] = self.get_candles(
                symbol=symbol,
                timeframe=timeframe,
                count=count,
            )

        return results