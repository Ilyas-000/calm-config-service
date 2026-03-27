"""Application settings from environment variables."""
import os

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "configs")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

APP_PORT = int(os.getenv("APP_PORT", "8080"))


def get_dsn():
    return (
        "host=%s port=%s dbname=%s user=%s password=%s"
        % (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)
    )
