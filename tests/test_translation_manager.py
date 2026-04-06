import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch

from managers.translation_manager import GameStatusTranslator, TranslationManager
from tools import build_translation_index
from tools import diagnose_translations
from tools import update_translation_sources


class TranslationManagerTests(unittest.TestCase):
    def test_translate_prefers_generated_alias_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            translation_file = base / "item_translations.json"
            translation_file.write_text("{}", encoding="utf-8")

            generated_dir = base / "generated"
            generated_dir.mkdir(parents=True, exist_ok=True)
            (generated_dir / "translation_index.json").write_text(
                '{"items":{"soma_prime":{"zh":"圣装 索玛","aliases":["圣装索玛"]}},"nodes":{},"mission_types":{},"factions":{}}',
                encoding="utf-8",
            )
            (generated_dir / "alias_index.json").write_text(
                '{"item_aliases":{"圣装索玛":"soma_prime","圣装索玛".lower():"soma_prime"},"node_aliases":{}}'.replace(
                    '"圣装索玛".lower()', '"圣装索玛"'
                ),
                encoding="utf-8",
            )

            manager = TranslationManager(str(translation_file))
            manager.translation_index_file = generated_dir / "translation_index.json"
            manager.alias_index_file = generated_dir / "alias_index.json"

            slug, matched = manager.translate("圣装索玛")

            self.assertEqual("soma_prime", slug)
            self.assertTrue(matched)

    def test_get_chinese_names_reads_generated_item_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            translation_file = base / "item_translations.json"
            translation_file.write_text("{}", encoding="utf-8")

            generated_dir = base / "generated"
            generated_dir.mkdir(parents=True, exist_ok=True)
            (generated_dir / "translation_index.json").write_text(
                '{"items":{"soma_prime":{"zh":"圣装 索玛","aliases":["圣装索玛","索玛P"]}},"nodes":{},"mission_types":{},"factions":{}}',
                encoding="utf-8",
            )
            (generated_dir / "alias_index.json").write_text(
                '{"item_aliases":{},"node_aliases":{}}', encoding="utf-8"
            )

            manager = TranslationManager(str(translation_file))
            manager.translation_index_file = generated_dir / "translation_index.json"
            manager.alias_index_file = generated_dir / "alias_index.json"
            manager.load_translations()

            self.assertEqual(
                ["圣装索玛", "索玛P"], manager.get_chinese_names("soma_prime")
            )

    def test_resolve_item_alias_and_display_name_use_generated_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            translation_file = base / "item_translations.json"
            translation_file.write_text("{}", encoding="utf-8")

            generated_dir = base / "generated"
            generated_dir.mkdir(parents=True, exist_ok=True)
            (generated_dir / "translation_index.json").write_text(
                '{"items":{"soma_prime":{"zh":"圣装 索玛","aliases":["圣装索玛","索玛P"]}},"nodes":{},"mission_types":{},"factions":{}}',
                encoding="utf-8",
            )
            (generated_dir / "alias_index.json").write_text(
                '{"item_aliases":{"索玛p":"soma_prime"},"node_aliases":{}}',
                encoding="utf-8",
            )

            manager = TranslationManager(str(translation_file))
            manager.translation_index_file = generated_dir / "translation_index.json"
            manager.alias_index_file = generated_dir / "alias_index.json"

            self.assertEqual("soma_prime", manager.resolve_item_alias("索玛P"))
            self.assertEqual(
                "圣装 索玛", manager.get_item_display_name("soma_prime", "原始查询")
            )


class GameStatusTranslatorTests(unittest.TestCase):
    def test_translate_node_prefers_generated_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            generated_dir = base / "generated"
            generated_dir.mkdir(parents=True, exist_ok=True)
            (generated_dir / "translation_index.json").write_text(
                '{"items":{},"nodes":{"SolNode999":{"zh":"地球 - 测试节点","aliases":["SolNode999","测试节点"]}},"mission_types":{},"factions":{}}',
                encoding="utf-8",
            )
            (generated_dir / "alias_index.json").write_text(
                '{"item_aliases":{},"node_aliases":{"测试节点":"SolNode999","solnode999":"SolNode999"}}',
                encoding="utf-8",
            )

            translator = GameStatusTranslator()
            translator.translation_index_file = generated_dir / "translation_index.json"
            translator.alias_index_file = generated_dir / "alias_index.json"

            with patch("os.path.exists", return_value=False):
                translator.load_translations()

            self.assertEqual("地球 - 测试节点", translator.translate_node("SolNode999"))
            self.assertEqual("地球 - 测试节点", translator.translate_node("测试节点"))


