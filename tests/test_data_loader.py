"""Tests for MT5 data loader helpers."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import pytest

from src.data.loader import _normalize_rates, _resolve_timeframe, fetch_mt5_history


class _FakeMt5:
    TIMEFRAME_M15 = 15
    TIMEFRAME_H1 = 60

    def __init__(self) -> None:
        self._last_error = (0, "ok")

    def last_error(self) -> tuple[int, str]:
        return self._last_error


def test_resolve_timeframe_maps_supported_values() -> None:
    mt5 = _FakeMt5()

    assert _resolve_timeframe(mt5, "M15") == 15
    assert _resolve_timeframe(mt5, "h1") == 60


def test_resolve_timeframe_rejects_unknown_value() -> None:
    with pytest.raises(ValueError, match="Unsupported timeframe"):
        _resolve_timeframe(_FakeMt5(), "M2")


def test_normalize_rates_returns_canonical_columns() -> None:
    rates = [
        {
            "time": 1735689600,
            "open": 1.1,
            "high": 1.2,
            "low": 1.0,
            "close": 1.15,
            "tick_volume": 100,
            "spread": 8,
            "real_volume": 0,
        }
    ]

    frame = _normalize_rates(rates)

    assert list(frame.columns) == [
        "timestamp",
        "open",
        "high",
        "low",
        "close",
        "tick_volume",
        "spread",
        "real_volume",
    ]
    assert pd.api.types.is_datetime64tz_dtype(frame["timestamp"])


def test_fetch_mt5_history_rejects_invalid_months_back() -> None:
    with pytest.raises(ValueError, match="months_back"):
        fetch_mt5_history(
            symbol="EURUSD",
            timeframe="M15",
            months_back=0,
            initialize=False,
            shutdown=False,
            end_time=datetime.now(timezone.utc),
        )
