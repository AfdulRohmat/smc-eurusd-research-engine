"""Configuration helpers for the SMC EURUSD research engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _coerce_scalar(value: str) -> Any:
    """Convert simple YAML-like scalar strings into Python values."""
    stripped = value.strip()
    lowered = stripped.lower()

    if lowered in {"true", "false"}:
        return lowered == "true"

    if stripped.startswith(("'", '"')) and stripped.endswith(("'", '"')) and len(stripped) >= 2:
        return stripped[1:-1]

    try:
        if "." in stripped:
            return float(stripped)
        return int(stripped)
    except ValueError:
        return stripped


def load_simple_yaml(path: str | Path) -> dict[str, Any]:
    """Load a minimal nested YAML subset used by the project config.

    Supported subset:
    - top-level and nested mappings
    - scalar values: strings, ints, floats, booleans
    """
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]

    for raw_line in lines:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()
        if ":" not in line:
            raise ValueError(f"Invalid config line: {raw_line}")

        key, raw_value = line.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()

        while stack and indent <= stack[-1][0]:
            stack.pop()

        current = stack[-1][1]

        if raw_value == "":
            child: dict[str, Any] = {}
            current[key] = child
            stack.append((indent, child))
        else:
            current[key] = _coerce_scalar(raw_value)

    return root
