"""Service layer for research command flows."""

from __future__ import annotations

from managers.archimedea_manager import ArchimedeaManager
from managers.game_status_manager import GameStatusManager
from managers.temporal_archimedea_manager import get_temporal_archimedea_manager
from services.service_models import ServiceError, ServiceResponse


def _get_archimedea_manager() -> tuple[
    ArchimedeaManager | None, GameStatusManager | None
]:
    try:
        from managers.translation_manager import (
            GameStatusTranslator,
            TranslationManager,
        )

        game_status_manager = GameStatusManager()
        translation_manager = TranslationManager()
        game_translator = GameStatusTranslator()

        translation_manager.load_translations()
        game_translator.load_translations()

        archimedea_manager = ArchimedeaManager(
            translation_manager=translation_manager,
            game_translator=game_translator,
            world_state_fetcher=game_status_manager.fetch_world_state,
        )
        return archimedea_manager, game_status_manager
    except Exception:
        return None, None


class ResearchService:
    """Handle user-facing research orchestration."""

    async def build_research_response(self) -> ServiceResponse:
        archimedea_manager, game_status_manager = _get_archimedea_manager()
        ta_manager = get_temporal_archimedea_manager()

        if not archimedea_manager or not ta_manager or not game_status_manager:
            raise ServiceError("无法初始化科研管理器，请联系管理员")

        archimedea_data = await archimedea_manager.get_archimedea_info()
        ta_data = await ta_manager.get_temporal_archimedea_info()
        world_state = await game_status_manager.fetch_world_state()
        conquests = world_state.get("Conquests", []) if world_state else []

        content = [{"type": "T1", "text": "科研任务查询", "align": "center"}]
        content.extend(
            archimedea_manager.get_archimedea_structured(archimedea_data, conquests)
        )
        content.extend(ta_manager.get_temporal_archimedea_structured(ta_data))

        archimedea_text = archimedea_manager.format_archimedea_message(
            archimedea_data, conquests
        )
        ta_text = ta_manager.format_temporal_archimedea_message(ta_data)
        combined_text = f"{archimedea_text}\n\n{ta_text}"
        return ServiceResponse.from_image_text(
            combined_text,
            notice="正在查询科研数据...",
            structured_content=content,
            image_name="research_overview",
        )


research_service = ResearchService()
