"""Application orchestration for SuperLotus."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import nonebot
from nonebot import get_driver
from nonebot.adapters.onebot.v11 import Adapter as OneBotV11Adapter

from app.bootstrap import load_handlers
from app.lifecycle import BackgroundTaskManager
from config import config
from core.api_manager import api_manager
from core.cache_manager import cache
from core.logger_config import print_banner, setup_logger
from managers.bounty_manager import bounty_manager
from managers.fissure_monitor import fissure_monitor
from managers.game_status_manager import game_status_manager
from managers.translation_manager import translation_manager, translator
from managers.void_trader_monitor import void_trader_monitor
from managers.zariman_bounty_monitor import zariman_bounty_monitor

logger = logging.getLogger(__name__)


class SuperLotusApplication:
    """Own framework setup and app lifecycle wiring."""

    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parent.parent
        self.task_manager = BackgroundTaskManager()
        self.driver = None
        self._logger_ready = False

    def bootstrap(self) -> None:
        """Configure process state, framework, and handlers."""
        self._configure_process()
        self._configure_logging()
        self._init_nonebot()
        self._load_translations()
        load_handlers()
        self._register_lifecycle_hooks()

    def run(self) -> None:
        """Run the app."""
        print_banner()
        bot_qq = config.get_bot_qq_number()
        platform = config.wfm_api_settings.platform
        logger.info("Bot: %s | platform: %s", bot_qq, platform)
        nonebot.run(host="0.0.0.0", port=8080)

    def _configure_process(self) -> None:
        os.chdir(self.project_root)

    def _configure_logging(self) -> None:
        if not self._logger_ready:
            setup_logger()
            self._logger_ready = True

    def _init_nonebot(self) -> None:
        nonebot.init()
        self.driver = get_driver()
        self.driver.register_adapter(OneBotV11Adapter)  # type: ignore[arg-type]

    def _load_translations(self) -> None:
        translation_manager.load_translations()
        translator.load_translations()

    def _register_lifecycle_hooks(self) -> None:
        assert self.driver is not None

        @self.driver.on_startup
        async def _startup() -> None:
            await self.startup()

        @self.driver.on_bot_connect
        async def _on_bot_connect(bot) -> None:
            await self.on_bot_connect(bot)

        @self.driver.on_shutdown
        async def _shutdown() -> None:
            await self.shutdown()

    async def startup(self) -> None:
        logger.info("Starting background services...")
        bounty_manager.load_data()
        self.task_manager.create("fissure_monitor", fissure_monitor.start())
        self.task_manager.create(
            "zariman_bounty_monitor", zariman_bounty_monitor.start()
        )
        self.task_manager.create("void_trader_monitor", void_trader_monitor.start())
        logger.info("Startup complete")

    async def on_bot_connect(self, bot: Any) -> None:
        from managers.market_report_scheduler import market_report_scheduler

        logger.info("Bot connected")
        zariman_bounty_monitor.set_bot(bot)

        if not config.is_market_report_enabled():
            logger.info("Market report disabled")
            return

        market_report_scheduler.set_bot(bot)
        market_report_scheduler.start()
        logger.info("Market report scheduler started")

    async def shutdown(self) -> None:
        from managers.market_report_scheduler import market_report_scheduler

        market_report_scheduler.stop()
        await fissure_monitor.stop()
        await zariman_bounty_monitor.stop()
        await void_trader_monitor.stop()
        await self.task_manager.cancel_all()
        await api_manager.close()
        await game_status_manager.close()
        await cache.clear_expired()
        logger.info("Shutdown complete")
