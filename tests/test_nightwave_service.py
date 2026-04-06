import unittest
from unittest.mock import AsyncMock, patch

from services.nightwave_service import NightwaveService
from services.service_models import ServiceError


class NightwaveServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_nightwave_response_returns_text(self) -> None:
        service = NightwaveService()
        fake_data = {"season": 1, "phase": 2, "challenges": [], "total_challenges": 0}

        with (
            patch.object(
                service.manager,
                "fetch_nightwave_info",
                new=AsyncMock(return_value=fake_data),
            ),
            patch.object(
                service.manager,
                "format_nightwave_info",
                return_value="午夜电波内容",
            ),
        ):
            payload = await service.build_nightwave_response()

        self.assertEqual(payload.text, "午夜电波内容")

    async def test_build_nightwave_response_raises_when_missing_data(self) -> None:
        service = NightwaveService()

        with patch.object(
            service.manager, "fetch_nightwave_info", new=AsyncMock(return_value=None)
        ):
            with self.assertRaisesRegex(ServiceError, "无法获取午夜电波数据"):
                await service.build_nightwave_response()
