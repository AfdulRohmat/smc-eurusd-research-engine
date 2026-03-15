"""Fair value gap detection utilities."""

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


def _validate_thresholds(min_gap_pips: float, pip_size: float) -> None:
    """Validate FVG detector parameters."""
    if min_gap_pips < 0:
        raise ValueError("min_gap_pips must be non-negative")
    if pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")


def detect_fvg(
    data: pd.DataFrame,
    min_gap_pips: float = 0.0,
    pip_size: float = 0.0001,
) -> pd.DataFrame:
    """Detect bullish and bearish fair value gaps using the 3-candle rule.

    For candle index `i`, the detector uses:
    - candle1: `i - 2`
    - candle2: `i - 1`
    - candle3: `i`
    """
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_thresholds(min_gap_pips=min_gap_pips, pip_size=pip_size)

    threshold = min_gap_pips * pip_size
    result = data.copy()

    bullish_fvg = pd.Series(False, index=result.index, dtype="bool")
    bearish_fvg = pd.Series(False, index=result.index, dtype="bool")
    fvg_upper = pd.Series(pd.NA, index=result.index, dtype="Float64")
    fvg_lower = pd.Series(pd.NA, index=result.index, dtype="Float64")
    fvg_midpoint = pd.Series(pd.NA, index=result.index, dtype="Float64")
    fvg_direction = pd.Series(pd.NA, index=result.index, dtype="object")
    fvg_gap_size = pd.Series(pd.NA, index=result.index, dtype="Float64")

    for position in range(2, len(result)):
        candle1_high = float(result["high"].iloc[position - 2])
        candle1_low = float(result["low"].iloc[position - 2])
        candle3_high = float(result["high"].iloc[position])
        candle3_low = float(result["low"].iloc[position])

        bullish_gap = candle3_low - candle1_high
        bearish_gap = candle1_low - candle3_high

        if bullish_gap > threshold:
            bullish_fvg.iloc[position] = True
            fvg_lower.iloc[position] = candle1_high
            fvg_upper.iloc[position] = candle3_low
            fvg_midpoint.iloc[position] = (candle1_high + candle3_low) / 2
            fvg_direction.iloc[position] = "bullish"
            fvg_gap_size.iloc[position] = bullish_gap

        elif bearish_gap > threshold:
            bearish_fvg.iloc[position] = True
            fvg_lower.iloc[position] = candle3_high
            fvg_upper.iloc[position] = candle1_low
            fvg_midpoint.iloc[position] = (candle3_high + candle1_low) / 2
            fvg_direction.iloc[position] = "bearish"
            fvg_gap_size.iloc[position] = bearish_gap

    result["bullish_fvg"] = bullish_fvg
    result["bearish_fvg"] = bearish_fvg
    result["fvg_lower"] = fvg_lower
    result["fvg_upper"] = fvg_upper
    result["fvg_midpoint"] = fvg_midpoint
    result["fvg_direction"] = fvg_direction
    result["fvg_gap_size"] = fvg_gap_size
    return result


def mark_fvg_mitigation(data: pd.DataFrame) -> pd.DataFrame:
    """Mark whether each detected FVG has been mitigated by a later candle.

    A zone is considered mitigated once any later candle overlaps the gap
    bounds. For bullish and bearish gaps alike, overlap means:
    `current_low <= zone_upper` and `current_high >= zone_lower`.
    """
    required_columns = (
        "high",
        "low",
        "bullish_fvg",
        "bearish_fvg",
        "fvg_lower",
        "fvg_upper",
    )
    _validate_columns(data, required_columns)

    result = data.copy()
    is_mitigated = pd.Series(False, index=result.index, dtype="bool")
    mitigation_index = pd.Series(pd.NA, index=result.index, dtype="Int64")

    for position in range(len(result)):
        if not (
            bool(result["bullish_fvg"].iloc[position])
            or bool(result["bearish_fvg"].iloc[position])
        ):
            continue

        zone_lower = float(result["fvg_lower"].iloc[position])
        zone_upper = float(result["fvg_upper"].iloc[position])

        for future_position in range(position + 1, len(result)):
            future_high = float(result["high"].iloc[future_position])
            future_low = float(result["low"].iloc[future_position])

            overlaps_zone = future_low <= zone_upper and future_high >= zone_lower
            if overlaps_zone:
                is_mitigated.iloc[position] = True
                mitigation_index.iloc[position] = future_position
                break

    result["fvg_is_mitigated"] = is_mitigated
    result["fvg_mitigation_index"] = mitigation_index
    return result
