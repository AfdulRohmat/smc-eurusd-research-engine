"""Tests for fair value gap detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.smc.fvg import detect_fvg, mark_fvg_mitigation


def _frame(highs: list[float], lows: list[float]) -> pd.DataFrame:
    size = len(highs)
    closes = [(high + low) / 2 for high, low in zip(highs, lows)]
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="15min"),
            "open": closes,
            "high": highs,
            "low": lows,
            "close": closes,
        }
    )


def test_detect_fvg_marks_bullish_gap_and_midpoint() -> None:
    frame = _frame(
        highs=[1.1000, 1.1010, 1.1040],
        lows=[1.0990, 1.1000, 1.1025],
    )

    result = detect_fvg(frame)

    assert result["bullish_fvg"].tolist() == [False, False, True]
    assert result["fvg_lower"].iloc[2] == pytest.approx(1.1000)
    assert result["fvg_upper"].iloc[2] == pytest.approx(1.1025)
    assert result["fvg_midpoint"].iloc[2] == pytest.approx(1.10125)
    assert result["fvg_direction"].iloc[2] == "bullish"


def test_detect_fvg_marks_bearish_gap_and_midpoint() -> None:
    frame = _frame(
        highs=[1.1030, 1.1020, 1.0990],
        lows=[1.1015, 1.1005, 1.0980],
    )

    result = detect_fvg(frame)

    assert result["bearish_fvg"].tolist() == [False, False, True]
    assert result["fvg_lower"].iloc[2] == pytest.approx(1.0990)
    assert result["fvg_upper"].iloc[2] == pytest.approx(1.1015)
    assert result["fvg_midpoint"].iloc[2] == pytest.approx(1.10025)
    assert result["fvg_direction"].iloc[2] == "bearish"


def test_detect_fvg_respects_min_gap_threshold() -> None:
    frame = _frame(
        highs=[1.1000, 1.1010, 1.1012],
        lows=[1.0990, 1.1000, 1.1005],
    )

    result = detect_fvg(frame, min_gap_pips=10, pip_size=0.0001)

    assert not result["bullish_fvg"].any()
    assert not result["bearish_fvg"].any()


def test_detect_fvg_marks_no_gap_when_imbalances_do_not_exist() -> None:
    frame = _frame(
        highs=[1.1000, 1.1010, 1.1012],
        lows=[1.0990, 1.0998, 1.0999],
    )

    result = detect_fvg(frame)

    assert not result["bullish_fvg"].any()
    assert not result["bearish_fvg"].any()


def test_mark_fvg_mitigation_marks_first_retest() -> None:
    frame = _frame(
        highs=[1.1000, 1.1010, 1.1040, 1.1030, 1.1018],
        lows=[1.0990, 1.1000, 1.1025, 1.1020, 1.1008],
    )

    result = mark_fvg_mitigation(detect_fvg(frame))

    assert result["fvg_is_mitigated"].iloc[2]
    assert result["fvg_mitigation_index"].iloc[2] == 4


def test_mark_fvg_mitigation_leaves_unretested_gap_unmitigated() -> None:
    frame = _frame(
        highs=[1.1000, 1.1010, 1.1040, 1.1050],
        lows=[1.0990, 1.1000, 1.1025, 1.1042],
    )

    result = mark_fvg_mitigation(detect_fvg(frame))

    assert not result["fvg_is_mitigated"].iloc[2]
    assert pd.isna(result["fvg_mitigation_index"].iloc[2])


def test_detect_fvg_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"high": [1.0]})

    with pytest.raises(ValueError, match="low"):
        detect_fvg(frame)


def test_detect_fvg_rejects_invalid_thresholds() -> None:
    frame = _frame(
        highs=[1.0, 1.1, 1.2],
        lows=[0.9, 1.0, 1.1],
    )

    with pytest.raises(ValueError, match="min_gap_pips"):
        detect_fvg(frame, min_gap_pips=-1)

    with pytest.raises(ValueError, match="pip_size"):
        detect_fvg(frame, pip_size=0)
