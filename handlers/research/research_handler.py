"""科研命令处理器。"""

import logging

from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message

from handlers._response import get_user_error_message, send_service_response
from services.research_service import research_service

logger = logging.getLogger(__name__)

research_cmd = on_command("科研", priority=10, block=True, aliases={"research"})


@research_cmd.handle()
async def handle_research(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await research_service.build_research_response())
    except Exception as e:
        logger.error("处理科研命令失败: %s", e, exc_info=True)
        await bot.send(event, Message(get_user_error_message(e, "查询科研信息失败")))
