"""Tests for backtest result exporting."""

from __future__ import annotations

import json

import pandas as pd

from src.backtest.reporter import export_backtest_results


def test_export_backtest_results_writes_expected_files(tmp_path) -> None:
    trades = pd.DataFrame(
        {
            "entry_time": pd.to_datetime(["2026-01-01 10:00:00"]),
            "exit_time": pd.to_datetime(["2026-01-01 11:00:00"]),
            "pnl": [1.5],
        }
    )
    equity_curve = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(["2026-01-01 11:00:00"]),
            "equity_r": [1.5],
        }
    )
    summary = {"total_trades": 1, "net_profit": 1.5}

    paths = export_backtest_results(trades, equity_curve, summary, tmp_path)

    assert paths["trades"].exists()
    assert paths["equity_curve"].exists()
    assert paths["summary"].exists()
    assert json.loads(paths["summary"].read_text(encoding="utf-8"))["total_trades"] == 1


def test_export_backtest_results_creates_output_directory(tmp_path) -> None:
    target = tmp_path / "nested" / "reports"
    trades = pd.DataFrame({"pnl": []})
    equity_curve = pd.DataFrame({"equity_r": []})

    export_backtest_results(trades, equity_curve, {"total_trades": 0}, target)

    assert target.exists()
