"""Swing high and swing low detection utilities."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = ("high", "low")


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_lookback(lookback: int) -> None:
    """Ensure the detector uses a meaningful lookback."""
    if lookback < 1:
        raise ValueError("lookback must be at least 1")


def detect_swings(data: pd.DataFrame, lookback: int = 3) -> pd.DataFrame:
    """Return a copy of the input frame with swing labels.

    A swing high is a candle whose high is strictly greater than the highs of
    `lookback` candles to the left and right. A swing low follows the symmetric
    rule for lows.

    Parameters
    ----------
    data:
        OHLC-style dataframe containing at least `high` and `low`.
    lookback:
        Number of candles on each side used to confirm a swing.

    Returns
    -------
    pd.DataFrame
        Copy of the input dataframe with boolean columns `is_swing_high`
        and `is_swing_low`.
    """
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_lookback(lookback)

    result = data.copy()
    size = len(result)
    swing_highs = pd.Series(False, index=result.index, dtype="bool")
    swing_lows = pd.Series(False, index=result.index, dtype="bool")

    if size < (lookback * 2) + 1:
        result["is_swing_high"] = swing_highs
        result["is_swing_low"] = swing_lows
        return result

    highs = result["high"]
    lows = result["low"]

    for position in range(lookback, size - lookback):
        current_high = highs.iloc[position]
        left_highs = highs.iloc[position - lookback : position]
        right_highs = highs.iloc[position + 1 : position + lookback + 1]

        current_low = lows.iloc[position]
        left_lows = lows.iloc[position - lookback : position]
        right_lows = lows.iloc[position + 1 : position + lookback + 1]

        if current_high > left_highs.max() and current_high > right_highs.max():
            swing_highs.iloc[position] = True

        if current_low < left_lows.min() and current_low < right_lows.min():
            swing_lows.iloc[position] = True

    result["is_swing_high"] = swing_highs
    result["is_swing_low"] = swing_lows
    return result
