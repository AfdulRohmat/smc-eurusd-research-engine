"""SMC strategy orchestration for setup and signal generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS: tuple[str, ...] = (
    "high",
    "low",
    "close",
    "bias",
    "bullish_bos",
    "bearish_bos",
    "bullish_sweep",
    "bearish_sweep",
    "bullish_fvg",
    "bearish_fvg",
    "fvg_lower",
    "fvg_upper",
    "fvg_midpoint",
    "fvg_is_mitigated",
    "bullish_ob",
    "bearish_ob",
    "ob_lower",
    "ob_upper",
    "ob_midpoint",
)


@dataclass(frozen=True)
class StrategyConfig:
    """Configuration for the MVP SMC strategy orchestrator."""

    take_profit_rr: float = 1.5
    stop_buffer_pips: float = 0.5
    pip_size: float = 0.0001
    prefer_fvg_over_ob: bool = True
    require_unmitigated_fvg: bool = True


def _validate_columns(frame: pd.DataFrame, required: Iterable[str]) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"DataFrame is missing required columns: {joined}")


def _validate_config(config: StrategyConfig) -> None:
    """Validate strategy configuration."""
    if config.take_profit_rr <= 0:
        raise ValueError("take_profit_rr must be greater than zero")
    if config.stop_buffer_pips < 0:
        raise ValueError("stop_buffer_pips must be non-negative")
    if config.pip_size <= 0:
        raise ValueError("pip_size must be greater than zero")


def _pick_zone(
    data: pd.DataFrame,
    direction: str,
    current_index: int,
    prefer_fvg_over_ob: bool,
    require_unmitigated_fvg: bool,
) -> tuple[str | None, float | None, float | None, float | None]:
    """Select the nearest eligible FVG or OB zone before the signal candle."""
    search_order = ("fvg", "ob") if prefer_fvg_over_ob else ("ob", "fvg")

    for zone_type in search_order:
        if zone_type == "fvg":
            if direction == "bullish":
                mask = data["bullish_fvg"]
            else:
                mask = data["bearish_fvg"]

            candidates = data.loc[: current_index - 1].loc[mask.loc[: current_index - 1]]
            if require_unmitigated_fvg:
                candidates = candidates.loc[~candidates["fvg_is_mitigated"]]

            if not candidates.empty:
                zone = candidates.iloc[-1]
                return (
                    "fvg",
                    float(zone["fvg_lower"]),
                    float(zone["fvg_upper"]),
                    float(zone["fvg_midpoint"]),
                )

        if zone_type == "ob":
            if direction == "bullish":
                mask = data["bullish_ob"]
            else:
                mask = data["bearish_ob"]

            candidates = data.loc[: current_index - 1].loc[mask.loc[: current_index - 1]]
            if not candidates.empty:
                zone = candidates.iloc[-1]
                return (
                    "ob",
                    float(zone["ob_lower"]),
                    float(zone["ob_upper"]),
                    float(zone["ob_midpoint"]),
                )

    return (None, None, None, None)


def generate_trade_signals(
    data: pd.DataFrame,
    config: StrategyConfig | None = None,
) -> pd.DataFrame:
    """Generate long and short trade signals from labelled detector outputs.

    v1 rules:
    - bullish setup requires bullish bias, bullish sweep, and bullish BOS
    - bearish setup requires bearish bias, bearish sweep, and bearish BOS
    - nearest prior FVG is preferred, with OB fallback
    - entry is placed at zone midpoint
    - stop is beyond sweep extreme with configurable pip buffer
    - target uses fixed RR
    """
    strategy_config = config or StrategyConfig()
    _validate_columns(data, REQUIRED_COLUMNS)
    _validate_config(strategy_config)

    result = data.copy()
    buffer_size = strategy_config.stop_buffer_pips * strategy_config.pip_size

    signal = pd.Series(pd.NA, index=result.index, dtype="object")
    setup_valid = pd.Series(False, index=result.index, dtype="bool")
    entry_price = pd.Series(pd.NA, index=result.index, dtype="Float64")
    stop_loss = pd.Series(pd.NA, index=result.index, dtype="Float64")
    take_profit = pd.Series(pd.NA, index=result.index, dtype="Float64")
    risk_amount = pd.Series(pd.NA, index=result.index, dtype="Float64")
    zone_source = pd.Series(pd.NA, index=result.index, dtype="object")
    zone_lower = pd.Series(pd.NA, index=result.index, dtype="Float64")
    zone_upper = pd.Series(pd.NA, index=result.index, dtype="Float64")

    for position in range(len(result)):
        current_bias = result["bias"].iloc[position]
        bullish_setup = (
            current_bias == "bullish"
            and bool(result["bullish_sweep"].iloc[position])
            and bool(result["bullish_bos"].iloc[position])
        )
        bearish_setup = (
            current_bias == "bearish"
            and bool(result["bearish_sweep"].iloc[position])
            and bool(result["bearish_bos"].iloc[position])
        )

        if bullish_setup:
            source, selected_lower, selected_upper, midpoint = _pick_zone(
                data=result,
                direction="bullish",
                current_index=position,
                prefer_fvg_over_ob=strategy_config.prefer_fvg_over_ob,
                require_unmitigated_fvg=strategy_config.require_unmitigated_fvg,
            )
            if source is None or midpoint is None:
                continue

            signal.iloc[position] = "buy"
            setup_valid.iloc[position] = True
            entry_price.iloc[position] = midpoint
            zone_source.iloc[position] = source
            zone_lower.iloc[position] = selected_lower
            zone_upper.iloc[position] = selected_upper

            stop = float(result["low"].iloc[position]) - buffer_size
            risk = midpoint - stop
            if risk <= 0:
                continue
            stop_loss.iloc[position] = stop
            risk_amount.iloc[position] = risk
            take_profit.iloc[position] = midpoint + (risk * strategy_config.take_profit_rr)

        elif bearish_setup:
            source, selected_lower, selected_upper, midpoint = _pick_zone(
                data=result,
                direction="bearish",
                current_index=position,
                prefer_fvg_over_ob=strategy_config.prefer_fvg_over_ob,
                require_unmitigated_fvg=strategy_config.require_unmitigated_fvg,
            )
            if source is None or midpoint is None:
                continue

            signal.iloc[position] = "sell"
            setup_valid.iloc[position] = True
            entry_price.iloc[position] = midpoint
            zone_source.iloc[position] = source
            zone_lower.iloc[position] = selected_lower
            zone_upper.iloc[position] = selected_upper

            stop = float(result["high"].iloc[position]) + buffer_size
            risk = stop - midpoint
            if risk <= 0:
                continue
            stop_loss.iloc[position] = stop
            risk_amount.iloc[position] = risk
            take_profit.iloc[position] = midpoint - (risk * strategy_config.take_profit_rr)

    result["signal"] = signal
    result["setup_valid"] = setup_valid
    result["entry_price"] = entry_price
    result["stop_loss"] = stop_loss
    result["take_profit"] = take_profit
    result["risk_amount"] = risk_amount
    result["zone_source"] = zone_source
    result["zone_lower"] = zone_lower
    result["zone_upper"] = zone_upper
    return result
