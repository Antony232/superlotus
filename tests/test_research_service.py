import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from services.research_service import ResearchService
from services.service_models import ServiceError


class ResearchServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_research_response_returns_text(self) -> None:
        service = ResearchService()
        archimedea_manager = MagicMock()
        archimedea_manager.get_archimedea_info = AsyncMock(
            return_value={"success": True}
        )
        archimedea_manager.get_archimedea_structured.return_value = [
            {"type": "T2", "text": "深层科研"}
        ]
        archimedea_manager.format_archimedea_message.return_value = "深层科研文本"

        game_status_manager = MagicMock()
        game_status_manager.fetch_world_state = AsyncMock(
            return_value={"Conquests": []}
        )

        ta_manager = MagicMock()
        ta_manager.get_temporal_archimedea_info = AsyncMock(
            return_value={"success": True}
        )
        ta_manager.get_temporal_archimedea_structured.return_value = [
            {"type": "T2", "text": "时光科研"}
        ]
        ta_manager.format_temporal_archimedea_message.return_value = "时光科研文本"

        with (
            patch(
                "services.research_service._get_archimedea_manager",
                return_value=(archimedea_manager, game_status_manager),
            ),
            patch(
                "services.research_service.get_temporal_archimedea_manager",
                return_value=ta_manager,
            ),
        ):
            payload = await service.build_research_response()

        self.assertIn("科研数据", payload.notice)
        self.assertIn("深层科研文本", payload.text)
        self.assertIn("时光科研文本", payload.text)

    async def test_build_research_response_raises_when_manager_missing(self) -> None:
        service = ResearchService()

        with (
            patch(
                "services.research_service._get_archimedea_manager",
                return_value=(None, None),
            ),
            patch(
                "services.research_service.get_temporal_archimedea_manager",
                return_value=None,
            ),
        ):
            with self.assertRaisesRegex(ServiceError, "无法初始化科研管理器"):
                await service.build_research_response()
