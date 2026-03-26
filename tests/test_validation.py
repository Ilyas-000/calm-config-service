import pytest

from src.validation import parse_yaml, validate_config


class TestParseYaml:
    def test_valid_yaml(self):
        raw = b"version: 1\ndatabase:\n  host: db.local\n  port: 5432\n"
        result = parse_yaml(raw)
        assert result["version"] == 1
        assert result["database"]["host"] == "db.local"

    def test_invalid_yaml(self):
        raw = b": :\n  - ][invalid"
        with pytest.raises(ValueError, match="Invalid YAML"):
            parse_yaml(raw)

    def test_non_mapping_yaml(self):
        raw = b"- item1\n- item2\n"
        with pytest.raises(ValueError, match="YAML root must be a mapping"):
            parse_yaml(raw)

    def test_empty_yaml(self):
        raw = b""
        with pytest.raises(ValueError, match="YAML root must be a mapping"):
            parse_yaml(raw)


class TestValidateConfig:
    def test_valid_config(self):
        data = {"database": {"host": "db.local", "port": 5432}}
        errors = validate_config(data)
        assert errors == []

    def test_missing_database(self):
        data = {"version": 1}
        errors = validate_config(data)
        assert len(errors) == 2
        assert any("database.host" in e for e in errors)
        assert any("database.port" in e for e in errors)

    def test_missing_host_only(self):
        data = {"database": {"port": 5432}}
        errors = validate_config(data)
        assert len(errors) == 1
        assert "database.host" in errors[0]

    def test_missing_port_only(self):
        data = {"database": {"host": "db.local"}}
        errors = validate_config(data)
        assert len(errors) == 1
        assert "database.port" in errors[0]

    def test_extra_fields_allowed(self):
        data = {
            "database": {"host": "db.local", "port": 5432},
            "features": {"enable_auth": True},
        }
        errors = validate_config(data)
        assert errors == []
