"""Simple one-trade-at-a-time backtest engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "high",
    "low",
    "close",
    "signal",
    "entry_price",
    "stop_loss",
    "take_profit",
)


@dataclass(frozen=True)
class BacktestConfig:
    """Configuration for the MVP backtest engine."""

    conservative_same_candle_handling: bool = True
    one_trade_at_a_time: bool = True
    spread_pips: float = 0.0
    pip_size: float = 0.0001


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_config(config: BacktestConfig) -> None:
    """Validate backtest configuration."""
    if config.spread_pips < 0:
        raise ValueError("spread_pips must be non-negative")
    if config.pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")


def _entry_touched(signal: str, candle_low: float, candle_high: float, entry_price: float) -> bool:
    """Return whether price touched the planned entry price."""
    if signal not in {"buy", "sell"}:
        return False
    return candle_low <= entry_price <= candle_high


def _resolve_exit(
    signal: str,
    candle_low: float,
    candle_high: float,
    stop_loss: float,
    take_profit: float,
    conservative_same_candle_handling: bool,
) -> tuple[str | None, float | None]:
    """Resolve whether SL or TP was hit within a candle."""
    if signal == "buy":
        stop_hit = candle_low <= stop_loss
        target_hit = candle_high >= take_profit
        if stop_hit and target_hit:
            return ("stop_loss", stop_loss) if conservative_same_candle_handling else ("take_profit", take_profit)
        if stop_hit:
            return ("stop_loss", stop_loss)
        if target_hit:
            return ("take_profit", take_profit)
        return (None, None)

    if signal == "sell":
        stop_hit = candle_high >= stop_loss
        target_hit = candle_low <= take_profit
        if stop_hit and target_hit:
            return ("stop_loss", stop_loss) if conservative_same_candle_handling else ("take_profit", take_profit)
        if stop_hit:
            return ("stop_loss", stop_loss)
        if target_hit:
            return ("take_profit", take_profit)
        return (None, None)

    return (None, None)


def run_backtest(
    signals: pd.DataFrame,
    config: BacktestConfig | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run a simple sequential backtest on pre-generated trade signals.

    Returns
    -------
    tuple[pd.DataFrame, pd.DataFrame]
        `trades` and `equity_curve` dataframes.
    """
    backtest_config = config or BacktestConfig()
    _validate_columns(signals, REQUIRED_COLUMNS)
    _validate_config(backtest_config)

    spread = backtest_config.spread_pips * backtest_config.pip_size
    trades: list[dict[str, object]] = []
    equity_points: list[dict[str, object]] = []

    active_trade: dict[str, object] | None = None
    cumulative_r = 0.0

    for position in range(len(signals)):
        row = signals.iloc[position]
        timestamp = row["timestamp"]
        high = float(row["high"])
        low = float(row["low"])
        close = float(row["close"])

        if active_trade is None and pd.notna(row["signal"]):
            signal = str(row["signal"])
            entry_price = float(row["entry_price"])
            stop_loss = float(row["stop_loss"])
            take_profit = float(row["take_profit"])

            if _entry_touched(signal, low, high, entry_price):
                adjusted_entry = entry_price + spread if signal == "buy" else entry_price - spread
                active_trade = {
                    "signal_index": position,
                    "entry_time": timestamp,
                    "direction": signal,
                    "entry_price": adjusted_entry,
                    "stop_loss": stop_loss,
                    "take_profit": take_profit,
                    "planned_entry_price": entry_price,
                }

                exit_reason, exit_price = _resolve_exit(
                    signal=signal,
                    candle_low=low,
                    candle_high=high,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    conservative_same_candle_handling=backtest_config.conservative_same_candle_handling,
                )
                if exit_reason is not None and exit_price is not None:
                    risk = (
                        adjusted_entry - stop_loss
                        if signal == "buy"
                        else stop_loss - adjusted_entry
                    )
                    pnl = (
                        exit_price - adjusted_entry
                        if signal == "buy"
                        else adjusted_entry - exit_price
                    )
                    realized_r = pnl / risk if risk > 0 else 0.0
                    cumulative_r += realized_r
                    trades.append(
                        {
                            **active_trade,
                            "exit_time": timestamp,
                            "exit_price": exit_price,
                            "exit_reason": exit_reason,
                            "bars_held": 0,
                            "pnl": pnl,
                            "r_multiple": realized_r,
                        }
                    )
                    equity_points.append(
                        {
                            "timestamp": timestamp,
                            "equity_r": cumulative_r,
                            "trade_count": len(trades),
                        }
                    )
                    active_trade = None
                continue

        elif active_trade is not None:
            exit_reason, exit_price = _resolve_exit(
                signal=str(active_trade["direction"]),
                candle_low=low,
                candle_high=high,
                stop_loss=float(active_trade["stop_loss"]),
                take_profit=float(active_trade["take_profit"]),
                conservative_same_candle_handling=backtest_config.conservative_same_candle_handling,
            )

            if exit_reason is not None and exit_price is not None:
                entry_price = float(active_trade["entry_price"])
                stop_loss = float(active_trade["stop_loss"])
                signal = str(active_trade["direction"])
                risk = entry_price - stop_loss if signal == "buy" else stop_loss - entry_price
                pnl = exit_price - entry_price if signal == "buy" else entry_price - exit_price
                realized_r = pnl / risk if risk > 0 else 0.0
                cumulative_r += realized_r
                trades.append(
                    {
                        **active_trade,
                        "exit_time": timestamp,
                        "exit_price": exit_price,
                        "exit_reason": exit_reason,
                        "bars_held": position - int(active_trade["signal_index"]),
                        "pnl": pnl,
                        "r_multiple": realized_r,
                    }
                )
                equity_points.append(
                    {
                        "timestamp": timestamp,
                        "equity_r": cumulative_r,
                        "trade_count": len(trades),
                    }
                )
                active_trade = None

        if not backtest_config.one_trade_at_a_time and active_trade is not None:
            raise NotImplementedError("Multiple simultaneous trades are not implemented in MVP")

    if active_trade is not None:
        entry_price = float(active_trade["entry_price"])
        signal = str(active_trade["direction"])
        stop_loss = float(active_trade["stop_loss"])
        risk = entry_price - stop_loss if signal == "buy" else stop_loss - entry_price
        pnl = close - entry_price if signal == "buy" else entry_price - close
        realized_r = pnl / risk if risk > 0 else 0.0
        cumulative_r += realized_r
        trades.append(
            {
                **active_trade,
                "exit_time": signals.iloc[-1]["timestamp"],
                "exit_price": close,
                "exit_reason": "end_of_data",
                "bars_held": (len(signals) - 1) - int(active_trade["signal_index"]),
                "pnl": pnl,
                "r_multiple": realized_r,
            }
        )
        equity_points.append(
            {
                "timestamp": signals.iloc[-1]["timestamp"],
                "equity_r": cumulative_r,
                "trade_count": len(trades),
            }
        )

    trades_frame = pd.DataFrame(trades)
    equity_curve = pd.DataFrame(equity_points)
    return trades_frame, equity_curve
