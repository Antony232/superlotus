"""Repository for riven weapon mapping data."""

from __future__ import annotations

import json
import logging

from app.paths import resolve_project_path

logger = logging.getLogger(__name__)


class RivenWeaponRepository:
    """Load riven weapon mapping records from disk."""

    def __init__(self, mapping_path: str = "data/game_data/riven_weapons.json") -> None:
        self.mapping_path = mapping_path

    def load_weapon_mapping(self) -> dict[str, str]:
        weapon_map: dict[str, str] = {}
        file_path = resolve_project_path(self.mapping_path)
        try:
            if not file_path.exists():
                logger.error("武器映射文件不存在: %s", file_path)
                return weapon_map

            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, list):
                logger.error("武器映射 JSON 格式错误，应为数组")
                return weapon_map

            for index, item in enumerate(data, 1):
                if not isinstance(item, dict):
                    continue
                zh_name = item.get("weapon_name_zh")
                url_name = item.get("weapon_url_name")
                if zh_name and url_name:
                    weapon_map[zh_name] = url_name
                else:
                    logger.warning("第%s条数据缺少weapon_name_zh或weapon_url_name字段", index)
        except Exception as exc:
            logger.error("加载武器映射失败: %s", exc, exc_info=True)

        return weapon_map
