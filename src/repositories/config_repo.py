"""Repository for configurations table."""
import json
from typing import Any, Optional

import psycopg2
from twisted.internet import defer

from src.domain.models import ConfigEntry, ConfigHistoryItem
from src.infrastructure.database import get_pool

# Race condition: concurrent INSERTs can read the same MAX(version) and conflict
# on UNIQUE(service, version). A proper fix is pg advisory lock or per-service sequence.
# Retry is simpler and sufficient under moderate load.
_MAX_AUTO_VERSION_RETRIES = 3


@defer.inlineCallbacks
def save_config(service: str, payload: dict[str, Any], version: Optional[int] = None) -> ConfigEntry:
    """Insert config, return saved entry. Auto-increments version if not specified."""
    pool = get_pool()
    payload_json = json.dumps(payload)

    if version is not None:
        rows = yield pool.runQuery(
            "INSERT INTO configurations (service, version, payload) "
            "VALUES (%s, %s, %s) RETURNING version, created_at",
            (service, version, payload_json),
        )
    else:
        for attempt in range(_MAX_AUTO_VERSION_RETRIES):
            try:
                rows = yield pool.runQuery(
                    "INSERT INTO configurations (service, version, payload) "
                    "VALUES (%s, "
                    "COALESCE((SELECT MAX(version) FROM configurations WHERE service = %s), 0) + 1, "
                    "%s) RETURNING version, created_at",
                    (service, service, payload_json),
                )
                break
            except psycopg2.IntegrityError:
                if attempt == _MAX_AUTO_VERSION_RETRIES - 1:
                    raise

    defer.returnValue(ConfigEntry(
        service=service,
        version=rows[0][0],
        payload=json.loads(payload_json),
        created_at=rows[0][1],
    ))


@defer.inlineCallbacks
def get_config(service: str, version: Optional[int] = None) -> Optional[ConfigEntry]:
    """Fetch one config: specific version or latest."""
    pool = get_pool()

    if version is not None:
        rows = yield pool.runQuery(
            "SELECT service, version, payload, created_at "
            "FROM configurations WHERE service = %s AND version = %s",
            (service, version),
        )
    else:
        rows = yield pool.runQuery(
            "SELECT service, version, payload, created_at "
            "FROM configurations WHERE service = %s "
            "ORDER BY version DESC LIMIT 1",
            (service,),
        )

    if not rows:
        defer.returnValue(None)

    row = rows[0]
    payload = row[2] if isinstance(row[2], dict) else json.loads(row[2])
    defer.returnValue(ConfigEntry(
        service=row[0],
        version=row[1],
        payload=payload,
        created_at=row[3],
    ))


@defer.inlineCallbacks
def get_history(service: str) -> list[ConfigHistoryItem]:
    """Fetch all versions for a service, ordered ascending."""
    pool = get_pool()
    rows = yield pool.runQuery(
        "SELECT version, created_at FROM configurations "
        "WHERE service = %s ORDER BY version ASC",
        (service,),
    )
    defer.returnValue([
        ConfigHistoryItem(version=row[0], created_at=row[1])
        for row in rows
    ])
