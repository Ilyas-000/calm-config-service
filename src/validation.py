from __future__ import annotations

from typing import Any

import yaml


REQUIRED_FIELDS: list[str] = [
    "database.host",
    "database.port",
]


def parse_yaml(raw: bytes) -> dict[str, Any]:
    """Parse raw bytes as YAML. Raises ValueError on invalid input."""
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML: {exc}")

    if not isinstance(data, dict):
        raise ValueError("YAML root must be a mapping")

    return data


def validate_config(data: dict[str, Any]) -> list[str]:
    """Return list of missing required field paths. Empty list = valid."""
    errors: list[str] = []
    for field_path in REQUIRED_FIELDS:
        parts = field_path.split(".")
        current: Any = data
        for part in parts:
            if not isinstance(current, dict) or part not in current:
                errors.append(f"Missing required field: {field_path}")
                break
            current = current[part]
    return errors
