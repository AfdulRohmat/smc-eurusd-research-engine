"""Tests for liquidity sweep detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.smc.liquidity import detect_liquidity_sweeps


def _frame(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    swing_highs: list[bool],
    swing_lows: list[bool],
) -> pd.DataFrame:
    size = len(highs)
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


def test_detect_liquidity_sweeps_marks_bearish_sweep_above_prior_swing_high() -> None:
    frame = _frame(
        highs=[1.1000, 1.1020, 1.1010, 1.1025],
        lows=[1.0980, 1.0990, 1.0992, 1.1000],
        closes=[1.0990, 1.1010, 1.1000, 1.1015],
        swing_highs=[False, True, False, False],
        swing_lows=[False, False, False, False],
    )

    result = detect_liquidity_sweeps(frame, sweep_threshold_pips=1, pip_size=0.0001)

    assert result["bearish_sweep"].tolist() == [False, False, False, True]
    assert result["swept_swing_high"].iloc[3] == pytest.approx(1.1020)


def test_detect_liquidity_sweeps_marks_bullish_sweep_below_prior_swing_low() -> None:
    frame = _frame(
        highs=[1.1020, 1.1010, 1.1005, 1.1000],
        lows=[1.1000, 1.0980, 1.0990, 1.0975],
        closes=[1.1010, 1.0990, 1.1000, 1.0985],
        swing_highs=[False, False, False, False],
        swing_lows=[False, True, False, False],
    )

    result = detect_liquidity_sweeps(frame, sweep_threshold_pips=1, pip_size=0.0001)

    assert result["bullish_sweep"].tolist() == [False, False, False, True]
    assert result["swept_swing_low"].iloc[3] == pytest.approx(1.0980)


def test_detect_liquidity_sweeps_uses_recent_reference_swings_only() -> None:
    frame = _frame(
        highs=[1.1000, 1.1020, 1.1010, 1.1040, 1.1030, 1.1025],
        lows=[1.0980, 1.0990, 1.0992, 1.1000, 1.1005, 1.1010],
        closes=[1.0990, 1.1010, 1.1000, 1.1030, 1.1020, 1.1015],
        swing_highs=[False, True, False, True, False, False],
        swing_lows=[False, False, False, False, False, False],
    )

    result = detect_liquidity_sweeps(frame, max_reference_swings=1)

    assert not result["bearish_sweep"].iloc[5]


def test_detect_liquidity_sweeps_requires_close_back_inside_level() -> None:
    frame = _frame(
        highs=[1.1000, 1.1020, 1.1030],
        lows=[1.0980, 1.0990, 1.1000],
        closes=[1.0990, 1.1010, 1.1025],
        swing_highs=[False, True, False],
        swing_lows=[False, False, False],
    )

    result = detect_liquidity_sweeps(frame, sweep_threshold_pips=1, pip_size=0.0001)

    assert not result["bearish_sweep"].any()


def test_detect_liquidity_sweeps_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"high": [1.0]})

    with pytest.raises(ValueError, match="low"):
        detect_liquidity_sweeps(frame)


def test_detect_liquidity_sweeps_rejects_invalid_parameters() -> None:
    frame = _frame(
        highs=[1.0],
        lows=[1.0],
        closes=[1.0],
        swing_highs=[False],
        swing_lows=[False],
    )

    with pytest.raises(ValueError, match="sweep_threshold_pips"):
        detect_liquidity_sweeps(frame, sweep_threshold_pips=-1)

    with pytest.raises(ValueError, match="pip_size"):
        detect_liquidity_sweeps(frame, pip_size=0)

    with pytest.raises(ValueError, match="max_reference_swings"):
        detect_liquidity_sweeps(frame, max_reference_swings=0)
