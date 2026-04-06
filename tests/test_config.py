import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import Config


class ConfigTests(unittest.TestCase):
    def test_typed_runtime_settings_are_hydrated_from_env(self) -> None:
        overrides = {
            "AI_ENABLED": "false",
            "AI_API_KEY": "test-key",
            "QWEN_ENABLED": "true",
            "QWEN_API_KEY": "qwen-key",
            "MARKET_REPORT_TARGET_GROUP": "123456",
        }

        with patch.dict(os.environ, overrides, clear=False):
            cfg = Config()

        self.assertFalse(cfg.ai_api.enabled)
        self.assertEqual("test-key", cfg.ai_api.api_key)
        self.assertTrue(cfg.qwen_api.enabled)
        self.assertEqual("qwen-key", cfg.qwen_api.api_key)
        self.assertEqual("pc", cfg.wfm_api_settings.platform)
        self.assertTrue(cfg.cache_runtime.enabled)
        self.assertEqual(123456, cfg.market_report_runtime.target_group)
        self.assertEqual("test-key", cfg.config["ai_api"]["api_key"])

    def test_typed_runtime_settings_cover_wfm_bot_and_cache(self) -> None:
        overrides = {
            "WFM_PLATFORM": "ps4",
            "WFM_RATE_LIMIT": "5",
            "BOT_QQ_NUMBER": "10001",
            "CACHE_ENABLED": "false",
            "CACHE_PATH": "./custom-cache",
        }

        with patch.dict(os.environ, overrides, clear=False):
            cfg = Config()

        self.assertEqual("ps4", cfg.wfm_api_settings.platform)
        self.assertEqual(5, cfg.wfm_api_settings.rate_limit)
        self.assertEqual("10001", cfg.bot_runtime.qq_number)
        self.assertFalse(cfg.cache_runtime.enabled)
        self.assertEqual("./custom-cache", cfg.cache_runtime.path)
        self.assertEqual("ps4", cfg.config["wfm_api"]["platform"])
        self.assertEqual("10001", cfg.config["bot"]["qq_number"])

    def test_resolve_path_uses_project_relative_location(self) -> None:
        cfg = Config()
        resolved = cfg.resolve_path("./cache")
        self.assertTrue(str(resolved).endswith(str(Path("cache"))))

    def test_custom_directories_are_created(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = str(Path(temp_dir) / "cache-dir")
            image_dir = str(Path(temp_dir) / "image-dir")
            overrides = {
                "CACHE_PATH": cache_dir,
                "MARKET_REPORT_IMAGE_OUTPUT_DIR": image_dir,
            }

            with patch.dict(os.environ, overrides, clear=False):
                Config()

            self.assertTrue(Path(cache_dir).exists())
            self.assertTrue(Path(image_dir).exists())
