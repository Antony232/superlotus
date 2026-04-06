import tempfile
import time
import unittest
from pathlib import Path

from managers.subscription_manager import SubscriptionManager


class SubscriptionManagerTests(unittest.TestCase):
    def test_clear_old_notifications_keeps_recent_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = SubscriptionManager(data_file=str(Path(temp_dir) / "subscriptions.json"))
            now = time.time()
            manager.notified_fissures = {
                "recent": now,
                "old": now - 7200,
            }

            manager.clear_old_notifications(older_than_hours=1)

            self.assertIn("recent", manager.notified_fissures)
            self.assertNotIn("old", manager.notified_fissures)

    def test_add_subscription_persists_to_requested_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_file = Path(temp_dir) / "subscriptions.json"
            manager = SubscriptionManager(data_file=str(data_file))

            created = manager.add_subscription(
                user_id="u1",
                group_id="g1",
                mission_type="capture",
            )

            self.assertTrue(created)
            self.assertTrue(data_file.exists())
