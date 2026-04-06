# managers/game_status_manager.py
"""
游戏状态管理器 - 重构版
使用统一的 WorldStateClient 和 time_utils
"""

import time
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from config import config
from core.constants import CacheTTL, FissureTiers, PlanetNames
from core.world_state_client import world_state_client, fetch_world_state
from utils.time_utils import (
    calculate_time_left,
    convert_to_beijing,
    get_current_beijing_hour_minute,
)
from utils.game_status_config import game_status_config
from managers.translation_manager import translator

logger = logging.getLogger(__name__)


class GameStatusManager:
    """
    游戏状态管理器

    职责：
    1. 提供游戏状态数据的便捷访问方法
    2. 格式化各类游戏数据
    3. 委托 WorldStateClient 处理数据获取和缓存
    """

    def __init__(self):
        # 直接使用全局 world_state_client，无需重复缓存
        self.plain_config = game_status_config.plain_calculation_config

    async def fetch_world_state(self) -> Optional[Dict]:
        """
        获取世界状态数据

        委托给统一的 WorldStateClient，保持方法签名兼容
        """
        return await world_state_client.fetch()

    # ========== 时间处理方法（保留以兼容现有调用）==========
    # 这些方法现在委托给 utils/time_utils.py

    def convert_to_beijing(self, time_input) -> str:
        """将时间戳或ISO字符串转换为北京时间"""
        return convert_to_beijing(time_input)

    def calculate_time_left(self, time_input) -> str:
        """通用时间计算函数"""
        return calculate_time_left(time_input)

    def convert_iso_to_beijing(self, iso_time_str: str) -> str:
        """将ISO格式时间字符串转换为北京时间"""
        return self.convert_to_beijing(iso_time_str)

    # ========== 游戏状态获取方法 ==========

    def _translate_node_display(self, node_name: str) -> str:
        return self.format_node_with_planet(translator.translate_node(node_name))

    def _extract_expiry(self, payload: dict[str, Any]) -> Any:
        return payload.get("Expiry", {}).get("$date", {}).get("$numberLong")

    def build_alert_records(self, data: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not data:
            return []

        records: list[dict[str, Any]] = []
        for index, alert in enumerate(data.get("Alerts", [])[:8], 1):
            mission_info = alert.get("MissionInfo", {})
            reward_info = mission_info.get("missionReward", {})
            records.append(
                {
                    "index": index,
                    "location_name": self._translate_node_display(
                        mission_info.get("location", "未知地点")
                    ),
                    "mission_type": translator.translate_mission_type(
                        mission_info.get("missionType", "未知类型")
                    ),
                    "faction_name": translator.translate_faction(
                        mission_info.get("faction", "未知派系")
                    ),
                    "credits": reward_info.get("credits", 0),
                    "time_left": self.calculate_time_left(self._extract_expiry(alert)),
                }
            )
        return records

    def build_sortie_records(self, data: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not data:
            return []

        records: list[dict[str, Any]] = []
        for title, rows in (
            ("普通突击", data.get("Sorties", [])),
            ("执行官猎杀", data.get("LiteSorties", [])),
        ):
            for row in rows:
                variants = row.get("Variants") or row.get("Missions") or []
                records.append(
                    {
                        "title": title,
                        "time_left": self.calculate_time_left(
                            self._extract_expiry(row)
                        ),
                        "missions": [
                            {
                                "index": idx,
                                "node_name": self._translate_node_display(
                                    variant.get("node", "未知节点")
                                ),
                                "mission_type": translator.translate_mission_type(
                                    variant.get("missionType", "未知类型")
                                ),
                            }
                            for idx, variant in enumerate(variants, 1)
                        ],
                    }
                )
        return records

    def build_fissure_records(
        self, data: dict[str, Any] | None, difficulty_filter: str = "all"
    ) -> dict[str, list[dict[str, Any]]]:
        if not data:
            return {}

        fissures = data.get("ActiveMissions", [])
        if difficulty_filter == "hard":
            fissures = [f for f in fissures if f.get("Hard", False)]
        elif difficulty_filter == "normal":
            fissures = [f for f in fissures if not f.get("Hard", False)]

        grouped: dict[str, list[dict[str, Any]]] = {}
        for fissure in fissures:
            tier = fissure.get("Modifier", "未知等级")
            grouped.setdefault(tier, []).append(
                {
                    "node_name": self._translate_node_display(
                        fissure.get("Node", "未知节点")
                    ),
                    "mission_type": translator.translate_mission_type(
                        fissure.get("MissionType", "未知类型")
                    ),
                    "is_hard": fissure.get("Hard", False),
                    "time_left": self.calculate_time_left(
                        self._extract_expiry(fissure)
                    ),
                }
            )
        return grouped

    async def get_alerts(self) -> str:
        """获取警报信息（去除emoji）"""
        data = await self.fetch_world_state()
        if not data:
            return "获取警报数据失败"

        alert_records = self.build_alert_records(data)

        if not alert_records:
            return "当前没有警报"

        response = "警报任务\n"
        response += "=" * 30 + "\n"
        response += f"当前有 {len(data.get('Alerts', []))} 个警报:\n\n"

        for record in alert_records[:5]:
            response += f"【警报{record['index']}】\n"
            response += (
                f"• 任务: {record['mission_type']} @ {record['location_name']}\n"
            )
            response += f"• 派系: {record['faction_name']}\n"
            if record["credits"] > 0:
                response += f"• 奖励: {record['credits']:,}现金\n"
            response += f"• 剩余: {record['time_left']}\n\n"

        if len(alert_records) > 5:
            response += f"... 还有 {len(alert_records) - 5} 个警报\n"

        return response.strip()

    async def get_sorties(self) -> str:
        """获取突击信息（去除emoji）"""
        data = await self.fetch_world_state()
        if not data:
            return "获取突击数据失败"

        sortie_records = self.build_sortie_records(data)

        if not sortie_records:
            return "突击任务\n==============================\n当前没有突击任务"

        response_lines = ["突击任务", "=============================="]

        for sortie in sortie_records:
            response_lines.append(f"\n【{sortie['title']}】")
            response_lines.append(f"剩余时间: {sortie['time_left']}")
            for mission in sortie["missions"]:
                response_lines.append(
                    f"阶段{mission['index']}: {mission['mission_type']} @ {mission['node_name']}"
                )

        return "\n".join(response_lines)

    def _format_node_with_planet(self, node_name: str) -> str:
        """格式化节点名称，添加星球显示"""
        for planet_cn, planet_display in PlanetNames.MAP.items():
            if planet_cn in node_name:
                return f"{node_name} ({planet_display})"
        return node_name

    def format_node_with_planet(self, node_name: str) -> str:
        """公开节点格式化接口，避免外层依赖私有实现。"""
        return self._format_node_with_planet(node_name)

    async def get_void_fissures(self, difficulty_filter: str = "all") -> str:
        """获取虚空裂缝信息（新格式）"""
        data = await self.fetch_world_state()
        if not data:
            return "获取裂缝数据失败"

        fissures_by_tier = self.build_fissure_records(data, difficulty_filter)

        if not data.get("ActiveMissions", []):
            return "当前没有虚空裂缝"

        if not fissures_by_tier:
            return f"当前没有{difficulty_filter}裂缝"

        response_lines = []

        # 按等级排序显示
        for tier in FissureTiers.ORDER:
            if tier in fissures_by_tier:
                tier_fissures = fissures_by_tier[tier]
                tier_name = FissureTiers.NAMES.get(tier, tier.replace("VoidT", "T"))

                response_lines.append(f"【{tier_name}裂缝】")

                for fissure in tier_fissures:
                    difficulty_prefix = "【钢铁】" if fissure["is_hard"] else "【普通】"
                    line = f"{difficulty_prefix} {fissure['mission_type']} @ {fissure['node_name']} 剩余：{fissure['time_left']}"
                    response_lines.append(line)

                response_lines.append("")

        if response_lines and response_lines[-1] == "":
            response_lines.pop()

        return "\n".join(response_lines).strip()

    async def get_plains_status(self) -> str:
        """计算并返回所有平原的昼夜状态"""
        response_lines = []
        current_utc = time.time()

        # 1. 希图斯（夜灵平野）
        cetus_info = self.plain_config.get("cetus", {})
        if cetus_info:
            plain_status = self._calculate_plain_status(
                cetus_info,
                current_utc,
                day_states=("白天", "夜晚"),
                warm_states=("白天", "夜晚"),
            )
            if plain_status:
                response_lines.append(f"【{cetus_info['name']}】")
                response_lines.extend(plain_status)
                response_lines.append("")

        # 2. 福尔图娜（奥布山谷）
        fortuna_info = self.plain_config.get("fortuna", {})
        if fortuna_info:
            plain_status = self._calculate_plain_status(
                fortuna_info,
                current_utc,
                day_states=("温暖期", "寒冷期"),
                warm_states=("温暖期", "寒冷期"),
            )
            if plain_status:
                response_lines.append(f"【{fortuna_info['name']}】")
                response_lines.extend(plain_status)
                response_lines.append("")

        # 3. 魔胎之境（双衍王境）
        deimos_info = self.plain_config.get("deimos", {})
        if deimos_info and cetus_info:
            plain_status = self._calculate_plain_status(
                cetus_info,
                current_utc,
                day_states=("Fass（活跃期）", "Vome（平静期）"),
                warm_states=("Fass（活跃期）", "Vome（平静期）"),
            )
            if plain_status:
                response_lines.append(f"【{deimos_info['name']}】")
                response_lines.extend(plain_status)

        if not response_lines:
            response_lines.append("未找到平原状态信息")

        if response_lines and response_lines[-1] == "":
            response_lines.pop()

        return "\n".join(response_lines).strip()

    def _calculate_plain_status(
        self,
        plain_info: Dict,
        current_utc: float,
        day_states: tuple,
        warm_states: tuple,
    ) -> List[str]:
        """计算单个平原状态"""
        try:
            time_delta = current_utc - plain_info["start"]
            cycle_pos = time_delta % plain_info["length"]

            if plain_info["day_start"] <= cycle_pos < plain_info["day_end"]:
                current_state = day_states[0]
                next_state = day_states[1]
                remaining_sec = plain_info["day_end"] - cycle_pos
            else:
                current_state = day_states[1]
                next_state = day_states[0]
                if cycle_pos < plain_info["day_start"]:
                    remaining_sec = plain_info["day_start"] - cycle_pos
                else:
                    remaining_sec = plain_info["length"] - cycle_pos

            remaining_min = int(remaining_sec // 60)
            remaining_sec_format = int(remaining_sec % 60)
            remaining_time = f"{remaining_min}分{remaining_sec_format:02d}秒"

            next_switch_utc = datetime.utcfromtimestamp(current_utc + remaining_sec)
            next_switch_cn = next_switch_utc + timedelta(hours=8)
            next_switch_time = next_switch_cn.strftime("%Y-%m-%d %H:%M:%S")

            return [
                f"• 当前状态: {current_state}",
                f"• 剩余时间: {remaining_time}",
                f"• 下次切换: {next_state}",
                f"• 切换时间: {next_switch_time}",
            ]
        except Exception as e:
            logger.error(f"计算平原状态失败: {e}")
            return [f"• 错误: 无法计算状态"]

    async def get_all_status(self) -> str:
        """获取所有游戏状态"""
        responses = []

        alerts = await self.get_alerts()
        sorties = await self.get_sorties()
        fissures = await self.get_void_fissures()
        plains = await self.get_plains_status()

        for res in [alerts, sorties, fissures, plains]:
            if res and res.strip():
                responses.append(res)

        responses.append(
            f"\n数据更新时间: {get_current_beijing_hour_minute()} (北京时间)"
        )

        return "\n\n".join(responses)

    async def close(self):
        """清理资源"""
        await world_state_client.close()


# 全局游戏状态管理器实例
game_status_manager = GameStatusManager()
