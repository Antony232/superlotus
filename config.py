# config.py - 主配置文件（支持环境变量）
import os
import random
from dataclasses import dataclass, asdict
from typing import Dict, Any
from pathlib import Path
from app.paths import resolve_project_path


@dataclass(slots=True)
class WarframeMarketSettings:
    base_url: str
    asset_url: str
    language: str
    platform: str
    crossplay: bool
    rate_limit: int


@dataclass(slots=True)
class BotRuntimeSettings:
    command_prefix: str
    cache_time: int
    max_results: int
    qq_number: str


@dataclass(slots=True)
class CacheRuntimeSettings:
    enabled: bool
    path: str


@dataclass(slots=True)
class ApiProviderSettings:
    enabled: bool
    api_key: str
    base_url: str
    model: str
    timeout: int
    max_retries: int


@dataclass(slots=True)
class MarketReportRuntimeSettings:
    enabled: bool
    auto_push: bool
    image_output_dir: str
    target_group: int
    schedule_day: int
    schedule_hour: int
    schedule_minute: int
    max_items_per_category: int


class Config:
    def __init__(self):
        self.config = self.load_config()
        self._hydrate_settings()
        self.sync_runtime_views()
        self.ensure_directories()

    def _hydrate_settings(self) -> None:
        wfm_config = self.config.get("wfm_api", {})
        self.wfm_api_settings = WarframeMarketSettings(
            base_url=str(wfm_config.get("base_url", "https://api.warframe.market/v2")),
            asset_url=str(
                wfm_config.get("asset_url", "https://warframe.market/static/assets")
            ),
            language=str(wfm_config.get("language", "en")),
            platform=str(wfm_config.get("platform", "pc")),
            crossplay=bool(wfm_config.get("crossplay", True)),
            rate_limit=int(wfm_config.get("rate_limit", 3)),
        )

        bot_config = self.config.get("bot", {})
        self.bot_runtime = BotRuntimeSettings(
            command_prefix=str(bot_config.get("command_prefix", "/wm")),
            cache_time=int(bot_config.get("cache_time", 30)),
            max_results=int(bot_config.get("max_results", 10)),
            qq_number=str(bot_config.get("qq_number", "2093845106")),
        )

        cache_config = self.config.get("cache", {})
        self.cache_runtime = CacheRuntimeSettings(
            enabled=bool(cache_config.get("enabled", True)),
            path=str(cache_config.get("path", "./cache")),
        )

        ai_config = self.config.get("ai_api", {})
        self.ai_api = ApiProviderSettings(
            enabled=bool(ai_config.get("enabled", True)),
            api_key=str(ai_config.get("api_key", "")),
            base_url=str(
                ai_config.get(
                    "base_url", "https://api.deepseek.com/v1/chat/completions"
                )
            ),
            model=str(ai_config.get("model", "deepseek-chat")),
            timeout=int(ai_config.get("timeout", 20)),
            max_retries=int(ai_config.get("max_retries", 2)),
        )

        qwen_config = self.config.get("qwen_api", {})
        self.qwen_api = ApiProviderSettings(
            enabled=bool(qwen_config.get("enabled", False)),
            api_key=str(qwen_config.get("api_key", "")),
            base_url=str(
                qwen_config.get(
                    "base_url",
                    "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                )
            ),
            model=str(qwen_config.get("model", "qwen-max")),
            timeout=int(qwen_config.get("timeout", 20)),
            max_retries=int(qwen_config.get("max_retries", 2)),
        )

        report_config = self.config.get("market_report", {})
        self.market_report_runtime = MarketReportRuntimeSettings(
            enabled=bool(report_config.get("enabled", True)),
            auto_push=bool(report_config.get("auto_push", True)),
            image_output_dir=str(
                report_config.get("image_output_dir", "./market_images")
            ),
            target_group=int(report_config.get("target_group", 813532268)),
            schedule_day=int(report_config.get("schedule_day", 0)),
            schedule_hour=int(report_config.get("schedule_hour", 10)),
            schedule_minute=int(report_config.get("schedule_minute", 0)),
            max_items_per_category=int(report_config.get("max_items_per_category", 10)),
        )

    def ensure_directories(self):
        """确保必要的目录存在"""
        for path_value in (
            self.cache_runtime.path,
            self.market_report_runtime.image_output_dir,
        ):
            resolve_project_path(path_value).mkdir(parents=True, exist_ok=True)

    def load_config(self) -> Dict[str, Any]:
        """加载配置（优先读取环境变量）"""
        return {
            "wfm_api": {
                "base_url": os.getenv(
                    "WFM_API_BASE_URL", "https://api.warframe.market/v2"
                ),
                "asset_url": "https://warframe.market/static/assets",
                "language": "en",
                "platform": os.getenv("WFM_PLATFORM", "pc"),
                "crossplay": os.getenv("WFM_CROSSPLAY", "true").lower() == "true",
                "rate_limit": int(os.getenv("WFM_RATE_LIMIT", 3)),
            },
            "bot": {
                "command_prefix": "/wm",
                "cache_time": 30,
                "max_results": 10,
                "qq_number": os.getenv(
                    "BOT_QQ_NUMBER", "2093845106"
                ),  # 支持环境变量配置
            },
            "cache": {
                "enabled": os.getenv("CACHE_ENABLED", "true").lower() == "true",
                "path": os.getenv("CACHE_PATH", "./cache"),
            },
            "catgirl_personality": {
                "name": "超级小莲",
                "greetings": [
                    "喵~ 找到价格信息了！",
                    "锵锵~ 价格信息来啦！",
                    "主人，我查到了哦~",
                ],
                "emojis": ["💫", "✨", "🌟", "⭐", "🐱", "🐾", "🌸", "🎀"],
                "suffixes": ["喵~", "啦~", "哦！", "呢~", "呐！"],
                "ending_phrases": [
                    "主人，这四个是最低价哦，赶快去交易吧喵~",
                    "这四个都是最低价呢，希望主人能买到心仪的物品~",
                    "价格都在这里啦，祝主人交易顺利喵~",
                    "喵~ 找到最划算的价格了，快去联系卖家吧！",
                    "这些卖家都在线呢，主人快去找他们交易吧~",
                ],
                "at_responses": [
                    "喵~ 主人叫小莲有什么事吗？",
                    "啊啦~ 主人在叫我吗？小莲在这里呢！",
                    "喵呜~ 小莲听到了！需要帮忙吗？",
                    "主人主人，小莲在哦！是不是想查询价格呀？",
                    "锵锵~ 小莲登场！主人有什么吩咐喵~",
                    "（竖起耳朵）喵？主人在叫小莲吗？",
                    "小莲来啦！主人是不是需要查询Warframe Market的价格呢？",
                    "喵~ 小莲在这里！随时为主人服务哦！",
                    "（摇晃尾巴）主人，小莲已经准备好啦！",
                    "呜喵~ 听到主人的召唤了！有什么可以帮您的吗？",
                    "主人，小莲在这里呢！需要查询价格的话，请使用 /wm 命令哦！",
                    "喵~ 小莲的耳朵可是很灵的！主人有什么需要吗？",
                    "（开心地转圈）主人叫小莲啦！小莲好开心喵~",
                    "主人，小莲已经上线了！需要帮忙查询物品价格吗？",
                    "喵呜~ 小莲听到主人的声音了！请吩咐吧！",
                ],
                "casual_responses": [
                    "喵~ 今天也是充满干劲的一天呢！",
                    "主人，要和小莲一起玩游戏吗？",
                    "小莲最喜欢帮助主人查询价格了！",
                    "喵呜~ 主人对小莲真好！",
                    "今天的Warframe市场也很热闹呢！",
                    "主人，您知道吗？小莲可是价格查询专家哦！",
                    "喵~ 看到主人小莲就好开心！",
                    "主人有什么想查询的物品吗？小莲随时待命！",
                    "小莲会努力帮主人找到最划算的价格的！",
                    "喵~ 主人今天想查询什么物品呢？",
                ],
            },
            "ai_api": {
                "enabled": os.getenv("AI_ENABLED", "true").lower() == "true",
                "api_key": os.getenv("AI_API_KEY", ""),
                "base_url": os.getenv(
                    "AI_API_BASE_URL", "https://api.deepseek.com/v1/chat/completions"
                ),
                "model": os.getenv("AI_MODEL", "deepseek-chat"),
                "timeout": int(os.getenv("AI_TIMEOUT", "20")),
                "max_retries": int(os.getenv("AI_MAX_RETRIES", "2")),
            },
            "qwen_api": {
                "enabled": os.getenv("QWEN_ENABLED", "false").lower() == "true",
                "api_key": os.getenv("QWEN_API_KEY", ""),
                "base_url": os.getenv(
                    "QWEN_API_BASE_URL",
                    "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                ),
                "model": os.getenv("QWEN_MODEL", "qwen-max"),
                "timeout": int(os.getenv("QWEN_TIMEOUT", "20")),
                "max_retries": int(os.getenv("QWEN_MAX_RETRIES", "2")),
            },
            "market_report": {
                "enabled": os.getenv("MARKET_REPORT_ENABLED", "true").lower() == "true",
                "auto_push": os.getenv("MARKET_REPORT_AUTO_PUSH", "true").lower()
                == "true",
                "image_output_dir": os.getenv(
                    "MARKET_REPORT_IMAGE_OUTPUT_DIR", "./market_images"
                ),
                "target_group": int(
                    os.getenv("MARKET_REPORT_TARGET_GROUP", "813532268")
                ),
                "schedule_day": int(os.getenv("MARKET_REPORT_SCHEDULE_DAY", "0")),
                "schedule_hour": int(os.getenv("MARKET_REPORT_SCHEDULE_HOUR", "10")),
                "schedule_minute": int(os.getenv("MARKET_REPORT_SCHEDULE_MINUTE", "0")),
                "max_items_per_category": int(
                    os.getenv("MARKET_REPORT_MAX_ITEMS_PER_CATEGORY", "10")
                ),
            },
        }

    @property
    def wfm_api(self) -> Dict[str, Any]:
        return asdict(self.wfm_api_settings)

    @property
    def bot_settings(self) -> Dict[str, Any]:
        return asdict(self.bot_runtime)

    @property
    def cache_settings(self) -> Dict[str, Any]:
        return asdict(self.cache_runtime)

    @property
    def personality(self) -> Dict[str, Any]:
        return self.config.get("catgirl_personality", {})

    @property
    def market_report_settings(self) -> Dict[str, Any]:
        return self.config.get("market_report", {})

    def sync_runtime_views(self) -> None:
        """Keep dict compatibility view aligned with typed settings."""
        self.config["wfm_api"] = asdict(self.wfm_api_settings)
        self.config["bot"] = asdict(self.bot_runtime)
        self.config["cache"] = asdict(self.cache_runtime)
        self.config["ai_api"] = asdict(self.ai_api)
        self.config["qwen_api"] = asdict(self.qwen_api)
        self.config["market_report"] = asdict(self.market_report_runtime)

    def resolve_path(self, path_value: str) -> Path:
        """Resolve project data paths without relying on cwd."""
        return resolve_project_path(path_value)

    def get_market_report_target_group(self) -> int:
        """获取市场报告推送目标群号"""
        return self.market_report_runtime.target_group

    def is_market_report_enabled(self) -> bool:
        """是否启用市场报告功能"""
        return self.market_report_runtime.enabled

    def is_auto_push_enabled(self) -> bool:
        """是否启用自动推送"""
        return self.market_report_runtime.auto_push

    def get_random_greeting(self) -> str:
        greetings = self.personality.get("greetings", [])
        return random.choice(greetings) if greetings else "查询结果"

    def get_random_emoji(self) -> str:
        emojis = self.personality.get("emojis", [])
        return random.choice(emojis) if emojis else "💫"

    def get_random_ending_phrase(self) -> str:
        phrases = self.personality.get("ending_phrases", [])
        return random.choice(phrases) if phrases else ""

    def get_random_at_response(self) -> str:
        """随机获取@回应"""
        responses = self.personality.get("at_responses", [])
        return random.choice(responses) if responses else "喵~ 我在呢！"

    def get_random_casual_response(self) -> str:
        """随机获取闲聊回应"""
        responses = self.personality.get("casual_responses", [])
        return random.choice(responses) if responses else "喵~ 今天天气真好！"

    def get_bot_qq_number(self) -> str:
        """获取机器人QQ号"""
        result = self.bot_runtime.qq_number
        if not result:
            result = os.getenv("BOT_QQ_NUMBER", "2093845106")
        return result


# 全局配置实例
config = Config()
