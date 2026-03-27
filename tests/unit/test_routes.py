import json
from unittest.mock import MagicMock

import pytest
from twisted.internet.defer import Deferred

from src.domain.exceptions import NotFoundError, ValidationError
from src.domain.models import ConfigEntry, ConfigHistoryItem, CreateConfigResult


def _make_request(body: bytes | None = None) -> MagicMock:
    request = MagicMock()
    request.args = {}

    response_code = [200]
    response_headers = {}

    def set_response_code(code: int) -> None:
        response_code[0] = code

    def set_header(key: bytes, value: bytes) -> None:
        response_headers[key] = value

    request.setResponseCode = set_response_code
    request.setHeader = set_header
    request.response_code = response_code
    request.response_headers = response_headers

    content = MagicMock()
    content.read.return_value = body or b""
    request.content = content
    return request


def _unwrap_result(value: Deferred | bytes) -> bytes:
    if isinstance(value, Deferred):
        resolved: list[bytes] = []
        failed: list[object] = []
        value.addCallbacks(resolved.append, failed.append)
        assert value.called, "Deferred was not resolved synchronously"
        if failed:
            failed[0].raiseException()
        return resolved[0]
    return value


def _parse_json_response(value: Deferred | bytes) -> dict:
    return json.loads(_unwrap_result(value).decode("utf-8"))


def test_post_config_happy_path_returns_201(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import post_config

    monkeypatch.setattr(
        "src.api.routes.create_config",
        lambda service, raw_body: CreateConfigResult(service=service, version=1),
    )

    request = _make_request(body=b"database:\n  host: db.local\n  port: 5432\n")
    body = _parse_json_response(post_config(request, "chat"))

    assert request.response_code[0] == 201
    assert body == {"service": "chat", "version": 1, "status": "saved"}


def test_post_config_invalid_yaml_returns_400(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import post_config

    def _raise_invalid_yaml(service, raw_body):
        raise ValueError("Invalid YAML: parse error")

    monkeypatch.setattr("src.api.routes.create_config", _raise_invalid_yaml)

    request = _make_request(body=b": :\n ][")
    body = _parse_json_response(post_config(request, "chat"))

    assert request.response_code[0] == 400
    assert body["error"]["code"] == 400


def test_post_config_validation_error_returns_422(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import post_config

    def _raise_validation(service, raw_body):
        raise ValidationError(["Missing required field: database.host"])

    monkeypatch.setattr("src.api.routes.create_config", _raise_validation)

    request = _make_request(body=b"version: 1\n")
    body = _parse_json_response(post_config(request, "chat"))

    assert request.response_code[0] == 422
    assert body["error"]["code"] == 422


def test_get_config_latest_returns_200(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import get_config

    captured = {}

    from datetime import datetime

    def _fetch(service, version, template_vars):
        captured["service"] = service
        captured["version"] = version
        captured["template_vars"] = template_vars
        return ConfigEntry(
            service=service, version=1,
            payload={"database": {"host": "db.local", "port": 5432}},
            created_at=datetime(2025, 8, 19, 12, 0, 0),
        )

    monkeypatch.setattr("src.api.routes.fetch_config", _fetch)

    request = _make_request()
    body = _parse_json_response(get_config(request, "chat"))

    assert request.response_code[0] == 200
    assert body["database"]["host"] == "db.local"
    assert captured == {"service": "chat", "version": None, "template_vars": None}


def test_get_config_with_version_and_template_vars(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import get_config

    captured = {}

    from datetime import datetime

    def _fetch(service, version, template_vars):
        captured["service"] = service
        captured["version"] = version
        captured["template_vars"] = template_vars
        return ConfigEntry(
            service=service, version=2,
            payload={"welcome_message": "Hello Alice!"},
            created_at=datetime(2025, 8, 19, 12, 0, 0),
        )

    monkeypatch.setattr("src.api.routes.fetch_config", _fetch)

    request = _make_request()
    request.args = {b"version": [b"2"], b"template": [b"1"], b"user": [b"Alice"]}
    body = _parse_json_response(get_config(request, "chat"))

    assert request.response_code[0] == 200
    assert body["welcome_message"] == "Hello Alice!"
    assert captured == {"service": "chat", "version": 2, "template_vars": {"user": "Alice"}}


def test_get_config_not_found_returns_404(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import get_config

    def _raise_not_found(service, version, template_vars):
        raise NotFoundError("No config for service 'chat'")

    monkeypatch.setattr("src.api.routes.fetch_config", _raise_not_found)

    request = _make_request()
    body = _parse_json_response(get_config(request, "chat"))

    assert request.response_code[0] == 404
    assert body["error"]["code"] == 404


def test_get_history_happy_path_returns_200(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import get_history

    from datetime import datetime

    monkeypatch.setattr(
        "src.api.routes.fetch_history",
        lambda service: [ConfigHistoryItem(version=1, created_at=datetime(2025, 8, 19, 12, 0, 0))],
    )

    request = _make_request()
    body = _parse_json_response(get_history(request, "chat"))

    assert request.response_code[0] == 200
    assert body == [{"version": 1, "created_at": "2025-08-19T12:00:00"}]


def test_get_history_not_found_returns_404(monkeypatch: pytest.MonkeyPatch):
    from src.api.routes import get_history

    def _raise_not_found(service):
        raise NotFoundError("No config for service 'chat'")

    monkeypatch.setattr("src.api.routes.fetch_history", _raise_not_found)

    request = _make_request()
    body = _parse_json_response(get_history(request, "chat"))

    assert request.response_code[0] == 404
    assert body["error"]["code"] == 404