class TranslationIndexBuildTests(unittest.TestCase):
    def test_build_prefers_official_item_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = Path(temp_dir)
            (source_dir / "ExportWeapons_zh.json").write_text(
                json.dumps(
                    {
                        "ExportWeapons": [
                            {
                                "slug": "soma_prime",
                                "name": "圣装 索玛",
                                "englishName": "Soma Prime",
                                "aliases": ["索玛P"],
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(
                build_translation_index, "OFFICIAL_SOURCE_DIR", source_dir
            ):
                item_index, alias_index = build_translation_index.build_item_indexes()

            self.assertEqual("圣装 索玛", item_index["soma_prime"]["zh"])
            self.assertEqual(
                "official_ExportWeapons_zh.json", item_index["soma_prime"]["source"]
            )
            self.assertEqual("soma_prime", alias_index["索玛p"])

    def test_apply_overrides_merges_aliases(self) -> None:
        base = {
            "soma_prime": {
                "zh": "圣装 索玛",
                "aliases": ["圣装索玛"],
                "source": "official",
            }
        }
        overrides = {
            "soma_prime": {
                "aliases": ["索玛P"],
            }
        }

        merged = build_translation_index.apply_overrides(base, overrides)

        self.assertEqual(["圣装索玛", "索玛P"], merged["soma_prime"]["aliases"])

    def test_apply_overrides_preserves_source_when_override_omits_it(self) -> None:
        base = {
            "SolNode801": {
                "zh": "Cetus (Earth)",
                "aliases": ["Cetus"],
                "source": "legacy_sol_nodes",
            }
        }
        overrides = {
            "SolNode801": {
                "zh": "地球 - 希图斯",
                "aliases": ["希图斯"],
            }
        }

        merged = build_translation_index.apply_overrides(base, overrides)

        self.assertEqual("legacy_sol_nodes", merged["SolNode801"]["source"])


class TranslationSourceUpdateTests(unittest.TestCase):
    def test_import_local_sources_copies_known_files(self) -> None:
        with (
            tempfile.TemporaryDirectory() as source_dir,
            tempfile.TemporaryDirectory() as target_dir,
        ):
            source_path = Path(source_dir)
            target_path = Path(target_dir)
            (source_path / "ExportWeapons_zh.json").write_text("{}", encoding="utf-8")
            (source_path / "ExportRegions_zh.json").write_text("{}", encoding="utf-8")

            copied = update_translation_sources.import_local_sources(
                source_path,
                target_path,
                [
                    "ExportWeapons_zh.json",
                    "ExportRegions_zh.json",
                    "ExportWarframes_zh.json",
                ],
            )

            self.assertEqual(2, len(copied))
            self.assertTrue((target_path / "ExportWeapons_zh.json").exists())
            self.assertTrue((target_path / "ExportRegions_zh.json").exists())

    def test_download_remote_sources_skips_failures(self) -> None:
        with tempfile.TemporaryDirectory() as target_dir:
            target_path = Path(target_dir)

            with patch(
                "tools.update_translation_sources.urllib.request.urlopen",
                side_effect=Exception("boom"),
            ):
                downloaded = update_translation_sources.download_remote_sources(
                    "https://example.com",
                    target_path,
                    ["ExportWeapons_zh.json"],
                )

            self.assertEqual([], downloaded)

    def test_download_wfm_items_skips_failures(self) -> None:
        with tempfile.TemporaryDirectory() as target_dir:
            target_path = Path(target_dir)

            with patch(
                "tools.update_translation_sources.urllib.request.urlopen",
                side_effect=Exception("boom"),
            ):
                downloaded = update_translation_sources.download_wfm_items(target_path)

            self.assertIsNone(downloaded)


class TranslationDiagnosticsTests(unittest.TestCase):
    def test_build_report_detects_missing_fields_and_dangling_aliases(self) -> None:
        translation_index = {
            "items": {
                "soma_prime": {
                    "zh": "圣装 索玛",
                    "aliases": ["圣装索玛"],
                    "source": "official",
                },
                "broken_item": {
                    "aliases": [],
                },
            },
            "nodes": {},
        }
        alias_index = {
            "item_aliases": {
                "圣装索玛": "soma_prime",
                "坏别名": "missing_item",
            },
            "node_aliases": {},
        }

        report = diagnose_translations.build_report(translation_index, alias_index)

        item_issues = report["items"]["missing_fields"]
        self.assertTrue(
            any(
                issue["key"] == "broken_item" and issue["issue"] == "missing_zh"
                for issue in item_issues
            )
        )
        self.assertTrue(
            any(
                issue["alias"] == "坏别名" and issue["target"] == "missing_item"
                for issue in report["items"]["dangling_aliases"]
            )
        )

    def test_build_report_detects_alias_conflicts(self) -> None:
        translation_index = {
            "items": {
                "item_a": {
                    "zh": "物品A",
                    "aliases": ["共享别名"],
                    "source": "official",
                },
                "item_b": {
                    "zh": "物品B",
                    "aliases": ["共享别名"],
                    "source": "official",
                },
            },
            "nodes": {},
        }
        alias_index = {"item_aliases": {}, "node_aliases": {}}

        report = diagnose_translations.build_report(translation_index, alias_index)

        self.assertEqual("共享别名", report["items"]["alias_conflicts"][0]["alias"])

    def test_build_wfm_report_detects_dangling_aliases(self) -> None:
        wfm_item_index = {
            "soma_prime": {
                "zh": "圣装 索玛",
                "aliases": ["索玛P"],
                "source": "wfm_v2_items",
            }
        }
        wfm_alias_index = {"索玛p": "soma_prime", "坏别名": "missing_slug"}

        report = diagnose_translations.build_wfm_report(wfm_item_index, wfm_alias_index)

        self.assertEqual(1, report["summary"]["item_count"])
        self.assertTrue(
            any(
                issue["alias"] == "坏别名" and issue["target"] == "missing_slug"
                for issue in report["items"]["dangling_aliases"]
            )
        )
