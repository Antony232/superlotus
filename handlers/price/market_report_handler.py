"""市场分析命令处理器。"""

import logging

from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message

from handlers._response import get_user_error_message, send_service_response
from services.market_report_service import market_report_service

logger = logging.getLogger(__name__)

market_analysis = on_command("市场分析", priority=10, block=True)


@market_analysis.handle()
async def handle_market_analysis(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await market_report_service.build_report_payload(force_refresh=False))
        logger.info("市场分析命令处理成功")
    except Exception as e:
        logger.error("市场分析异常: %s", e, exc_info=True)
        await bot.send(event, Message(get_user_error_message(e, "市场分析失败")))
