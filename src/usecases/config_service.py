"""Use cases for configuration management."""
from typing import Any, Optional

from twisted.internet import defer

from src.domain.exceptions import NotFoundError, TemplateRenderError, ValidationError
from src.domain.models import ConfigEntry, ConfigHistoryItem, CreateConfigResult
from src.domain.validators import parse_yaml, validate_config
from src.infrastructure.template_engine import render_templates
from src.repositories import config_repo


@defer.inlineCallbacks
def create_config(service: str, raw_body: bytes) -> CreateConfigResult:
    """Parse YAML, validate, persist. Returns result with assigned version."""
    data = parse_yaml(raw_body)

    errors = validate_config(data)
    if errors:
        raise ValidationError(errors)

    # version is part of YAML payload but stored as a DB column
    version = data.pop("version", None)
    if version is not None:
        if not isinstance(version, int) or version < 1:
            raise ValidationError(["version must be a positive integer"])

    entry = yield config_repo.save_config(service, data, version)

    defer.returnValue(CreateConfigResult(
        service=entry.service,
        version=entry.version,
    ))


@defer.inlineCallbacks
def fetch_config(service: str, version: Optional[int] = None,
                 template_vars: Optional[dict[str, str]] = None) -> ConfigEntry:
    """Fetch config by service/version. Renders Jinja2 templates if vars provided."""
    entry = yield config_repo.get_config(service, version)
    if entry is None:
        raise NotFoundError("No config for service '%s'" % service)

    if template_vars is not None:
        try:
            entry.payload = render_templates(entry.payload, template_vars)
        except Exception as exc:
            raise TemplateRenderError(str(exc))

    defer.returnValue(entry)


@defer.inlineCallbacks
def fetch_history(service: str) -> list[ConfigHistoryItem]:
    """Fetch version list for a service."""
    history = yield config_repo.get_history(service)
    if not history:
        raise NotFoundError("No config for service '%s'" % service)
    defer.returnValue(history)
