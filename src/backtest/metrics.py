"""Performance metrics for backtest results."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


TRADE_REQUIRED_COLUMNS: tuple[str, ...] = (
    "entry_time",
    "exit_time",
    "direction",
    "pnl",
    "r_multiple",
)

EQUITY_REQUIRED_COLUMNS: tuple[str, ...] = ("timestamp", "equity_r")


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def calculate_drawdown(equity_curve: pd.DataFrame) -> pd.DataFrame:
    """Return equity curve with running peak and drawdown columns."""
    _validate_columns(equity_curve, EQUITY_REQUIRED_COLUMNS)

    result = equity_curve.copy()
    if result.empty:
        result["equity_peak"] = pd.Series(dtype="float64")
        result["drawdown_r"] = pd.Series(dtype="float64")
        return result

    result["equity_peak"] = result["equity_r"].cummax()
    result["drawdown_r"] = result["equity_r"] - result["equity_peak"]
    return result


def summarize_trades(trades: pd.DataFrame, equity_curve: pd.DataFrame | None = None) -> dict[str, float | int]:
    """Calculate summary metrics from closed trades and optional equity data."""
    _validate_columns(trades, TRADE_REQUIRED_COLUMNS)

    if trades.empty:
        return {
            "total_trades": 0,
            "win_rate": 0.0,
            "average_r": 0.0,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "net_profit": 0.0,
            "profit_factor": 0.0,
            "expectancy": 0.0,
            "average_trade_duration_bars": 0.0,
            "long_trades": 0,
            "short_trades": 0,
            "long_win_rate": 0.0,
            "short_win_rate": 0.0,
            "max_drawdown_r": 0.0,
            "trades_per_month": 0.0,
        }

    trades_frame = trades.copy()
    trades_frame["entry_time"] = pd.to_datetime(trades_frame["entry_time"])
    trades_frame["exit_time"] = pd.to_datetime(trades_frame["exit_time"])

    total_trades = int(len(trades_frame))
    wins = trades_frame["pnl"] > 0
    long_mask = trades_frame["direction"] == "buy"
    short_mask = trades_frame["direction"] == "sell"

    gross_profit = float(trades_frame.loc[trades_frame["pnl"] > 0, "pnl"].sum())
    gross_loss = float(trades_frame.loc[trades_frame["pnl"] < 0, "pnl"].sum())
    net_profit = float(trades_frame["pnl"].sum())
    average_r = float(trades_frame["r_multiple"].mean())
    expectancy = average_r
    win_rate = float(wins.mean() * 100)
    profit_factor = gross_profit / abs(gross_loss) if gross_loss < 0 else 0.0

    if "bars_held" in trades_frame.columns:
        average_trade_duration_bars = float(trades_frame["bars_held"].mean())
    else:
        average_trade_duration_bars = 0.0

    long_trades = int(long_mask.sum())
    short_trades = int(short_mask.sum())
    long_win_rate = float((trades_frame.loc[long_mask, "pnl"] > 0).mean() * 100) if long_trades else 0.0
    short_win_rate = float((trades_frame.loc[short_mask, "pnl"] > 0).mean() * 100) if short_trades else 0.0

    months = trades_frame["entry_time"].dt.to_period("M").nunique()
    trades_per_month = float(total_trades / months) if months else 0.0

    max_drawdown_r = 0.0
    if equity_curve is not None:
        drawdown_frame = calculate_drawdown(equity_curve)
        if not drawdown_frame.empty:
            max_drawdown_r = float(drawdown_frame["drawdown_r"].min())

    return {
        "total_trades": total_trades,
        "win_rate": win_rate,
        "average_r": average_r,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "net_profit": net_profit,
        "profit_factor": profit_factor,
        "expectancy": expectancy,
        "average_trade_duration_bars": average_trade_duration_bars,
        "long_trades": long_trades,
        "short_trades": short_trades,
        "long_win_rate": long_win_rate,
        "short_win_rate": short_win_rate,
        "max_drawdown_r": max_drawdown_r,
        "trades_per_month": trades_per_month,
    }


def summarize_by_month(trades: pd.DataFrame) -> pd.DataFrame:
    """Aggregate net PnL and count of trades by year-month."""
    _validate_columns(trades, TRADE_REQUIRED_COLUMNS)

    if trades.empty:
        return pd.DataFrame(columns=["year_month", "trade_count", "net_profit", "average_r"])

    trades_frame = trades.copy()
    trades_frame["entry_time"] = pd.to_datetime(trades_frame["entry_time"])
    trades_frame["year_month"] = trades_frame["entry_time"].dt.to_period("M").astype(str)

    summary = (
        trades_frame.groupby("year_month", as_index=False)
        .agg(
            trade_count=("pnl", "size"),
            net_profit=("pnl", "sum"),
            average_r=("r_multiple", "mean"),
        )
        .sort_values("year_month")
        .reset_index(drop=True)
    )
    return summary
