import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS_DIR = ROOT / "data" / "translations"
ITEM_TRANSLATIONS_FILE = TRANSLATIONS_DIR / "item_translations.json"
SOL_NODES_FILE = ROOT / "data" / "game_data" / "solNodes.json"
OFFICIAL_SOURCE_DIR = TRANSLATIONS_DIR / "source"
GENERATED_DIR = TRANSLATIONS_DIR / "generated"
OVERRIDES_DIR = TRANSLATIONS_DIR / "overrides"
WFM_SOURCE_FILE = OFFICIAL_SOURCE_DIR / "wfm_items.json"


def read_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def normalize_alias(text: str) -> str:
    return text.replace(" ", "").replace("_", "").lower()


def dedupe_aliases(*groups: list[str]) -> list[str]:
    aliases = []
    for group in groups:
        for alias in group:
            if alias and alias not in aliases:
                aliases.append(alias)
    return aliases


def _extract_official_entries(file_name: str, key: str) -> list[dict]:
    path = OFFICIAL_SOURCE_DIR / file_name
    payload = read_json(path, {})
    values = payload.get(key, []) if isinstance(payload, dict) else []
    return values if isinstance(values, list) else []


def build_official_item_indexes() -> tuple[dict, dict]:
    item_index = {}
    alias_index = {}
    file_specs = [
        ("ExportWeapons_zh.json", "ExportWeapons", "weapon"),
        ("ExportWarframes_zh.json", "ExportWarframes", "warframe"),
        ("ExportResources_zh.json", "ExportResources", "resource"),
        ("ExportRelicArcane_zh.json", "ExportRelicArcane", "relic_or_arcane"),
    ]

    for file_name, key, item_type in file_specs:
        for entry in _extract_official_entries(file_name, key):
            slug = entry.get("slug") or entry.get("name") or entry.get("uniqueName")
            zh_name = entry.get("name") or entry.get("zh")
            en_name = entry.get("englishName") or entry.get("en") or slug
            if not slug or not zh_name:
                continue
            aliases = dedupe_aliases([zh_name], [en_name], entry.get("aliases", []))
            item_index[slug] = {
                "zh": zh_name,
                "en": en_name,
                "aliases": aliases,
                "type": item_type,
                "source": f"official_{file_name}",
            }
            for alias in aliases:
                alias_index[normalize_alias(alias)] = slug

    return item_index, alias_index


def build_official_node_indexes() -> tuple[dict, dict]:
    node_index = {}
    alias_index = {}
    for entry in _extract_official_entries("ExportRegions_zh.json", "ExportRegions"):
        node_id = entry.get("uniqueName") or entry.get("node") or entry.get("name")
        zh_name = entry.get("name") or entry.get("value")
        en_name = entry.get("englishName") or entry.get("en") or node_id
        if not node_id or not zh_name:
            continue
        aliases = dedupe_aliases([zh_name], [en_name], entry.get("aliases", []))
        node_index[node_id] = {
            "zh": zh_name,
            "en": en_name,
            "aliases": aliases,
            "source": "official_ExportRegions_zh.json",
        }
        for alias in aliases:
            alias_index[normalize_alias(alias)] = node_id

    return node_index, alias_index


def build_item_indexes() -> tuple[dict, dict]:
    official_index, official_alias_index = build_official_item_indexes()
    if official_index:
        return official_index, official_alias_index

    item_data = read_json(ITEM_TRANSLATIONS_FILE, {})
    item_index = {}
    alias_index = {}

    for slug, chinese_names in item_data.items():
        aliases = chinese_names if isinstance(chinese_names, list) else [chinese_names]
        if not aliases:
            continue
        item_index[slug] = {
            "zh": aliases[0],
            "aliases": aliases,
            "source": "legacy_item_translations",
        }
        for alias in aliases:
            alias_index[normalize_alias(alias)] = slug

    return item_index, alias_index


def build_node_indexes() -> tuple[dict, dict]:
    official_index, official_alias_index = build_official_node_indexes()
    if official_index:
        return official_index, official_alias_index

    sol_nodes = read_json(SOL_NODES_FILE, {})
    node_index = {}
    alias_index = {}

    for node_id, payload in sol_nodes.items():
        value = payload.get("value", node_id)
        node_index[node_id] = {
            "zh": value,
            "aliases": [value, node_id],
            "source": "legacy_sol_nodes",
        }
        for alias in (value, node_id):
            alias_index[normalize_alias(alias)] = node_id

    return node_index, alias_index


