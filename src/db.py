from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from twisted.internet import defer
from txpostgres import txpostgres

from src import settings
from src.models import ConfigEntry


_pool: txpostgres.ConnectionPool | None = None

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


def _dsn() -> str:
    return (
        f"host={settings.DB_HOST} "
        f"port={settings.DB_PORT} "
        f"dbname={settings.DB_NAME} "
        f"user={settings.DB_USER} "
        f"password={settings.DB_PASSWORD}"
    )


@defer.inlineCallbacks
def init_pool(min_connections: int = 1, max_connections: int = 5):
    global _pool
    _pool = txpostgres.ConnectionPool(
        None, min=min_connections, dsn=_dsn(),
    )
    yield _pool.start()
    yield _run_migrations()


@defer.inlineCallbacks
def close_pool():
    global _pool
    if _pool is not None:
        yield _pool.close()
        _pool = None


@defer.inlineCallbacks
def _run_migrations():
    sql_file = MIGRATIONS_DIR / "001_init.sql"
    sql = sql_file.read_text()
    yield _pool.runOperation(sql)


@defer.inlineCallbacks
def save_config(service: str, payload: dict[str, Any], version: int | None = None) -> ConfigEntry:
    """Save config. If version is None, auto-increment atomically."""
    payload_json = json.dumps(payload)

    if version is None:
        rows = yield _pool.runQuery(
            "INSERT INTO configurations (service, version, payload) "
            "VALUES (%s, COALESCE((SELECT MAX(version) FROM configurations WHERE service = %s), 0) + 1, %s) "
            "RETURNING version",
            (service, service, payload_json),
        )
        version = rows[0][0]
    else:
        yield _pool.runOperation(
            "INSERT INTO configurations (service, version, payload) VALUES (%s, %s, %s)",
            (service, version, payload_json),
        )

    defer.returnValue(ConfigEntry(service=service, version=version, payload=payload))


@defer.inlineCallbacks
def get_config(service: str, version: int | None = None) -> ConfigEntry | None:
    if version is not None:
        rows = yield _pool.runQuery(
            "SELECT service, version, payload, created_at "
            "FROM configurations WHERE service = %s AND version = %s",
            (service, version),
        )
    else:
        rows = yield _pool.runQuery(
            "SELECT service, version, payload, created_at "
            "FROM configurations WHERE service = %s ORDER BY version DESC LIMIT 1",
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
def get_history(service: str) -> list[dict[str, Any]]:
    rows = yield _pool.runQuery(
        "SELECT version, created_at FROM configurations "
        "WHERE service = %s ORDER BY version ASC",
        (service,),
    )
    defer.returnValue([
        {"version": r[0], "created_at": r[1].isoformat()}
        for r in rows
    ])
