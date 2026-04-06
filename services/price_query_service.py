"""Service layer for user-facing price query flows."""

from __future__ import annotations

import logging

from core.formatters.response_formatter import ResponseFormatter
from managers.wfm_translation_manager import wfm_translation_manager
from services.service_models import ServiceResponse
from utils.price_query_utils import query_item_price

logger = logging.getLogger(__name__)


class PriceQueryService:
    """Handle user-facing price query orchestration."""

    async def build_price_response(self, original_query: str) -> ServiceResponse:
        resolved_slug, _ = wfm_translation_manager.translate_item_query(original_query)
        result = await query_item_price(original_query)

        if not result.english_slug:
            return ServiceResponse.from_text(
                ResponseFormatter.format_error_response("无法识别物品名称"),
                success=False,
                metadata={
                    "result": result,
                    "display_name": original_query,
                    "resolved_slug": resolved_slug,
                },
            )

        display_name = wfm_translation_manager.get_item_display_name(
            result.english_slug, fallback=original_query
        )
        logger.info(
            "翻译结果: '%s' -> '%s' | alias命中: %s | 显示名称: %s",
            original_query,
            result.english_slug,
            resolved_slug,
            display_name,
        )

        if result.is_arcane:
            if not result.orders and not result.max_rank_orders:
                return ServiceResponse.from_text(
                    ResponseFormatter.format_error_response(
                        f"没有找到'{display_name}'的价格信息"
                    ),
                    success=False,
                    metadata={
                        "result": result,
                        "display_name": display_name,
                        "resolved_slug": resolved_slug,
                    },
                )

            response = ResponseFormatter.format_price_response(
                display_name,
                result.english_slug,
                result.orders or [],
                is_translated=True,
                is_arcane=True,
                rank0_orders=result.orders,
                max_rank_orders=result.max_rank_orders,
                max_rank=result.max_rank,
            )
            return ServiceResponse.from_text(
                response,
                metadata={
                    "result": result,
                    "display_name": display_name,
                    "resolved_slug": resolved_slug,
                },
            )

        if not result.orders:
            response = ResponseFormatter.format_error_response(
                f"物品 '{display_name}' 不存在或无卖出订单"
            )
            return ServiceResponse.from_text(
                response,
                success=False,
                metadata={
                    "result": result,
                    "display_name": display_name,
                    "resolved_slug": resolved_slug,
                },
            )

        response = ResponseFormatter.format_price_response(
            display_name,
            result.english_slug,
            result.orders,
            is_translated=True,
        )
        return ServiceResponse.from_text(
            response,
            metadata={
                "result": result,
                "display_name": display_name,
                "resolved_slug": resolved_slug,
            },
        )


price_query_service = PriceQueryService()
