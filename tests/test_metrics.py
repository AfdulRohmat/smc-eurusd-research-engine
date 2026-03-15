"""Tests for backtest performance metrics."""

from __future__ import annotations

import pandas as pd
import pytest

from src.backtest.metrics import calculate_drawdown, summarize_by_month, summarize_trades


def _trades() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "entry_time": pd.to_datetime(
                ["2026-01-02 10:00:00", "2026-01-10 12:00:00", "2026-02-03 09:00:00"]
            ),
            "exit_time": pd.to_datetime(
                ["2026-01-02 11:00:00", "2026-01-10 13:00:00", "2026-02-03 10:00:00"]
            ),
            "direction": ["buy", "sell", "buy"],
            "pnl": [1.5, -1.0, 0.5],
            "r_multiple": [1.5, -1.0, 0.5],
            "bars_held": [2, 1, 3],
        }
    )


def _equity() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2026-01-02 11:00:00", "2026-01-10 13:00:00", "2026-02-03 10:00:00"]
            ),
            "equity_r": [1.5, 0.5, 1.0],
        }
    )


def test_calculate_drawdown_adds_peak_and_drawdown_columns() -> None:
    result = calculate_drawdown(_equity())

    assert result["equity_peak"].tolist() == [1.5, 1.5, 1.5]
    assert result["drawdown_r"].tolist() == [0.0, -1.0, -0.5]


def test_summarize_trades_returns_core_metrics() -> None:
    summary = summarize_trades(_trades(), _equity())

    assert summary["total_trades"] == 3
    assert summary["win_rate"] == pytest.approx(66.6666666667)
    assert summary["average_r"] == pytest.approx((1.5 - 1.0 + 0.5) / 3)
    assert summary["gross_profit"] == pytest.approx(2.0)
    assert summary["gross_loss"] == pytest.approx(-1.0)
    assert summary["net_profit"] == pytest.approx(1.0)
    assert summary["profit_factor"] == pytest.approx(2.0)
    assert summary["max_drawdown_r"] == pytest.approx(-1.0)
    assert summary["trades_per_month"] == pytest.approx(1.5)


def test_summarize_trades_handles_empty_input() -> None:
    empty_trades = pd.DataFrame(columns=["entry_time", "exit_time", "direction", "pnl", "r_multiple"])

    summary = summarize_trades(empty_trades)

    assert summary["total_trades"] == 0
    assert summary["net_profit"] == 0.0


def test_summarize_by_month_groups_results() -> None:
    result = summarize_by_month(_trades())

    assert result["year_month"].tolist() == ["2026-01", "2026-02"]
    assert result["trade_count"].tolist() == [2, 1]
    assert result["net_profit"].tolist() == [0.5, 0.5]


def test_metrics_reject_missing_columns() -> None:
    frame = pd.DataFrame({"pnl": [1.0]})

    with pytest.raises(ValueError, match="entry_time"):
        summarize_trades(frame)
