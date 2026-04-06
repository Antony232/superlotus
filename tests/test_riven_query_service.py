import unittest
from unittest.mock import AsyncMock, patch

from services.riven_query_service import RivenQueryService


class RivenQueryServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_parse_args_supports_zero_roll(self) -> None:
        weapon_name, is_zero_roll = RivenQueryService.parse_args("玻之武杖 0洗")
        self.assertEqual(weapon_name, "玻之武杖")
        self.assertTrue(is_zero_roll)

    async def test_build_riven_response_returns_help_for_empty_query(self) -> None:
        service = RivenQueryService()
        payload = await service.build_riven_response("")
        self.assertIn("紫卡查询用法", payload.text)

    async def test_build_riven_response_handles_unknown_weapon(self) -> None:
        service = RivenQueryService()
        service.weapon_map = {"已知武器": "known_weapon"}
        with patch(
            "services.riven_query_service.wfm_translation_manager.resolve_riven_weapon",
            return_value=(None, ["已知武器A", "已知武器B"]),
        ):
            payload = await service.build_riven_response("未知武器")
        self.assertIn("未找到", payload.text)
        self.assertIn("相似武器", payload.text)

    async def test_build_riven_response_returns_image_for_valid_results(self) -> None:
        service = RivenQueryService()
        service.weapon_map = {"玻之武杖": "bo_weapon"}
        fake_riven = {
            "closed": False,
            "owner": {"status": "ingame", "ingame_name": "seller"},
            "starting_price": 100,
            "buyout_price": 120,
            "item": {
                "re_rolls": 0,
                "mastery_level": 8,
                "mod_rank": 0,
                "polarity": "madurai",
                "attributes": [],
            },
        }

        with (
            patch(
                "services.riven_query_service.wfm_translation_manager.resolve_riven_weapon",
                return_value=("bo_weapon", []),
            ),
            patch(
                "services.riven_query_service.cache.get",
                new=AsyncMock(return_value=None),
            ),
            patch(
                "services.riven_query_service.cache.set",
                new=AsyncMock(),
            ),
            patch.object(
                service,
                "query_riven_api_async",
                new=AsyncMock(return_value=[fake_riven]),
            ),
        ):
            payload = await service.build_riven_response("玻之武杖 0洗")

        self.assertIsNotNone(payload.notice)
        self.assertIn("玻之武杖", payload.text)
        self.assertIn("seller", payload.text)
