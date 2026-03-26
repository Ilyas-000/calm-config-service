from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ConfigEntry:
    service: str
    version: int
    payload: dict[str, Any]
    created_at: datetime = field(default_factory=datetime.utcnow)
