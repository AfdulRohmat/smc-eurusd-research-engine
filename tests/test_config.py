"""Tests for simple config loading."""

from __future__ import annotations

from src.config import load_simple_yaml


def test_load_simple_yaml_parses_nested_values(tmp_path) -> None:
    path = tmp_path / "strategy.yaml"
    path.write_text(
        "\n".join(
            [
                "symbol: EURUSD",
                "risk:",
                "  risk_per_trade_pct: 0.5",
                "  max_trades_per_day: 1",
                "entry:",
                "  prefer_fvg_over_ob: true",
            ]
        ),
        encoding="utf-8",
    )

    config = load_simple_yaml(path)

    assert config["symbol"] == "EURUSD"
    assert config["risk"]["risk_per_trade_pct"] == 0.5
    assert config["risk"]["max_trades_per_day"] == 1
    assert config["entry"]["prefer_fvg_over_ob"] is True
