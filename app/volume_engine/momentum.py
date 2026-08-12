from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


class VolumeMomentumEngine:
    """
    Forex Trading Pro v11.0.5

    Detects:
    - Relative volume
    - Volume spikes
    - Rising/falling participation
    - Buyer/seller pressure proxy
    - Low-volume pullbacks
    - EMA 9 / 20 / 50 alignment
    - EMA slope
    - RSI
    - Candle-body strength
    - Directional streak
    - ATR-normalized displacement
    - Momentum state and score

    Important:
    This engine does NOT generate BUY NOW / SELL NOW.
    It only measures participation and momentum quality.
    """

    def __init__(
        self,
        volume_lookback: int = 20,
        atr_period: int = 14,
        rsi_period: int = 14,
    ) -> None:
        self.volume_lookback = volume_lookback
        self.atr_period = atr_period
        self.rsi_period = rsi_period

    def analyze(
        self,
        df: pd.DataFrame,
    ) -> dict[str, Any]:

        if df is None or df.empty or len(df) < 60:
            return {
                "status": "insufficient_data",
            }

        data = df.reset_index(drop=True).copy()

        self._add_indicators(data)

        latest = data.iloc[-1]
        previous = data.iloc[-2]

        volume = self._volume_analysis(data)
        momentum = self._momentum_analysis(
            data=data,
            latest=latest,
            previous=previous,
        )

        score = self._build_score(
            volume=volume,
            momentum=momentum,
        )

        state = self._classify_state(
            score=score,
            momentum=momentum,
        )

        return {
            "status": "ok",
            "current_price": float(latest["close"]),
            "volume": volume,
            "momentum": momentum,
            "score": score,
            "state": state,
        }

    # ============================================================
    # INDICATORS
    # ============================================================

    def _add_indicators(
        self,
        df: pd.DataFrame,
    ) -> None:

        close = df["close"].astype(float)
        high = df["high"].astype(float)
        low = df["low"].astype(float)

        df["ema9"] = close.ewm(
            span=9,
            adjust=False,
        ).mean()

        df["ema20"] = close.ewm(
            span=20,
            adjust=False,
        ).mean()

        df["ema50"] = close.ewm(
            span=50,
            adjust=False,
        ).mean()

        prev_close = close.shift(1)

        tr = pd.concat(
            [
                high - low,
                (high - prev_close).abs(),
                (low - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)

        df["atr"] = tr.rolling(
            self.atr_period
        ).mean()

        delta = close.diff()

        gain = delta.clip(lower=0.0)
        loss = -delta.clip(upper=0.0)

        avg_gain = gain.ewm(
            alpha=1 / self.rsi_period,
            adjust=False,
        ).mean()

        avg_loss = loss.ewm(
            alpha=1 / self.rsi_period,
            adjust=False,
        ).mean()

        rs = avg_gain / avg_loss.replace(
            0,
            np.nan,
        )

        df["rsi"] = 100 - (
            100 / (1 + rs)
        )

    # ============================================================
    # VOLUME
    # ============================================================

    def _volume_analysis(
        self,
        df: pd.DataFrame,
    ) -> dict[str, Any]:

        recent = df.tail(
            max(
                self.volume_lookback + 5,
                25,
            )
        )

        volumes = recent[
            "tick_volume"
        ].astype(float)

        latest_volume = float(
            volumes.iloc[-1]
        )

        baseline = volumes.iloc[
            -self.volume_lookback - 1:-1
        ]

        if baseline.empty:
            avg_volume = float(
                volumes.mean()
            )
        else:
            avg_volume = float(
                baseline.mean()
            )

        avg_volume = max(
            avg_volume,
            1.0,
        )

        rvol = (
            latest_volume
            / avg_volume
        )

        recent_5 = volumes.tail(5)

        older_5 = volumes.iloc[
            -10:-5
        ]

        if older_5.empty:
            participation_change = 0.0
        else:
            old_avg = max(
                float(older_5.mean()),
                1.0,
            )

            participation_change = (
                (
                    float(recent_5.mean())
                    - old_avg
                )
                / old_avg
            ) * 100.0

        # ----------------------------------------
        # Buyer / seller pressure proxy
        # ----------------------------------------

        pressure_window = df.tail(12)

        bullish_volume = 0.0
        bearish_volume = 0.0

        for row in pressure_window.itertuples():

            volume = float(
                row.tick_volume
            )

            candle_range = max(
                float(row.high)
                - float(row.low),
                1e-9,
            )

            body = abs(
                float(row.close)
                - float(row.open)
            )

            body_weight = max(
                body / candle_range,
                0.15,
            )

            weighted_volume = (
                volume
                * body_weight
            )

            if row.close > row.open:
                bullish_volume += (
                    weighted_volume
                )

            elif row.close < row.open:
                bearish_volume += (
                    weighted_volume
                )

            else:
                bullish_volume += (
                    weighted_volume / 2
                )
                bearish_volume += (
                    weighted_volume / 2
                )

        total_pressure = max(
            bullish_volume
            + bearish_volume,
            1e-9,
        )

        buyer_pct = (
            bullish_volume
            / total_pressure
        ) * 100.0

        seller_pct = (
            bearish_volume
            / total_pressure
        ) * 100.0

        if rvol >= 1.8:
            volume_state = "SPIKE"

        elif rvol >= 1.2:
            volume_state = "ABOVE_AVERAGE"

        elif rvol <= 0.65:
            volume_state = "LOW"

        else:
            volume_state = "NORMAL"

        return {
            "latest": latest_volume,
            "average": avg_volume,
            "rvol": rvol,
            "state": volume_state,
            "participation_change_pct": (
                participation_change
            ),
            "buyer_pressure_pct": buyer_pct,
            "seller_pressure_pct": seller_pct,
        }

    # ============================================================
    # MOMENTUM
    # ============================================================

    def _momentum_analysis(
        self,
        data: pd.DataFrame,
        latest: pd.Series,
        previous: pd.Series,
    ) -> dict[str, Any]:

        close = float(
            latest["close"]
        )

        open_price = float(
            latest["open"]
        )

        high = float(
            latest["high"]
        )

        low = float(
            latest["low"]
        )

        ema9 = float(
            latest["ema9"]
        )

        ema20 = float(
            latest["ema20"]
        )

        ema50 = float(
            latest["ema50"]
        )

        previous_ema20 = float(
            previous["ema20"]
        )

        atr = float(
            latest["atr"]
        )

        if not np.isfinite(atr) or atr <= 0:
            atr = max(
                high - low,
                1e-9,
            )

        rsi = float(
            latest["rsi"]
        )

        if not np.isfinite(rsi):
            rsi = 50.0

        # ----------------------------------------
        # EMA alignment
        # ----------------------------------------

        if (
            close > ema9
            and ema9 > ema20
            and ema20 > ema50
        ):
            ema_alignment = (
                "STRONG_BULLISH"
            )

        elif (
            close < ema9
            and ema9 < ema20
            and ema20 < ema50
        ):
            ema_alignment = (
                "STRONG_BEARISH"
            )

        elif (
            close > ema20
            and ema20 > ema50
        ):
            ema_alignment = "BULLISH"

        elif (
            close < ema20
            and ema20 < ema50
        ):
            ema_alignment = "BEARISH"

        else:
            ema_alignment = "MIXED"

        ema20_slope = (
            ema20
            - previous_ema20
        )

        # ----------------------------------------
        # Latest candle body
        # ----------------------------------------

        candle_range = max(
            high - low,
            1e-9,
        )

        body = abs(
            close - open_price
        )

        body_ratio = (
            body
            / candle_range
        )

        if close > open_price:
            candle_direction = "BULLISH"

        elif close < open_price:
            candle_direction = "BEARISH"

        else:
            candle_direction = "NEUTRAL"

        displacement_atr = (
            body
            / atr
        )

        # ----------------------------------------
        # Directional streak
        # ----------------------------------------

        streak_direction = None
        streak_count = 0

        for i in range(
            len(data) - 1,
            max(
                len(data) - 8,
                -1,
            ),
            -1,
        ):

            row = data.iloc[i]

            if row["close"] > row["open"]:
                direction = "BULLISH"

            elif row["close"] < row["open"]:
                direction = "BEARISH"

            else:
                direction = "NEUTRAL"

            if streak_direction is None:
                streak_direction = direction
                streak_count = 1

            elif direction == streak_direction:
                streak_count += 1

            else:
                break

        # ----------------------------------------
        # Low-volume pullback proxy
        # ----------------------------------------

        recent = data.tail(6)

        recent_direction = (
            "BULLISH"
            if (
                float(recent.iloc[-1]["close"])
                >
                float(recent.iloc[0]["close"])
            )
            else "BEARISH"
        )

        pullback = False

        if ema_alignment in [
            "STRONG_BULLISH",
            "BULLISH",
        ]:

            pullback = (
                candle_direction
                == "BEARISH"
            )

        elif ema_alignment in [
            "STRONG_BEARISH",
            "BEARISH",
        ]:

            pullback = (
                candle_direction
                == "BULLISH"
            )

        return {
            "ema9": ema9,
            "ema20": ema20,
            "ema50": ema50,
            "ema_alignment": ema_alignment,
            "ema20_slope": ema20_slope,
            "rsi": rsi,
            "candle_direction": (
                candle_direction
            ),
            "body_ratio": body_ratio,
            "displacement_atr": (
                displacement_atr
            ),
            "streak_direction": (
                streak_direction
            ),
            "streak_count": (
                streak_count
            ),
            "recent_direction": (
                recent_direction
            ),
            "pullback_candle": pullback,
        }

    # ============================================================
    # SCORE
    # ============================================================

    def _build_score(
        self,
        volume: dict[str, Any],
        momentum: dict[str, Any],
    ) -> dict[str, Any]:

        bullish = 0.0
        bearish = 0.0

        alignment = momentum[
            "ema_alignment"
        ]

        if alignment == "STRONG_BULLISH":
            bullish += 25

        elif alignment == "BULLISH":
            bullish += 18

        elif alignment == "STRONG_BEARISH":
            bearish += 25

        elif alignment == "BEARISH":
            bearish += 18

        rsi = float(
            momentum["rsi"]
        )

        if rsi >= 60:
            bullish += min(
                15,
                (rsi - 50) * 0.75,
            )

        elif rsi <= 40:
            bearish += min(
                15,
                (50 - rsi) * 0.75,
            )

        candle_direction = momentum[
            "candle_direction"
        ]

        body_ratio = float(
            momentum["body_ratio"]
        )

        displacement = float(
            momentum[
                "displacement_atr"
            ]
        )

        candle_points = min(
            20,
            body_ratio * 12
            + displacement * 8,
        )

        if candle_direction == "BULLISH":
            bullish += candle_points

        elif candle_direction == "BEARISH":
            bearish += candle_points

        if momentum["ema20_slope"] > 0:
            bullish += 8

        elif momentum["ema20_slope"] < 0:
            bearish += 8

        buyer_pressure = float(
            volume[
                "buyer_pressure_pct"
            ]
        )

        seller_pressure = float(
            volume[
                "seller_pressure_pct"
            ]
        )

        bullish += max(
            0.0,
            (buyer_pressure - 50)
            * 0.35,
        )

        bearish += max(
            0.0,
            (seller_pressure - 50)
            * 0.35,
        )

        rvol = float(
            volume["rvol"]
        )

        volume_bonus = min(
            15,
            max(
                0.0,
                (rvol - 1.0) * 12,
            ),
        )

        if candle_direction == "BULLISH":
            bullish += volume_bonus

        elif candle_direction == "BEARISH":
            bearish += volume_bonus

        bullish = max(
            0.0,
            min(
                100.0,
                bullish,
            ),
        )

        bearish = max(
            0.0,
            min(
                100.0,
                bearish,
            ),
        )

        return {
            "bullish": round(
                bullish,
                2,
            ),
            "bearish": round(
                bearish,
                2,
            ),
            "dominant": (
                "BULLISH"
                if bullish > bearish
                else (
                    "BEARISH"
                    if bearish > bullish
                    else "NEUTRAL"
                )
            ),
        }

    # ============================================================
    # STATE
    # ============================================================

    def _classify_state(
        self,
        score: dict[str, Any],
        momentum: dict[str, Any],
    ) -> str:

        bullish = float(
            score["bullish"]
        )

        bearish = float(
            score["bearish"]
        )

        difference = abs(
            bullish - bearish
        )

        if difference < 8:
            return "NEUTRAL"

        if bullish > bearish:

            if (
                bullish >= 70
                and momentum[
                    "displacement_atr"
                ] >= 0.55
            ):
                return (
                    "BULLISH_IMPULSE"
                )

            if bullish >= 50:
                return (
                    "BULLISH_MOMENTUM"
                )

            return "BULLISH_WEAK"

        if (
            bearish >= 70
            and momentum[
                "displacement_atr"
            ] >= 0.55
        ):
            return (
                "BEARISH_IMPULSE"
            )

        if bearish >= 50:
            return (
                "BEARISH_MOMENTUM"
            )

        return "BEARISH_WEAK"