"""Dedicated translation helpers for Warframe Market item and riven queries."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from app.paths import resolve_project_path
from repositories.riven_weapon_repository import RivenWeaponRepository
from utils.market_aliases import WARFRAME_ALIASES, WEAPON_ALIASES

logger = logging.getLogger(__name__)


class WfmTranslationManager:
    """Market-specific translation manager separated from game-state translations."""

    COMPONENT_SUFFIX_MAP = {
        "头": "头部神经光元蓝图",
        "机体": "机体蓝图",
        "系统": "系统蓝图",
        "总图": "蓝图",
        "蓝图": "蓝图",
    }
    WARFRAME_ALIAS_OVERRIDES = {
        "wukong": ["猴"],
    }

    def __init__(
        self,
        translation_index_path: str = "data/translations/generated/wfm_item_index.json",
        alias_index_path: str = "data/translations/generated/wfm_alias_index.json",
        riven_repository: RivenWeaponRepository | None = None,
    ) -> None:
        self.translation_index_path = resolve_project_path(translation_index_path)
        self.alias_index_path = resolve_project_path(alias_index_path)
        self.riven_repository = riven_repository or RivenWeaponRepository()
        self.item_index: dict[str, dict] = {}
        self.item_alias_index: dict[str, str] = {}
        self.riven_weapon_map: dict[str, str] = {}
        self.riven_alias_index: dict[str, str] = {}
        self.initialized = False

    @staticmethod
    def _normalize(text: str) -> str:
        return text.replace(" ", "").replace("_", "").lower().replace("prime", "p")

    @classmethod
    def _expand_component_shorthand(cls, query: str) -> list[str]:
        stripped = query.strip()
        candidates = [stripped]
        for suffix, expanded in cls.COMPONENT_SUFFIX_MAP.items():
            if stripped.endswith(suffix):
                base = stripped[: -len(suffix)].rstrip()
                if base:
                    candidates.append(f"{base}{expanded}")
        deduped = []
        for candidate in candidates:
            if candidate not in deduped:
                deduped.append(candidate)
        return deduped

    @classmethod
    def _build_warframe_component_candidate(cls, query: str) -> Optional[str]:
        stripped = query.strip()
        for suffix, expanded in cls.COMPONENT_SUFFIX_MAP.items():
            if not stripped.endswith(suffix):
                continue
            base = stripped[: -len(suffix)].rstrip()
            normalized_base = cls._normalize(base)
            for warframe_slug, aliases in WARFRAME_ALIASES.items():
                merged_aliases = list(aliases) + cls.WARFRAME_ALIAS_OVERRIDES.get(
                    warframe_slug, []
                )
                normalized_aliases = {cls._normalize(alias) for alias in merged_aliases}
                normalized_aliases.add(warframe_slug)
                normalized_aliases.add(f"{warframe_slug}p")
                normalized_aliases.add(f"{warframe_slug}prime")
                if normalized_base in normalized_aliases:
                    if expanded == "蓝图":
                        return f"{warframe_slug}p蓝图"
                    return f"{warframe_slug}p{expanded}"
        return None

    @classmethod
    def _build_weapon_candidate(cls, query: str) -> Optional[str]:
        stripped = query.strip()
        normalized_query = cls._normalize(stripped)

        has_set = any(
            keyword in stripped.lower() for keyword in ["一套", "set", "全套", "整套"]
        )
        for chinese_name, english_names in WEAPON_ALIASES.items():
            normalized_aliases = {cls._normalize(chinese_name)}
            normalized_aliases.update(cls._normalize(name) for name in english_names)
            if normalized_query not in normalized_aliases:
                continue

            english_name = english_names[0].replace(" ", "_")
            if has_set:
                return english_name
            return english_name
        return None

    def load(self) -> None:
        if self.initialized:
            return

        self.item_index = self._read_json(self.translation_index_path, {})
        self.item_alias_index = self._read_json(self.alias_index_path, {})
        self.riven_weapon_map = self.riven_repository.load_weapon_mapping()
        self.riven_alias_index = {
            self._normalize(name): url_name
            for name, url_name in self.riven_weapon_map.items()
        }
        self.initialized = True

    @staticmethod
    def _read_json(path: Path, default: dict) -> dict:
        if not path.exists():
            return default
        try:
            with open(path, "r", encoding="utf-8") as file:
                payload = json.load(file)
            return payload if isinstance(payload, dict) else default
        except Exception as exc:
            logger.error("加载 WFM 翻译索引失败: %s", exc)
            return default

    def translate_item_query(self, query: str) -> tuple[Optional[str], bool]:
        self.load()
        warframe_candidate = self._build_warframe_component_candidate(query)
        weapon_candidate = self._build_weapon_candidate(query)
        candidates = self._expand_component_shorthand(query)
        if warframe_candidate:
            candidates.insert(0, warframe_candidate)
        if weapon_candidate:
            candidates.insert(0, weapon_candidate)

        for candidate in candidates:
            normalized = self._normalize(candidate)
            slug = self.item_alias_index.get(normalized)
            if slug:
                return slug, True
        if not any("\u4e00" <= char <= "\u9fff" for char in query):
            return self._normalize(query), False
        return None, False

    def get_item_display_name(self, slug: str, fallback: str = "") -> str:
        self.load()
        payload = self.item_index.get(slug, {})
        zh_name = payload.get("zh") if isinstance(payload, dict) else None
        if zh_name:
            return zh_name
        aliases = payload.get("aliases") if isinstance(payload, dict) else None
        if isinstance(aliases, list) and aliases:
            return aliases[0]
        return fallback or slug

    def resolve_riven_weapon(self, weapon_name: str) -> tuple[Optional[str], list[str]]:
        self.load()
        normalized = self._normalize(weapon_name)
        if normalized in self.riven_alias_index:
            return self.riven_alias_index[normalized], []

        similar_names = [
            name
            for name in self.riven_weapon_map
            if normalized in self._normalize(name)
        ]
        return None, similar_names[:3]


wfm_translation_manager = WfmTranslationManager()
