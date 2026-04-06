import unittest
from unittest.mock import AsyncMock, patch

from services.bounty_service import BountyService
from services.service_models import ServiceError


class BountyServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_bounty_response_returns_text(self) -> None:
        service = BountyService()

        with (
            patch("services.bounty_service.bounty_manager.data_loaded", False),
            patch("services.bounty_service.bounty_manager.load_data") as mock_load_data,
            patch(
                "services.bounty_service.bounty_manager.fetch_bounty_cycles",
                new=AsyncMock(return_value={"cycles": []}),
            ),
            patch(
                "services.bounty_service.bounty_manager.format_bounty_cycles",
                return_value="赏金内容",
            ),
        ):
            payload = await service.build_bounty_response()

        mock_load_data.assert_called_once()
        self.assertEqual(payload.text, "赏金内容")
        self.assertIn("正在查询赏金任务数据", payload.notice)

    async def test_build_bounty_response_raises_when_fetch_fails(self) -> None:
        service = BountyService()

        with (
            patch("services.bounty_service.bounty_manager.data_loaded", True),
            patch(
                "services.bounty_service.bounty_manager.fetch_bounty_cycles",
                new=AsyncMock(return_value=None),
            ),
        ):
            with self.assertRaisesRegex(ServiceError, "获取赏金任务失败"):
                await service.build_bounty_response()
