from nonebot import on_message
from nonebot.adapters.onebot.v11 import Bot, Event, Message
from nonebot.matcher import Matcher
from nonebot.rule import Rule
import logging

from core.formatters.response_formatter import ResponseFormatter
from handlers._response import get_user_error_message, send_service_response
from services.price_query_service import price_query_service
from utils.command_checker import extract_wm_query, is_wm_command

logger = logging.getLogger(__name__)

wm_handler = on_message(rule=Rule(is_wm_command), priority=10, block=True)


@wm_handler.handle()
async def handle_wm_message(bot: Bot, event: Event, matcher: Matcher):
    msg = event.get_plaintext().strip()
    original_query = extract_wm_query(msg)
    if not original_query:
        await bot.send(event, Message(ResponseFormatter.format_short_help()))
        return

    try:
        payload = await price_query_service.build_price_response(original_query)
        await send_service_response(bot, event, payload)
    except Exception as e:
        logger.error("查询异常: %s", e, exc_info=True)
        error_response = ResponseFormatter.format_error_response(get_user_error_message(e, f"查询'{original_query}'失败"))
        await bot.send(event, Message(error_response))
