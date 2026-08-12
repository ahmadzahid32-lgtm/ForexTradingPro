from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class SwingPoint:
    index: int
    price: float
    kind: str  # HIGH or LOW


class MarketStructureEngine:
    """Basic market structure engine for Forex Trading Pro v11.0.2."""

    def __init__(
        self,
        swing_window: int = 2,
        breakout_buffer: float = 0.0,
    ) -> None:
        self.swing_window = swing_window
        self.breakout_buffer = breakout_buffer

    def analyze(
        self,
        df: pd.DataFrame,
    ) -> dict[str, Any]:

        if df is None or df.empty or len(df) < 20:
            return {
                "status": "insufficient_data",
            }

        data = df.reset_index(drop=True).copy()

        swings = self._find_swings(data)

        swing_highs = [
            swing for swing in swings
            if swing.kind == "HIGH"
        ]

        swing_lows = [
            swing for swing in swings
            if swing.kind == "LOW"
        ]

        structure = self._classify_structure(
            swing_highs,
            swing_lows,
        )

        latest_close = float(data.iloc[-1]["close"])
        previous_close = float(data.iloc[-2]["close"])

        support = self._nearest_support(
            swing_lows,
            latest_close,
        )

        resistance = self._nearest_resistance(
            swing_highs,
            latest_close,
        )

        market_state = self._market_state(
            data=data,
            support=support,
            resistance=resistance,
            latest_close=latest_close,
        )

        bos_choch = self._detect_bos_choch(
            structure=structure,
            swing_highs=swing_highs,
            swing_lows=swing_lows,
            latest_close=latest_close,
            previous_close=previous_close,
        )

        return {
            "status": "ok",
            "trend": structure["trend"],
            "structure": structure,
            "market_state": market_state,
            "support": support,
            "resistance": resistance,
            "bos_choch": bos_choch,
            "recent_swings": {
                "highs": [
                    {
                        "index": swing.index,
                        "price": swing.price,
                    }
                    for swing in swing_highs[-5:]
                ],
                "lows": [
                    {
                        "index": swing.index,
                        "price": swing.price,
                    }
                    for swing in swing_lows[-5:]
                ],
            },
        }

    def _find_swings(
        self,
        df: pd.DataFrame,
    ) -> list[SwingPoint]:

        swings: list[SwingPoint] = []

        window = self.swing_window

        for i in range(window, len(df) - window):

            high = float(df.iloc[i]["high"])
            low = float(df.iloc[i]["low"])

            left_highs = df.iloc[
                i - window:i
            ]["high"]

            right_highs = df.iloc[
                i + 1:i + window + 1
            ]["high"]

            left_lows = df.iloc[
                i - window:i
            ]["low"]

            right_lows = df.iloc[
                i + 1:i + window + 1
            ]["low"]

            if (
                high >= left_highs.max()
                and high >= right_highs.max()
            ):
                swings.append(
                    SwingPoint(
                        index=i,
                        price=high,
                        kind="HIGH",
                    )
                )

            if (
                low <= left_lows.min()
                and low <= right_lows.min()
            ):
                swings.append(
                    SwingPoint(
                        index=i,
                        price=low,
                        kind="LOW",
                    )
                )

        return swings

    def _classify_structure(
        self,
        highs: list[SwingPoint],
        lows: list[SwingPoint],
    ) -> dict[str, Any]:

        result = {
            "trend": "MIXED",
            "last_high_label": None,
            "last_low_label": None,
        }

        if len(highs) < 2 or len(lows) < 2:
            return result

        h1 = highs[-2].price
        h2 = highs[-1].price

        l1 = lows[-2].price
        l2 = lows[-1].price

        if h2 > h1:
            high_label = "HH"
        elif h2 < h1:
            high_label = "LH"
        else:
            high_label = "EQH"

        if l2 > l1:
            low_label = "HL"
        elif l2 < l1:
            low_label = "LL"
        else:
            low_label = "EQL"

        if high_label == "HH" and low_label == "HL":
            trend = "BULLISH"

        elif high_label == "LH" and low_label == "LL":
            trend = "BEARISH"

        else:
            trend = "MIXED"

        result.update(
            {
                "trend": trend,
                "last_high_label": high_label,
                "last_low_label": low_label,
                "previous_high": h1,
                "latest_high": h2,
                "previous_low": l1,
                "latest_low": l2,
            }
        )

        return result

    def _nearest_support(
        self,
        lows: list[SwingPoint],
        price: float,
    ) -> float | None:

        candidates = [
            swing.price
            for swing in lows
            if swing.price < price
        ]

        if not candidates:
            return None

        return max(candidates)

    def _nearest_resistance(
        self,
        highs: list[SwingPoint],
        price: float,
    ) -> float | None:

        candidates = [
            swing.price
            for swing in highs
            if swing.price > price
        ]

        if not candidates:
            return None

        return min(candidates)

    def _market_state(
        self,
        data: pd.DataFrame,
        support: float | None,
        resistance: float | None,
        latest_close: float,
    ) -> dict[str, Any]:

        recent = data.tail(20)

        recent_high = float(recent["high"].max())
        recent_low = float(recent["low"].min())

        width = recent_high - recent_low

        avg_range = float(
            (recent["high"] - recent["low"]).mean()
        )

        breakout = None

        if resistance is not None:
            if latest_close > (
                resistance + self.breakout_buffer
            ):
                breakout = "UP"

        if support is not None:
            if latest_close < (
                support - self.breakout_buffer
            ):
                breakout = "DOWN"

        if breakout == "UP":
            state = "BREAKOUT_UP"

        elif breakout == "DOWN":
            state = "BREAKOUT_DOWN"

        elif avg_range > 0 and width <= avg_range * 6:
            state = "RANGE"

        else:
            state = "TRENDING"

        return {
            "state": state,
            "recent_high": recent_high,
            "recent_low": recent_low,
            "range_width": width,
            "average_candle_range": avg_range,
            "breakout": breakout,
        }

    def _detect_bos_choch(
        self,
        structure: dict[str, Any],
        swing_highs: list[SwingPoint],
        swing_lows: list[SwingPoint],
        latest_close: float,
        previous_close: float,
    ) -> dict[str, Any]:

        trend = structure.get("trend", "MIXED")

        bullish_bos = False
        bearish_bos = False
        bullish_choch = False
        bearish_choch = False

        broken_level = None

        if swing_highs:
            last_high = swing_highs[-1].price

            if (
                previous_close <= last_high
                and latest_close > last_high
            ):
                broken_level = last_high

                if trend == "BULLISH":
                    bullish_bos = True
                else:
                    bullish_choch = True

        if swing_lows:
            last_low = swing_lows[-1].price

            if (
                previous_close >= last_low
                and latest_close < last_low
            ):
                broken_level = last_low

                if trend == "BEARISH":
                    bearish_bos = True
                else:
                    bearish_choch = True

        return {
            "bullish_bos": bullish_bos,
            "bearish_bos": bearish_bos,
            "bullish_choch": bullish_choch,
            "bearish_choch": bearish_choch,
            "broken_level": broken_level,
        }