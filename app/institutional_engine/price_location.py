from __future__ import annotations

from typing import Any

import pandas as pd


class InstitutionalPriceEngine:
    """
    Forex Trading Pro v11.0.4a

    Institutional Price-Location Engine

    Detects:
    - Bullish / bearish Fair Value Gaps
    - Bullish / bearish Order Blocks
    - Relevant dealing range
    - Automatic Fibonacci
    - Premium / Equilibrium / Discount
    - Above-range / Below-range conditions
    - Nearest FVG / OB

    Important:
    A historical swing is NOT automatically treated as the
    current actionable dealing range.
    """

    def __init__(
        self,
        swing_window: int = 3,
        max_zones: int = 10,
        range_lookback: int = 120,
    ) -> None:

        self.swing_window = swing_window
        self.max_zones = max_zones
        self.range_lookback = range_lookback

    # ============================================================
    # MAIN ANALYSIS
    # ============================================================

    def analyze(
        self,
        df: pd.DataFrame,
    ) -> dict[str, Any]:

        if df is None or df.empty or len(df) < 50:
            return {
                "status": "insufficient_data",
            }

        data = (
            df
            .reset_index(drop=True)
            .copy()
        )

        current_price = float(
            data.iloc[-1]["close"]
        )

        fvg = self._detect_fvg(data)

        order_blocks = (
            self._detect_order_blocks(data)
        )

        swing = self._find_active_swing(
            data,
            current_price,
        )

        price_location = (
            self._premium_discount(
                swing=swing,
                current_price=current_price,
            )
        )

        fibonacci = (
            self._build_fibonacci(
                swing=swing,
                current_price=current_price,
                location=price_location,
            )
        )

        nearest_fvg = self._nearest_zone(
            zones=fvg,
            price=current_price,
        )

        nearest_ob = self._nearest_zone(
            zones=order_blocks,
            price=current_price,
        )

        return {
            "status": "ok",
            "current_price": current_price,

            "active_swing": swing,

            "price_location": (
                price_location
            ),

            "fibonacci": fibonacci,

            "nearest_fvg": nearest_fvg,

            "nearest_order_block": (
                nearest_ob
            ),

            "fvg": (
                fvg[-self.max_zones:]
            ),

            "order_blocks": (
                order_blocks[
                    -self.max_zones:
                ]
            ),
        }

    # ============================================================
    # FAIR VALUE GAP
    # ============================================================

    def _detect_fvg(
        self,
        df: pd.DataFrame,
    ) -> list[dict[str, Any]]:

        zones = []

        for i in range(
            2,
            len(df),
        ):

            candle_1 = df.iloc[i - 2]
            candle_3 = df.iloc[i]

            first_high = float(
                candle_1["high"]
            )

            first_low = float(
                candle_1["low"]
            )

            third_high = float(
                candle_3["high"]
            )

            third_low = float(
                candle_3["low"]
            )

            # ----------------------------------------
            # Bullish FVG
            # ----------------------------------------

            if third_low > first_high:

                zones.append(
                    {
                        "type": (
                            "BULLISH_FVG"
                        ),
                        "index": i,
                        "low": first_high,
                        "high": third_low,
                        "mid": (
                            first_high
                            + third_low
                        ) / 2.0,
                    }
                )

            # ----------------------------------------
            # Bearish FVG
            # ----------------------------------------

            if third_high < first_low:

                zones.append(
                    {
                        "type": (
                            "BEARISH_FVG"
                        ),
                        "index": i,
                        "low": third_high,
                        "high": first_low,
                        "mid": (
                            third_high
                            + first_low
                        ) / 2.0,
                    }
                )

        # --------------------------------------------
        # Determine whether each FVG has been filled
        # --------------------------------------------

        for zone in zones:

            future = df.iloc[
                zone["index"] + 1:
            ]

            filled = False

            if not future.empty:

                if (
                    zone["type"]
                    == "BULLISH_FVG"
                ):

                    filled = bool(
                        (
                            future["low"]
                            <= zone["low"]
                        ).any()
                    )

                else:

                    filled = bool(
                        (
                            future["high"]
                            >= zone["high"]
                        ).any()
                    )

            zone["filled"] = filled
            zone["active"] = not filled

        return zones

    # ============================================================
    # ORDER BLOCKS
    # ============================================================

    def _detect_order_blocks(
        self,
        df: pd.DataFrame,
    ) -> list[dict[str, Any]]:

        zones = []

        for i in range(
            2,
            len(df) - 1,
        ):

            candle = df.iloc[i]
            next_candle = df.iloc[i + 1]

            open_price = float(
                candle["open"]
            )

            close_price = float(
                candle["close"]
            )

            high = float(
                candle["high"]
            )

            low = float(
                candle["low"]
            )

            next_open = float(
                next_candle["open"]
            )

            next_close = float(
                next_candle["close"]
            )

            candle_range = max(
                high - low,
                1e-9,
            )

            next_body = abs(
                next_close
                - next_open
            )

            displacement = (
                next_body
                / candle_range
            )

            # ----------------------------------------
            # Bullish Order Block
            # ----------------------------------------

            if (
                close_price < open_price
                and next_close > next_open
                and next_close > high
                and displacement >= 0.8
            ):

                zones.append(
                    {
                        "type": (
                            "BULLISH_OB"
                        ),
                        "index": i,
                        "low": low,
                        "high": open_price,
                        "mid": (
                            low
                            + open_price
                        ) / 2.0,
                    }
                )

            # ----------------------------------------
            # Bearish Order Block
            # ----------------------------------------

            if (
                close_price > open_price
                and next_close < next_open
                and next_close < low
                and displacement >= 0.8
            ):

                zones.append(
                    {
                        "type": (
                            "BEARISH_OB"
                        ),
                        "index": i,
                        "low": open_price,
                        "high": high,
                        "mid": (
                            open_price
                            + high
                        ) / 2.0,
                    }
                )

        # --------------------------------------------
        # Mitigation check
        # --------------------------------------------

        for zone in zones:

            future = df.iloc[
                zone["index"] + 2:
            ]

            mitigated = False

            if not future.empty:

                zone_low = float(
                    zone["low"]
                )

                zone_high = float(
                    zone["high"]
                )

                touches = (
                    (
                        future["low"]
                        <= zone_high
                    )
                    &
                    (
                        future["high"]
                        >= zone_low
                    )
                )

                mitigated = bool(
                    touches.any()
                )

            zone["mitigated"] = (
                mitigated
            )

            zone["active"] = (
                not mitigated
            )

        return zones

    # ============================================================
    # SWING DETECTION
    # ============================================================

    def _find_swings(
        self,
        df: pd.DataFrame,
    ) -> tuple[
        list[dict[str, Any]],
        list[dict[str, Any]],
    ]:

        highs = []
        lows = []

        w = self.swing_window

        for i in range(
            w,
            len(df) - w,
        ):

            current_high = float(
                df.iloc[i]["high"]
            )

            current_low = float(
                df.iloc[i]["low"]
            )

            left = df.iloc[
                i - w:i
            ]

            right = df.iloc[
                i + 1:i + w + 1
            ]

            if (
                current_high
                >= float(
                    left["high"].max()
                )
                and current_high
                >= float(
                    right["high"].max()
                )
            ):

                highs.append(
                    {
                        "index": i,
                        "price": (
                            current_high
                        ),
                    }
                )

            if (
                current_low
                <= float(
                    left["low"].min()
                )
                and current_low
                <= float(
                    right["low"].min()
                )
            ):

                lows.append(
                    {
                        "index": i,
                        "price": (
                            current_low
                        ),
                    }
                )

        return highs, lows

    # ============================================================
    # ACTIVE DEALING RANGE
    # ============================================================

    def _find_active_swing(
        self,
        df: pd.DataFrame,
        current_price: float,
    ) -> dict[str, Any] | None:

        highs, lows = (
            self._find_swings(df)
        )

        if not highs or not lows:
            return None

        last_high = highs[-1]
        last_low = lows[-1]

        historical_low = float(
            last_low["price"]
        )

        historical_high = float(
            last_high["price"]
        )

        # --------------------------------------------------------
        # Case 1:
        # Current price still inside most recent confirmed range
        # --------------------------------------------------------

        if (
            historical_low
            <= current_price
            <= historical_high
        ):

            direction = (
                "BULLISH"
                if (
                    last_low["index"]
                    < last_high["index"]
                )
                else "BEARISH"
            )

            return {
                "direction": direction,

                "low": historical_low,
                "high": historical_high,

                "low_index": (
                    last_low["index"]
                ),

                "high_index": (
                    last_high["index"]
                ),

                "source": (
                    "CONFIRMED_SWINGS"
                ),

                "range_valid": True,
            }

        # --------------------------------------------------------
        # Case 2:
        # Price has broken ABOVE the old swing high.
        #
        # Build a new expansion range from a relevant recent low
        # to the highest price of the current expansion.
        # --------------------------------------------------------

        if current_price > historical_high:

            start_index = max(
                0,
                len(df)
                - self.range_lookback,
            )

            recent = df.iloc[
                start_index:
            ]

            recent_low_position = int(
                recent["low"].values.argmin()
            )

            low_index = (
                start_index
                + recent_low_position
            )

            expansion = df.iloc[
                low_index:
            ]

            high_position = int(
                expansion[
                    "high"
                ].values.argmax()
            )

            high_index = (
                low_index
                + high_position
            )

            range_low = float(
                df.iloc[
                    low_index
                ]["low"]
            )

            range_high = float(
                df.iloc[
                    high_index
                ]["high"]
            )

            return {
                "direction": "BULLISH",

                "low": range_low,
                "high": range_high,

                "low_index": low_index,
                "high_index": high_index,

                "source": (
                    "BULLISH_EXPANSION"
                ),

                "previous_swing_high": (
                    historical_high
                ),

                "range_valid": True,
            }

        # --------------------------------------------------------
        # Case 3:
        # Price has broken BELOW the old swing low.
        # --------------------------------------------------------

        start_index = max(
            0,
            len(df)
            - self.range_lookback,
        )

        recent = df.iloc[
            start_index:
        ]

        recent_high_position = int(
            recent["high"].values.argmax()
        )

        high_index = (
            start_index
            + recent_high_position
        )

        expansion = df.iloc[
            high_index:
        ]

        low_position = int(
            expansion[
                "low"
            ].values.argmin()
        )

        low_index = (
            high_index
            + low_position
        )

        range_high = float(
            df.iloc[
                high_index
            ]["high"]
        )

        range_low = float(
            df.iloc[
                low_index
            ]["low"]
        )

        return {
            "direction": "BEARISH",

            "low": range_low,
            "high": range_high,

            "low_index": low_index,
            "high_index": high_index,

            "source": (
                "BEARISH_EXPANSION"
            ),

            "previous_swing_low": (
                historical_low
            ),

            "range_valid": True,
        }

    # ============================================================
    # PREMIUM / DISCOUNT
    # ============================================================

    def _premium_discount(
        self,
        swing: dict[str, Any] | None,
        current_price: float,
    ) -> dict[str, Any] | None:

        if not swing:
            return None

        low = float(
            swing["low"]
        )

        high = float(
            swing["high"]
        )

        width = high - low

        if width <= 0:
            return None

        equilibrium = (
            low + high
        ) / 2.0

        raw_position = (
            (
                current_price
                - low
            )
            / width
        ) * 100.0

        # --------------------------------------------------------
        # Outside dealing range
        # --------------------------------------------------------

        if current_price > high:

            zone = "ABOVE_RANGE"

        elif current_price < low:

            zone = "BELOW_RANGE"

        # --------------------------------------------------------
        # Inside dealing range
        # --------------------------------------------------------

        elif current_price > equilibrium:

            zone = "PREMIUM"

        elif current_price < equilibrium:

            zone = "DISCOUNT"

        else:

            zone = "EQUILIBRIUM"

        inside_range = (
            low
            <= current_price
            <= high
        )

        position_pct = (
            max(
                0.0,
                min(
                    100.0,
                    raw_position,
                ),
            )
            if inside_range
            else raw_position
        )

        return {
            "zone": zone,

            "swing_low": low,

            "equilibrium": (
                equilibrium
            ),

            "swing_high": high,

            "position_pct": (
                position_pct
            ),

            "inside_range": (
                inside_range
            ),
        }

    # ============================================================
    # FIBONACCI
    # ============================================================

    def _build_fibonacci(
        self,
        swing: dict[str, Any] | None,
        current_price: float,
        location: dict[str, Any] | None,
    ) -> dict[str, Any] | None:

        if not swing:
            return None

        low = float(
            swing["low"]
        )

        high = float(
            swing["high"]
        )

        width = high - low

        if width <= 0:
            return None

        direction = swing[
            "direction"
        ]

        ratios = [
            0.0,
            0.382,
            0.5,
            0.618,
            0.705,
            0.786,
            0.886,
            1.0,
        ]

        levels = {}

        if direction == "BULLISH":

            for ratio in ratios:

                levels[str(ratio)] = (
                    high
                    - width * ratio
                )

        else:

            for ratio in ratios:

                levels[str(ratio)] = (
                    low
                    + width * ratio
                )

        nearest_ratio = min(
            levels,
            key=lambda ratio: abs(
                levels[ratio]
                - current_price
            ),
        )

        # --------------------------------------------------------
        # Fib status
        # --------------------------------------------------------

        if location is None:

            fib_status = "INVALID"

        elif location[
            "inside_range"
        ]:

            fib_status = "ACTIVE"

        else:

            fib_status = "EXTENDED"

        return {
            "direction": direction,

            "status": fib_status,

            "levels": levels,

            "nearest_ratio": (
                nearest_ratio
            ),

            "nearest_level": (
                levels[
                    nearest_ratio
                ]
            ),

            "distance": abs(
                levels[
                    nearest_ratio
                ]
                - current_price
            ),
        }

    # ============================================================
    # NEAREST INSTITUTIONAL ZONE
    # ============================================================

    def _nearest_zone(
        self,
        zones: list[dict[str, Any]],
        price: float,
    ) -> dict[str, Any] | None:

        if not zones:
            return None

        active = [
            zone
            for zone in zones
            if zone.get(
                "active",
                False,
            )
        ]

        # Prefer active zones.
        # Historical zones are fallback only.

        candidates = (
            active
            if active
            else zones
        )

        def distance(
            zone: dict[str, Any],
        ) -> float:

            low = float(
                zone["low"]
            )

            high = float(
                zone["high"]
            )

            if (
                low
                <= price
                <= high
            ):
                return 0.0

            return min(
                abs(
                    price - low
                ),
                abs(
                    price - high
                ),
            )

        nearest = min(
            candidates,
            key=distance,
        )

        return {
            **nearest,

            "distance_from_price": (
                distance(nearest)
            ),
        }