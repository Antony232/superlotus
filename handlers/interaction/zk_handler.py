from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message
from nonebot.params import CommandArg
import logging

from handlers._response import send_service_response
from services.riven_query_service import riven_query_service

logger = logging.getLogger(__name__)

riven_handler = on_command("紫卡", priority=12, block=True)


@riven_handler.handle()
async def handle_riven_command(bot: Bot, event: Event, args: Message = CommandArg()):
    try:
        payload = await riven_query_service.build_riven_response(args.extract_plain_text().strip())
        await send_service_response(bot, event, payload)
    except Exception as e:
        logger.error("紫卡查询异常: %s", e, exc_info=True)
        await bot.send(event, Message(f"查询紫卡时出错: {str(e)[:30]}..."))
