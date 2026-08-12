from __future__ import annotations

from typing import Any

import pandas as pd


class StructuralTargetEngine:
    """
    Forex Trading Pro v11.0.11

    Structural Target Engine

    Builds TP1 / TP2 / TP3 using:
    - M5 / M15 / H1 support-resistance
    - EQH / EQL liquidity
    - recent swing highs / lows
    - institutional FVG / OB boundaries
    - Fibonacci-style extension fallback

    This engine does NOT place trades.
    """

    VERSION = "11.0.11"

    def __init__(
        self,
        minimum_target_atr: float = 0.45,
        duplicate_tolerance_atr: float = 0.20,
    ) -> None:

        self.minimum_target_atr = minimum_target_atr
        self.duplicate_tolerance_atr = duplicate_tolerance_atr

    # =========================================================
    # MAIN
    # =========================================================

    def analyze(
        self,
        direction: str,
        entry_price: float,
        stop_loss: float,
        atr: float,
        structure: dict[str, Any],
        liquidity: dict[str, Any],
        institutional: dict[str, Any],
    ) -> dict[str, Any]:

        direction = direction.upper()

        if direction not in (
            "BUY",
            "SELL",
        ):
            return {
                "status": "no_direction",
                "version": self.VERSION,
            }

        atr = max(
            float(atr),
            0.01,
        )

        candidates = []

        candidates.extend(
            self._structure_candidates(
                direction=direction,
                entry_price=entry_price,
                structure=structure,
            )
        )

        candidates.extend(
            self._liquidity_candidates(
                direction=direction,
                entry_price=entry_price,
                liquidity=liquidity,
            )
        )

        candidates.extend(
            self._institutional_candidates(
                direction=direction,
                entry_price=entry_price,
                institutional=institutional,
            )
        )

        candidates = (
            self._filter_candidates(
                direction=direction,
                entry_price=entry_price,
                atr=atr,
                candidates=candidates,
            )
        )

        selected = self._select_targets(
            direction=direction,
            entry_price=entry_price,
            atr=atr,
            candidates=candidates,
        )

        fallback_used = False

        if len(selected) < 3:

            fallback_used = True

            selected = self._add_fallback_targets(
                direction=direction,
                entry_price=entry_price,
                stop_loss=stop_loss,
                atr=atr,
                existing=selected,
            )

        selected = selected[:3]

        result = {}

        for index, target in enumerate(
            selected,
            start=1,
        ):

            result[
                f"tp{index}"
            ] = {
                "price": round(
                    float(
                        target["price"]
                    ),
                    2,
                ),

                "source": target[
                    "source"
                ],

                "timeframe": target.get(
                    "timeframe"
                ),

                "reason": target[
                    "reason"
                ],

                "distance": round(
                    abs(
                        float(
                            target["price"]
                        )
                        - entry_price
                    ),
                    2,
                ),

                "risk_reward": round(
                    self._rr(
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        target=float(
                            target["price"]
                        ),
                    ),
                    2,
                ),
            }

        return {
            "status": "ok",

            "version": self.VERSION,

            "direction": direction,

            "entry_price": round(
                entry_price,
                2,
            ),

            "stop_loss": round(
                stop_loss,
                2,
            ),

            "atr": round(
                atr,
                4,
            ),

            "fallback_used": (
                fallback_used
            ),

            "targets": result,

            "candidate_count": len(
                candidates
            ),
        }

    # =========================================================
    # STRUCTURE CANDIDATES
    # =========================================================

    def _structure_candidates(
        self,
        direction: str,
        entry_price: float,
        structure: dict[str, Any],
    ) -> list[dict[str, Any]]:

        candidates = []

        for timeframe in (
            "M5",
            "M15",
            "M30",
            "H1",
        ):

            data = structure.get(
                timeframe,
                {},
            )

            if direction == "BUY":

                resistance = data.get(
                    "resistance"
                )

                if (
                    resistance is not None
                    and float(
                        resistance
                    ) > entry_price
                ):

                    candidates.append(
                        {
                            "price": float(
                                resistance
                            ),

                            "source": (
                                "STRUCTURE_RESISTANCE"
                            ),

                            "timeframe": (
                                timeframe
                            ),

                            "reason": (
                                f"{timeframe} resistance"
                            ),
                        }
                    )

                recent_highs = (
                    data.get(
                        "recent_swings",
                        {},
                    ).get(
                        "highs",
                        [],
                    )
                )

                for swing in recent_highs:

                    price = float(
                        swing["price"]
                    )

                    if price > entry_price:

                        candidates.append(
                            {
                                "price": price,

                                "source": (
                                    "SWING_HIGH"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} swing high"
                                ),
                            }
                        )

            else:

                support = data.get(
                    "support"
                )

                if (
                    support is not None
                    and float(
                        support
                    ) < entry_price
                ):

                    candidates.append(
                        {
                            "price": float(
                                support
                            ),

                            "source": (
                                "STRUCTURE_SUPPORT"
                            ),

                            "timeframe": (
                                timeframe
                            ),

                            "reason": (
                                f"{timeframe} support"
                            ),
                        }
                    )

                recent_lows = (
                    data.get(
                        "recent_swings",
                        {},
                    ).get(
                        "lows",
                        [],
                    )
                )

                for swing in recent_lows:

                    price = float(
                        swing["price"]
                    )

                    if price < entry_price:

                        candidates.append(
                            {
                                "price": price,

                                "source": (
                                    "SWING_LOW"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} swing low"
                                ),
                            }
                        )

        return candidates

    # =========================================================
    # LIQUIDITY CANDIDATES
    # =========================================================

    def _liquidity_candidates(
        self,
        direction: str,
        entry_price: float,
        liquidity: dict[str, Any],
    ) -> list[dict[str, Any]]:

        candidates = []

        for timeframe in (
            "M5",
            "M15",
            "M30",
            "H1",
        ):

            data = liquidity.get(
                timeframe,
                {},
            )

            if direction == "BUY":

                buy_side = data.get(
                    "buy_side_liquidity"
                )

                if buy_side:

                    level = float(
                        buy_side[
                            "level"
                        ]
                    )

                    if level > entry_price:

                        candidates.append(
                            {
                                "price": level,

                                "source": (
                                    "BUY_SIDE_LIQUIDITY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} buy-side liquidity"
                                ),
                            }
                        )

                for eqh in data.get(
                    "eqh",
                    [],
                ):

                    level = float(
                        eqh[
                            "level"
                        ]
                    )

                    if level > entry_price:

                        candidates.append(
                            {
                                "price": level,

                                "source": "EQH",

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} equal highs"
                                ),
                            }
                        )

            else:

                sell_side = data.get(
                    "sell_side_liquidity"
                )

                if sell_side:

                    level = float(
                        sell_side[
                            "level"
                        ]
                    )

                    if level < entry_price:

                        candidates.append(
                            {
                                "price": level,

                                "source": (
                                    "SELL_SIDE_LIQUIDITY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} sell-side liquidity"
                                ),
                            }
                        )

                for eql in data.get(
                    "eql",
                    [],
                ):

                    level = float(
                        eql[
                            "level"
                        ]
                    )

                    if level < entry_price:

                        candidates.append(
                            {
                                "price": level,

                                "source": "EQL",

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} equal lows"
                                ),
                            }
                        )

        return candidates

    # =========================================================
    # INSTITUTIONAL CANDIDATES
    # =========================================================

    def _institutional_candidates(
        self,
        direction: str,
        entry_price: float,
        institutional: dict[str, Any],
    ) -> list[dict[str, Any]]:

        candidates = []

        for timeframe in (
            "M15",
            "M30",
            "H1",
        ):

            data = institutional.get(
                timeframe,
                {},
            )

            fvg = data.get(
                "nearest_fvg"
            )

            ob = data.get(
                "nearest_order_block"
            )

            if direction == "BUY":

                if fvg:

                    high = float(
                        fvg["high"]
                    )

                    if high > entry_price:

                        candidates.append(
                            {
                                "price": high,

                                "source": (
                                    "FVG_BOUNDARY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} FVG boundary"
                                ),
                            }
                        )

                if ob:

                    low = float(
                        ob["low"]
                    )

                    if low > entry_price:

                        candidates.append(
                            {
                                "price": low,

                                "source": (
                                    "ORDER_BLOCK_BOUNDARY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} order block boundary"
                                ),
                            }
                        )

            else:

                if fvg:

                    low = float(
                        fvg["low"]
                    )

                    if low < entry_price:

                        candidates.append(
                            {
                                "price": low,

                                "source": (
                                    "FVG_BOUNDARY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} FVG boundary"
                                ),
                            }
                        )

                if ob:

                    high = float(
                        ob["high"]
                    )

                    if high < entry_price:

                        candidates.append(
                            {
                                "price": high,

                                "source": (
                                    "ORDER_BLOCK_BOUNDARY"
                                ),

                                "timeframe": (
                                    timeframe
                                ),

                                "reason": (
                                    f"{timeframe} order block boundary"
                                ),
                            }
                        )

        return candidates

    # =========================================================
    # FILTER / DEDUPLICATE
    # =========================================================

    def _filter_candidates(
        self,
        direction: str,
        entry_price: float,
        atr: float,
        candidates: list[
            dict[str, Any]
        ],
    ) -> list[
        dict[str, Any]
    ]:

        minimum_distance = (
            atr
            * self.minimum_target_atr
        )

        duplicate_tolerance = (
            atr
            * self.duplicate_tolerance_atr
        )

        valid = []

        for candidate in candidates:

            price = float(
                candidate["price"]
            )

            if direction == "BUY":

                if (
                    price
                    <= entry_price
                    + minimum_distance
                ):
                    continue

            else:

                if (
                    price
                    >= entry_price
                    - minimum_distance
                ):
                    continue

            duplicate = False

            for existing in valid:

                if (
                    abs(
                        price
                        - float(
                            existing[
                                "price"
                            ]
                        )
                    )
                    <= duplicate_tolerance
                ):

                    duplicate = True

                    # Prefer liquidity over
                    # simple swing levels.
                    if (
                        self._priority(
                            candidate
                        )
                        >
                        self._priority(
                            existing
                        )
                    ):

                        existing.update(
                            candidate
                        )

                    break

            if not duplicate:

                valid.append(
                    candidate
                )

        return valid

    # =========================================================
    # SELECT TARGETS
    # =========================================================

    def _select_targets(
        self,
        direction: str,
        entry_price: float,
        atr: float,
        candidates: list[
            dict[str, Any]
        ],
    ) -> list[
        dict[str, Any]
    ]:

        if direction == "BUY":

            ordered = sorted(
                candidates,
                key=lambda item: float(
                    item["price"]
                ),
            )

        else:

            ordered = sorted(
                candidates,
                key=lambda item: float(
                    item["price"]
                ),
                reverse=True,
            )

        selected = []

        minimum_gap = (
            atr * 0.35
        )

        for candidate in ordered:

            if not selected:

                selected.append(
                    candidate
                )

                continue

            previous_price = float(
                selected[-1][
                    "price"
                ]
            )

            current_price = float(
                candidate[
                    "price"
                ]
            )

            if (
                abs(
                    current_price
                    - previous_price
                )
                >= minimum_gap
            ):

                selected.append(
                    candidate
                )

            if len(selected) >= 3:
                break

        return selected

    # =========================================================
    # FALLBACK TARGETS
    # =========================================================

    def _add_fallback_targets(
        self,
        direction: str,
        entry_price: float,
        stop_loss: float,
        atr: float,
        existing: list[
            dict[str, Any]
        ],
    ) -> list[
        dict[str, Any]
    ]:

        result = list(
            existing
        )

        risk = max(
            abs(
                entry_price
                - stop_loss
            ),
            atr * 0.50,
        )

        multipliers = [
            1.0,
            2.0,
            3.0,
            4.0,
        ]

        for multiplier in multipliers:

            if direction == "BUY":

                price = (
                    entry_price
                    + risk
                    * multiplier
                )

            else:

                price = (
                    entry_price
                    - risk
                    * multiplier
                )

            too_close = any(
                abs(
                    price
                    - float(
                        existing_target[
                            "price"
                        ]
                    )
                )
                <= atr * 0.30

                for existing_target
                in result
            )

            if too_close:
                continue

            result.append(
                {
                    "price": price,

                    "source": (
                        "RR_FALLBACK"
                    ),

                    "timeframe": None,

                    "reason": (
                        f"{multiplier:.1f}R fallback target"
                    ),
                }
            )

            if len(result) >= 3:
                break

        if direction == "BUY":

            result = sorted(
                result,
                key=lambda item: float(
                    item["price"]
                ),
            )

        else:

            result = sorted(
                result,
                key=lambda item: float(
                    item["price"]
                ),
                reverse=True,
            )

        return result

    # =========================================================
    # PRIORITY
    # =========================================================

    @staticmethod
    def _priority(
        candidate: dict[str, Any],
    ) -> int:

        source = candidate.get(
            "source",
            "",
        )

        priorities = {
            "BUY_SIDE_LIQUIDITY": 6,
            "SELL_SIDE_LIQUIDITY": 6,
            "EQH": 5,
            "EQL": 5,
            "STRUCTURE_RESISTANCE": 4,
            "STRUCTURE_SUPPORT": 4,
            "SWING_HIGH": 3,
            "SWING_LOW": 3,
            "ORDER_BLOCK_BOUNDARY": 2,
            "FVG_BOUNDARY": 2,
            "RR_FALLBACK": 1,
        }

        return priorities.get(
            source,
            0,
        )

    # =========================================================
    # R:R
    # =========================================================

    @staticmethod
    def _rr(
        entry_price: float,
        stop_loss: float,
        target: float,
    ) -> float:

        risk = abs(
            entry_price
            - stop_loss
        )

        if risk <= 0:
            return 0.0

        reward = abs(
            target
            - entry_price
        )

        return (
            reward
            / risk
        )