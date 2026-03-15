"""Tests for swing high and swing low detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.smc.swings import detect_swings


def _frame(highs: list[float], lows: list[float]) -> pd.DataFrame:
    size = len(highs)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="15min"),
            "open": [1.0] * size,
            "high": highs,
            "low": lows,
            "close": [1.0] * size,
        }
    )


def test_detect_swings_marks_single_swing_high_and_low() -> None:
    frame = _frame(
        highs=[1, 2, 5, 2, 1, 2, 3],
        lows=[5, 4, 3, 0, 3, 4, 5],
    )

    result = detect_swings(frame, lookback=1)

    assert result["is_swing_high"].tolist() == [False, False, True, False, False, False, False]
    assert result["is_swing_low"].tolist() == [False, False, False, True, False, False, False]


def test_detect_swings_does_not_mark_equal_highs_as_swing_highs() -> None:
    frame = _frame(
        highs=[1, 3, 3, 2, 1],
        lows=[5, 4, 3, 4, 5],
    )

    result = detect_swings(frame, lookback=1)

    assert not result["is_swing_high"].any()


def test_detect_swings_returns_false_when_frame_too_short() -> None:
    frame = _frame(
        highs=[1, 2, 1, 2],
        lows=[4, 3, 2, 3],
    )

    result = detect_swings(frame, lookback=2)

    assert not result["is_swing_high"].any()
    assert not result["is_swing_low"].any()


def test_detect_swings_rejects_invalid_lookback() -> None:
    frame = _frame(
        highs=[1, 2, 3],
        lows=[3, 2, 1],
    )

    with pytest.raises(ValueError, match="lookback"):
        detect_swings(frame, lookback=0)


def test_detect_swings_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"high": [1, 2, 3]})

    with pytest.raises(ValueError, match="low"):
        detect_swings(frame, lookback=1)
