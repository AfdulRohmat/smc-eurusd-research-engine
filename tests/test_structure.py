"""Tests for BOS and CHoCH detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.smc.structure import detect_structure


def _frame(
    closes: list[float],
    highs: list[float],
    lows: list[float],
    swing_highs: list[bool],
    swing_lows: list[bool],
) -> pd.DataFrame:
    size = len(closes)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="15min"),
            "open": closes,
            "high": highs,
            "low": lows,
            "close": closes,
            "is_swing_high": swing_highs,
            "is_swing_low": swing_lows,
        }
    )


def test_detect_structure_marks_bullish_bos_above_last_swing_high() -> None:
    frame = _frame(
        closes=[1.0990, 1.1000, 1.1015, 1.0995, 1.1020],
        highs=[1.0995, 1.1000, 1.1020, 1.1005, 1.1025],
        lows=[1.0980, 1.0985, 1.0990, 1.0987, 1.1005],
        swing_highs=[False, False, True, False, False],
        swing_lows=[False, False, False, False, False],
    )

    result = detect_structure(frame)

    assert result["bullish_bos"].tolist() == [False, False, False, False, True]
    assert result["structure_direction"].tolist() == [None, None, None, None, "bullish"]


def test_detect_structure_marks_bearish_bos_below_last_swing_low() -> None:
    frame = _frame(
        closes=[1.1010, 1.1005, 1.0990, 1.1000, 1.0980],
        highs=[1.1015, 1.1010, 1.1000, 1.1008, 1.0990],
        lows=[1.1000, 1.0995, 1.0990, 1.0988, 1.0975],
        swing_highs=[False, False, False, False, False],
        swing_lows=[False, False, True, False, False],
    )

    result = detect_structure(frame)

    assert result["bearish_bos"].tolist() == [False, False, False, False, True]
    assert result["structure_direction"].tolist() == [None, None, None, None, "bearish"]


def test_detect_structure_marks_bullish_choch_after_bearish_direction() -> None:
    frame = _frame(
        closes=[1.1010, 1.1005, 1.0990, 1.0980, 1.1000, 1.1010, 1.1020],
        highs=[1.1012, 1.1008, 1.1000, 1.0985, 1.1005, 1.1010, 1.1025],
        lows=[1.1000, 1.0995, 1.0990, 1.0978, 1.0990, 1.1000, 1.1005],
        swing_highs=[False, False, False, False, False, True, False],
        swing_lows=[False, False, True, False, False, False, False],
    )

    result = detect_structure(frame)

    assert result["bearish_bos"].tolist() == [False, False, False, True, False, False, False]
    assert result["bullish_bos"].tolist() == [False, False, False, False, False, False, True]
    assert result["bullish_choch"].tolist() == [False, False, False, False, False, False, True]
    assert result["structure_direction"].iloc[6] == "bullish"


def test_detect_structure_respects_min_break_threshold() -> None:
    frame = _frame(
        closes=[1.0990, 1.1000, 1.1010],
        highs=[1.0995, 1.1000, 1.1012],
        lows=[1.0985, 1.0990, 1.1000],
        swing_highs=[False, True, False],
        swing_lows=[False, False, False],
    )

    result = detect_structure(frame, min_break_pips=15, pip_size=0.0001)

    assert not result["bullish_bos"].any()


def test_detect_structure_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"close": [1.0]})

    with pytest.raises(ValueError, match="is_swing_high"):
        detect_structure(frame)


def test_detect_structure_rejects_invalid_thresholds() -> None:
    frame = _frame(
        closes=[1.0],
        highs=[1.0],
        lows=[1.0],
        swing_highs=[False],
        swing_lows=[False],
    )

    with pytest.raises(ValueError, match="min_break_pips"):
        detect_structure(frame, min_break_pips=-1)

    with pytest.raises(ValueError, match="pip_size"):
        detect_structure(frame, pip_size=0)
