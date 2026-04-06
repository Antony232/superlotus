"""Service layer for fissure subscription command flows."""

from __future__ import annotations

from datetime import datetime

from managers.subscription_manager import SubscriptionManager, subscription_manager
from services.service_models import ServiceResponse

SUPPORTED_PLANETS = {
    "水星": "水星", "金星": "金星", "地球": "地球", "火星": "火星", "木星": "木星", "土星": "土星",
    "天王星": "天王星", "海王星": "海王星", "冥王星": "冥王星", "赛德娜": "赛德娜", "欧罗巴": "欧罗巴",
    "阋神星": "阋神星", "火卫二": "火卫二", "火卫一": "火卫一", "月球": "月球", "帕尔沃斯": "帕尔沃斯的姐妹",
    "星环": "星环", "钢铁之路": "钢铁之路", "mercury": "水星", "venus": "金星", "earth": "地球",
    "mars": "火星", "jupiter": "木星", "saturn": "土星", "uranus": "天王星", "neptune": "海王星",
    "pluto": "冥王星", "sedna": "赛德娜", "europa": "欧罗巴", "eris": "阋神星", "deimos": "火卫二",
    "phobos": "火卫一", "lua": "月球", "parvos": "帕尔沃斯的姐妹", "orokin": "月球", "void": "虚空",
    "steel": "钢铁之路", "steel path": "钢铁之路", "全部": "all", "所有": "all", "all": "all",
}
SUPPORTED_MISSION_TYPES = {
    "防御": "防御", "捕获": "捕获", "生存": "生存", "间谍": "间谍", "歼灭": "歼灭", "移动防御": "移动防御",
    "移动防禦": "移动防御", "救援": "救援", "破坏": "破坏", "拦截": "拦截", "刺杀": "刺杀", "挖掘": "挖掘",
    "叛逃": "叛逃", "中断": "中断", "清巢": "清巢", "元素转换": "元素转换", "defense": "防御",
    "capture": "捕获", "survival": "生存", "spy": "间谍", "extermination": "歼灭", "mobile defense": "移动防御",
    "mobiledefense": "移动防御", "rescue": "救援", "sabotage": "破坏", "interception": "拦截",
    "assassination": "刺杀", "excavation": "挖掘", "defection": "叛逃", "disruption": "中断", "hive": "清巢",
    "alchemy": "元素转换", "defense (archwing)": "防御", "mobile defense (archwing)": "移动防御",
    "extermination (archwing)": "歼灭",
}
SUPPORTED_TIERS = {"古纪": "古纪", "前纪": "前纪", "中纪": "中纪", "后纪": "后纪", "安魂": "安魂", "全能": "全能", "全部": "all", "所有": "all", "all": "all"}
SUPPORTED_DIFFICULTIES = {"钢铁": "steel", "普通": "normal", "steel": "steel", "hard": "steel", "normal": "normal", "所有": "both", "both": "both"}


