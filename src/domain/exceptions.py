"""Domain-level exceptions. Mapped to HTTP codes in api/errors.py."""


class ValidationError(Exception):
    """Config payload is missing required fields or has invalid values."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


class NotFoundError(Exception):
    """Requested config or service does not exist."""
    pass


class TemplateRenderError(Exception):
    """Jinja2 template rendering failed (undefined variable, sandbox violation, etc)."""
    pass
