import json
import tempfile
import unittest
from pathlib import Path

from core.translators.void_trader_translator import VoidTraderTranslator


class VoidTraderTranslatorTests(unittest.TestCase):
    def test_translate_item_prefers_generated_translation_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            translation_index = base / "translation_index.json"
            translation_index.write_text(
                json.dumps(
                    {
                        "items": {
                            "test_weapon": {
                                "zh": "测试武器",
                                "aliases": ["测试武器"],
                            }
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            translator = VoidTraderTranslator(
                export_dir=str(base / "missing_exports"),
                translation_index_file=str(translation_index),
            )

            result = translator.translate_item("/Lotus/Weapons/TestWeapon")

            self.assertEqual("测试武器", result)

    def test_translate_item_falls_back_to_export_dir(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            export_dir = base / "warframe_exports"
            export_dir.mkdir(parents=True, exist_ok=True)
            (export_dir / "ExportWeapons.json").write_text(
                json.dumps(
                    {
                        "ExportWeapons": [
                            {
                                "uniqueName": "/Lotus/Weapons/TestWeapon",
                                "name": "测试武器",
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            translator = VoidTraderTranslator(
                export_dir=str(export_dir),
                translation_index_file=str(base / "missing.json"),
            )

            result = translator.translate_item("/Lotus/Weapons/TestWeapon")

            self.assertEqual("测试武器", result)
