import unittest
from unittest.mock import AsyncMock, patch

from services.price_query_service import PriceQueryService
from utils.price_query_utils import PriceQueryResult


class PriceQueryServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_price_response_for_regular_item(self) -> None:
        service = PriceQueryService()
        query_result = PriceQueryResult(
            english_slug="test_item",
            orders=[{"platinum": 10, "user": {"ingameName": "seller"}}],
            success=True,
        )

        with (
            patch(
                "services.price_query_service.query_item_price",
                new=AsyncMock(return_value=query_result),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.translate_item_query",
                return_value=("test_item", True),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.get_item_display_name",
                return_value="测试物品",
            ),
        ):
            payload = await service.build_price_response("测试物品")

        self.assertTrue(payload.success)
        self.assertIn("测试物品", payload.response)
        self.assertEqual("test_item", payload.metadata["resolved_slug"])

    async def test_build_price_response_for_arcane_without_orders(self) -> None:
        service = PriceQueryService()
        query_result = PriceQueryResult(
            english_slug="test_arcane",
            orders=[],
            max_rank_orders=[],
            is_arcane=True,
            success=True,
        )

        with (
            patch(
                "services.price_query_service.query_item_price",
                new=AsyncMock(return_value=query_result),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.translate_item_query",
                return_value=("test_arcane", True),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.get_item_display_name",
                return_value=["测试赋能"][0],
            ),
        ):
            payload = await service.build_price_response("测试赋能")

        self.assertFalse(payload.success)
        self.assertIn("没有找到", payload.response)

    async def test_build_price_response_for_unknown_item(self) -> None:
        service = PriceQueryService()
        query_result = PriceQueryResult()

        with (
            patch(
                "services.price_query_service.query_item_price",
                new=AsyncMock(return_value=query_result),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.translate_item_query",
                return_value=(None, False),
            ),
        ):
            payload = await service.build_price_response("未知物品")

        self.assertFalse(payload.success)
        self.assertIn("无法识别物品名称", payload.response)

    async def test_build_price_response_uses_display_name_helper_for_metadata(
        self,
    ) -> None:
        service = PriceQueryService()
        query_result = PriceQueryResult(
            english_slug="soma_prime",
            orders=[{"platinum": 10, "user": {"ingameName": "seller"}}],
            success=True,
        )

        with (
            patch(
                "services.price_query_service.query_item_price",
                new=AsyncMock(return_value=query_result),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.translate_item_query",
                return_value=("soma_prime", True),
            ),
            patch(
                "services.price_query_service.wfm_translation_manager.get_item_display_name",
                return_value="圣装 索玛",
            ),
        ):
            payload = await service.build_price_response("索玛P")

        self.assertEqual("圣装 索玛", payload.metadata["display_name"])
        self.assertEqual("soma_prime", payload.metadata["resolved_slug"])
