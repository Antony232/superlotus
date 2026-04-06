"""Market report service."""

from __future__ import annotations

import asyncio
import logging

from config import config
from core.formatters.market_report_formatter import MarketReportFormatter
from managers.market_data_manager import market_data_manager
from services.service_models import ServiceError, ServiceResponse

logger = logging.getLogger(__name__)


class MarketReportService:
    """Generate formatted market reports."""

    def __init__(self):
        self.data_manager = market_data_manager
        self.formatter = MarketReportFormatter()

    async def generate_report(self, force_refresh: bool = False):
        try:
            rankings = await self.data_manager.get_market_report(
                force_refresh=force_refresh
            )
            if not rankings:
                return None
            return {
                "rankings": rankings,
                "generated_at": self.data_manager.get_cache_time(),
                "is_cached": not force_refresh and self.data_manager.is_cache_valid(),
            }
        except Exception as exc:
            logger.error("生成市场报告失败: %s", exc, exc_info=True)
            return None

    def format_report(self, report_data):
        if not report_data or "rankings" not in report_data:
            return {}
        rankings = report_data["rankings"]
        return {
            "volume": self.formatter.format_volume_ranking(rankings),
            "price": self.formatter.format_price_ranking(rankings),
            "gain": self.formatter.format_gain_ranking(rankings),
            "loss": self.formatter.format_loss_ranking(rankings),
        }

    async def get_report_payload_data(self, force_refresh: bool = False):
        report_data = await self.generate_report(force_refresh=force_refresh)
        if not report_data:
            return None
        return {
            "data": report_data,
            "formatted_text": self.format_report(report_data),
        }

    async def build_report_payload(
        self, force_refresh: bool = False
    ) -> ServiceResponse:
        full_report = await self.get_report_payload_data(force_refresh=force_refresh)
        if not full_report:
            raise ServiceError("暂无市场数据，请稍后再试")

        report_sections = full_report["formatted_text"]
        combined_text = "\n\n".join(
            section
            for section in [
                report_sections.get("volume", ""),
                report_sections.get("price", ""),
                report_sections.get("gain", ""),
                report_sections.get("loss", ""),
            ]
            if section
        )
        return ServiceResponse.from_text(
            combined_text,
            notice="正在生成 PRIME 市场分析报告...",
        )


market_report_service = MarketReportService()
