from __future__ import annotations

import json
from typing import Any

from jinja2.sandbox import SandboxedEnvironment
from jinja2 import StrictUndefined
from klein import Klein
from twisted.internet import defer
from twisted.web.http import Request

from src import db
from src.validation import parse_yaml, validate_config

import psycopg2


app = Klein()

_jinja_env = SandboxedEnvironment(undefined=StrictUndefined)


def _json_response(request: Request, data: Any, code: int = 200) -> bytes:
    request.setResponseCode(code)
    request.setHeader(b"content-type", b"application/json")
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def _error_response(request: Request, code: int, message: str, details: str = "") -> bytes:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return _json_response(request, body, code)


def _render_value(value: Any, variables: dict[str, str]) -> Any:
    """Render a single value recursively."""
    if isinstance(value, str):
        return _jinja_env.from_string(value).render(**variables)
    if isinstance(value, dict):
        return _render_template(value, variables)
    if isinstance(value, list):
        return [_render_value(item, variables) for item in value]
    return value


def _render_template(payload: dict[str, Any], variables: dict[str, str]) -> dict[str, Any]:
    """Recursively render string values through Jinja2 sandbox."""
    rendered: dict[str, Any] = {}
    for key, value in payload.items():
        if isinstance(value, str):
            tmpl = _jinja_env.from_string(value)
            rendered[key] = tmpl.render(**variables)
        elif isinstance(value, dict):
            rendered[key] = _render_template(value, variables)
        elif isinstance(value, list):
            rendered[key] = [_render_value(item, variables) for item in value]
        else:
            rendered[key] = value
    return rendered


@app.route("/config/<service>", methods=["POST"])
@defer.inlineCallbacks
def post_config(request: Request, service: str):
    content_type = (request.getHeader("content-type") or "").lower().split(";")[0].strip()
    if content_type not in ("application/x-yaml", "text/yaml", "text/x-yaml"):
        defer.returnValue(_error_response(
            request, 400, "Bad Content-Type",
            "Expected application/x-yaml or text/yaml",
        ))

    raw_body = request.content.read()
    try:
        data = parse_yaml(raw_body)
    except ValueError as exc:
        defer.returnValue(_error_response(request, 400, "Invalid YAML", str(exc)))

    errors = validate_config(data)
    if errors:
        defer.returnValue(_error_response(request, 422, "Validation failed", "; ".join(errors)))

    version = data.pop("version", None)
    if version is not None:
        if not isinstance(version, int) or version < 1:
            defer.returnValue(_error_response(request, 422, "Validation failed", "version must be a positive integer"))

    try:
        entry = yield db.save_config(service, data, version)
    except psycopg2.IntegrityError as exc:
        defer.returnValue(_error_response(request, 409, "Conflict", str(exc)))
    except Exception as exc:
        defer.returnValue(_error_response(request, 500, "Internal error", str(exc)))

    defer.returnValue(_json_response(request, {
        "service": entry.service,
        "version": entry.version,
        "status": "saved",
    }, 201))


@app.route("/config/<service>", methods=["GET"])
@defer.inlineCallbacks
def get_config(request: Request, service: str):
    version_param = request.args.get(b"version", [None])[0]
    version: int | None = None
    if version_param:
        try:
            version = int(version_param)
        except (ValueError, TypeError):
            defer.returnValue(_error_response(request, 400, "Bad request", "version must be an integer"))

    entry = yield db.get_config(service, version)
    if entry is None:
        defer.returnValue(_error_response(request, 404, "Not found", f"No config for service '{service}'"))

    payload = entry.payload

    template_param = request.args.get(b"template", [None])[0]
    if template_param == b"1":
        # Collect all query params except 'version' and 'template' as Jinja2 variables
        variables: dict[str, str] = {}
        for key, values in request.args.items():
            k = key.decode("utf-8") if isinstance(key, bytes) else key
            if k in ("version", "template"):
                continue
            v = values[0].decode("utf-8") if isinstance(values[0], bytes) else values[0]
            variables[k] = v
        try:
            payload = _render_template(payload, variables)
        except Exception as exc:
            defer.returnValue(_error_response(request, 400, "Template error", str(exc)))

    defer.returnValue(_json_response(request, payload))


@app.route("/config/<service>/history", methods=["GET"])
@defer.inlineCallbacks
def get_history(request: Request, service: str):
    history = yield db.get_history(service)
    if not history:
        defer.returnValue(_error_response(request, 404, "Not found", f"No config for service '{service}'"))
    defer.returnValue(_json_response(request, history))
