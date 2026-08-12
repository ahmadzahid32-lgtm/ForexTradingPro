from __future__ import annotations

from typing import Any


class ConfluenceBrain:
    """
    Forex Trading Pro v11.0.8
    Gate-Based Multi-Timeframe Confluence Brain

    Final states:
        NO TRADE
        BUY READY
        BUY NOW
        SELL READY
        SELL NOW

    Architecture:
        1. Direction Gate       20
        2. Location Gate        20
        3. Institutional Gate   20
        4. Liquidity Gate       15
        5. Participation Gate   15
        6. Execution Gate       10

    Maximum confidence = 100

    Important:
    BUY NOW / SELL NOW cannot be produced simply because
    many indicators agree. The execution gate must pass.
    """

    VERSION = "11.0.8"

    def analyze(
        self,
        structure: dict[str, Any],
        liquidity: dict[str, Any],
        institutional: dict[str, Any],
        volume: dict[str, Any],
    ) -> dict[str, Any]:

        buy = self._evaluate_direction(
            direction="BUY",
            structure=structure,
            liquidity=liquidity,
            institutional=institutional,
            volume=volume,
        )

        sell = self._evaluate_direction(
            direction="SELL",
            structure=structure,
            liquidity=liquidity,
            institutional=institutional,
            volume=volume,
        )

        decision = self._final_decision(
            buy=buy,
            sell=sell,
        )

        return {
            "version": self.VERSION,
            **decision,
            "buy_setup": buy,
            "sell_setup": sell,
        }

    # =========================================================
    # COMPLETE DIRECTION EVALUATION
    # =========================================================

    def _evaluate_direction(
        self,
        direction: str,
        structure: dict[str, Any],
        liquidity: dict[str, Any],
        institutional: dict[str, Any],
        volume: dict[str, Any],
    ) -> dict[str, Any]:

        reasons: list[str] = []
        missing: list[str] = []
        warnings: list[str] = []

        direction_gate = self._direction_gate(
            direction,
            structure,
        )

        location_gate = self._location_gate(
            direction,
            institutional,
        )

        institutional_gate = self._institutional_gate(
            direction,
            institutional,
        )

        liquidity_gate = self._liquidity_gate(
            direction,
            liquidity,
        )

        participation_gate = self._participation_gate(
            direction,
            volume,
        )

        execution_gate = self._execution_gate(
            direction,
            structure,
            liquidity,
            volume,
        )

        gates = {
            "direction": direction_gate,
            "location": location_gate,
            "institutional": institutional_gate,
            "liquidity": liquidity_gate,
            "participation": participation_gate,
            "execution": execution_gate,
        }

        total_score = sum(
            gate["score"]
            for gate in gates.values()
        )

        total_score = max(
            0,
            min(
                100,
                round(total_score),
            ),
        )

        for gate in gates.values():
            reasons.extend(
                gate.get(
                    "reasons",
                    [],
                )
            )

            missing.extend(
                gate.get(
                    "missing",
                    [],
                )
            )

            warnings.extend(
                gate.get(
                    "warnings",
                    [],
                )
            )

        direction_pass = (
            direction_gate["passed"]
        )

        location_pass = (
            location_gate["passed"]
        )

        institutional_pass = (
            institutional_gate["passed"]
        )

        participation_pass = (
            participation_gate["passed"]
        )

        execution_pass = (
            execution_gate["passed"]
        )

        setup_ready = (
            direction_pass
            and (
                location_pass
                or institutional_pass
            )
            and total_score >= 55
        )

        now_ready = (
            setup_ready
            and participation_pass
            and execution_pass
            and total_score >= 72
        )

        if now_ready:
            status = "NOW"

        elif setup_ready:
            status = "READY"

        else:
            status = "NO_TRADE"

        return {
            "direction": direction,
            "status": status,
            "confidence": total_score,
            "setup_ready": setup_ready,
            "now_ready": now_ready,
            "gates": gates,
            "reasons": self._unique(
                reasons
            ),
            "missing": self._unique(
                missing
            ),
            "warnings": self._unique(
                warnings
            ),
        }

    # =========================================================
    # 1. DIRECTION GATE — 20 POINTS
    # =========================================================

    def _direction_gate(
        self,
        direction: str,
        structure: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

        target = (
            "BULLISH"
            if direction == "BUY"
            else "BEARISH"
        )

        opposite = (
            "BEARISH"
            if direction == "BUY"
            else "BULLISH"
        )

        weights = {
            "H4": 3,
            "H1": 6,
            "M30": 5,
            "M15": 6,
        }

        aligned_weight = 0
        opposing_weight = 0

        for timeframe, weight in weights.items():

            data = structure.get(
                timeframe,
                {},
            )

            trend = data.get(
                "trend",
                "MIXED",
            )

            if trend == target:

                score += weight
                aligned_weight += weight

                reasons.append(
                    f"{timeframe} structure {target.lower()}"
                )

            elif trend == opposite:

                opposing_weight += weight

                warnings.append(
                    f"{timeframe} structure opposes {direction}"
                )

        if aligned_weight < 11:
            missing.append(
                "Insufficient H1/M30/M15 directional alignment"
            )

        passed = (
            aligned_weight >= 11
            and aligned_weight > opposing_weight
        )

        return {
            "score": round(score, 2),
            "max_score": 20,
            "passed": passed,
            "aligned_weight": aligned_weight,
            "opposing_weight": opposing_weight,
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # 2. LOCATION GATE — 20 POINTS
    # =========================================================

    def _location_gate(
        self,
        direction: str,
        institutional: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

        preferred = (
            "DISCOUNT"
            if direction == "BUY"
            else "PREMIUM"
        )

        opposite = (
            "PREMIUM"
            if direction == "BUY"
            else "DISCOUNT"
        )

        weights = {
            "M5": 9,
            "M15": 7,
            "M30": 4,
        }

        preferred_count = 0

        for timeframe, weight in weights.items():

            data = institutional.get(
                timeframe,
                {},
            )

            location = data.get(
                "price_location",
                {},
            )

            zone = location.get(
                "zone"
            )

            if zone == preferred:

                score += weight
                preferred_count += 1

                reasons.append(
                    f"{timeframe} price in {preferred.lower()}"
                )

            elif zone == opposite:

                warnings.append(
                    f"{timeframe} price in {opposite.lower()}"
                )

        if preferred_count == 0:

            missing.append(
                f"No setup timeframe in {preferred.lower()}"
            )

        passed = score >= 9

        return {
            "score": round(score, 2),
            "max_score": 20,
            "passed": passed,
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # 3. INSTITUTIONAL GATE — 20 POINTS
    # =========================================================

    def _institutional_gate(
        self,
        direction: str,
        institutional: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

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

        for timeframe, fvg_points, ob_points in [
            ("M5", 6, 6),
            ("M15", 4, 4),
        ]:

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

                score += fvg_points

                reasons.append(
                    f"{timeframe} active {wanted_fvg.lower()}"
                )

            if (
                ob
                and ob.get("active")
                and ob.get("type")
                == wanted_ob
            ):

                score += ob_points

                reasons.append(
                    f"{timeframe} active {wanted_ob.lower()}"
                )

        score = min(
            score,
            20,
        )

        passed = score >= 8

        if not passed:

            missing.append(
                "Institutional FVG/Order Block confluence"
            )

        return {
            "score": round(score, 2),
            "max_score": 20,
            "passed": passed,
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # 4. LIQUIDITY GATE — 15 POINTS
    # =========================================================

    def _liquidity_gate(
        self,
        direction: str,
        liquidity: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

        wanted_sweep = (
            "SELL_SIDE_SWEEP"
            if direction == "BUY"
            else "BUY_SIDE_SWEEP"
        )

        opposite_sweep = (
            "BUY_SIDE_SWEEP"
            if direction == "BUY"
            else "SELL_SIDE_SWEEP"
        )

        weights = {
            "M1": 6,
            "M5": 6,
            "M15": 3,
        }

        for timeframe, weight in weights.items():

            data = liquidity.get(
                timeframe,
                {},
            )

            sweep = data.get(
                "sweep",
                {},
            )

            sweep_type = sweep.get(
                "type"
            )

            if sweep_type == wanted_sweep:

                score += weight

                reasons.append(
                    f"{timeframe} {wanted_sweep.lower()}"
                )

            elif sweep_type == opposite_sweep:

                warnings.append(
                    f"{timeframe} opposing liquidity sweep"
                )

        passed = score >= 6

        if not passed:

            missing.append(
                "Fresh supporting liquidity sweep"
            )

        return {
            "score": round(score, 2),
            "max_score": 15,
            "passed": passed,
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # 5. PARTICIPATION GATE — 15 POINTS
    # =========================================================

    def _participation_gate(
        self,
        direction: str,
        volume: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

        bullish = (
            direction == "BUY"
        )

        m1 = volume.get(
            "M1",
            {},
        )

        m5 = volume.get(
            "M5",
            {},
        )

        m15 = volume.get(
            "M15",
            {},
        )

        m1_volume = m1.get(
            "volume",
            {},
        )

        m5_volume = m5.get(
            "volume",
            {},
        )

        m15_volume = m15.get(
            "volume",
            {},
        )

        m1_rvol = float(
            m1_volume.get(
                "rvol",
                0,
            )
        )

        m5_rvol = float(
            m5_volume.get(
                "rvol",
                0,
            )
        )

        m15_rvol = float(
            m15_volume.get(
                "rvol",
                0,
            )
        )

        if m5_rvol >= 1.20:

            score += 6

            reasons.append(
                "M5 volume above average"
            )

        elif m5_rvol >= 0.80:

            score += 4

            reasons.append(
                "M5 participation acceptable"
            )

        elif m5_rvol >= 0.50:

            score += 2

            warnings.append(
                "M5 participation below preferred level"
            )

        else:

            warnings.append(
                "M5 volume participation weak"
            )

        if m1_rvol >= 1.00:

            score += 3

            reasons.append(
                "M1 volume participation confirmed"
            )

        elif m1_rvol >= 0.70:

            score += 2

        if m15_rvol >= 0.80:

            score += 2

            reasons.append(
                "M15 participation supportive"
            )

        m5_buyer = float(
            m5_volume.get(
                "buyer_pressure_pct",
                50,
            )
        )

        m5_seller = float(
            m5_volume.get(
                "seller_pressure_pct",
                50,
            )
        )

        if bullish:

            if m5_buyer >= 58:

                score += 4

                reasons.append(
                    "M5 buyer pressure dominant"
                )

            elif m5_buyer >= 53:

                score += 2

        else:

            if m5_seller >= 58:

                score += 4

                reasons.append(
                    "M5 seller pressure dominant"
                )

            elif m5_seller >= 53:

                score += 2

        score = min(
            score,
            15,
        )

        # NOW requires real M5 participation.
        passed = (
            m5_rvol >= 0.80
            and score >= 7
        )

        if m5_rvol < 0.80:

            missing.append(
                "M5 volume participation"
            )

        if not passed:

            missing.append(
                "Execution participation confirmation"
            )

        return {
            "score": round(score, 2),
            "max_score": 15,
            "passed": passed,
            "m1_rvol": round(
                m1_rvol,
                2,
            ),
            "m5_rvol": round(
                m5_rvol,
                2,
            ),
            "m15_rvol": round(
                m15_rvol,
                2,
            ),
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # 6. EXECUTION GATE — 10 POINTS
    # =========================================================

    def _execution_gate(
        self,
        direction: str,
        structure: dict[str, Any],
        liquidity: dict[str, Any],
        volume: dict[str, Any],
    ) -> dict[str, Any]:

        score = 0.0
        reasons = []
        missing = []
        warnings = []

        m1_structure = structure.get(
            "M1",
            {},
        )

        m1_bos = m1_structure.get(
            "bos_choch",
            {},
        )

        m1_volume = volume.get(
            "M1",
            {},
        )

        m1_momentum = m1_volume.get(
            "momentum",
            {},
        )

        m1_volume_data = m1_volume.get(
            "volume",
            {},
        )

        candle_direction = (
            m1_momentum.get(
                "candle_direction"
            )
        )

        body_ratio = float(
            m1_momentum.get(
                "body_ratio",
                0,
            )
        )

        displacement = float(
            m1_momentum.get(
                "displacement_atr",
                0,
            )
        )

        rvol = float(
            m1_volume_data.get(
                "rvol",
                0,
            )
        )

        if direction == "BUY":

            structure_trigger = bool(
                m1_bos.get(
                    "bullish_bos"
                )
                or m1_bos.get(
                    "bullish_choch"
                )
            )

            correct_candle = (
                candle_direction
                == "BULLISH"
            )

        else:

            structure_trigger = bool(
                m1_bos.get(
                    "bearish_bos"
                )
                or m1_bos.get(
                    "bearish_choch"
                )
            )

            correct_candle = (
                candle_direction
                == "BEARISH"
            )

        if structure_trigger:

            score += 4

            reasons.append(
                f"Fresh M1 {direction.lower()} structure trigger"
            )

        else:

            missing.append(
                f"Fresh M1 {direction.lower()} BOS/CHOCH"
            )

        if (
            correct_candle
            and body_ratio >= 0.45
        ):

            score += 2

            reasons.append(
                "M1 directional confirmation candle"
            )

        else:

            missing.append(
                "M1 directional confirmation candle"
            )

        if displacement >= 0.55:

            score += 2

            reasons.append(
                "M1 displacement confirmed"
            )

        else:

            missing.append(
                "M1 displacement"
            )

        if rvol >= 0.90:

            score += 2

            reasons.append(
                "M1 execution volume confirmed"
            )

        else:

            missing.append(
                "M1 execution volume"
            )

        passed = (
            structure_trigger
            and correct_candle
            and body_ratio >= 0.45
            and displacement >= 0.55
            and rvol >= 0.90
        )

        return {
            "score": round(score, 2),
            "max_score": 10,
            "passed": passed,
            "structure_trigger": (
                structure_trigger
            ),
            "candle_confirmed": (
                correct_candle
                and body_ratio >= 0.45
            ),
            "displacement_confirmed": (
                displacement >= 0.55
            ),
            "volume_confirmed": (
                rvol >= 0.90
            ),
            "body_ratio": round(
                body_ratio,
                2,
            ),
            "displacement_atr": round(
                displacement,
                2,
            ),
            "rvol": round(
                rvol,
                2,
            ),
            "reasons": reasons,
            "missing": missing,
            "warnings": warnings,
        }

    # =========================================================
    # FINAL DECISION
    # =========================================================

    def _final_decision(
        self,
        buy: dict[str, Any],
        sell: dict[str, Any],
    ) -> dict[str, Any]:

        buy_confidence = int(
            buy["confidence"]
        )

        sell_confidence = int(
            sell["confidence"]
        )

        difference = abs(
            buy_confidence
            - sell_confidence
        )

        # -----------------------------------------------------
        # Strong conflicting market
        # -----------------------------------------------------

        if (
            buy["setup_ready"]
            and sell["setup_ready"]
            and difference < 12
        ):

            return {
                "state": "NO TRADE",
                "confidence": max(
                    buy_confidence,
                    sell_confidence,
                ),
                "direction": "MIXED",
                "entry_quality": "POOR",
                "reason": (
                    "Conflicting buy and sell confluence"
                ),
                "reasons": [
                    "Directional edge is not sufficiently clear"
                ],
                "missing": [
                    "Clear directional separation"
                ],
                "warnings": (
                    self._unique(
                        buy["warnings"]
                        + sell["warnings"]
                    )
                ),
                "execution_trigger": {
                    "bullish": False,
                    "bearish": False,
                },
            }

        # -----------------------------------------------------
        # BUY
        # -----------------------------------------------------

        if (
            buy_confidence
            > sell_confidence
        ):

            if buy["now_ready"]:

                state = "BUY NOW"
                quality = "HIGH"

            elif buy["setup_ready"]:

                state = "BUY READY"

                if buy_confidence >= 70:
                    quality = "GOOD"
                else:
                    quality = "DEVELOPING"

            else:

                state = "NO TRADE"
                quality = "POOR"

            return {
                "state": state,
                "confidence": (
                    buy_confidence
                ),
                "direction": "BUY",
                "entry_quality": quality,
                "reason": (
                    "Buy setup has stronger confluence"
                    if state != "NO TRADE"
                    else
                    "Buy bias exists but mandatory setup gates are incomplete"
                ),
                "reasons": (
                    buy["reasons"]
                ),
                "missing": (
                    buy["missing"]
                ),
                "warnings": (
                    buy["warnings"]
                ),
                "execution_trigger": {
                    "bullish": (
                        buy[
                            "gates"
                        ][
                            "execution"
                        ][
                            "passed"
                        ]
                    ),
                    "bearish": False,
                },
            }

        # -----------------------------------------------------
        # SELL
        # -----------------------------------------------------

        if (
            sell_confidence
            > buy_confidence
        ):

            if sell["now_ready"]:

                state = "SELL NOW"
                quality = "HIGH"

            elif sell["setup_ready"]:

                state = "SELL READY"

                if sell_confidence >= 70:
                    quality = "GOOD"
                else:
                    quality = "DEVELOPING"

            else:

                state = "NO TRADE"
                quality = "POOR"

            return {
                "state": state,
                "confidence": (
                    sell_confidence
                ),
                "direction": "SELL",
                "entry_quality": quality,
                "reason": (
                    "Sell setup has stronger confluence"
                    if state != "NO TRADE"
                    else
                    "Sell bias exists but mandatory setup gates are incomplete"
                ),
                "reasons": (
                    sell["reasons"]
                ),
                "missing": (
                    sell["missing"]
                ),
                "warnings": (
                    sell["warnings"]
                ),
                "execution_trigger": {
                    "bullish": False,
                    "bearish": (
                        sell[
                            "gates"
                        ][
                            "execution"
                        ][
                            "passed"
                        ]
                    ),
                },
            }

        return {
            "state": "NO TRADE",
            "confidence": max(
                buy_confidence,
                sell_confidence,
            ),
            "direction": "MIXED",
            "entry_quality": "POOR",
            "reason": (
                "Buy and sell confidence equal"
            ),
            "reasons": [],
            "missing": [
                "Clear directional edge"
            ],
            "warnings": [],
            "execution_trigger": {
                "bullish": False,
                "bearish": False,
            },
        }

    # =========================================================
    # UTILITIES
    # =========================================================

    @staticmethod
    def _unique(
        items: list[str],
    ) -> list[str]:

        result = []

        for item in items:

            if item not in result:
                result.append(item)

        return result