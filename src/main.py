"""MVP pipeline for the SMC EURUSD research engine."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.backtest.engine import BacktestConfig, run_backtest
from src.backtest.metrics import summarize_trades
from src.backtest.reporter import export_backtest_results
from src.config import load_simple_yaml
from src.data.loader import fetch_mt5_history
from src.smc.fvg import detect_fvg, mark_fvg_mitigation
from src.smc.liquidity import detect_liquidity_sweeps
from src.smc.order_block import detect_order_blocks
from src.smc.structure import detect_structure
from src.smc.swings import detect_swings
from src.strategy.bias import determine_bias
from src.strategy.smc_strategy import StrategyConfig, generate_trade_signals


def _optional_int(value: object) -> int | None:
    """Convert config values into optional integers."""
    if value in (None, ""):
        return None
    return int(value)


def _load_market_data(config: dict[str, object]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load H1 bias data and M15 execution data from MT5."""
    data_config = config["data"]
    mt5_config = data_config.get("mt5", {})
    symbol = str(data_config["symbol"])
    months_back = int(data_config["months_back"])
    bias_timeframe = str(data_config["bias_timeframe"])
    execution_timeframe = str(data_config["execution_timeframe"])

    mt5_login = mt5_config.get("login")
    mt5_password = mt5_config.get("password")
    mt5_server = mt5_config.get("server")
    mt5_path = mt5_config.get("path")

    bias_data = fetch_mt5_history(
        symbol=symbol,
        timeframe=bias_timeframe,
        months_back=months_back,
        login=_optional_int(mt5_login),
        password=str(mt5_password) if mt5_password is not None else None,
        server=str(mt5_server) if mt5_server is not None else None,
        path=str(mt5_path) if mt5_path is not None else None,
    )
    execution_data = fetch_mt5_history(
        symbol=symbol,
        timeframe=execution_timeframe,
        months_back=months_back,
        login=_optional_int(mt5_login),
        password=str(mt5_password) if mt5_password is not None else None,
        server=str(mt5_server) if mt5_server is not None else None,
        path=str(mt5_path) if mt5_path is not None else None,
    )
    return bias_data, execution_data


def _attach_bias_to_execution(
    bias_frame: pd.DataFrame,
    execution_frame: pd.DataFrame,
    swing_lookback: int,
    structure_break: float,
) -> pd.DataFrame:
    """Compute H1 bias and map it onto the execution timeframe."""
    bias_labels = detect_swings(bias_frame, lookback=swing_lookback)
    bias_labels = detect_structure(bias_labels, min_break_pips=structure_break)
    bias_labels = determine_bias(bias_labels)[["timestamp", "bias", "bias_changed"]].copy()

    return pd.merge_asof(
        execution_frame.sort_values("timestamp"),
        bias_labels.sort_values("timestamp"),
        on="timestamp",
        direction="backward",
    )


def run_pipeline(config_path: str | Path = "config/strategy.yaml") -> dict[str, Path]:
    """Run the MVP detector-to-backtest pipeline using MT5 historical data."""
    config = load_simple_yaml(config_path)

    swing_lookback = int(config["swings"]["lookback"])
    structure_break = float(config["structure"]["min_break_pips"])
    sweep_threshold = float(config["liquidity"]["sweep_threshold_pips"])
    reference_swings = int(config["liquidity"]["reference_swings"])
    fvg_gap = float(config["fvg"]["min_gap_pips"])
    ob_displacement = float(config["order_block"]["min_displacement_pips"])
    stop_buffer = float(config["exit"]["stop_buffer_pips"])
    take_profit_rr = float(config["exit"]["take_profit_rr"])
    spread_pips = float(config["backtest"]["spread_pips"])
    conservative_same_candle = bool(config["backtest"]["conservative_same_candle_handling"])

    bias_data, execution_data = _load_market_data(config)
    execution_with_bias = _attach_bias_to_execution(
        bias_frame=bias_data,
        execution_frame=execution_data,
        swing_lookback=swing_lookback,
        structure_break=structure_break,
    )

    enriched = detect_swings(execution_with_bias, lookback=swing_lookback)
    enriched = detect_structure(enriched, min_break_pips=structure_break)
    enriched = detect_liquidity_sweeps(
        enriched,
        sweep_threshold_pips=sweep_threshold,
        max_reference_swings=reference_swings,
    )
    enriched = mark_fvg_mitigation(detect_fvg(enriched, min_gap_pips=fvg_gap))
    enriched = detect_order_blocks(
        enriched,
        min_displacement_pips=ob_displacement,
    )
    signals = generate_trade_signals(
        enriched,
        StrategyConfig(
            take_profit_rr=take_profit_rr,
            stop_buffer_pips=stop_buffer,
            prefer_fvg_over_ob=bool(config["entry"]["prefer_fvg_over_ob"]),
        ),
    )

    trades, equity_curve = run_backtest(
        signals,
        BacktestConfig(
            spread_pips=spread_pips,
            conservative_same_candle_handling=conservative_same_candle,
        ),
    )
    summary = summarize_trades(trades, equity_curve)
    return export_backtest_results(trades, equity_curve, summary, "outputs/reports")


if __name__ == "__main__":
    paths = run_pipeline()
    for name, path in paths.items():
        print(f"{name}: {path}")
