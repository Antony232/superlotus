from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message
import logging

from core.formatters.response_formatter import ResponseFormatter
from handlers._response import get_user_error_message, send_service_response
from services.bounty_service import bounty_service

logger = logging.getLogger(__name__)

bounty_handler = on_command("赏金", aliases={"bounty", "bounties", "赏金任务"}, priority=15, block=True)


@bounty_handler.handle()
async def handle_bounty_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await bounty_service.build_bounty_response())
    except Exception as e:
        logger.error("处理赏金命令异常: %s", e, exc_info=True)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询赏金任务失败"))))
