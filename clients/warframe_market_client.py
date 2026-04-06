"""HTTP client for Warframe Market integrations."""

from __future__ import annotations

import logging

import aiohttp

logger = logging.getLogger(__name__)


class WarframeMarketClient:
    """Small HTTP client for riven auction queries."""

    API_URL = "https://api.warframe.market/v1/auctions/search"

    async def search_riven_auctions(self, weapon_url_name: str) -> list[dict]:
        params = {
            "type": "riven",
            "sort_by": "price_asc",
            "weapon_url_name": weapon_url_name,
            "platform": "pc",
            "buyout_policy": "direct",
        }
        headers = {
            "Accept": "application/json",
            "Language": "zh-hans",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36",
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.API_URL,
                    params=params,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return data.get("payload", {}).get("auctions", [])
        except Exception as exc:
            logger.error("Warframe Market 查询失败: %s", exc)
            return []
