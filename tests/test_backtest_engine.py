"""Tests for the simple backtest engine."""

from __future__ import annotations

import pandas as pd
import pytest

from src.backtest.engine import BacktestConfig, run_backtest


def _signal_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=5, freq="15min"),
            "high": [1.1015, 1.1030, 1.1020, 1.1010, 1.1005],
            "low": [1.1000, 1.1005, 1.0990, 1.0985, 1.0980],
            "close": [1.1010, 1.1020, 1.1000, 1.0990, 1.0985],
            "signal": [pd.NA, "buy", pd.NA, pd.NA, pd.NA],
            "entry_price": [pd.NA, 1.1010, pd.NA, pd.NA, pd.NA],
            "stop_loss": [pd.NA, 1.1000, pd.NA, pd.NA, pd.NA],
            "take_profit": [pd.NA, 1.1025, pd.NA, pd.NA, pd.NA],
        }
    )


def test_run_backtest_closes_trade_at_take_profit() -> None:
    frame = _signal_frame()

    trades, equity = run_backtest(frame)

    assert len(trades) == 1
    assert trades["exit_reason"].iloc[0] == "take_profit"
    assert trades["r_multiple"].iloc[0] == pytest.approx(1.5)
    assert equity["equity_r"].iloc[-1] == pytest.approx(1.5)


def test_run_backtest_uses_conservative_same_candle_handling() -> None:
    frame = _signal_frame()
    frame.loc[1, "low"] = 1.0995
    frame.loc[1, "high"] = 1.1030

    trades, _ = run_backtest(frame, BacktestConfig(conservative_same_candle_handling=True))

    assert trades["exit_reason"].iloc[0] == "stop_loss"


def test_run_backtest_can_use_optimistic_same_candle_handling() -> None:
    frame = _signal_frame()
    frame.loc[1, "low"] = 1.0995
    frame.loc[1, "high"] = 1.1030

    trades, _ = run_backtest(frame, BacktestConfig(conservative_same_candle_handling=False))

    assert trades["exit_reason"].iloc[0] == "take_profit"


def test_run_backtest_supports_sell_trades() -> None:
    frame = _signal_frame()
    frame["signal"] = [pd.NA, "sell", pd.NA, pd.NA, pd.NA]
    frame["entry_price"] = [pd.NA, 1.1010, pd.NA, pd.NA, pd.NA]
    frame["stop_loss"] = [pd.NA, 1.1020, pd.NA, pd.NA, pd.NA]
    frame["take_profit"] = [pd.NA, 1.0995, pd.NA, pd.NA, pd.NA]

    trades, _ = run_backtest(frame)

    assert trades["exit_reason"].iloc[0] == "take_profit"
    assert trades["r_multiple"].iloc[0] == pytest.approx(1.5)


def test_run_backtest_closes_open_trade_at_end_of_data() -> None:
    frame = _signal_frame()
    frame["take_profit"] = [pd.NA, 1.1050, pd.NA, pd.NA, pd.NA]

    trades, _ = run_backtest(frame)

    assert trades["exit_reason"].iloc[0] == "end_of_data"


def test_run_backtest_rejects_missing_columns() -> None:
    frame = pd.DataFrame({"signal": ["buy"]})

    with pytest.raises(ValueError, match="timestamp"):
        run_backtest(frame)


def test_run_backtest_rejects_invalid_config() -> None:
    frame = _signal_frame()

    with pytest.raises(ValueError, match="spread_pips"):
        run_backtest(frame, BacktestConfig(spread_pips=-1))
