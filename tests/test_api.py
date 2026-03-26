import pytest
from jinja2 import UndefinedError
from jinja2.exceptions import SecurityError
from jinja2.sandbox import SandboxedEnvironment
from jinja2 import StrictUndefined


_jinja_env = SandboxedEnvironment(undefined=StrictUndefined)


def _render_template(payload: dict, variables: dict) -> dict:
    """Mirror of src.api._render_template for isolated testing."""
    rendered = {}
    for key, value in payload.items():
        if isinstance(value, str):
            tmpl = _jinja_env.from_string(value)
            rendered[key] = tmpl.render(**variables)
        elif isinstance(value, dict):
            rendered[key] = _render_template(value, variables)
        elif isinstance(value, list):
            rendered[key] = [
                _jinja_env.from_string(item).render(**variables) if isinstance(item, str) else item
                for item in value
            ]
        else:
            rendered[key] = value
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

    def test_undefined_variable_raises(self):
        payload = {"msg": "{{ undefined_var }}"}
        with pytest.raises(UndefinedError):
            _render_template(payload, {})

    def test_sandbox_blocks_dangerous_access(self):
        payload = {"exploit": "{{ ''.__class__.__mro__ }}"}
        with pytest.raises(SecurityError):
            _render_template(payload, {})
