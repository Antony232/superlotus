"""Service layer for game status command flows."""

from __future__ import annotations

import asyncio

from core.constants import FissureTiers
from core.formatters.response_formatter import ResponseFormatter
from managers.game_status_manager import game_status_manager
from managers.translation_manager import translator
from services.service_models import ServiceResponse
from utils.time_utils import get_current_beijing_hour_minute


class GameStatusService:
    """Handle user-facing game status orchestration."""

    @staticmethod
    def _world_time() -> str:
        return f"{get_current_beijing_hour_minute()} 北京时间"

    @staticmethod
    def _build_alert_structured(alert_records: list[dict]) -> list[dict]:
        if not alert_records:
            return [{"type": "T4", "text": "获取警报数据失败"}]

        content = [
            {"type": "T1", "text": "警报任务", "align": "center"},
            {
                "type": "T2",
                "text": f"当前活跃 {len(alert_records)} 个",
                "align": "center",
            },
        ]

        for alert in alert_records:
            content.append(
                {
                    "type": "T3",
                    "text": f"警报 {alert['index']} · {alert['location_name']}",
                    "meta": {"tag": alert["mission_type"]},
                }
            )
            content.append({"type": "T4", "text": f"派系：{alert['faction_name']}"})
            if alert["credits"] > 0:
                content.append(
                    {"type": "T4", "text": f"奖励：{alert['credits']:,} 现金"}
                )
            content.append({"type": "T4", "text": f"剩余：{alert['time_left']}"})
        return content

    @staticmethod
    def _build_sortie_structured(sortie_records: list[dict]) -> list[dict]:
        if not sortie_records:
            return [{"type": "T4", "text": "获取突击数据失败"}]

        content = [{"type": "T1", "text": "突击任务", "align": "center"}]
        for sortie in sortie_records:
            content.append(
                {
                    "type": "T2",
                    "text": sortie["title"],
                    "meta": {"tag": f"剩余 {sortie['time_left']}"},
                }
            )
            for mission in sortie["missions"]:
                content.append(
                    {
                        "type": "T3",
                        "text": f"阶段 {mission['index']} · {mission['mission_type']}",
                    }
                )
                content.append({"type": "T4", "text": f"地点：{mission['node_name']}"})
        return content

    @staticmethod
    def _build_fissure_structured(
        fissure_groups: dict[str, list[dict]], difficulty_filter: str
    ) -> list[dict]:
        if not fissure_groups:
            return [{"type": "T4", "text": "获取裂缝数据失败"}]

        title_map = {"hard": "钢铁裂缝", "normal": "普通裂缝", "all": "虚空裂缝"}
        content = [
            {
                "type": "T1",
                "text": title_map.get(difficulty_filter, "虚空裂缝"),
                "align": "center",
            }
        ]

        for tier in FissureTiers.ORDER:
            if tier not in fissure_groups:
                continue
            tier_name = FissureTiers.NAMES.get(tier, tier)
            content.append({"type": "T2", "text": f"{tier_name} 裂缝"})
            for fissure in fissure_groups[tier]:
                content.append(
                    {
                        "type": "T3",
                        "text": f"{fissure['mission_type']} · {fissure['node_name']}",
                        "meta": {"tag": "钢铁" if fissure["is_hard"] else "普通"},
                    }
                )
                content.append({"type": "T4", "text": f"剩余：{fissure['time_left']}"})
        return content

    @classmethod
    def _build_all_status_structured(
        cls,
        alert_records: list[dict],
        sortie_records: list[dict],
        fissure_groups: dict[str, list[dict]],
    ) -> list[dict]:
        if not alert_records and not sortie_records and not fissure_groups:
            return [{"type": "T4", "text": "获取游戏状态失败"}]

        content = [{"type": "T1", "text": "全部状态", "align": "center"}]
        for section_title, section_builder in (
            ("警报", lambda: cls._build_alert_structured(alert_records)),
            ("突击", lambda: cls._build_sortie_structured(sortie_records)),
            ("裂缝", lambda: cls._build_fissure_structured(fissure_groups, "all")),
        ):
            content.append({"type": "T2", "text": section_title})
            section_content = section_builder()
            content.extend(
                block for block in section_content if block.get("type") != "T1"
            )

        return content

    async def build_plain_payload(self) -> ServiceResponse:
        plain_text = await game_status_manager.get_plains_status()
        return ServiceResponse.from_text(
            ResponseFormatter.format_game_status_response(plain_text),
            notice="正在查询平原昼夜状态...",
        )

    async def build_alert_response(self) -> ServiceResponse:
        world_data = await game_status_manager.fetch_world_state()
        alert_records = game_status_manager.build_alert_records(world_data)
        response = await game_status_manager.get_alerts()
        return ServiceResponse.from_image_text(
            ResponseFormatter.format_game_status_response(response),
            notice="正在查询警报任务...",
            structured_content=self._build_alert_structured(alert_records),
            image_name="alerts",
            render_config={
                "theme": "alert",
                "header_title": "警报任务",
                "header_subtitle": "实时警报与奖励概览",
                "updated_at": self._world_time(),
                "status_tag": "Alerts",
            },
        )

    async def build_sortie_response(self) -> ServiceResponse:
        world_data = await game_status_manager.fetch_world_state()
        sortie_records = game_status_manager.build_sortie_records(world_data)
        response = await game_status_manager.get_sorties()
        return ServiceResponse.from_image_text(
            ResponseFormatter.format_game_status_response(response),
            notice="正在查询突击任务...",
            structured_content=self._build_sortie_structured(sortie_records),
            image_name="sorties",
            render_config={
                "theme": "sortie",
                "header_title": "突击任务",
                "header_subtitle": "普通突击与执行官猎杀",
                "updated_at": self._world_time(),
                "status_tag": "Sortie",
            },
        )

    async def build_fissure_payload(
        self, difficulty_filter: str = "all"
    ) -> ServiceResponse:
        title_map = {
            "hard": "钢铁裂缝查询结果",
            "normal": "普通裂缝查询结果",
            "all": "虚空裂缝查询结果",
        }
        notice_map = {
            "hard": "正在查询钢铁裂缝...",
            "normal": "正在查询普通裂缝...",
            "all": "正在查询所有虚空裂缝...",
        }
        normalized_filter = (
            difficulty_filter if difficulty_filter in title_map else "all"
        )
        world_data = await game_status_manager.fetch_world_state()
        fissure_groups = game_status_manager.build_fissure_records(
            world_data, normalized_filter
        )
        fissure_text = await game_status_manager.get_void_fissures(
            difficulty_filter=normalized_filter
        )
        return ServiceResponse.from_image_text(
            ResponseFormatter.format_game_status_response(fissure_text),
            notice=notice_map[normalized_filter],
            structured_content=self._build_fissure_structured(
                fissure_groups, normalized_filter
            ),
            image_name=f"fissures_{normalized_filter}",
            render_config={
                "theme": "fissure",
                "header_title": title_map[normalized_filter],
                "header_subtitle": "按纪元和难度分组显示",
                "updated_at": self._world_time(),
                "status_tag": "Fissures",
            },
        )

    async def build_all_status_response(self) -> ServiceResponse:
        world_data = await game_status_manager.fetch_world_state()
        alerts, sorties, fissures, plains = await asyncio.gather(
            game_status_manager.get_alerts(),
            game_status_manager.get_sorties(),
            game_status_manager.get_void_fissures(),
            game_status_manager.get_plains_status(),
        )
        sections = [alerts, sorties, fissures, "\n" + "=" * 30 + "\n" + plains]
        response = "\n\n".join(
            section for section in sections if section and section.strip()
        )
        alert_records = game_status_manager.build_alert_records(world_data)
        sortie_records = game_status_manager.build_sortie_records(world_data)
        fissure_groups = game_status_manager.build_fissure_records(world_data, "all")
        content = self._build_all_status_structured(
            alert_records, sortie_records, fissure_groups
        )
        content.append({"type": "T2", "text": "平原状态"})
        for line in plains.splitlines():
            if line.strip():
                content.append(
                    {"type": "T3" if line.startswith("【") else "T4", "text": line}
                )
        return ServiceResponse.from_image_text(
            ResponseFormatter.format_game_status_response(response),
            notice="正在查询所有游戏状态，请稍等...",
            structured_content=content,
            image_name="all_status",
            render_config={
                "theme": "default",
                "header_title": "全部状态",
                "header_subtitle": "警报、突击、裂缝与平原一览",
                "updated_at": self._world_time(),
                "status_tag": "Overview",
                "page_max_height": 1760,
            },
        )


game_status_service = GameStatusService()
