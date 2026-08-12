from __future__ import annotations

from typing import Any

import pandas as pd

from app.execution_engine.targets import StructuralTargetEngine


class ExecutionEngine:
    """
    Forex Trading Pro v11.0.13

    Direction-Aware Integrated Execution Engine

    Main responsibilities:
    - Detect M1 execution trigger
    - Measure trigger freshness
    - Locate institutional entry zone
    - Build structural stop loss
    - Build structural targets
    - Determine whether price is:
        * inside entry
        * approaching entry
        * moved beyond entry
    - Detect missed trades
    - Prevent chasing
    - Calculate remaining structural R:R

    Analysis only.
    This engine does NOT execute trades.
    """

    VERSION = "11.0.13"

    def __init__(
        self,
        atr_period: int = 14,
        max_trigger_age: int = 2,
        chase_atr_limit: float = 0.65,
        near_zone_atr_limit: float = 0.20,
        minimum_remaining_rr: float = 0.80,
    ) -> None:

        self.atr_period = atr_period
        self.max_trigger_age = max_trigger_age
        self.chase_atr_limit = chase_atr_limit
        self.near_zone_atr_limit = near_zone_atr_limit
        self.minimum_remaining_rr = minimum_remaining_rr

        self.target_engine = StructuralTargetEngine()

    # =========================================================
    # MAIN
    # =========================================================

    def analyze(
        self,
        direction: str,
        brain_state: str,
        confidence: int,
        m1: pd.DataFrame,
        m5: pd.DataFrame,
        structure: dict[str, Any],
        liquidity: dict[str, Any],
        institutional: dict[str, Any],
        volume: dict[str, Any],
    ) -> dict[str, Any]:

        direction = str(direction).upper()

        if direction not in ("BUY", "SELL"):
            return self._error_result(
                "no_direction",
                "No directional trading edge",
            )

        if m1 is None or m1.empty or len(m1) < 30:
            return self._error_result(
                "insufficient_data",
                "Insufficient M1 data",
            )

        if m5 is None or m5.empty or len(m5) < 30:
            return self._error_result(
                "insufficient_data",
                "Insufficient M5 data",
            )

        current_price = float(
            m1.iloc[-1]["close"]
        )

        atr = self._atr(m1)

        trigger = self._find_trigger(
            direction=direction,
            m1=m1,
        )

        freshness = self._trigger_freshness(
            trigger
        )

        entry_zone = self._build_entry_zone(
            direction=direction,
            current_price=current_price,
            atr=atr,
            institutional=institutional,
        )

        stop_loss = self._build_stop(
            direction=direction,
            entry_zone=entry_zone,
            atr=atr,
            structure=structure,
        )

        entry_price = float(
            entry_zone["mid"]
        )

        structural_result = (
            self.target_engine.analyze(
                direction=direction,
                entry_price=entry_price,
                stop_loss=stop_loss,
                atr=atr,
                structure=structure,
                liquidity=liquidity,
                institutional=institutional,
            )
        )

        structural_targets = (
            structural_result.get(
                "targets",
                {},
            )
        )

        targets = self._flatten_targets(
            structural_targets
        )

        target_progress = (
            self._target_progress(
                direction=direction,
                current_price=current_price,
                targets=targets,
            )
        )

        distance = (
            self._distance_from_entry(
                direction=direction,
                current_price=current_price,
                entry_zone=entry_zone,
                atr=atr,
            )
        )

        remaining_rr = (
            self._remaining_reward(
                direction=direction,
                current_price=current_price,
                stop=stop_loss,
                targets=targets,
            )
        )

        validation = (
            self._validate_entry(
                direction=direction,
                brain_state=brain_state,
                confidence=confidence,
                freshness=freshness,
                target_progress=target_progress,
                distance=distance,
                remaining_rr=remaining_rr,
            )
        )

        return {
            "status": "ok",

            "version": self.VERSION,

            "direction": direction,

            "brain_state": brain_state,

            "confidence": confidence,

            "current_price": round(
                current_price,
                2,
            ),

            "atr": round(
                atr,
                4,
            ),

            "entry_status": validation[
                "entry_status"
            ],

            "entry_quality": validation[
                "entry_quality"
            ],

            "reason": validation[
                "reason"
            ],

            "instruction": validation[
                "instruction"
            ],

            "entry_zone": entry_zone,

            "stop_loss": stop_loss,

            "targets": targets,

            "structural_targets": (
                structural_targets
            ),

            "target_engine": {
                "version": (
                    structural_result.get(
                        "version"
                    )
                ),

                "fallback_used": (
                    structural_result.get(
                        "fallback_used"
                    )
                ),

                "candidate_count": (
                    structural_result.get(
                        "candidate_count"
                    )
                ),
            },

            "remaining_risk_reward": (
                remaining_rr
            ),

            "target_progress": (
                target_progress
            ),

            "distance_from_entry": (
                distance
            ),

            "trigger": trigger,

            "trigger_freshness": freshness,

            "do_not_chase": validation[
                "do_not_chase"
            ],

            "checks": validation[
                "checks"
            ],

            "warnings": validation[
                "warnings"
            ],
        }

    # =========================================================
    # ERROR
    # =========================================================

    def _error_result(
        self,
        status: str,
        reason: str,
    ) -> dict[str, Any]:

        return {
            "status": status,
            "version": self.VERSION,
            "entry_status": "WAIT",
            "entry_quality": "NO_SETUP",
            "reason": reason,
            "instruction": "WAIT",
            "do_not_chase": True,
        }

    # =========================================================
    # ATR
    # =========================================================

    def _atr(
        self,
        df: pd.DataFrame,
    ) -> float:

        recent = df.tail(
            self.atr_period + 1
        )

        true_ranges = []

        for i in range(
            1,
            len(recent),
        ):

            current = recent.iloc[i]
            previous = recent.iloc[i - 1]

            high = float(
                current["high"]
            )

            low = float(
                current["low"]
            )

            previous_close = float(
                previous["close"]
            )

            true_range = max(
                high - low,
                abs(
                    high - previous_close
                ),
                abs(
                    low - previous_close
                ),
            )

            true_ranges.append(
                true_range
            )

        if not true_ranges:

            fallback = (
                float(
                    df.iloc[-1]["high"]
                )
                - float(
                    df.iloc[-1]["low"]
                )
            )

            return max(
                fallback,
                0.01,
            )

        return max(
            sum(true_ranges)
            / len(true_ranges),
            0.01,
        )

    # =========================================================
    # M1 TRIGGER
    # =========================================================

    def _find_trigger(
        self,
        direction: str,
        m1: pd.DataFrame,
    ) -> dict[str, Any]:

        recent = (
            m1.tail(10)
            .reset_index(drop=True)
        )

        found_index = None
        trigger_type = None
        trigger_price = None
        trigger_time = None

        for i in range(
            2,
            len(recent),
        ):

            previous_high = float(
                recent.iloc[
                    i - 2:i
                ]["high"].max()
            )

            previous_low = float(
                recent.iloc[
                    i - 2:i
                ]["low"].min()
            )

            close = float(
                recent.iloc[i]["close"]
            )

            if (
                direction == "BUY"
                and close > previous_high
            ):

                found_index = i
                trigger_type = (
                    "BULLISH_BREAK"
                )
                trigger_price = (
                    previous_high
                )

            elif (
                direction == "SELL"
                and close < previous_low
            ):

                found_index = i
                trigger_type = (
                    "BEARISH_BREAK"
                )
                trigger_price = (
                    previous_low
                )

        if found_index is None:

            return {
                "found": False,
                "type": None,
                "price": None,
                "time": None,
                "age_candles": None,
            }

        if "time" in recent.columns:

            trigger_time = recent.iloc[
                found_index
            ]["time"]

            if hasattr(
                trigger_time,
                "isoformat",
            ):

                trigger_time = (
                    trigger_time.isoformat()
                )

            else:

                trigger_time = str(
                    trigger_time
                )

        age = (
            len(recent)
            - 1
            - found_index
        )

        return {
            "found": True,

            "type": trigger_type,

            "price": round(
                trigger_price,
                2,
            ),

            "time": trigger_time,

            "age_candles": age,
        }

    # =========================================================
    # TRIGGER FRESHNESS
    # =========================================================

    def _trigger_freshness(
        self,
        trigger: dict[str, Any],
    ) -> dict[str, Any]:

        if not trigger.get(
            "found"
        ):

            return {
                "fresh": False,
                "age_candles": None,
                "max_age": (
                    self.max_trigger_age
                ),
                "status": "NO_TRIGGER",
            }

        age = trigger.get(
            "age_candles"
        )

        fresh = (
            age is not None
            and age
            <= self.max_trigger_age
        )

        return {
            "fresh": fresh,

            "age_candles": age,

            "max_age": (
                self.max_trigger_age
            ),

            "status": (
                "FRESH"
                if fresh
                else "EXPIRED"
            ),
        }

    # =========================================================
    # ENTRY ZONE
    # =========================================================

    def _build_entry_zone(
        self,
        direction: str,
        current_price: float,
        atr: float,
        institutional: dict[str, Any],
    ) -> dict[str, Any]:

        candidates = []

        wanted_fvg = (
            "BULLISH_FVG"
            if direction == "BUY"
            else "BEARISH_FVG"
        )

        wanted_ob = (
            "BULLISH_OB"
            if direction == "BUY"
            else "BEARISH_OB"
        )

        for timeframe in (
            "M5",
            "M15",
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

            if (
                fvg
                and fvg.get("active")
                and fvg.get("type")
                == wanted_fvg
            ):

                low = float(
                    fvg["low"]
                )

                high = float(
                    fvg["high"]
                )

                candidates.append(
                    {
                        "source": (
                            f"{timeframe}_FVG"
                        ),

                        "low": min(
                            low,
                            high,
                        ),

                        "high": max(
                            low,
                            high,
                        ),
                    }
                )

            if (
                ob
                and ob.get("active")
                and ob.get("type")
                == wanted_ob
            ):

                low = float(
                    ob["low"]
                )

                high = float(
                    ob["high"]
                )

                candidates.append(
                    {
                        "source": (
                            f"{timeframe}_ORDER_BLOCK"
                        ),

                        "low": min(
                            low,
                            high,
                        ),

                        "high": max(
                            low,
                            high,
                        ),
                    }
                )

        if candidates:

            def zone_distance(
                zone: dict[str, Any],
            ) -> float:

                if (
                    zone["low"]
                    <= current_price
                    <= zone["high"]
                ):

                    return 0.0

                return min(
                    abs(
                        current_price
                        - zone["low"]
                    ),
                    abs(
                        current_price
                        - zone["high"]
                    ),
                )

            nearest = min(
                candidates,
                key=zone_distance,
            )

            low = nearest["low"]
            high = nearest["high"]
            source = nearest["source"]

        else:

            buffer = (
                atr * 0.20
            )

            low = (
                current_price
                - buffer
            )

            high = (
                current_price
                + buffer
            )

            source = "ATR_FALLBACK"

        return {
            "low": round(
                low,
                2,
            ),

            "high": round(
                high,
                2,
            ),

            "mid": round(
                (low + high)
                / 2,
                2,
            ),

            "source": source,
        }

    # =========================================================
    # STOP LOSS
    # =========================================================

    def _build_stop(
        self,
        direction: str,
        entry_zone: dict[str, Any],
        atr: float,
        structure: dict[str, Any],
    ) -> float:

        buffer = max(
            atr * 0.35,
            0.10,
        )

        m5 = structure.get(
            "M5",
            {},
        )

        if direction == "BUY":

            base = float(
                entry_zone["low"]
            )

            support = m5.get(
                "support"
            )

            if support is not None:

                support = float(
                    support
                )

                if (
                    abs(
                        base - support
                    )
                    <= atr * 3
                ):

                    base = min(
                        base,
                        support,
                    )

            stop = (
                base - buffer
            )

        else:

            base = float(
                entry_zone["high"]
            )

            resistance = m5.get(
                "resistance"
            )

            if resistance is not None:

                resistance = float(
                    resistance
                )

                if (
                    abs(
                        base - resistance
                    )
                    <= atr * 3
                ):

                    base = max(
                        base,
                        resistance,
                    )

            stop = (
                base + buffer
            )

        return round(
            stop,
            2,
        )

    # =========================================================
    # TARGETS
    # =========================================================

    @staticmethod
    def _flatten_targets(
        structural_targets: dict[
            str,
            Any,
        ],
    ) -> dict[str, float]:

        result = {}

        for name in (
            "tp1",
            "tp2",
            "tp3",
        ):

            data = structural_targets.get(
                name
            )

            if not data:
                continue

            price = data.get(
                "price"
            )

            if price is None:
                continue

            result[name] = float(
                price
            )

        return result

    # =========================================================
    # TARGET PROGRESS
    # =========================================================

    def _target_progress(
        self,
        direction: str,
        current_price: float,
        targets: dict[str, float],
    ) -> dict[str, Any]:

        result = {
            "tp1_reached": False,
            "tp2_reached": False,
            "tp3_reached": False,
            "stage": "TARGETS_AHEAD",
        }

        for name in (
            "tp1",
            "tp2",
            "tp3",
        ):

            if name not in targets:
                continue

            target = float(
                targets[name]
            )

            if direction == "BUY":

                reached = (
                    current_price
                    >= target
                )

            else:

                reached = (
                    current_price
                    <= target
                )

            result[
                f"{name}_reached"
            ] = reached

        if result["tp3_reached"]:

            result["stage"] = (
                "TP3_REACHED"
            )

        elif result["tp2_reached"]:

            result["stage"] = (
                "TP2_REACHED"
            )

        elif result["tp1_reached"]:

            result["stage"] = (
                "TP1_REACHED"
            )

        return result

    # =========================================================
    # DIRECTION-AWARE ENTRY LOCATION
    # =========================================================

    def _distance_from_entry(
        self,
        direction: str,
        current_price: float,
        entry_zone: dict[str, Any],
        atr: float,
    ) -> dict[str, Any]:

        low = float(
            entry_zone["low"]
        )

        high = float(
            entry_zone["high"]
        )

        mid = float(
            entry_zone["mid"]
        )

        if (
            low
            <= current_price
            <= high
        ):

            raw_distance = 0.0

            state = "IN_ENTRY_ZONE"

            relationship = (
                "EXECUTION_ZONE"
            )

            approaching = False
            moved_beyond = False

        elif direction == "BUY":

            if current_price < low:

                raw_distance = (
                    low
                    - current_price
                )

                state = (
                    "BELOW_BUY_ENTRY"
                )

                relationship = (
                    "APPROACHING_ENTRY"
                )

                approaching = True
                moved_beyond = False

            else:

                raw_distance = (
                    current_price
                    - high
                )

                state = (
                    "ABOVE_BUY_ENTRY"
                )

                relationship = (
                    "MOVED_BEYOND_ENTRY"
                )

                approaching = False
                moved_beyond = True

        else:

            if current_price > high:

                raw_distance = (
                    current_price
                    - high
                )

                state = (
                    "ABOVE_SELL_ENTRY"
                )

                relationship = (
                    "APPROACHING_ENTRY"
                )

                approaching = True
                moved_beyond = False

            else:

                raw_distance = (
                    low
                    - current_price
                )

                state = (
                    "BELOW_SELL_ENTRY"
                )

                relationship = (
                    "MOVED_BEYOND_ENTRY"
                )

                approaching = False
                moved_beyond = True

        atr_distance = (
            raw_distance / atr
            if atr > 0
            else 0.0
        )

        return {
            "state": state,

            "relationship": (
                relationship
            ),

            "price_distance": round(
                raw_distance,
                2,
            ),

            "mid_distance": round(
                abs(
                    current_price
                    - mid
                ),
                2,
            ),

            "atr_distance": round(
                atr_distance,
                2,
            ),

            "in_zone": (
                relationship
                == "EXECUTION_ZONE"
            ),

            "approaching": approaching,

            "moved_beyond": (
                moved_beyond
            ),
        }

    # =========================================================
    # REMAINING R:R
    # =========================================================

    def _remaining_reward(
        self,
        direction: str,
        current_price: float,
        stop: float,
        targets: dict[str, float],
    ) -> dict[str, float]:

        risk_now = abs(
            current_price
            - stop
        )

        if risk_now <= 0:
            return {}

        result = {}

        for name, target in (
            targets.items()
        ):

            target = float(
                target
            )

            if direction == "BUY":

                reward = (
                    target
                    - current_price
                )

            else:

                reward = (
                    current_price
                    - target
                )

            reward = max(
                reward,
                0.0,
            )

            result[name] = round(
                reward / risk_now,
                2,
            )

        return result

    # =========================================================
    # ENTRY VALIDATION
    # =========================================================

    def _validate_entry(
        self,
        direction: str,
        brain_state: str,
        confidence: int,
        freshness: dict[str, Any],
        target_progress: dict[str, Any],
        distance: dict[str, Any],
        remaining_rr: dict[str, float],
    ) -> dict[str, Any]:

        checks = {}
        warnings = []

        brain_state = str(
            brain_state
        ).upper()

        correct_now_state = (
            "BUY NOW"
            if direction == "BUY"
            else "SELL NOW"
        )

        correct_ready_state = (
            "BUY READY"
            if direction == "BUY"
            else "SELL READY"
        )

        brain_trade_state = (
            brain_state
            == correct_now_state
        )

        brain_ready_state = (
            brain_state
            == correct_ready_state
        )

        checks[
            "brain_execution"
        ] = brain_trade_state

        checks[
            "brain_ready"
        ] = brain_ready_state

        checks[
            "confidence"
        ] = (
            confidence >= 60
        )

        trigger_fresh = bool(
            freshness.get(
                "fresh"
            )
        )

        checks[
            "fresh_trigger"
        ] = trigger_fresh

        in_zone = bool(
            distance.get(
                "in_zone"
            )
        )

        approaching = bool(
            distance.get(
                "approaching"
            )
        )

        moved_beyond = bool(
            distance.get(
                "moved_beyond"
            )
        )

        atr_distance = float(
            distance.get(
                "atr_distance",
                0.0,
            )
        )

        near_zone = (
            in_zone
            or atr_distance
            <= self.near_zone_atr_limit
        )

        # IMPORTANT:
        # Distance is a chase problem ONLY
        # if price has moved beyond the entry
        # in the direction of the trade.

        chase_distance = (
            moved_beyond
            and atr_distance
            > self.chase_atr_limit
        )

        checks[
            "in_entry_zone"
        ] = in_zone

        checks[
            "approaching_entry"
        ] = approaching

        checks[
            "moved_beyond_entry"
        ] = moved_beyond

        checks[
            "near_entry_zone"
        ] = near_zone

        checks[
            "chase_distance"
        ] = chase_distance

        tp1_reached = bool(
            target_progress.get(
                "tp1_reached"
            )
        )

        tp2_reached = bool(
            target_progress.get(
                "tp2_reached"
            )
        )

        checks[
            "tp1_not_reached"
        ] = not tp1_reached

        checks[
            "tp2_not_reached"
        ] = not tp2_reached

        remaining_values = [
            float(value)
            for value
            in remaining_rr.values()
        ]

        best_remaining_rr = max(
            remaining_values,
            default=0.0,
        )

        reward_available = (
            best_remaining_rr
            >= self.minimum_remaining_rr
        )

        checks[
            "reward_remaining"
        ] = reward_available

        # -----------------------------------------------------
        # WARNINGS
        # -----------------------------------------------------

        if tp1_reached:

            warnings.append(
                "Structural TP1 has already been reached"
            )

        if tp2_reached:

            warnings.append(
                "Structural TP2 has already been reached"
            )

        if chase_distance:

            warnings.append(
                "Price has moved too far beyond ideal entry"
            )

        if (
            moved_beyond
            and not reward_available
        ):

            warnings.append(
                "Insufficient structural reward remains"
            )

        if not trigger_fresh:

            warnings.append(
                "Execution trigger is not fresh"
            )

        # -----------------------------------------------------
        # MISSED
        # -----------------------------------------------------

        missed = (
            tp1_reached
            or tp2_reached
            or chase_distance
            or (
                moved_beyond
                and not reward_available
            )
        )

        if missed:

            return {
                "entry_status": "MISSED",

                "entry_quality": (
                    "DO_NOT_CHASE"
                ),

                "reason": (
                    "Original execution opportunity has passed"
                ),

                "instruction": (
                    "WAIT FOR NEW SETUP"
                ),

                "do_not_chase": True,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # PRICE APPROACHING ENTRY
        # -----------------------------------------------------

        if approaching:

            return {
                "entry_status": "WAIT",

                "entry_quality": (
                    "APPROACHING_ENTRY"
                ),

                "reason": (
                    "Price has not yet reached the preferred entry zone"
                ),

                "instruction": (
                    "WAIT FOR PRICE TO ENTER ZONE"
                ),

                "do_not_chase": False,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # NO TRADE
        # -----------------------------------------------------

        if brain_state == "NO TRADE":

            return {
                "entry_status": "WAIT",

                "entry_quality": (
                    "NO_SETUP"
                ),

                "reason": (
                    "AI Brain has not approved a trade setup"
                ),

                "instruction": "WAIT",

                "do_not_chase": False,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # READY
        # -----------------------------------------------------

        if brain_ready_state:

            return {
                "entry_status": "WAIT",

                "entry_quality": (
                    "SETUP_DEVELOPING"
                ),

                "reason": (
                    "Price is correctly positioned but execution confirmation is incomplete"
                ),

                "instruction": (
                    "WAIT FOR FRESH M1 CONFIRMATION"
                ),

                "do_not_chase": False,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # EXECUTABLE
        # -----------------------------------------------------

        valid = (
            brain_trade_state
            and trigger_fresh
            and near_zone
            and not tp1_reached
            and reward_available
            and confidence >= 60
        )

        if valid:

            return {
                "entry_status": "VALID",

                "entry_quality": (
                    "EXECUTABLE"
                ),

                "reason": (
                    "Fresh confirmed setup inside execution area with structural reward available"
                ),

                "instruction": (
                    f"{direction} ENTRY VALID"
                ),

                "do_not_chase": False,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # FRESH TRIGGER MISSING
        # -----------------------------------------------------

        if (
            in_zone
            and not trigger_fresh
        ):

            return {
                "entry_status": "WAIT",

                "entry_quality": (
                    "FRESH_TRIGGER_REQUIRED"
                ),

                "reason": (
                    "Price is in the entry area but the previous execution trigger is stale"
                ),

                "instruction": (
                    "WAIT FOR FRESH M1 TRIGGER"
                ),

                "do_not_chase": False,

                "checks": checks,

                "warnings": warnings,
            }

        # -----------------------------------------------------
        # DEFAULT WAIT
        # -----------------------------------------------------

        return {
            "entry_status": "WAIT",

            "entry_quality": (
                "CONFIRMATION_REQUIRED"
            ),

            "reason": (
                "Setup is not yet executable"
            ),

            "instruction": (
                "WAIT FOR CONFIRMATION"
            ),

            "do_not_chase": False,

            "checks": checks,

            "warnings": warnings,
        }