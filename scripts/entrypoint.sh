#!/usr/bin/env bash
set -e

echo "Running migrations..."
PGPASSWORD="${DB_PASSWORD}" psql \
    -h "${DB_HOST}" \
    -p "${DB_PORT}" \
    -U "${DB_USER}" \
    -d "${DB_NAME}" \
    -f /app/migrations/001_init.sql

echo "Starting application..."
exec python -m src.app
