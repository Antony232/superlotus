"""Service layer for void trader command flows."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.paths import resolve_project_path
from core.translators.void_trader_translator import void_trader_translator
from managers.game_status_manager import game_status_manager
from services.service_models import ServiceError, ServiceResponse
from utils.time_utils import get_current_beijing_hour_minute

logger = logging.getLogger(__name__)


class VoidTraderService:
    """Handle user-facing void trader orchestration."""

    def __init__(self) -> None:
        self._cache: dict[str, dict[str, Any]] = {}
        self._node_translations: dict[str, str] | None = None

    def _load_node_translations(self) -> dict[str, str]:
        if self._node_translations is not None:
            return self._node_translations

        path = resolve_project_path("data/game_data/solNodes.json")
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except Exception as exc:
            logger.error("加载节点翻译数据失败: %s", exc)
            self._node_translations = {}
            return self._node_translations

        translations: dict[str, str] = {}
        for key, value in data.items():
            if isinstance(value, dict) and "value" in value:
                translations[key] = value["value"]
        self._node_translations = translations
        return translations

    def _translate_node(self, node: str) -> str:
        return self._load_node_translations().get(node, node)

    @staticmethod
    def _parse_timestamp(ts_data: dict[str, Any]) -> datetime | None:
        try:
            timestamp_ms = ts_data.get("$date", {}).get("$numberLong")
            if timestamp_ms:
                return datetime.utcfromtimestamp(int(timestamp_ms) / 1000)
        except Exception:
            return None
        return None

    @staticmethod
    def _format_time_remaining(expiry_utc: datetime) -> str:
        now_utc = datetime.utcnow()
        time_diff = expiry_utc - now_utc
        if time_diff.total_seconds() <= 0:
            return "已离开"
        total_seconds = int(time_diff.total_seconds())
        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60
        if days > 0:
            return f"{days}天{hours}小时"
        if hours > 0:
            return f"{hours}小时{minutes}分钟"
        return f"{minutes}分钟"

    @staticmethod
    def _format_arrival_time(activation_utc: datetime) -> tuple[str, str]:
        beijing_tz = timezone(timedelta(hours=8))
        activation_beijing = activation_utc.replace(tzinfo=timezone.utc).astimezone(
            beijing_tz
        )
        time_str = activation_beijing.strftime("%Y-%m-%d %H:%M:%S")
        now_utc = datetime.utcnow()
        time_diff = activation_utc - now_utc
        if time_diff.total_seconds() <= 0:
            return time_str, "已到达"
        total_seconds = int(time_diff.total_seconds())
        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60
        if days > 0:
            countdown = f"{days}天{hours}小时"
        elif hours > 0:
            countdown = f"{hours}小时{minutes}分钟"
        else:
            countdown = f"{minutes}分钟"
        return time_str, countdown

    def _build_trader_info(self, trader: dict[str, Any]) -> dict[str, Any]:
        activation = self._parse_timestamp(trader.get("Activation", {}))
        expiry = self._parse_timestamp(trader.get("Expiry", {}))
        return {
            "character": trader.get("Character", "虚空商人"),
            "node": self._translate_node(trader.get("Node", "未知节点")),
            "activation": activation,
            "expiry": expiry,
            "is_active": bool(activation and datetime.utcnow() >= activation),
        }

    @staticmethod
    def _translate_manifest(manifest: list[dict[str, Any]]) -> list[dict[str, Any]]:
        void_trader_translator.load_data()
        translated_items = void_trader_translator.translate_manifest(manifest)
        return [
            {
                "name": item["name_zh"] if item["name_zh"] else item["keyword"],
                "ducat": item["primePrice"],
                "credit": item["regularPrice"],
            }
            for item in translated_items
        ]

    @staticmethod
    def _display_width(value: str) -> int:
        width = 0
        for char in value:
            if (
                "\u4e00" <= char <= "\u9fff"
                or "\u3000" <= char <= "\u303f"
                or "\uff00" <= char <= "\uffef"
            ):
                width += 2
            else:
                width += 1
        return width

    def _pad_to_width(self, value: str, width: int, align: str = "left") -> str:
        padding = width - self._display_width(value)
        if padding <= 0:
            return value
        return (" " * padding) + value if align == "right" else value + (" " * padding)

    def _format_response(
        self, info: dict[str, Any], items: list[dict[str, Any]] | None = None
    ) -> str:
        lines = [
            "【虚空商人】",
            "=" * 40,
            f"  商人: {info['character']}",
            f"  节点: {info['node']}",
        ]
        if info["is_active"]:
            remaining = (
                self._format_time_remaining(info["expiry"])
                if info["expiry"]
                else "未知"
            )
            lines.append(f"  剩余时间: {remaining}")
            if items:
                lines.append("")
                lines.append(f"【商品列表】共{len(items)}件")
                lines.append("-" * 40)
                header_name = self._pad_to_width("名称", 24)
                header_ducat = self._pad_to_width("杜卡德金币", 8, "right")
                header_credit = self._pad_to_width("现金", 10, "right")
                lines.append(f"    {header_name} {header_ducat} {header_credit}")
                lines.append("-" * 40)
                for item in items:
                    name = item["name"]
                    while self._display_width(name) > 22:
                        name = name[:-1]
                    if self._display_width(item["name"]) > 22:
                        name = name[:-2] + ".."
                    padded_name = self._pad_to_width(name, 24)
                    padded_ducat = self._pad_to_width(str(item["ducat"]), 8, "right")
                    padded_credit = self._pad_to_width(str(item["credit"]), 10, "right")
                    lines.append(f"    {padded_name} {padded_ducat} {padded_credit}")
        else:
            if info["activation"]:
                arrival_time, countdown = self._format_arrival_time(info["activation"])
                lines.append(f"  到达时间: {arrival_time}")
                lines.append(f"  倒计时: {countdown}")
            else:
                lines.append("  状态: 即将到来")
        return "\n".join(lines)

    def _build_structured_content(
        self, info: dict[str, Any], items: list[dict[str, Any]] | None = None
    ) -> list[dict[str, Any]]:
        content = [
            {"type": "T1", "text": "虚空商人", "align": "center"},
            {
                "type": "T2",
                "text": info["character"],
                "align": "center",
                "meta": {"tag": "已到达" if info["is_active"] else "即将到来"},
            },
            {"type": "T4", "text": f"地点：{info['node']}"},
        ]

        if info["is_active"]:
            remaining = (
                self._format_time_remaining(info["expiry"])
                if info["expiry"]
                else "未知"
            )
            content.append({"type": "T4", "text": f"停留时间：{remaining}"})
            if items:
                content.append({"type": "T2", "text": f"商品列表 · 共 {len(items)} 件"})
                for item in items:
                    content.append(
                        {
                            "type": "T3",
                            "text": item["name"],
                            "meta": {"tag": f"{item['ducat']} 杜卡德"},
                        }
                    )
                    content.append({"type": "T4", "text": f"现金：{item['credit']:,}"})
        else:
            if info["activation"]:
                arrival_time, countdown = self._format_arrival_time(info["activation"])
                content.append({"type": "T4", "text": f"到达时间：{arrival_time}"})
                content.append({"type": "T4", "text": f"倒计时：{countdown}"})
        return content

    def _clear_expired_cache(self, current_activation: str) -> None:
        self._cache = {
            key: value
            for key, value in self._cache.items()
            if key == current_activation
        }

    async def build_void_trader_response(self) -> ServiceResponse:
        world_data = await game_status_manager.fetch_world_state()
        if not world_data:
            raise ServiceError("获取世界状态失败，请稍后重试")

        void_traders = world_data.get("VoidTraders", [])
        if not void_traders:
            raise ServiceError("当前没有虚空商人数据")

        trader = void_traders[0]
        activation_ts = (
            trader.get("Activation", {}).get("$date", {}).get("$numberLong", "")
        )
        expiry_ts = trader.get("Expiry", {}).get("$date", {}).get("$numberLong", "")
        if expiry_ts:
            expiry_time = datetime.utcfromtimestamp(int(expiry_ts) / 1000)
            if datetime.utcnow() > expiry_time:
                self._clear_expired_cache("")
                raise ServiceError("虚空商人已离开，请等待下次到来")

        self._clear_expired_cache(activation_ts)
        cached = self._cache.get(activation_ts)
        if cached:
            info = cached["info"]
            items = cached["items"]
        else:
            info = self._build_trader_info(trader)
            items = None
            if info["is_active"] and trader.get("Manifest"):
                items = self._translate_manifest(trader["Manifest"])
                items.sort(key=lambda item: item["ducat"], reverse=True)
            if info["is_active"]:
                self._cache[activation_ts] = {"info": info, "items": items}

        response_text = self._format_response(info, items)
        return ServiceResponse.from_image_text(
            response_text,
            notice="正在查询虚空商人信息...",
            structured_content=self._build_structured_content(info, items),
            image_name="void_trader",
            render_config={
                "theme": "trader",
                "header_title": "虚空商人",
                "header_subtitle": "Baro Ki'Teer 到访情报",
                "updated_at": f"{get_current_beijing_hour_minute()} 北京时间",
                "status_tag": "Trader",
                "page_max_height": 1720,
            },
        )


void_trader_service = VoidTraderService()
