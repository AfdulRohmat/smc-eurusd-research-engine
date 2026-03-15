"""Bias determination utilities based on market structure."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = ("bullish_bos", "bearish_bos")


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def determine_bias(data: pd.DataFrame) -> pd.DataFrame:
    """Label directional bias from the latest confirmed BOS.

    Rules:
    - latest bullish BOS => bullish bias
    - latest bearish BOS => bearish bias
    - no prior BOS => no bias
    """
    _validate_columns(data, REQUIRED_COLUMNS)

    result = data.copy()
    bias = pd.Series(pd.NA, index=result.index, dtype="object")
    bias_changed = pd.Series(False, index=result.index, dtype="bool")

    current_bias: str | None = None

    for position in range(len(result)):
        has_bullish_bos = bool(result["bullish_bos"].iloc[position])
        has_bearish_bos = bool(result["bearish_bos"].iloc[position])

        previous_bias = current_bias

        if has_bullish_bos and not has_bearish_bos:
            current_bias = "bullish"
        elif has_bearish_bos and not has_bullish_bos:
            current_bias = "bearish"

        bias.iloc[position] = current_bias
        bias_changed.iloc[position] = current_bias != previous_bias and current_bias is not None

    result["bias"] = bias
    result["bias_changed"] = bias_changed
    return result


def get_latest_bias(data: pd.DataFrame) -> str | None:
    """Return the most recent non-null bias value."""
    _validate_columns(data, ("bias",))

    non_null_bias = data["bias"].dropna()
    if non_null_bias.empty:
        return None
    return str(non_null_bias.iloc[-1])
