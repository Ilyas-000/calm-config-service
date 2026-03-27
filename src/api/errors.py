"""Exception-to-HTTP mapping and error handling decorator."""
from functools import wraps

from twisted.internet import defer
from twisted.python import log

from src.api.params import BadRequestError
from src.api.responses import error_response
from src.domain.exceptions import NotFoundError, TemplateRenderError, ValidationError

# Exception -> (HTTP code, short message).
# Order matters: first match wins, so more specific types go first.
EXCEPTION_MAP = {
    BadRequestError: (400, "Bad request"),
    ValueError: (400, "Invalid YAML"),
    ValidationError: (422, "Validation failed"),
    NotFoundError: (404, "Not found"),
    TemplateRenderError: (400, "Template error"),
}


def handle_errors(fn):
    """Decorator that catches exceptions and returns structured error responses."""
    @wraps(fn)
    @defer.inlineCallbacks
    def wrapper(request, *args, **kwargs):
        try:
            result = yield defer.maybeDeferred(fn, request, *args, **kwargs)
            defer.returnValue(result)
        except Exception as exc:
            for exc_type, (code, message) in EXCEPTION_MAP.items():
                if isinstance(exc, exc_type):
                    # ValidationError carries a list of field errors per TZ requirement
                    details = exc.errors if isinstance(exc, ValidationError) else str(exc)
                    defer.returnValue(error_response(request, code, message, details))
            log.err(exc, "Unhandled error")
            defer.returnValue(error_response(request, 500, "Internal error", str(exc)))
    return wrapper
