"""PostgreSQL connection pool management."""
from twisted.internet import defer
from twisted.python import log
from txpostgres import txpostgres

from src.infrastructure import settings

_pool = None


@defer.inlineCallbacks
def init_pool(min_connections=1, max_connections=5):
    """Create and start the connection pool. Called once at app startup."""
    global _pool
    _pool = txpostgres.ConnectionPool(
        None, min=min_connections, dsn=settings.get_dsn(),
    )
    yield _pool.start()
    log.msg("Database pool initialized")


def get_pool() -> txpostgres.ConnectionPool:
    """Return the active pool. Raises RuntimeError if not initialized."""
    if _pool is None:
        raise RuntimeError("Database pool is not initialized")
    return _pool
