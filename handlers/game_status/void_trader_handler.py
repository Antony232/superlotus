"""虚空商人命令处理器。"""

import logging

from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message

from handlers._response import get_user_error_message, send_service_response
from services.void_trader_service import void_trader_service

logger = logging.getLogger(__name__)

void_trader_handler = on_command("商人", aliases={"虚空商人"}, priority=15, block=True)


@void_trader_handler.handle()
async def handle_void_trader(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await void_trader_service.build_void_trader_response())
    except Exception as e:
        logger.error("查询虚空商人异常: %s", e, exc_info=True)
        await bot.send(event, Message(get_user_error_message(e, "查询虚空商人失败")))
