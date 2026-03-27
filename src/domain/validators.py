"""YAML parsing and config validation rules."""
from typing import Any

import yaml

REQUIRED_FIELDS = [
    "database.host",
    "database.port",
]


def parse_yaml(raw: bytes) -> dict[str, Any]:
    """Parse raw bytes as YAML dict. Raises ValueError on bad input."""
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML: %s" % exc)

    if not isinstance(data, dict):
        raise ValueError("YAML root must be a mapping")

    return data


def validate_config(data: dict[str, Any]) -> list[str]:
    """Check required fields by dot-path. Returns list of errors."""
    errors = []
    for field_path in REQUIRED_FIELDS:
        parts = field_path.split(".")
        current = data
        for part in parts:
            if not isinstance(current, dict) or part not in current:
                errors.append("Missing required field: %s" % field_path)
                break
            current = current[part]
    return errors
