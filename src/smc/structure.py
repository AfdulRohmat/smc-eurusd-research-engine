"""Market structure detection based on confirmed swing levels."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = (
    "close",
    "high",
    "low",
    "is_swing_high",
    "is_swing_low",
)


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_thresholds(min_break_pips: float, pip_size: float) -> None:
    """Validate threshold parameters used by the detector."""
    if min_break_pips < 0:
        raise ValueError("min_break_pips must be non-negative")
    if pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")


def detect_structure(
    data: pd.DataFrame,
    min_break_pips: float = 0.0,
    pip_size: float = 0.0001,
) -> pd.DataFrame:
    """Detect BOS and CHoCH events from prior confirmed swing levels.

    Parameters
    ----------
    data:
        Dataframe containing OHLC data plus swing labels.
    min_break_pips:
        Minimum close distance beyond a swing level required to count as a BOS.
    pip_size:
        Instrument pip size used to translate `min_break_pips` into price units.

    Returns
    -------
    pd.DataFrame
        Copy of the input dataframe with additional columns describing the most
        recent reference swing levels, BOS, CHoCH, and active structure
        direction.
    """
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_thresholds(min_break_pips=min_break_pips, pip_size=pip_size)

    threshold = min_break_pips * pip_size
    result = data.copy()

    bullish_bos = pd.Series(False, index=result.index, dtype="bool")
    bearish_bos = pd.Series(False, index=result.index, dtype="bool")
    bullish_choch = pd.Series(False, index=result.index, dtype="bool")
    bearish_choch = pd.Series(False, index=result.index, dtype="bool")
    reference_swing_high = pd.Series(pd.NA, index=result.index, dtype="Float64")
    reference_swing_low = pd.Series(pd.NA, index=result.index, dtype="Float64")
    structure_direction = pd.Series(pd.NA, index=result.index, dtype="object")

    last_swing_high: float | None = None
    last_swing_low: float | None = None
    last_direction: str | None = None

    for position in range(len(result)):
        reference_swing_high.iloc[position] = last_swing_high
        reference_swing_low.iloc[position] = last_swing_low

        close = float(result["close"].iloc[position])

        bullish_break = (
            last_swing_high is not None and close > last_swing_high + threshold
        )
        bearish_break = (
            last_swing_low is not None and close < last_swing_low - threshold
        )

        if bullish_break:
            bullish_bos.iloc[position] = True
            if last_direction == "bearish":
                bullish_choch.iloc[position] = True
            last_direction = "bullish"

        elif bearish_break:
            bearish_bos.iloc[position] = True
            if last_direction == "bullish":
                bearish_choch.iloc[position] = True
            last_direction = "bearish"

        structure_direction.iloc[position] = last_direction

        if bool(result["is_swing_high"].iloc[position]):
            last_swing_high = float(result["high"].iloc[position])

        if bool(result["is_swing_low"].iloc[position]):
            last_swing_low = float(result["low"].iloc[position])

    result["reference_swing_high"] = reference_swing_high
    result["reference_swing_low"] = reference_swing_low
    result["bullish_bos"] = bullish_bos
    result["bearish_bos"] = bearish_bos
    result["bullish_choch"] = bullish_choch
    result["bearish_choch"] = bearish_choch
    result["structure_direction"] = structure_direction
    return result
