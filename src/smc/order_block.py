"""Simplified order block detection utilities."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = (
    "open",
    "high",
    "low",
    "close",
    "bullish_bos",
    "bearish_bos",
)


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_parameters(min_displacement_pips: float, pip_size: float, max_bars_after_ob: int) -> None:
    """Validate detector parameters."""
    if min_displacement_pips < 0:
        raise ValueError("min_displacement_pips must be non-negative")
    if pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")
    if max_bars_after_ob < 1:
        raise ValueError("max_bars_after_ob must be at least 1")


def detect_order_blocks(
    data: pd.DataFrame,
    min_displacement_pips: float = 0.0,
    pip_size: float = 0.0001,
    max_bars_after_ob: int = 5,
) -> pd.DataFrame:
    """Detect simplified bullish and bearish order blocks.

    Bullish order block:
    - the last bearish candle before a bullish BOS
    - the confirming BOS candle must have a body size greater than or equal to
      `min_displacement_pips`
    - the OB candle must be within `max_bars_after_ob` candles before the BOS

    Bearish order block follows the symmetric rule.
    """
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_parameters(
        min_displacement_pips=min_displacement_pips,
        pip_size=pip_size,
        max_bars_after_ob=max_bars_after_ob,
    )

    threshold = min_displacement_pips * pip_size
    result = data.copy()

    bullish_ob = pd.Series(False, index=result.index, dtype="bool")
    bearish_ob = pd.Series(False, index=result.index, dtype="bool")
    ob_lower = pd.Series(pd.NA, index=result.index, dtype="Float64")
    ob_upper = pd.Series(pd.NA, index=result.index, dtype="Float64")
    ob_midpoint = pd.Series(pd.NA, index=result.index, dtype="Float64")
    ob_direction = pd.Series(pd.NA, index=result.index, dtype="object")
    ob_confirmed_by_index = pd.Series(pd.NA, index=result.index, dtype="Int64")

    for position in range(len(result)):
        open_price = float(result["open"].iloc[position])
        close_price = float(result["close"].iloc[position])
        body_size = abs(close_price - open_price)

        if bool(result["bullish_bos"].iloc[position]) and body_size >= threshold:
            start = max(0, position - max_bars_after_ob)
            for candidate in range(position - 1, start - 1, -1):
                candidate_open = float(result["open"].iloc[candidate])
                candidate_close = float(result["close"].iloc[candidate])
                is_bearish_candle = candidate_close < candidate_open
                if is_bearish_candle:
                    bullish_ob.iloc[candidate] = True
                    ob_lower.iloc[candidate] = float(result["low"].iloc[candidate])
                    ob_upper.iloc[candidate] = float(result["high"].iloc[candidate])
                    ob_midpoint.iloc[candidate] = (
                        float(result["low"].iloc[candidate]) + float(result["high"].iloc[candidate])
                    ) / 2
                    ob_direction.iloc[candidate] = "bullish"
                    ob_confirmed_by_index.iloc[candidate] = position
                    break

        if bool(result["bearish_bos"].iloc[position]) and body_size >= threshold:
            start = max(0, position - max_bars_after_ob)
            for candidate in range(position - 1, start - 1, -1):
                candidate_open = float(result["open"].iloc[candidate])
                candidate_close = float(result["close"].iloc[candidate])
                is_bullish_candle = candidate_close > candidate_open
                if is_bullish_candle:
                    bearish_ob.iloc[candidate] = True
                    ob_lower.iloc[candidate] = float(result["low"].iloc[candidate])
                    ob_upper.iloc[candidate] = float(result["high"].iloc[candidate])
                    ob_midpoint.iloc[candidate] = (
                        float(result["low"].iloc[candidate]) + float(result["high"].iloc[candidate])
                    ) / 2
                    ob_direction.iloc[candidate] = "bearish"
                    ob_confirmed_by_index.iloc[candidate] = position
                    break

    result["bullish_ob"] = bullish_ob
    result["bearish_ob"] = bearish_ob
    result["ob_lower"] = ob_lower
    result["ob_upper"] = ob_upper
    result["ob_midpoint"] = ob_midpoint
    result["ob_direction"] = ob_direction
    result["ob_confirmed_by_index"] = ob_confirmed_by_index
    return result
