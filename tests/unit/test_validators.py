import pytest

from src.domain.validators import parse_yaml, validate_config


def test_parse_yaml_valid_and_required_fields_present():
    raw = b"version: 1\ndatabase:\n  host: db.local\n  port: 5432\n"
    parsed = parse_yaml(raw)
    assert validate_config(parsed) == []


def test_parse_yaml_invalid_raises_value_error():
    with pytest.raises(ValueError, match="Invalid YAML"):
        parse_yaml(b": :\n  - ][invalid")


def test_validate_config_missing_required_fields():
    errors = validate_config({"version": 1})
    assert len(errors) == 2
    assert any("database.host" in item for item in errors)
    assert any("database.port" in item for item in errors)
