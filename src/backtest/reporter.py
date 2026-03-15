"""Utilities to export backtest outputs to disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def _ensure_directory(path: Path) -> None:
    """Create the output directory when it does not exist."""
    path.mkdir(parents=True, exist_ok=True)


def _json_default(value: Any) -> Any:
    """Convert pandas and timestamp values into JSON-safe primitives."""
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def export_backtest_results(
    trades: pd.DataFrame,
    equity_curve: pd.DataFrame,
    summary: dict[str, Any],
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write core backtest outputs to the given directory."""
    base_path = Path(output_dir)
    _ensure_directory(base_path)

    trades_path = base_path / "trades.csv"
    equity_curve_path = base_path / "equity_curve.csv"
    summary_path = base_path / "summary.json"

    trades.to_csv(trades_path, index=False)
    equity_curve.to_csv(equity_curve_path, index=False)
    summary_path.write_text(
        json.dumps(summary, indent=2, default=_json_default),
        encoding="utf-8",
    )

    return {
        "trades": trades_path,
        "equity_curve": equity_curve_path,
        "summary": summary_path,
    }
