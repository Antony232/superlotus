"""Service layer for nightwave command flows."""

from __future__ import annotations

from managers.nightwave_manager import NightwaveManager
from services.service_models import ServiceError, ServiceResponse


class NightwaveService:
    """Handle user-facing nightwave orchestration."""

    def __init__(self) -> None:
        self.manager = NightwaveManager()

    async def build_nightwave_response(self) -> ServiceResponse:
        nightwave_data = await self.manager.fetch_nightwave_info()
        if not nightwave_data:
            raise ServiceError("无法获取午夜电波数据")

        result = self.manager.format_nightwave_info(nightwave_data)
        content = [
            {"type": "T1", "text": "午夜电波", "align": "center"},
            {
                "type": "T2",
                "text": f"赛季 {nightwave_data['season']} · 阶段 {nightwave_data['phase']}",
                "align": "center",
            },
        ]
        for index, challenge in enumerate(nightwave_data["challenges"], 1):
            title = challenge["title"]
            title = __import__("re").sub(r"<DT_\w+>", "", title)
            prefix = "日常" if challenge["is_daily"] else "周常"
            content.append(
                {
                    "type": "T3",
                    "text": f"{index}. [{prefix}] {title}",
                }
            )
            content.append(
                {
                    "type": "T4",
                    "text": f"声望 +{challenge['standing']} · {challenge['remaining_time']}",
                }
            )
        return ServiceResponse.from_image_text(
            result,
            structured_content=content,
            image_name="nightwave",
        )


nightwave_service = NightwaveService()
