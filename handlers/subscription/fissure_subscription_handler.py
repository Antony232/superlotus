from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message
from nonebot.params import CommandArg
import logging

from handlers._response import send_service_response
from services.fissure_subscription_service import fissure_subscription_service

logger = logging.getLogger(__name__)

subscribe_handler = on_command("订阅裂缝", aliases={"订阅", "subscribe", "订阅虚空裂缝"}, priority=15, block=True)
unsubscribe_handler = on_command("取消订阅", aliases={"取消", "退订", "unsubscribe"}, priority=15, block=True)
list_subscriptions_handler = on_command("我的订阅", aliases={"订阅列表", "list", "subscriptions"}, priority=15, block=True)


@subscribe_handler.handle()
async def handle_subscribe_command(bot: Bot, event: Event, args: Message = CommandArg()):
    try:
        payload = fissure_subscription_service.build_subscribe_response(
            user_id=str(event.user_id),
            group_id=str(event.group_id) if hasattr(event, "group_id") and event.group_id else None,
            raw_args=args.extract_plain_text(),
        )
        await send_service_response(bot, event, payload)
    except Exception as e:
        logger.error("处理订阅命令异常: %s", e, exc_info=True)
        await bot.send(event, Message("订阅失败，请稍后再试"))


@unsubscribe_handler.handle()
async def handle_unsubscribe_command(bot: Bot, event: Event, args: Message = CommandArg()):
    try:
        payload = fissure_subscription_service.build_unsubscribe_response(
            user_id=str(event.user_id),
            group_id=str(event.group_id) if hasattr(event, "group_id") and event.group_id else None,
            raw_args=args.extract_plain_text(),
        )
        await send_service_response(bot, event, payload)
    except Exception as e:
        logger.error("处理取消订阅命令异常: %s", e, exc_info=True)
        await bot.send(event, Message("取消订阅失败，请稍后再试"))


@list_subscriptions_handler.handle()
async def handle_list_subscriptions_command(bot: Bot, event: Event):
    try:
        payload = fissure_subscription_service.build_list_response(
            user_id=str(event.user_id),
            group_id=str(event.group_id) if hasattr(event, "group_id") and event.group_id else None,
        )
        await send_service_response(bot, event, payload)
    except Exception as e:
        logger.error("处理查看订阅列表命令异常: %s", e, exc_info=True)
        await bot.send(event, Message("查看订阅列表失败，请稍后再试"))
