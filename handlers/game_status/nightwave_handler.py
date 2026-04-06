"""午夜电波命令处理器。"""

import logging

from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, MessageEvent, Message

from handlers._response import get_user_error_message, send_service_response
from services.nightwave_service import nightwave_service

logger = logging.getLogger(__name__)

nightwave_cmd = on_command("电波", aliases={"午夜电波", "nightwave"}, priority=15, block=True)


class NightwaveHandler:
    async def handle_nightwave_command(self, event: MessageEvent | None = None) -> str:
        payload = await nightwave_service.build_nightwave_response()
        return payload.text or ""

    async def get_nightwave_text(self) -> str:
        payload = await nightwave_service.build_nightwave_response()
        return payload.text or ""


nightwave_handler = NightwaveHandler()


@nightwave_cmd.handle()
async def handle_nightwave(bot: Bot, event: MessageEvent):
    try:
        await send_service_response(bot, event, await nightwave_service.build_nightwave_response())
    except Exception as e:
        logger.error("处理午夜电波命令异常: %s", e, exc_info=True)
        await bot.send(event, Message(get_user_error_message(e, "查询午夜电波失败")))
