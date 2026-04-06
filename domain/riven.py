"""Domain models and formatting helpers for riven queries."""

from __future__ import annotations

from dataclasses import dataclass


RIVEN_ATTR_MAP = {
    "punch_through": "穿透",
    "slash_damage": "切割伤害",
    "impact_damage": "冲击伤害",
    "toxin_damage": "毒素伤害",
    "status_duration": "异常持续时间",
    "ammo_maximum": "最大弹药量",
    "recoil": "后坐力",
    "zoom": "变焦",
    "channeling_damage": "初始连击",
    "channeling_efficiency": "重击效率",
    "critical_chance": "暴击几率",
    "critical_damage": "暴击伤害",
    "base_damage_/_melee_damage": "基础伤害/近战伤害",
    "heat_damage": "火焰伤害",
    "multishot": "多重射击",
    "reload_speed": "换弹速度",
    "range": "攻击范围",
    "damage_vs_corpus": "对Corpus伤害",
    "damage_vs_grineer": "对Grineer伤害",
    "puncture_damage": "穿刺伤害",
    "damage_vs_infested": "对Infested伤害",
    "electric_damage": "电击伤害",
    "finisher_damage": "处决伤害",
    "fire_rate_/_attack_speed": "射速/攻击速度",
    "projectile_speed": "投射物速度",
    "magazine_capacity": "弹匣容量",
    "status_chance": "异常几率",
    "cold_damage": "冰冷伤害",
    "combo_duration": "连击持续时间",
    "critical_chance_on_slide_attack": "滑行暴击几率",
    "chance_to_gain_extra_combo_count": "额外连击计数几率",
    "chance_to_gain_combo_count": "获取连击计数几率",
}

POLARITY_MAP = {
    "madurai": "Madurai",
    "vazarin": "Vazarin",
    "naramon": "Naramon",
}


@dataclass(slots=True)
class ParsedRivenQuery:
    weapon_name: str
    is_zero_roll: bool


def parse_riven_query(raw_text: str) -> ParsedRivenQuery:
    raw_text = raw_text.strip()
    is_zero_roll = "0洗" in raw_text
    weapon_name = raw_text.replace("0洗", "").strip()
    return ParsedRivenQuery(weapon_name=weapon_name, is_zero_roll=is_zero_roll)


def format_riven_response(weapon_name: str, rivens: list[dict], is_zero_roll: bool) -> str:
    title = (
        f"找到了 {weapon_name} 的0洗紫卡，价格最低前3"
        if is_zero_roll
        else f"找到了 {weapon_name} 的紫卡，价格最低前3"
    )
    lines = [title, ""]

    for index, riven in enumerate(rivens, 1):
        item = riven.get("item", {})
        owner = riven.get("owner", {})
        starting_price = riven.get("starting_price", 0)
        buyout_price = riven.get("buyout_price")
        re_rolls = item.get("re_rolls", 0)
        mastery_level = item.get("mastery_level", 0)
        mod_rank = item.get("mod_rank", 0)
        raw_polarity = item.get("polarity", "").lower()
        polarity = POLARITY_MAP.get(raw_polarity, raw_polarity.capitalize())

        attrs = []
        for attr in item.get("attributes", []):
            if not isinstance(attr, dict):
                continue
            sign = "+" if attr.get("positive", False) else "-"
            url_name = attr.get("url_name", "未知属性")
            attr_name = RIVEN_ATTR_MAP.get(url_name, url_name)
            attrs.append(f"{sign}{round(attr.get('value', 0), 1)} {attr_name}")

        attr_str = " | ".join(attrs) if attrs else "无属性"
        seller_name = owner.get("ingame_name", "未知卖家")
        price_str = f"{buyout_price} 白金（直接购买）" if buyout_price is not None else f"{starting_price} 白金（起拍价）"

        lines.extend(
            [
                f"第{index}条",
                f"价格: {price_str}",
                f"段位要求: {mastery_level} | 紫卡等级: {mod_rank} | 重Roll次数: {re_rolls}次 | 极性: {polarity}",
                f"紫卡属性: {attr_str}",
                f"卖家: {seller_name}（在线可交易）",
                "",
            ]
        )

    lines.append("提示: 价格单位为白金，游戏内直接搜索卖家名称即可发起交易")
    return "\n".join(lines)
