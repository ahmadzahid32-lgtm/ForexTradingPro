from __future__ import annotations

from typing import Any

import pandas as pd


class LiquidityEngine:
    """
    Liquidity analysis for Forex Trading Pro v11.0.3.

    Detects:
    - Equal Highs (EQH)
    - Equal Lows (EQL)
    - Buy-side liquidity
    - Sell-side liquidity
    - Liquidity sweeps
    - Reclaims
    - Nearest liquidity targets
    """

    def __init__(
        self,
        tolerance_pct: float = 0.0008,
        swing_window: int = 2,
    ) -> None:
        self.tolerance_pct = tolerance_pct
        self.swing_window = swing_window

    def analyze(
        self,
        df: pd.DataFrame,
    ) -> dict[str, Any]:

        if df is None or df.empty or len(df) < 30:
            return {
                "status": "insufficient_data",
            }

        data = df.reset_index(drop=True).copy()

        swings = self._find_swings(data)

        highs = [
            x
            for x in swings
            if x["kind"] == "HIGH"
        ]

        lows = [
            x
            for x in swings
            if x["kind"] == "LOW"
        ]

        eqh = self._find_equal_levels(
            highs,
            kind="EQH",
        )

        eql = self._find_equal_levels(
            lows,
            kind="EQL",
        )

        latest = data.iloc[-1]
        previous = data.iloc[-2]

        latest_close = float(latest["close"])
        latest_high = float(latest["high"])
        latest_low = float(latest["low"])

        previous_close = float(
            previous["close"]
        )

        buy_side = self._nearest_above(
            eqh,
            latest_close,
        )

        sell_side = self._nearest_below(
            eql,
            latest_close,
        )

        sweep = self._detect_sweep(
            latest_close=latest_close,
            previous_close=previous_close,
            latest_high=latest_high,
            latest_low=latest_low,
            eqh=eqh,
            eql=eql,
        )

        return {
            "status": "ok",
            "eqh": eqh[-5:],
            "eql": eql[-5:],
            "buy_side_liquidity": buy_side,
            "sell_side_liquidity": sell_side,
            "sweep": sweep,
            "nearest_target": self._nearest_target(
                latest_close,
                buy_side,
                sell_side,
            ),
        }

    def _find_swings(
        self,
        df: pd.DataFrame,
    ) -> list[dict[str, Any]]:

        result = []
        w = self.swing_window

        for i in range(
            w,
            len(df) - w,
        ):

            high = float(
                df.iloc[i]["high"]
            )

            low = float(
                df.iloc[i]["low"]
            )

            left_high = df.iloc[
                i - w:i
            ]["high"].max()

            right_high = df.iloc[
                i + 1:i + w + 1
            ]["high"].max()

            left_low = df.iloc[
                i - w:i
            ]["low"].min()

            right_low = df.iloc[
                i + 1:i + w + 1
            ]["low"].min()

            if (
                high >= left_high
                and high >= right_high
            ):
                result.append(
                    {
                        "index": i,
                        "price": high,
                        "kind": "HIGH",
                    }
                )

            if (
                low <= left_low
                and low <= right_low
            ):
                result.append(
                    {
                        "index": i,
                        "price": low,
                        "kind": "LOW",
                    }
                )

        return result

    def _find_equal_levels(
        self,
        swings: list[dict[str, Any]],
        kind: str,
    ) -> list[dict[str, Any]]:

        result = []

        for i in range(len(swings)):

            for j in range(
                i + 1,
                len(swings),
            ):

                p1 = float(
                    swings[i]["price"]
                )

                p2 = float(
                    swings[j]["price"]
                )

                average = (
                    p1 + p2
                ) / 2.0

                tolerance = (
                    average
                    * self.tolerance_pct
                )

                if abs(p1 - p2) <= tolerance:

                    result.append(
                        {
                            "type": kind,
                            "level": average,
                            "first_index": (
                                swings[i]["index"]
                            ),
                            "second_index": (
                                swings[j]["index"]
                            ),
                            "distance": abs(
                                p1 - p2
                            ),
                        }
                    )

        # Remove near-duplicate levels
        filtered = []

        for item in result:

            if not filtered:
                filtered.append(item)
                continue

            duplicate = False

            for existing in filtered:

                level = float(
                    item["level"]
                )

                existing_level = float(
                    existing["level"]
                )

                tolerance = (
                    existing_level
                    * self.tolerance_pct
                )

                if (
                    abs(
                        level
                        - existing_level
                    )
                    <= tolerance
                ):
                    duplicate = True
                    break

            if not duplicate:
                filtered.append(item)

        return filtered

    def _nearest_above(
        self,
        levels: list[dict[str, Any]],
        price: float,
    ) -> dict[str, Any] | None:

        candidates = [
            x
            for x in levels
            if float(x["level"]) > price
        ]

        if not candidates:
            return None

        nearest = min(
            candidates,
            key=lambda x: (
                float(x["level"])
                - price
            ),
        )

        return {
            **nearest,
            "distance_from_price": (
                float(nearest["level"])
                - price
            ),
        }

    def _nearest_below(
        self,
        levels: list[dict[str, Any]],
        price: float,
    ) -> dict[str, Any] | None:

        candidates = [
            x
            for x in levels
            if float(x["level"]) < price
        ]

        if not candidates:
            return None

        nearest = max(
            candidates,
            key=lambda x: float(
                x["level"]
            ),
        )

        return {
            **nearest,
            "distance_from_price": (
                price
                - float(
                    nearest["level"]
                )
            ),
        }

    def _detect_sweep(
        self,
        latest_close: float,
        previous_close: float,
        latest_high: float,
        latest_low: float,
        eqh: list[dict[str, Any]],
        eql: list[dict[str, Any]],
    ) -> dict[str, Any]:

        result = {
            "type": None,
            "level": None,
            "reclaimed": False,
        }

        # Buy-side liquidity sweep:
        # wick trades above EQH, candle closes back below.
        for level in reversed(eqh):

            price = float(
                level["level"]
            )

            if (
                latest_high > price
                and latest_close < price
            ):
                result = {
                    "type": (
                        "BUY_SIDE_SWEEP"
                    ),
                    "level": price,
                    "reclaimed": True,
                }
                return result

        # Sell-side liquidity sweep:
        # wick trades below EQL, candle closes back above.
        for level in reversed(eql):

            price = float(
                level["level"]
            )

            if (
                latest_low < price
                and latest_close > price
            ):
                result = {
                    "type": (
                        "SELL_SIDE_SWEEP"
                    ),
                    "level": price,
                    "reclaimed": True,
                }
                return result

        return result

    def _nearest_target(
        self,
        price: float,
        buy_side: dict[str, Any] | None,
        sell_side: dict[str, Any] | None,
    ) -> dict[str, Any] | None:

        choices = []

        if buy_side:
            choices.append(
                {
                    "side": "BUY_SIDE",
                    "level": (
                        buy_side["level"]
                    ),
                    "distance": (
                        buy_side[
                            "distance_from_price"
                        ]
                    ),
                }
            )

        if sell_side:
            choices.append(
                {
                    "side": "SELL_SIDE",
                    "level": (
                        sell_side["level"]
                    ),
                    "distance": (
                        sell_side[
                            "distance_from_price"
                        ]
                    ),
                }
            )

        if not choices:
            return None

        return min(
            choices,
            key=lambda x: x["distance"],
        )