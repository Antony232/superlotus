import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from managers.wfm_translation_manager import WfmTranslationManager
from tools import build_translation_index


class WfmTranslationManagerTests(unittest.TestCase):
    def test_translate_item_query_uses_market_alias_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            (base / "translation_index.json").write_text(
                json.dumps({"soma_prime": {"zh": "圣装 索玛"}}, ensure_ascii=False),
                encoding="utf-8",
            )
            (base / "alias_index.json").write_text(
                json.dumps({"索玛p": "soma_prime"}, ensure_ascii=False),
                encoding="utf-8",
            )
            repo = Mock()
            repo.load_weapon_mapping.return_value = {}

            manager = WfmTranslationManager(
                translation_index_path=str(base / "translation_index.json"),
                alias_index_path=str(base / "alias_index.json"),
                riven_repository=repo,
            )

            self.assertEqual(
                ("soma_prime", True), manager.translate_item_query("索玛P")
            )
            self.assertEqual("圣装 索玛", manager.get_item_display_name("soma_prime"))

    def test_resolve_riven_weapon_uses_dedicated_weapon_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            (base / "translation_index.json").write_text(
                json.dumps({}, ensure_ascii=False), encoding="utf-8"
            )
            (base / "alias_index.json").write_text(
                json.dumps({}, ensure_ascii=False), encoding="utf-8"
            )
            repo = Mock()
            repo.load_weapon_mapping.return_value = {"玻之武杖": "bo_weapon"}

            manager = WfmTranslationManager(
                translation_index_path=str(base / "translation_index.json"),
                alias_index_path=str(base / "alias_index.json"),
                riven_repository=repo,
            )

            self.assertEqual(
                ("bo_weapon", []), manager.resolve_riven_weapon("玻之武杖")
            )
            self.assertEqual((None, ["玻之武杖"]), manager.resolve_riven_weapon("玻之"))

    def test_translate_item_query_expands_component_shorthand(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            (base / "translation_index.json").write_text(
                json.dumps(
                    {
                        "wukong_prime_neuroptics_blueprint": {
                            "zh": "Wukong Prime 头部神经光元 蓝图"
                        },
                        "wukong_prime_chassis_blueprint": {
                            "zh": "Wukong Prime 机体 蓝图"
                        },
                        "wukong_prime_systems_blueprint": {
                            "zh": "Wukong Prime 系统 蓝图"
                        },
                        "wukong_prime_blueprint": {"zh": "Wukong Prime 蓝图"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (base / "alias_index.json").write_text(
                json.dumps(
                    {
                        "wukongp头部神经光元蓝图": "wukong_prime_neuroptics_blueprint",
                        "wukongp机体蓝图": "wukong_prime_chassis_blueprint",
                        "wukongp系统蓝图": "wukong_prime_systems_blueprint",
                        "wukongp蓝图": "wukong_prime_blueprint",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            repo = Mock()
            repo.load_weapon_mapping.return_value = {}

            manager = WfmTranslationManager(
                translation_index_path=str(base / "translation_index.json"),
                alias_index_path=str(base / "alias_index.json"),
                riven_repository=repo,
            )

            self.assertEqual(
                ("wukong_prime_neuroptics_blueprint", True),
                manager.translate_item_query("wukong p 头"),
            )
            self.assertEqual(
                ("wukong_prime_chassis_blueprint", True),
                manager.translate_item_query("wukong p 机体"),
            )
            self.assertEqual(
                ("wukong_prime_systems_blueprint", True),
                manager.translate_item_query("wukong p 系统"),
            )
            self.assertEqual(
                ("wukong_prime_blueprint", True),
                manager.translate_item_query("wukong p 总图"),
            )

    def test_translate_item_query_supports_warframe_nickname_component_queries(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            (base / "translation_index.json").write_text(
                json.dumps(
                    {
                        "volt_prime_neuroptics_blueprint": {
                            "zh": "Volt Prime 头部神经光元 蓝图"
                        },
                        "wukong_prime_blueprint": {"zh": "Wukong Prime 蓝图"},
                        "trinity_prime_systems_blueprint": {
                            "zh": "Trinity Prime 系统 蓝图"
                        },
                        "mag_prime_blueprint": {"zh": "Mag Prime 蓝图"},
                        "nekros_prime_systems_blueprint": {
                            "zh": "Nekros Prime 系统 蓝图"
                        },
                        "mirage_prime_chassis_blueprint": {
                            "zh": "Mirage Prime 机体 蓝图"
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (base / "alias_index.json").write_text(
                json.dumps(
                    {
                        "voltp头部神经光元蓝图": "volt_prime_neuroptics_blueprint",
                        "wukongp蓝图": "wukong_prime_blueprint",
                        "trinityp系统蓝图": "trinity_prime_systems_blueprint",
                        "magp蓝图": "mag_prime_blueprint",
                        "nekrosp系统蓝图": "nekros_prime_systems_blueprint",
                        "miragep机体蓝图": "mirage_prime_chassis_blueprint",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            repo = Mock()
            repo.load_weapon_mapping.return_value = {}

            manager = WfmTranslationManager(
                translation_index_path=str(base / "translation_index.json"),
                alias_index_path=str(base / "alias_index.json"),
                riven_repository=repo,
            )

            self.assertEqual(
                ("volt_prime_neuroptics_blueprint", True),
                manager.translate_item_query("电男头"),
            )
            self.assertEqual(
                ("wukong_prime_blueprint", True),
                manager.translate_item_query("猴总图"),
            )
            self.assertEqual(
                ("trinity_prime_systems_blueprint", True),
                manager.translate_item_query("奶妈系统"),
            )
            self.assertEqual(
                ("mag_prime_blueprint", True),
                manager.translate_item_query("磁妹总图"),
            )
            self.assertEqual(
                ("nekros_prime_systems_blueprint", True),
                manager.translate_item_query("摸尸系统"),
            )
            self.assertEqual(
                ("mirage_prime_chassis_blueprint", True),
                manager.translate_item_query("小丑机体"),
            )

    def test_translate_item_query_supports_shared_weapon_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            (base / "translation_index.json").write_text(
                json.dumps(
                    {
                        "latron_wraith": {"zh": "拉特昂亡魂"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (base / "alias_index.json").write_text(
                json.dumps(
                    {"latronwraith": "latron_wraith", "拉特昂亡魂": "latron_wraith"},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            repo = Mock()
            repo.load_weapon_mapping.return_value = {}

            manager = WfmTranslationManager(
                translation_index_path=str(base / "translation_index.json"),
                alias_index_path=str(base / "alias_index.json"),
                riven_repository=repo,
            )

            self.assertEqual(
                ("latron_wraith", True), manager.translate_item_query("拉特昂亡魂")
            )


class WfmIndexBuildTests(unittest.TestCase):
    def test_build_wfm_indexes_uses_wfm_items_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            wfm_source = base / "wfm_items.json"
            wfm_source.write_text(
                json.dumps(
                    {
                        "data": [
                            {
                                "id": "1",
                                "slug": "soma_prime",
                                "gameRef": "/Lotus/Weapons/Tenno/Rifle/SomaPrime",
                                "tags": ["weapon", "prime"],
                                "i18n": {"en": {"name": "Soma Prime"}},
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            item_translations = base / "item_translations.json"
            item_translations.write_text(
                json.dumps({"soma_prime": ["圣装 索玛", "索玛P"]}, ensure_ascii=False),
                encoding="utf-8",
            )
            overrides_dir = base / "overrides"
            overrides_dir.mkdir(parents=True, exist_ok=True)
            (overrides_dir / "items.json").write_text("{}", encoding="utf-8")
            (overrides_dir / "aliases.json").write_text(
                json.dumps({"item_aliases": {}}, ensure_ascii=False), encoding="utf-8"
            )

            with (
                patch.object(build_translation_index, "WFM_SOURCE_FILE", wfm_source),
                patch.object(
                    build_translation_index, "ITEM_TRANSLATIONS_FILE", item_translations
                ),
                patch.object(build_translation_index, "OVERRIDES_DIR", overrides_dir),
            ):
                item_index, alias_index = build_translation_index.build_wfm_indexes()

            self.assertEqual("圣装 索玛", item_index["soma_prime"]["zh"])
            self.assertEqual("Soma Prime", item_index["soma_prime"]["name_en"])
            self.assertEqual("soma_prime", alias_index["索玛p"])

    def test_build_wfm_indexes_removes_wrong_prime_aliases_from_base_item(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            wfm_source = base / "wfm_items.json"
            wfm_source.write_text(
                json.dumps(
                    {
                        "data": [
                            {
                                "id": "1",
                                "slug": "corvas_set",
                                "gameRef": "/Lotus/Weapons/Tenno/Archwing/Primary/LaunchGrenade/ArchCannon",
                                "tags": ["weapon", "set"],
                                "i18n": {"en": {"name": "Corvas Set"}},
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            item_translations = base / "item_translations.json"
            item_translations.write_text(
                json.dumps(
                    {"corvas_set": ["黑鸦 一套", "黑鸦 Prime", "黑鸦 P"]},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            overrides_dir = base / "overrides"
            overrides_dir.mkdir(parents=True, exist_ok=True)
            (overrides_dir / "items.json").write_text("{}", encoding="utf-8")
            (overrides_dir / "aliases.json").write_text(
                json.dumps({"item_aliases": {}}, ensure_ascii=False), encoding="utf-8"
            )
            (overrides_dir / "wfm_alias_removals.json").write_text(
                json.dumps(
                    {"corvas_set": ["黑鸦 Prime", "黑鸦 P"]}, ensure_ascii=False
                ),
                encoding="utf-8",
            )

            with (
                patch.object(build_translation_index, "WFM_SOURCE_FILE", wfm_source),
                patch.object(
                    build_translation_index, "ITEM_TRANSLATIONS_FILE", item_translations
                ),
                patch.object(build_translation_index, "OVERRIDES_DIR", overrides_dir),
            ):
                item_index, alias_index = build_translation_index.build_wfm_indexes()

            self.assertEqual(
                ["黑鸦 一套", "Corvas Set"], item_index["corvas_set"]["aliases"]
            )
            self.assertNotIn("黑鸦prime", alias_index)
