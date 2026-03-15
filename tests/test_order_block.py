"""Tests for simplified order block detection."""

from __future__ import annotations

import pandas as pd
import pytest

from src.smc.order_block import detect_order_blocks


def _frame(
    opens: list[float],
    highs: list[float],
    lows: list[float],
    closes: list[float],
    bullish_bos: list[bool],
    bearish_bos: list[bool],
) -> pd.DataFrame:
    size = len(opens)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="15min"),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "bullish_bos": bullish_bos,
            "bearish_bos": bearish_bos,
        }
    )


def test_detect_order_blocks_marks_bullish_ob_on_last_bearish_candle() -> None:
    frame = _frame(
        opens=[1.1000, 1.1010, 1.1002, 1.1005],
        highs=[1.1008, 1.1012, 1.1028, 1.1015],
        lows=[1.0995, 1.1000, 1.1000, 1.1001],
        closes=[1.1005, 1.1002, 1.1025, 1.1010],
        bullish_bos=[False, False, True, False],
        bearish_bos=[False, False, False, False],
    )

    result = detect_order_blocks(frame)

    assert result["bullish_ob"].tolist() == [False, True, False, False]
    assert result["ob_direction"].iloc[1] == "bullish"
    assert result["ob_confirmed_by_index"].iloc[1] == 2
    assert result["ob_lower"].iloc[1] == pytest.approx(1.1000)
    assert result["ob_upper"].iloc[1] == pytest.approx(1.1012)


def test_detect_order_blocks_marks_bearish_ob_on_last_bullish_candle() -> None:
    frame = _frame(
        opens=[1.1020, 1.1010, 1.1015, 1.1008],
        highs=[1.1025, 1.1020, 1.1018, 1.1010],
        lows=[1.1015, 1.1008, 1.0990, 1.0995],
        closes=[1.1018, 1.1015, 1.0992, 1.1000],
        bullish_bos=[False, False, False, False],
        bearish_bos=[False, False, True, False],
    )

    result = detect_order_blocks(frame)

    assert result["bearish_ob"].tolist() == [False, True, False, False]
    assert result["ob_direction"].iloc[1] == "bearish"
    assert result["ob_confirmed_by_index"].iloc[1] == 2
    assert result["ob_lower"].iloc[1] == pytest.approx(1.1008)
    assert result["ob_upper"].iloc[1] == pytest.approx(1.1020)


def test_detect_order_blocks_respects_displacement_threshold() -> None:
    frame = _frame(
        opens=[1.1000, 1.1010, 1.1002],
        highs=[1.1008, 1.1012, 1.1010],
        lows=[1.0995, 1.1000, 1.1000],
        closes=[1.1005, 1.1002, 1.1006],
        bullish_bos=[False, False, True],
        bearish_bos=[False, False, False],
    )

    result = detect_order_blocks(frame, min_displacement_pips=10, pip_size=0.0001)

    assert not result["bullish_ob"].any()
    assert not result["bearish_ob"].any()


def test_detect_order_blocks_respects_max_bars_after_ob() -> None:
    frame = _frame(
        opens=[1.1000, 1.1010, 1.1015, 1.1018, 1.1020],
        highs=[1.1008, 1.1012, 1.1020, 1.1022, 1.1035],
        lows=[1.0995, 1.1000, 1.1010, 1.1015, 1.1018],
        closes=[1.1005, 1.1002, 1.1017, 1.1020, 1.1032],
        bullish_bos=[False, False, False, False, True],
        bearish_bos=[False, False, False, False, False],
    )

    result = detect_order_blocks(frame, max_bars_after_ob=2)

    assert not result["bullish_ob"].any()


def test_detect_order_blocks_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"open": [1.0]})

    with pytest.raises(ValueError, match="bullish_bos"):
        detect_order_blocks(frame)


def test_detect_order_blocks_rejects_invalid_parameters() -> None:
    frame = _frame(
        opens=[1.0],
        highs=[1.0],
        lows=[1.0],
        closes=[1.0],
        bullish_bos=[False],
        bearish_bos=[False],
    )

    with pytest.raises(ValueError, match="min_displacement_pips"):
        detect_order_blocks(frame, min_displacement_pips=-1)

    with pytest.raises(ValueError, match="pip_size"):
        detect_order_blocks(frame, pip_size=0)

    with pytest.raises(ValueError, match="max_bars_after_ob"):
        detect_order_blocks(frame, max_bars_after_ob=0)
