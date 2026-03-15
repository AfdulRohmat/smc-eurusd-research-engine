"""Tests for SMC strategy orchestration."""

from __future__ import annotations

import pandas as pd
import pytest

from src.strategy.smc_strategy import StrategyConfig, generate_trade_signals


def _base_frame() -> pd.DataFrame:
    size = 5
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=size, freq="15min"),
            "open": [1.1000, 1.1005, 1.1010, 1.1008, 1.1012],
            "high": [1.1010, 1.1015, 1.1030, 1.1020, 1.1035],
            "low": [1.0995, 1.1000, 1.1015, 1.0998, 1.1005],
            "close": [1.1005, 1.1010, 1.1025, 1.1002, 1.1030],
            "bias": [pd.NA, "bullish", "bullish", "bullish", "bullish"],
            "bullish_bos": [False, False, False, True, False],
            "bearish_bos": [False, False, False, False, False],
            "bullish_sweep": [False, False, False, True, False],
            "bearish_sweep": [False, False, False, False, False],
            "bullish_fvg": [False, False, True, False, False],
            "bearish_fvg": [False, False, False, False, False],
            "fvg_lower": [pd.NA, pd.NA, 1.1010, pd.NA, pd.NA],
            "fvg_upper": [pd.NA, pd.NA, 1.1015, pd.NA, pd.NA],
            "fvg_midpoint": [pd.NA, pd.NA, 1.10125, pd.NA, pd.NA],
            "fvg_is_mitigated": [False, False, False, False, False],
            "bullish_ob": [False, True, False, False, False],
            "bearish_ob": [False, False, False, False, False],
            "ob_lower": [pd.NA, 1.1000, pd.NA, pd.NA, pd.NA],
            "ob_upper": [pd.NA, 1.1015, pd.NA, pd.NA, pd.NA],
            "ob_midpoint": [pd.NA, 1.10075, pd.NA, pd.NA, pd.NA],
        }
    )


def test_generate_trade_signals_creates_buy_signal_from_fvg() -> None:
    frame = _base_frame()

    result = generate_trade_signals(frame)

    assert result["signal"].iloc[3] == "buy"
    assert result["setup_valid"].iloc[3]
    assert result["zone_source"].iloc[3] == "fvg"
    assert result["entry_price"].iloc[3] == pytest.approx(1.10125)
    assert result["stop_loss"].iloc[3] == pytest.approx(1.09975)
    assert result["take_profit"].iloc[3] == pytest.approx(1.1035)


def test_generate_trade_signals_falls_back_to_order_block_when_no_fvg_exists() -> None:
    frame = _base_frame()
    frame["bullish_fvg"] = [False] * len(frame)
    frame["fvg_lower"] = [pd.NA] * len(frame)
    frame["fvg_upper"] = [pd.NA] * len(frame)
    frame["fvg_midpoint"] = [pd.NA] * len(frame)

    result = generate_trade_signals(frame)

    assert result["signal"].iloc[3] == "buy"
    assert result["zone_source"].iloc[3] == "ob"
    assert result["entry_price"].iloc[3] == pytest.approx(1.10075)


def test_generate_trade_signals_skips_mitigated_fvg_when_configured() -> None:
    frame = _base_frame()
    frame["fvg_is_mitigated"] = [False, False, True, False, False]

    result = generate_trade_signals(frame)

    assert result["zone_source"].iloc[3] == "ob"


def test_generate_trade_signals_creates_sell_signal() -> None:
    frame = _base_frame()
    frame["bias"] = [pd.NA, "bearish", "bearish", "bearish", "bearish"]
    frame["bullish_bos"] = [False] * len(frame)
    frame["bullish_sweep"] = [False] * len(frame)
    frame["bearish_bos"] = [False, False, False, True, False]
    frame["bearish_sweep"] = [False, False, False, True, False]
    frame["bearish_fvg"] = [False, False, True, False, False]
    frame["bullish_fvg"] = [False] * len(frame)
    frame["fvg_lower"] = [pd.NA, pd.NA, 1.1015, pd.NA, pd.NA]
    frame["fvg_upper"] = [pd.NA, pd.NA, 1.1025, pd.NA, pd.NA]
    frame["fvg_midpoint"] = [pd.NA, pd.NA, 1.1020, pd.NA, pd.NA]
    frame["bearish_ob"] = [False, True, False, False, False]
    frame["bullish_ob"] = [False] * len(frame)
    frame["ob_lower"] = [pd.NA, 1.1010, pd.NA, pd.NA, pd.NA]
    frame["ob_upper"] = [pd.NA, 1.1018, pd.NA, pd.NA, pd.NA]
    frame["ob_midpoint"] = [pd.NA, 1.1014, pd.NA, pd.NA, pd.NA]

    result = generate_trade_signals(frame)

    assert result["signal"].iloc[3] == "sell"
    assert result["zone_source"].iloc[3] == "fvg"
    assert result["entry_price"].iloc[3] == pytest.approx(1.1020)
    assert result["stop_loss"].iloc[3] == pytest.approx(1.10205)
    assert result["take_profit"].iloc[3] == pytest.approx(1.101925)


def test_generate_trade_signals_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"bias": ["bullish"]})

    with pytest.raises(ValueError, match="bullish_bos"):
        generate_trade_signals(frame)


def test_generate_trade_signals_rejects_invalid_config() -> None:
    frame = _base_frame()

    with pytest.raises(ValueError, match="take_profit_rr"):
        generate_trade_signals(frame, StrategyConfig(take_profit_rr=0))
