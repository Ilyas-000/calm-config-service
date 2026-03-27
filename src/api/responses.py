"""HTTP response formatting helpers."""
import json
from typing import Any


def json_response(request: Any, data: Any, code: int = 200) -> bytes:
    """Serialize data to JSON and set response headers."""
    request.setResponseCode(code)
    request.setHeader(b"content-type", b"application/json")
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def error_response(request: Any, code: int, message: str,
                    details: str | list[str] = "") -> bytes:
    """Structured error response. Details can be a string or list (for validation errors)."""
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return json_response(request, body, code)
