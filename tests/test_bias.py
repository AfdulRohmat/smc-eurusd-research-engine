"""Tests for higher timeframe bias determination."""

from __future__ import annotations

import pandas as pd
import pytest

from src.strategy.bias import determine_bias, get_latest_bias


def _frame(bullish_bos: list[bool], bearish_bos: list[bool]) -> pd.DataFrame:
    size = len(bullish_bos)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="1h"),
            "bullish_bos": bullish_bos,
            "bearish_bos": bearish_bos,
        }
    )


def test_determine_bias_sets_bullish_bias_after_bullish_bos() -> None:
    frame = _frame(
        bullish_bos=[False, False, True, False],
        bearish_bos=[False, False, False, False],
    )

    result = determine_bias(frame)

    assert result["bias"].tolist() == [None, None, "bullish", "bullish"]
    assert result["bias_changed"].tolist() == [False, False, True, False]


def test_determine_bias_sets_bearish_bias_after_bearish_bos() -> None:
    frame = _frame(
        bullish_bos=[False, False, False, False],
        bearish_bos=[False, True, False, False],
    )

    result = determine_bias(frame)

    assert result["bias"].tolist() == [None, "bearish", "bearish", "bearish"]
    assert result["bias_changed"].tolist() == [False, True, False, False]


def test_determine_bias_switches_when_opposite_bos_appears() -> None:
    frame = _frame(
        bullish_bos=[False, True, False, False, False],
        bearish_bos=[False, False, False, True, False],
    )

    result = determine_bias(frame)

    assert result["bias"].tolist() == [None, "bullish", "bullish", "bearish", "bearish"]
    assert result["bias_changed"].tolist() == [False, True, False, True, False]


def test_get_latest_bias_returns_latest_non_null_bias() -> None:
    frame = _frame(
        bullish_bos=[False, True, False],
        bearish_bos=[False, False, False],
    )

    result = determine_bias(frame)

    assert get_latest_bias(result) == "bullish"


def test_get_latest_bias_returns_none_when_no_bias_exists() -> None:
    frame = pd.DataFrame({"bias": [pd.NA, pd.NA]})

    assert get_latest_bias(frame) is None


def test_determine_bias_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"bullish_bos": [True]})

    with pytest.raises(ValueError, match="bearish_bos"):
        determine_bias(frame)
