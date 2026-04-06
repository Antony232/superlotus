import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from repositories.market_cache_repository import MarketCacheRepository
from repositories.subscription_repository import SubscriptionRepository


class RepositoryTests(unittest.TestCase):
    def test_subscription_repository_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = SubscriptionRepository(str(Path(temp_dir) / "subscriptions.json"))
            payload = [{"user_id": "1", "group_id": "2", "mission_type": "capture"}]

            repository.save(payload)
            loaded = repository.load()

            self.assertEqual(payload, loaded)

    def test_market_cache_repository_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = MarketCacheRepository(str(Path(temp_dir) / "market_cache.json"))
            cached_at = datetime(2026, 4, 2, 8, 0, 0)
            payload = {"rankings": {"price": []}}

            repository.save(payload, cached_at)
            loaded_data, loaded_time = repository.load()

            self.assertEqual("2026-04-02T08:00:00", loaded_data["cached_time"])
            self.assertEqual(cached_at, loaded_time)
