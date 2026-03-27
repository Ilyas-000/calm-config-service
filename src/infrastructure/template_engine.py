"""Jinja2 template rendering with sandbox protection."""
from typing import Any

from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

_jinja_env = SandboxedEnvironment(undefined=StrictUndefined)


def render_value(value: Any, variables: dict[str, str]) -> Any:
    """Render a single value recursively."""
    if isinstance(value, str):
        return _jinja_env.from_string(value).render(**variables)
    if isinstance(value, dict):
        return render_templates(value, variables)
    if isinstance(value, list):
        return [render_value(item, variables) for item in value]
    return value


def render_templates(payload: dict[str, Any], variables: dict[str, str]) -> dict[str, Any]:
    """Render all string values in payload through Jinja2 sandbox."""
    rendered = {}
    for key, value in payload.items():
        rendered[key] = render_value(value, variables)
    return rendered
