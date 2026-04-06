import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from managers.nightwave_manager import NightwaveManager


class NightwaveManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_nightwave_info_uses_shared_world_state_client(self) -> None:
        manager = NightwaveManager()
        manager._translator.translate_challenge_with_standing = lambda _challenge_id: ("Test Challenge", 1000)
        manager._translator.format_remaining_time = lambda _expiry: "1小时"

        payload = {
            "SeasonInfo": {
                "Season": 7,
                "Phase": 3,
                "ActiveChallenges": [
                    {
                        "Challenge": "/Lotus/Types/Game/Nightwave/TestChallenge",
                        "Daily": True,
                        "Expiry": {"$date": {"$numberLong": "1893456000000"}},
                    }
                ],
            }
        }

        with patch.object(manager, "_should_force_refresh", return_value=False), \
             patch("managers.nightwave_manager.world_state_client.fetch", new=AsyncMock(return_value=payload)) as mocked_fetch:
            result = await manager.fetch_nightwave_info()

        self.assertIsNotNone(result)
        self.assertEqual(result["season"], 7)
        mocked_fetch.assert_awaited_once()

    async def test_fetch_nightwave_info_uses_cache_when_available(self) -> None:
        manager = NightwaveManager()
        manager._cache = {
            "season": 1,
            "phase": 1,
            "challenges": [],
            "total_challenges": 0,
        }
        manager._cache_time = datetime.now(timezone.utc)

        with patch.object(manager, "_should_force_refresh", return_value=False), \
             patch("managers.nightwave_manager.world_state_client.fetch", new=AsyncMock()) as mocked_fetch:
            result = await manager.fetch_nightwave_info()

        self.assertEqual(result["season"], 1)
        mocked_fetch.assert_not_awaited()