class FissureSubscriptionService:
    """Handle user-facing fissure subscription orchestration."""

    def _format_subscription_list(self, subscriptions) -> str:
        if not subscriptions:
            return "无订阅"
        rows = []
        for index, sub in enumerate(subscriptions, 1):
            difficulty_text = "钢铁" if sub.difficulty == "steel" else "普通"
            tier_text = sub.tier if sub.tier != "all" else "所有等级"
            planet_text = sub.planet if sub.planet != "all" else "所有星球"
            created_time = datetime.fromtimestamp(sub.created_time)
            days = (datetime.now() - created_time).days
            rows.append(
                f"{index}. {sub.mission_type} ({difficulty_text}, {tier_text}, {planet_text})\n"
                f"   订阅于 {created_time.strftime('%Y-%m-%d')} ({days}天前)"
            )
        return "\n".join(rows)

    def get_subscribe_help(self) -> str:
        mission_types = sorted(set(SUPPORTED_MISSION_TYPES.values()))[:10]
        planets_list = ["水星", "金星", "地球", "火星", "木星", "土星", "天王星", "海王星", "冥王星", "火卫二", "月球", "所有"]
        return (
            "裂缝订阅帮助:\n"
            "命令格式: /订阅裂缝 [难度] [任务类型] [星球(可选)] [等级(可选)]\n\n"
            f"难度: 钢铁 / 普通 (默认: 普通)\n任务类型: {'、'.join(mission_types)}...\n"
            f"星球: {'、'.join(planets_list)} (默认: 所有)\n"
            "等级: 古纪、前纪、中纪、后纪、安魂、全能、全部 (默认: 全部)"
        )

    def get_unsubscribe_help(self) -> str:
        return "取消订阅帮助:\n命令格式: /取消订阅 [任务类型/全部]\n示例:\n/取消订阅 防御\n/取消订阅 全部"

    def _resolve_mission_type(self, mission_input: str) -> str | None:
        mission_input_lower = mission_input.lower()
        if mission_input in SUPPORTED_MISSION_TYPES:
            return SUPPORTED_MISSION_TYPES[mission_input]
        if mission_input_lower in SUPPORTED_MISSION_TYPES:
            return SUPPORTED_MISSION_TYPES[mission_input_lower]
        for key, value in SUPPORTED_MISSION_TYPES.items():
            if mission_input in key or key in mission_input or mission_input_lower in key.lower() or key.lower() in mission_input_lower:
                return value
        return None

    def build_subscribe_response(self, *, user_id: str, group_id: str | None, raw_args: str) -> ServiceResponse:
        if not group_id:
            return ServiceResponse.from_text("订阅功能仅在群聊中可用", success=False)
        raw_args = raw_args.strip()
        if not raw_args:
            return ServiceResponse.from_text(self.get_subscribe_help(), success=False)

        parts = raw_args.split()
        difficulty = "normal"
        tier = "all"
        planet = "all"

        for index, part in enumerate(list(parts)):
            normalized = part.lower()
            if normalized in SUPPORTED_DIFFICULTIES:
                difficulty = SUPPORTED_DIFFICULTIES[normalized]
                parts.pop(index)
                break
        for index, part in enumerate(list(parts)):
            normalized = part.lower()
            if normalized in SUPPORTED_PLANETS:
                planet = SUPPORTED_PLANETS[normalized]
                parts.pop(index)
                break
        if parts and parts[-1].lower() in SUPPORTED_TIERS:
            tier = SUPPORTED_TIERS[parts[-1].lower()]
            parts.pop()
        if not parts:
            return ServiceResponse.from_text(self.get_subscribe_help(), success=False)

        mission_type = self._resolve_mission_type("".join(parts))
        if not mission_type:
            return ServiceResponse.from_text(f"不支持的任务类型: {''.join(parts)}\n\n{self.get_subscribe_help()}", success=False)

        success = subscription_manager.add_subscription(
            user_id=user_id,
            group_id=group_id,
            mission_type=mission_type,
            difficulty=difficulty,
            tier=tier,
            planet=planet,
            node_filter=None,
        )
        if success:
            difficulty_text = "钢铁" if difficulty == "steel" else "普通"
            tier_text = tier if tier != "all" else "所有等级"
            planet_text = planet if planet != "all" else "所有星球"
            return ServiceResponse.from_text(
                "订阅成功\n"
                f"任务类型: {mission_type}\n难度: {difficulty_text}\n等级: {tier_text}\n星球: {planet_text}\n通知方式: 在群聊中@提醒"
            )

        user_subs = [sub for sub in subscription_manager.subscriptions if sub.user_id == user_id]
        if len(user_subs) >= SubscriptionManager.MAX_SUBSCRIPTIONS_PER_USER:
            return ServiceResponse.from_text(
                f"订阅失败: 已达到订阅上限（{SubscriptionManager.MAX_SUBSCRIPTIONS_PER_USER}个）",
                success=False,
            )
        return ServiceResponse.from_text("您已经订阅过相同的裂缝任务了", success=False)

    def build_unsubscribe_response(self, *, user_id: str, group_id: str | None, raw_args: str) -> ServiceResponse:
        if not group_id:
            return ServiceResponse.from_text("取消订阅功能仅在群聊中可用", success=False)
        raw_args = raw_args.strip()
        if not raw_args:
            subs = subscription_manager.get_user_subscriptions(user_id, group_id)
            if not subs:
                return ServiceResponse.from_text("您当前没有任何裂缝订阅", success=False)
            return ServiceResponse.from_text(
                "您的订阅列表:\n"
                f"{self._format_subscription_list(subs)}\n\n"
                "要取消订阅，请使用:\n/取消订阅 [任务类型]\n/取消订阅 全部",
                success=False,
            )
        if raw_args.lower() in ["全部", "所有", "all"]:
            removed = subscription_manager.remove_subscription(user_id, group_id)
            return ServiceResponse.from_text(
                f"已取消您的 {len(removed)} 个裂缝订阅" if removed else "您当前没有任何裂缝订阅",
                success=bool(removed),
            )
        mission_type = self._resolve_mission_type(raw_args)
        if not mission_type:
            return ServiceResponse.from_text(f"不支持的任务类型: {raw_args}\n\n{self.get_unsubscribe_help()}", success=False)
        removed = subscription_manager.remove_subscription(user_id=user_id, group_id=group_id, mission_type=mission_type)
        return ServiceResponse.from_text(
            f"已取消您的 {mission_type} 裂缝订阅（共 {len(removed)} 个）" if removed else f"您没有订阅 {mission_type} 裂缝",
            success=bool(removed),
        )

    def build_list_response(self, *, user_id: str, group_id: str | None) -> ServiceResponse:
        if not group_id:
            subs = subscription_manager.get_user_subscriptions(user_id)
            if not subs:
                return ServiceResponse.from_text("您当前没有任何裂缝订阅", success=False)
            subs_by_group: dict[str, list] = {}
            for sub in subs:
                subs_by_group.setdefault(sub.group_id, []).append(sub)
            sections = ["您的裂缝订阅列表:"]
            for current_group_id, group_subs in subs_by_group.items():
                sections.append(f"\n群组: {current_group_id}")
                sections.append(self._format_subscription_list(group_subs))
            return ServiceResponse.from_text("\n".join(sections))

        subs = subscription_manager.get_user_subscriptions(user_id, group_id)
        if not subs:
            return ServiceResponse.from_text("您在当前群聊没有任何裂缝订阅", success=False)
        return ServiceResponse.from_text(
            f"您的裂缝订阅列表 (群 {group_id}):\n{self._format_subscription_list(subs)}\n\n统计: 共 {len(subs)} 个订阅"
        )


fissure_subscription_service = FissureSubscriptionService()
