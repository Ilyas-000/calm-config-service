"""Query parameter parsing. BadRequestError avoids collision with ValueError (YAML errors)."""
from typing import Optional


class BadRequestError(Exception):
    """Malformed query parameter."""
    pass


def parse_version(request) -> Optional[int]:
    """Parse ?version=N. Returns None if absent, raises BadRequestError if invalid."""
    raw = request.args.get(b"version", [None])[0]
    if raw is None:
        return None
    try:
        return int(raw)
    except (ValueError, TypeError):
        raise BadRequestError("version must be an integer")


def parse_template_vars(request) -> Optional[dict[str, str]]:
    """Collect query params as Jinja2 variables when ?template=1 is set.

    Excludes 'version' and 'template' from the result.
    """
    if request.args.get(b"template", [None])[0] != b"1":
        return None
    variables = {}
    for key, values in request.args.items():
        name = key.decode() if isinstance(key, bytes) else key
        if name in ("version", "template"):
            continue
        variables[name] = values[0].decode() if isinstance(values[0], bytes) else values[0]
    return variables
