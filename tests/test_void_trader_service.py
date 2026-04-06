import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from services.void_trader_service import VoidTraderService
from services.service_models import ServiceError


def _mongo_date(dt: datetime) -> dict:
    return {
        "$date": {
            "$numberLong": str(int(dt.replace(tzinfo=timezone.utc).timestamp() * 1000))
        }
    }


class VoidTraderServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_void_trader_response_for_active_trader(self) -> None:
        service = VoidTraderService()
        now = datetime.utcnow()
        world_data = {
            "VoidTraders": [
                {
                    "Character": "Baro Ki'Teer",
                    "Node": "Mercury/Maroo",
                    "Activation": _mongo_date(now - timedelta(hours=1)),
                    "Expiry": _mongo_date(now + timedelta(hours=2)),
                    "Manifest": [
                        {
                            "ItemType": "/Lotus/Weapons/Test",
                            "PrimePrice": 50,
                            "RegularPrice": 100000,
                        }
                    ],
                }
            ]
        }

        with (
            patch(
                "services.void_trader_service.game_status_manager.fetch_world_state",
                new=AsyncMock(return_value=world_data),
            ),
            patch.object(
                service,
                "_translate_node",
                return_value="水星中继站",
            ),
            patch.object(
                service,
                "_translate_manifest",
                return_value=[{"name": "测试物品", "ducat": 50, "credit": 100000}],
            ),
        ):
            payload = await service.build_void_trader_response()

        self.assertIn("虚空商人", payload.notice)
        self.assertIn("测试物品", payload.text)
        self.assertIn("水星中继站", payload.text)

    async def test_build_void_trader_response_for_arriving_trader(self) -> None:
        service = VoidTraderService()
        now = datetime.utcnow()
        world_data = {
            "VoidTraders": [
                {
                    "Character": "Baro Ki'Teer",
                    "Node": "Mercury/Maroo",
                    "Activation": _mongo_date(now + timedelta(hours=3)),
                    "Expiry": _mongo_date(now + timedelta(days=1)),
                    "Manifest": [],
                }
            ]
        }

        with (
            patch(
                "services.void_trader_service.game_status_manager.fetch_world_state",
                new=AsyncMock(return_value=world_data),
            ),
            patch.object(service, "_translate_node", return_value="水星中继站"),
        ):
            payload = await service.build_void_trader_response()

        self.assertIn("到达时间", payload.text)
        self.assertIn("水星中继站", payload.text)

    async def test_build_void_trader_response_raises_when_missing_data(self) -> None:
        service = VoidTraderService()

        with patch(
            "services.void_trader_service.game_status_manager.fetch_world_state",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(ServiceError, "获取世界状态失败"):
                await service.build_void_trader_response()
