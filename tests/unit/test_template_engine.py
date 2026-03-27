import pytest
from jinja2.exceptions import SecurityError

from src.infrastructure.template_engine import render_templates


def test_render_templates_substitutes_values_recursively():
    payload = {"welcome": "Hello {{ user }}!", "servers": [{"host": "{{ host }}", "port": 80}]}
    result = render_templates(payload, {"user": "Alice", "host": "db.local"})
    assert result["welcome"] == "Hello Alice!"
    assert result["servers"] == [{"host": "db.local", "port": 80}]


def test_render_templates_blocks_unsafe_template_access():
    payload = {"exploit": "{{ ''.__class__.__mro__ }}"}
    with pytest.raises(SecurityError):
        render_templates(payload, {})
