from typing import Any

import pytest
from jinja2 import UndefinedError
from jinja2.exceptions import SecurityError
from jinja2.sandbox import SandboxedEnvironment
from jinja2 import StrictUndefined


_jinja_env = SandboxedEnvironment(undefined=StrictUndefined)


def _render_value(value: Any, variables: dict[str, str]) -> Any:
    if isinstance(value, str):
        return _jinja_env.from_string(value).render(**variables)
    if isinstance(value, dict):
        return _render_template(value, variables)
    if isinstance(value, list):
        return [_render_value(item, variables) for item in value]
    return value


def _render_template(payload: dict, variables: dict) -> dict:
    """Mirror of src.api._render_template for isolated testing."""
    rendered = {}
    for key, value in payload.items():
        rendered[key] = _render_value(value, variables)
    return rendered


class TestRenderTemplate:
    def test_simple_substitution(self):
        payload = {"greeting": "Hello {{ user }}!"}
        result = _render_template(payload, {"user": "Alice"})
        assert result["greeting"] == "Hello Alice!"

    def test_nested_dict(self):
        payload = {"outer": {"inner": "{{ val }}"}}
        result = _render_template(payload, {"val": "test"})
        assert result["outer"]["inner"] == "test"

    def test_no_template_markers(self):
        payload = {"key": "plain value"}
        result = _render_template(payload, {"user": "Alice"})
        assert result["key"] == "plain value"

    def test_non_string_values_preserved(self):
        payload = {"count": 42, "flag": True, "name": "{{ user }}"}
        result = _render_template(payload, {"user": "Bob"})
        assert result["count"] == 42
        assert result["flag"] is True
        assert result["name"] == "Bob"

    def test_list_values(self):
        payload = {"items": ["{{ a }}", "static", "{{ b }}"]}
        result = _render_template(payload, {"a": "x", "b": "y"})
        assert result["items"] == ["x", "static", "y"]

    def test_dict_inside_list(self):
        payload = {"servers": [{"host": "{{ h }}", "port": 80}]}
        result = _render_template(payload, {"h": "example.com"})
        assert result["servers"] == [{"host": "example.com", "port": 80}]

    def test_undefined_variable_raises(self):
        payload = {"msg": "{{ undefined_var }}"}
        with pytest.raises(UndefinedError):
            _render_template(payload, {})

    def test_sandbox_blocks_dangerous_access(self):
        payload = {"exploit": "{{ ''.__class__.__mro__ }}"}
        with pytest.raises(SecurityError):
            _render_template(payload, {})
