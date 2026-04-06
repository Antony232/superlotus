"""Service layer for bounty command flows."""

from __future__ import annotations

from managers.bounty_manager import bounty_manager
from services.service_models import ServiceError, ServiceResponse


class BountyService:
    """Handle user-facing bounty orchestration."""

    async def build_bounty_response(self) -> ServiceResponse:
        if not bounty_manager.data_loaded:
            bounty_manager.load_data()

        bounty_data = await bounty_manager.fetch_bounty_cycles()
        if not bounty_data:
            raise ServiceError("获取赏金任务失败")

        bounty_text = bounty_manager.format_bounty_cycles(bounty_data)
        bounty_content = bounty_manager.get_bounty_structured(bounty_data)
        return ServiceResponse.from_image_text(
            bounty_text,
            notice="正在查询赏金任务数据...",
            structured_content=bounty_content,
            image_name="bounty_cycles",
        )


bounty_service = BountyService()
