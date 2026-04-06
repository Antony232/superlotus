"""Persistence helpers for fissure subscriptions."""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any

from app.paths import resolve_project_path

logger = logging.getLogger(__name__)

_file_lock = threading.Lock()


class SubscriptionRepository:
    """Store and load subscription records from a JSON file."""

    def __init__(self, data_file: str = "./data/subscriptions.json") -> None:
        self.data_file = resolve_project_path(data_file)
        self.data_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[dict[str, Any]]:
        """Load raw subscription records."""
        try:
            with _file_lock:
                if not self.data_file.exists():
                    logger.info("Subscription file does not exist yet: %s", self.data_file)
                    return []
                with open(self.data_file, "r", encoding="utf-8") as file:
                    return json.load(file)
        except Exception as exc:
            logger.error("Failed to load subscriptions: %s", exc)
            return []

    def save(self, records: list[dict[str, Any]]) -> None:
        """Persist raw subscription records atomically."""
        try:
            with _file_lock:
                temp_file = self.data_file.with_suffix(".json.tmp")
                with open(temp_file, "w", encoding="utf-8") as file:
                    json.dump(records, file, ensure_ascii=False, indent=2)
                temp_file.replace(self.data_file)
        except Exception as exc:
            logger.error("Failed to save subscriptions: %s", exc)

