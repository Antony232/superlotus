"""Lifecycle helpers for background tasks."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable

logger = logging.getLogger(__name__)


class BackgroundTaskManager:
    """Track long-running tasks so startup/shutdown stays explicit."""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task[object]] = {}

    def create(self, name: str, awaitable: Awaitable[object]) -> asyncio.Task[object]:
        """Create and track a background task."""
        existing = self._tasks.get(name)
        if existing and not existing.done():
            close = getattr(awaitable, "close", None)
            if callable(close):
                close()
            return existing

        task = asyncio.create_task(awaitable, name=name)
        task.add_done_callback(lambda finished, task_name=name: self._on_done(task_name, finished))
        self._tasks[name] = task
        return task

    async def cancel_all(self) -> None:
        """Cancel all tracked tasks and wait for them to finish."""
        pending = [task for task in self._tasks.values() if not task.done()]
        for task in pending:
            task.cancel()

        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

        self._tasks.clear()

    def _on_done(self, name: str, task: asyncio.Task[object]) -> None:
        try:
            result = task.result()
            if result is not None:
                logger.debug("Background task %s finished with result: %r", name, result)
        except asyncio.CancelledError:
            logger.debug("Background task %s cancelled", name)
        except Exception:
            logger.exception("Background task %s crashed", name)
        finally:
            self._tasks.pop(name, None)
