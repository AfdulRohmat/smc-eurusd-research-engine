"""Liquidity sweep detection around previously confirmed swing levels."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = (
    "high",
    "low",
    "close",
    "is_swing_high",
    "is_swing_low",
)


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_parameters(
    sweep_threshold_pips: float,
    pip_size: float,
    max_reference_swings: int,
) -> None:
    """Ensure detector parameters are valid."""
    if sweep_threshold_pips < 0:
        raise ValueError("sweep_threshold_pips must be non-negative")
    if pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")
    if max_reference_swings < 1:
        raise ValueError("max_reference_swings must be at least 1")


def detect_liquidity_sweeps(
    data: pd.DataFrame,
    sweep_threshold_pips: float = 1.0,
    pip_size: float = 0.0001,
    max_reference_swings: int = 5,
) -> pd.DataFrame:
    """Detect bullish and bearish liquidity sweeps on prior swing levels.

    A bearish sweep happens when the current candle's high trades above a prior
    swing high by at least the threshold and closes back below that swing high.
    A bullish sweep happens when the current candle's low trades below a prior
    swing low by at least the threshold and closes back above that swing low.
    """
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_parameters(
        sweep_threshold_pips=sweep_threshold_pips,
        pip_size=pip_size,
        max_reference_swings=max_reference_swings,
    )

    threshold = sweep_threshold_pips * pip_size
    result = data.copy()

    bearish_sweep = pd.Series(False, index=result.index, dtype="bool")
    bullish_sweep = pd.Series(False, index=result.index, dtype="bool")
    swept_swing_high = pd.Series(pd.NA, index=result.index, dtype="Float64")
    swept_swing_low = pd.Series(pd.NA, index=result.index, dtype="Float64")

    prior_swing_highs: list[float] = []
    prior_swing_lows: list[float] = []

    for position in range(len(result)):
        high = float(result["high"].iloc[position])
        low = float(result["low"].iloc[position])
        close = float(result["close"].iloc[position])

        candidate_highs = prior_swing_highs[-max_reference_swings:]
        candidate_lows = prior_swing_lows[-max_reference_swings:]

        for level in reversed(candidate_highs):
            if high >= level + threshold and close < level:
                bearish_sweep.iloc[position] = True
                swept_swing_high.iloc[position] = level
                break

        for level in reversed(candidate_lows):
            if low <= level - threshold and close > level:
                bullish_sweep.iloc[position] = True
                swept_swing_low.iloc[position] = level
                break

        if bool(result["is_swing_high"].iloc[position]):
            prior_swing_highs.append(float(result["high"].iloc[position]))

        if bool(result["is_swing_low"].iloc[position]):
            prior_swing_lows.append(float(result["low"].iloc[position]))

    result["bearish_sweep"] = bearish_sweep
    result["bullish_sweep"] = bullish_sweep
    result["swept_swing_high"] = swept_swing_high
    result["swept_swing_low"] = swept_swing_low
    return result
