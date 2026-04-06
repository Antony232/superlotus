from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, Message
from nonebot.params import CommandArg
import logging

from core.formatters.response_formatter import ResponseFormatter
from handlers._response import get_user_error_message, send_service_response
from services.game_status_service import game_status_service

logger = logging.getLogger(__name__)

game_status_handler = on_command("game_status", aliases={"状态", "game", "status"}, priority=15, block=True)
alert_handler = on_command("警报", aliases={"alerts", "alert"}, priority=15, block=True)
sortie_handler = on_command("突击", aliases={"sortie", "sorties", "archon"}, priority=15, block=True)
fissure_handler = on_command("裂缝", aliases={"虚空裂缝", "fissure", "fissures", "古纪", "前纪", "中纪", "后纪", "安魂", "全能"}, priority=15, block=True)
hard_fissure_handler = on_command("钢铁裂缝", aliases={"钢铁", "/钢铁裂缝", "hardfissure", "hard", "钢铁虚空裂缝"}, priority=15, block=True)
normal_fissure_handler = on_command("普通裂缝", aliases={"普通", "/普通裂缝", "normalfissure", "normal", "普通虚空裂缝"}, priority=15, block=True)
all_handler = on_command("all", aliases={"全部", "所有", "gameall", "statusall"}, priority=15, block=True)
plain_handler = on_command("平原", aliases={"平原时间", "昼夜", "希图斯", "福尔图娜", "魔胎之境"}, priority=15, block=True)


@game_status_handler.handle()
async def handle_game_status(bot: Bot, event: Event, args: Message = CommandArg()):
    command = args.extract_plain_text().strip().lower()
    if not command:
        await bot.send(event, Message(ResponseFormatter.format_short_help()))
        return
    if command in ["警报", "alerts", "alert"]:
        await handle_alert_command(bot, event)
    elif command in ["突击", "sortie", "sorties"]:
        await handle_sortie_command(bot, event)
    elif command in ["裂缝", "虚空裂缝", "fissure"]:
        await handle_fissure_command(bot, event, args)
    elif command in ["all", "全部", "所有"]:
        await handle_all_command(bot, event)
    else:
        await bot.send(event, Message(ResponseFormatter.format_short_help()))


@plain_handler.handle()
async def handle_plain_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_plain_payload())
    except Exception as e:
        logger.error("查询平原状态异常: %s", e, exc_info=True)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询平原昼夜信息失败"))))


@alert_handler.handle()
async def handle_alert_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_alert_response())
    except Exception as e:
        logger.error("查询警报异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询警报信息失败"))))


@sortie_handler.handle()
async def handle_sortie_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_sortie_response())
    except Exception as e:
        logger.error("查询突击异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询突击信息失败"))))


@fissure_handler.handle()
async def handle_fissure_command(bot: Bot, event: Event, args: Message = CommandArg()):
    try:
        param = args.extract_plain_text().strip().lower()
        difficulty_filter = "hard" if param in {"钢铁", "hard"} else "normal" if param in {"普通", "normal"} else "all"
        await send_service_response(bot, event, await game_status_service.build_fissure_payload(difficulty_filter))
    except Exception as e:
        logger.error("查询裂缝异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询裂缝信息失败"))))


@hard_fissure_handler.handle()
async def handle_hard_fissure_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_fissure_payload("hard"))
    except Exception as e:
        logger.error("查询钢铁裂缝异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询钢铁裂缝信息失败"))))


@normal_fissure_handler.handle()
async def handle_normal_fissure_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_fissure_payload("normal"))
    except Exception as e:
        logger.error("查询普通裂缝异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询普通裂缝信息失败"))))


@all_handler.handle()
async def handle_all_command(bot: Bot, event: Event):
    try:
        await send_service_response(bot, event, await game_status_service.build_all_status_response(), text_chunk_size=800)
    except Exception as e:
        logger.error("查询所有状态异常: %s", e)
        await bot.send(event, Message(ResponseFormatter.format_error_response(get_user_error_message(e, "查询游戏状态信息失败"))))


async def get_game_status_help() -> str:
    return ResponseFormatter.format_short_help()
