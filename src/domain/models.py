"""Domain models. Used as data contracts between layers."""
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class ConfigEntry:
    """Full configuration record as stored in DB."""
    service: str
    version: int
    payload: dict[str, Any]
    created_at: datetime


@dataclass
class ConfigHistoryItem:
    """Version list entry (without payload)."""
    version: int
    created_at: datetime


@dataclass
class CreateConfigResult:
    """Response after saving a new config version."""
    service: str
    version: int
    status: str = "saved"
