"""MT5 historical data loading utilities."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd


TIMEFRAME_MAP: dict[str, str] = {
    "M1": "TIMEFRAME_M1",
    "M5": "TIMEFRAME_M5",
    "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30",
    "H1": "TIMEFRAME_H1",
    "H4": "TIMEFRAME_H4",
    "D1": "TIMEFRAME_D1",
}


def _import_mt5() -> Any:
    """Import MetaTrader5 lazily so local tests do not require the package."""
    try:
        import MetaTrader5 as mt5  # type: ignore
    except ImportError as error:
        raise RuntimeError(
            "MetaTrader5 package is not installed. Install `MetaTrader5` in your environment first."
        ) from error
    return mt5


def _resolve_timeframe(mt5: Any, timeframe: str) -> int:
    """Resolve human-readable timeframe into MT5 constant."""
    normalized = timeframe.upper()
    if normalized not in TIMEFRAME_MAP:
        supported = ", ".join(sorted(TIMEFRAME_MAP))
        raise ValueError(f"Unsupported timeframe `{timeframe}`. Supported: {supported}")

    constant_name = TIMEFRAME_MAP[normalized]
    return int(getattr(mt5, constant_name))


def _normalize_rates(rates: Any) -> pd.DataFrame:
    """Convert MT5 rate output into canonical OHLC dataframe."""
    if rates is None or len(rates) == 0:
        return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"])

    frame = pd.DataFrame(rates)
    frame["timestamp"] = pd.to_datetime(frame["time"], unit="s", utc=True)
    columns = ["timestamp", "open", "high", "low", "close"]

    optional_columns = [column for column in ("tick_volume", "spread", "real_volume") if column in frame.columns]
    result = frame[columns + optional_columns].copy()
    result = result.sort_values("timestamp").drop_duplicates(subset=["timestamp"]).reset_index(drop=True)
    return result


def initialize_mt5(
    *,
    login: int | None = None,
    password: str | None = None,
    server: str | None = None,
    path: str | None = None,
) -> Any:
    """Initialize MT5 terminal connection and return the imported module."""
    mt5 = _import_mt5()

    initialize_kwargs: dict[str, Any] = {}
    if path:
        initialize_kwargs["path"] = path
    if login is not None:
        initialize_kwargs["login"] = login
    if password is not None:
        initialize_kwargs["password"] = password
    if server is not None:
        initialize_kwargs["server"] = server

    if not mt5.initialize(**initialize_kwargs):
        error_code, error_message = mt5.last_error()
        raise RuntimeError(f"MT5 initialize failed: {error_code} {error_message}")

    return mt5


def shutdown_mt5(mt5: Any) -> None:
    """Close MT5 connection."""
    mt5.shutdown()


def fetch_mt5_history(
    symbol: str,
    timeframe: str,
    *,
    months_back: int = 6,
    end_time: datetime | None = None,
    login: int | None = None,
    password: str | None = None,
    server: str | None = None,
    path: str | None = None,
    initialize: bool = True,
    shutdown: bool = True,
) -> pd.DataFrame:
    """Fetch historical OHLC data from MT5 for the requested lookback window."""
    if months_back < 1:
        raise ValueError("months_back must be at least 1")

    mt5 = initialize_mt5(login=login, password=password, server=server, path=path) if initialize else _import_mt5()

    resolved_timeframe = _resolve_timeframe(mt5, timeframe)
    utc_end = end_time.astimezone(timezone.utc) if end_time is not None else datetime.now(timezone.utc)
    utc_start = utc_end - timedelta(days=30 * months_back)

    try:
        rates = mt5.copy_rates_range(symbol, resolved_timeframe, utc_start, utc_end)
        if rates is None:
            error_code, error_message = mt5.last_error()
            raise RuntimeError(f"MT5 copy_rates_range failed: {error_code} {error_message}")
        return _normalize_rates(rates)
    finally:
        if initialize and shutdown:
            shutdown_mt5(mt5)