def apply_overrides(base_index: dict, overrides: dict) -> dict:
    for key, payload in overrides.items():
        current = base_index.get(key, {})
        merged = {**current, **payload}
        if "aliases" in current or "aliases" in payload:
            merged_aliases = []
            for alias in current.get("aliases", []) + payload.get("aliases", []):
                if alias not in merged_aliases:
                    merged_aliases.append(alias)
            merged["aliases"] = merged_aliases
        if "source" not in merged:
            merged["source"] = current.get("source", "override")
        base_index[key] = merged
    return base_index


def build_wfm_indexes() -> tuple[dict, dict]:
    source_payload = read_json(WFM_SOURCE_FILE, {})
    items = source_payload.get("data", []) if isinstance(source_payload, dict) else []
    wfm_item_index = {}
    wfm_alias_index = {}
    legacy_item_data = read_json(ITEM_TRANSLATIONS_FILE, {})

    for entry in items:
        if not isinstance(entry, dict):
            continue
        slug = entry.get("slug")
        i18n = entry.get("i18n", {}) if isinstance(entry.get("i18n"), dict) else {}
        en_data = i18n.get("en", {}) if isinstance(i18n.get("en"), dict) else {}
        name_en = en_data.get("name") or slug
        if not slug:
            continue

        aliases = legacy_item_data.get(slug, [])
        aliases = aliases if isinstance(aliases, list) else [aliases] if aliases else []
        zh_name = aliases[0] if aliases else ""

        wfm_item_index[slug] = {
            "slug": slug,
            "id": entry.get("id"),
            "gameRef": entry.get("gameRef"),
            "name_en": name_en,
            "zh": zh_name,
            "aliases": dedupe_aliases(aliases, [name_en]),
            "tags": entry.get("tags", []),
            "ducats": entry.get("ducats"),
            "maxRank": entry.get("maxRank"),
            "vaulted": entry.get("vaulted"),
            "source": "wfm_v2_items",
        }

    overrides = read_json(OVERRIDES_DIR / "items.json", {})
    for slug, payload in overrides.items():
        if slug not in wfm_item_index:
            continue
        merged = {**wfm_item_index[slug], **payload}
        merged["aliases"] = dedupe_aliases(
            wfm_item_index[slug].get("aliases", []), payload.get("aliases", [])
        )
        wfm_item_index[slug] = merged

    alias_removals = read_json(OVERRIDES_DIR / "wfm_alias_removals.json", {})
    for slug, aliases_to_remove in alias_removals.items():
        if slug not in wfm_item_index:
            continue
        wfm_item_index[slug]["aliases"] = [
            alias
            for alias in wfm_item_index[slug].get("aliases", [])
            if alias not in aliases_to_remove
        ]

    extra_aliases = read_json(OVERRIDES_DIR / "aliases.json", {"item_aliases": {}})
    for slug, payload in wfm_item_index.items():
        for alias in payload.get("aliases", []):
            wfm_alias_index[normalize_alias(alias)] = slug
        wfm_alias_index[normalize_alias(slug)] = slug
    wfm_alias_index.update(extra_aliases.get("item_aliases", {}))

    return wfm_item_index, wfm_alias_index


def main() -> None:
    item_index, item_aliases = build_item_indexes()
    node_index, node_aliases = build_node_indexes()
    wfm_item_index, wfm_alias_index = build_wfm_indexes()

    item_index = apply_overrides(
        item_index, read_json(OVERRIDES_DIR / "items.json", {})
    )
    node_index = apply_overrides(
        node_index, read_json(OVERRIDES_DIR / "nodes.json", {})
    )
    extra_aliases = read_json(
        OVERRIDES_DIR / "aliases.json", {"item_aliases": {}, "node_aliases": {}}
    )

    for slug, payload in item_index.items():
        for alias in payload.get("aliases", []):
            item_aliases[normalize_alias(alias)] = slug

    for node_id, payload in node_index.items():
        for alias in payload.get("aliases", []):
            node_aliases[normalize_alias(alias)] = node_id

    item_aliases.update(extra_aliases.get("item_aliases", {}))
    node_aliases.update(extra_aliases.get("node_aliases", {}))

    write_json(
        GENERATED_DIR / "translation_index.json",
        {
            "items": item_index,
            "nodes": node_index,
            "mission_types": {},
            "factions": {},
        },
    )
    write_json(
        GENERATED_DIR / "alias_index.json",
        {"item_aliases": item_aliases, "node_aliases": node_aliases},
    )
    write_json(GENERATED_DIR / "wfm_item_index.json", wfm_item_index)
    write_json(GENERATED_DIR / "wfm_alias_index.json", wfm_alias_index)


if __name__ == "__main__":
    main()
