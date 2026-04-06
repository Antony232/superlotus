import json
import tempfile
import unittest
from pathlib import Path

from core.cache_manager import CacheManager


class CacheManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_set_and_get_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = CacheManager(temp_dir)

            await manager.set("item_details", {"name": "test"}, "slug")

            cached = await manager.get("item_details", "slug")
            self.assertEqual({"name": "test"}, cached)

    async def test_get_removes_invalid_timestamp_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = CacheManager(temp_dir)
            cache_file = Path(temp_dir) / manager._get_cache_key("item_details", "slug")
            cache_file.write_text(
                json.dumps({"timestamp": "bad", "content": {"name": "broken"}}),
                encoding="utf-8",
            )

            cached = await manager.get("item_details", "slug")

            self.assertIsNone(cached)
            self.assertFalse(cache_file.exists())

    async def test_clear_expired_removes_broken_and_old_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = CacheManager(temp_dir)
            old_file = Path(temp_dir) / manager._get_cache_key("item_orders", "old")
            old_file.write_text(
                json.dumps({"timestamp": 0, "content": [1, 2, 3]}),
                encoding="utf-8",
            )
            broken_file = Path(temp_dir) / manager._get_cache_key(
                "item_orders", "broken"
            )
            broken_file.write_text("{not-json", encoding="utf-8")

            await manager.clear_expired()

            self.assertFalse(old_file.exists())
            self.assertFalse(broken_file.exists())
