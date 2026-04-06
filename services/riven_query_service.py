"""Service layer for riven query command flows."""

from __future__ import annotations

import logging

from clients.warframe_market_client import WarframeMarketClient
from config import config
from core.cache_manager import cache
from domain.riven import format_riven_response, parse_riven_query
from managers.wfm_translation_manager import wfm_translation_manager
from repositories.riven_weapon_repository import RivenWeaponRepository
from services.service_models import ServiceResponse

logger = logging.getLogger(__name__)


class RivenQueryService:
    """Handle user-facing riven query orchestration."""

    def __init__(
        self,
        weapon_repository: RivenWeaponRepository | None = None,
        market_client: WarframeMarketClient | None = None,
    ) -> None:
        self.weapon_repository = weapon_repository or RivenWeaponRepository()
        self.market_client = market_client or WarframeMarketClient()
        self.weapon_map = self.weapon_repository.load_weapon_mapping()

    @staticmethod
    def parse_args(raw_text: str):
        parsed = parse_riven_query(raw_text)
        return parsed.weapon_name, parsed.is_zero_roll

    async def query_riven_api_async(self, weapon_url_name: str) -> list[dict]:
        return await self.market_client.search_riven_auctions(weapon_url_name)

    async def build_riven_response(self, raw_input: str) -> ServiceResponse:
        parsed = parse_riven_query(raw_input)
        weapon_zh = parsed.weapon_name
        is_zero_roll = parsed.is_zero_roll

        if not weapon_zh:
            return ServiceResponse.from_text(
                "紫卡查询用法:\n基础格式: /紫卡 + 武器中文名称\n示例: /紫卡 玻之武杖\n0洗筛选: /紫卡 玻之武杖 0洗",
                success=False,
            )

        weapon_url_name, similar_names = wfm_translation_manager.resolve_riven_weapon(
            weapon_zh
        )
        if not weapon_url_name:
            text = f"未找到 {weapon_zh} 的映射数据"
            if similar_names:
                text += f"\n相似武器: {', '.join(similar_names[:3])}"
            return ServiceResponse.from_text(text, success=False)

        notice = (
            f"{config.get_random_emoji()} 正在查询 {weapon_zh} 的0洗紫卡数据..."
            if is_zero_roll
            else f"{config.get_random_emoji()} 正在查询 {weapon_zh} 的紫卡数据..."
        )

        cached_rivens = await cache.get("riven_data", weapon_url_name)
        rivens_data = cached_rivens or await self.query_riven_api_async(weapon_url_name)
        if rivens_data and not cached_rivens:
            await cache.set("riven_data", rivens_data, weapon_url_name)
        if not rivens_data:
            return ServiceResponse.from_text(
                "API查询失败，请稍后再试", notice=notice, success=False
            )

        valid_rivens = [
            riven
            for riven in rivens_data
            if riven.get("closed") is False
            and riven.get("owner", {}).get("status") == "ingame"
        ]
        if is_zero_roll:
            valid_rivens = [
                riven
                for riven in valid_rivens
                if riven.get("item", {}).get("re_rolls", 0) == 0
            ]

        if not valid_rivens:
            text = (
                f"{weapon_zh} 暂无在售且卖家在线的0洗紫卡"
                if is_zero_roll
                else f"{weapon_zh} 暂无在售且卖家在线的紫卡"
            )
            return ServiceResponse.from_text(text, notice=notice, success=False)

        valid_rivens.sort(
            key=lambda item: (
                item.get("starting_price", 99999) or item.get("buyout_price", 99999)
            )
        )
        response_text = format_riven_response(weapon_zh, valid_rivens[:3], is_zero_roll)
        return ServiceResponse.from_text(
            response_text,
            notice=notice,
        )


riven_query_service = RivenQueryService()
