"""Shared response helpers for command handlers."""

from __future__ import annotations

from nonebot.adapters.onebot.v11 import Message, MessageSegment

from core.renderers import text_image_renderer
from services.service_models import ServiceError, ServiceResponse


async def send_service_response(
    bot, event, payload: ServiceResponse, *, text_chunk_size: int | None = None
) -> None:
    """Send a unified service response through the bot adapter."""
    if payload.notice:
        await bot.send(event, Message(payload.notice))

    image_path = payload.image_path
    image_paths = payload.image_paths or []
    should_render_image = bool(
        image_paths
        or image_path
        or payload.structured_content
        or (payload.text and payload.metadata.get("render_text_image", True))
    )

    if should_render_image:
        try:
            if not image_path and not image_paths:
                image_paths = text_image_renderer.render_to_files(
                    structured_content=payload.structured_content,
                    plain_text=payload.text,
                    image_name=payload.metadata.get("image_name", "service_response"),
                    render_config=payload.metadata.get("render_config"),
                )
            elif image_path and not image_paths:
                image_paths = [image_path]

            for path in image_paths:
                image_uri = f"file:///{path.replace(chr(92), '/')}"
                await bot.send(event, Message(MessageSegment.image(image_uri)))
            return
        except Exception:
            image_path = None

    if payload.text:
        if text_chunk_size and len(payload.text) > text_chunk_size:
            for index in range(0, len(payload.text), text_chunk_size):
                await bot.send(
                    event, Message(payload.text[index : index + text_chunk_size])
                )
        else:
            await bot.send(event, Message(payload.text))


def get_user_error_message(error: Exception, default_message: str) -> str:
    """Map internal exceptions to user-facing messages."""
    if isinstance(error, ServiceError):
        return error.user_message
    return default_message
