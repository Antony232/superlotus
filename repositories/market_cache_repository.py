"""Persistence helpers for market report cache."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.paths import resolve_project_path

logger = logging.getLogger(__name__)


class MarketCacheRepository:
    """Store and load serialized market cache payloads."""

    def __init__(self, cache_file: str = "data/market_report_cache.json") -> None:
        self.cache_file = resolve_project_path(cache_file)

    def load(self) -> tuple[dict[str, Any] | None, datetime | None]:
        """Return cached payload plus its timestamp."""
        try:
            if not self.cache_file.exists():
                return None, None

            with open(self.cache_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            cached_time_str = data.get("cached_time", "2000-01-01T00:00:00")
            return data, datetime.fromisoformat(cached_time_str)
        except Exception as exc:
            logger.warning("Failed to load market cache: %s", exc)
            return None, None

    def save(self, data: dict[str, Any], cached_at: datetime) -> None:
        """Persist cache payload and timestamp."""
        try:
            payload = dict(data)
            payload["cached_time"] = cached_at.isoformat()
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.error("Failed to save market cache: %s", exc)

