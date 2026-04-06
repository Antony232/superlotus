import unittest
from unittest.mock import AsyncMock, patch

from services.game_status_service import GameStatusService


class GameStatusServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_alert_response_formats_manager_output(self) -> None:
        service = GameStatusService()

        with (
            patch(
                "services.game_status_service.game_status_manager.fetch_world_state",
                new=AsyncMock(return_value={"Alerts": []}),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_alerts",
                new=AsyncMock(return_value="警报内容"),
            ),
        ):
            payload = await service.build_alert_response()

        self.assertIn("正在查询警报任务", payload.notice)
        self.assertIn("警报内容", payload.response)
        self.assertIsNotNone(payload.structured_content)
        self.assertEqual(
            payload.metadata.get("render_config", {}).get("theme"), "alert"
        )

    async def test_build_fissure_payload_for_hard_mode(self) -> None:
        service = GameStatusService()

        with (
            patch(
                "services.game_status_service.game_status_manager.fetch_world_state",
                new=AsyncMock(return_value={"ActiveMissions": []}),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_void_fissures",
                new=AsyncMock(return_value="钢铁裂缝内容"),
            ) as mock_get_fissures,
        ):
            payload = await service.build_fissure_payload("hard")

        mock_get_fissures.assert_awaited_once_with(difficulty_filter="hard")
        self.assertIn("钢铁裂缝", payload.notice)
        self.assertIn("钢铁裂缝内容", payload.response)
        self.assertEqual(
            payload.metadata.get("render_config", {}).get("theme"), "fissure"
        )

    async def test_build_all_status_response_combines_sections(self) -> None:
        service = GameStatusService()

        with (
            patch(
                "services.game_status_service.game_status_manager.fetch_world_state",
                new=AsyncMock(
                    return_value={
                        "Alerts": [],
                        "Sorties": [],
                        "LiteSorties": [],
                        "ActiveMissions": [],
                    }
                ),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_alerts",
                new=AsyncMock(return_value="警报"),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_sorties",
                new=AsyncMock(return_value="突击"),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_void_fissures",
                new=AsyncMock(return_value="裂缝"),
            ),
            patch(
                "services.game_status_service.game_status_manager.get_plains_status",
                new=AsyncMock(return_value="平原"),
            ),
        ):
            payload = await service.build_all_status_response()

        self.assertIn("警报", payload.response)
        self.assertIn("突击", payload.response)
        self.assertIn("裂缝", payload.response)
        self.assertIn("平原", payload.response)
        self.assertEqual(
            payload.metadata.get("render_config", {}).get("status_tag"), "Overview"
        )
