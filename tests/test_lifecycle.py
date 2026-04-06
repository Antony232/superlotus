import asyncio
import unittest

from app.lifecycle import BackgroundTaskManager


class BackgroundTaskManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_returns_existing_running_task(self) -> None:
        manager = BackgroundTaskManager()
        gate = asyncio.Event()

        async def sleeper() -> None:
            await gate.wait()

        first = manager.create("worker", sleeper())
        second = manager.create("worker", sleeper())

        self.assertIs(first, second)

        gate.set()
        await asyncio.gather(first, return_exceptions=True)

    async def test_cancel_all_cancels_running_tasks(self) -> None:
        manager = BackgroundTaskManager()

        async def sleeper() -> None:
            await asyncio.sleep(60)

        task = manager.create("worker", sleeper())
        await manager.cancel_all()

        self.assertTrue(task.cancelled())
