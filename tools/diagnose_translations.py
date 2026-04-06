import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS_DIR = ROOT / "data" / "translations"
GENERATED_DIR = TRANSLATIONS_DIR / "generated"


def read_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_alias(text: str) -> str:
    return text.replace(" ", "").replace("_", "").lower()


def collect_missing_fields(entries: dict) -> list[dict]:
    issues = []
    for key, payload in entries.items():
        if not isinstance(payload, dict):
            issues.append({"key": key, "issue": "entry_not_object"})
            continue
        if not payload.get("zh"):
            issues.append({"key": key, "issue": "missing_zh"})
        if not payload.get("aliases"):
            issues.append({"key": key, "issue": "missing_aliases"})
        if not payload.get("source"):
            issues.append({"key": key, "issue": "missing_source"})
    return issues


def collect_alias_conflicts(entries: dict) -> list[dict]:
    alias_to_keys: dict[str, list[str]] = {}
    for key, payload in entries.items():
        if not isinstance(payload, dict):
            continue
        for alias in payload.get("aliases", []):
            normalized = normalize_alias(alias)
            alias_to_keys.setdefault(normalized, [])
            if key not in alias_to_keys[normalized]:
                alias_to_keys[normalized].append(key)
    return [
        {"alias": alias, "keys": keys}
        for alias, keys in alias_to_keys.items()
        if len(keys) > 1
    ]


def collect_unused_alias_entries(entries: dict, alias_index: dict) -> list[dict]:
    issues = []
    for alias, target in alias_index.items():
        if target not in entries:
            issues.append({"alias": alias, "target": target, "issue": "missing_target"})
    return issues


def build_report(translation_index: dict, alias_index: dict) -> dict:
    items = translation_index.get("items", {})
    nodes = translation_index.get("nodes", {})
    item_aliases = alias_index.get("item_aliases", {})
    node_aliases = alias_index.get("node_aliases", {})

    return {
        "summary": {
            "item_count": len(items),
            "node_count": len(nodes),
            "item_alias_count": len(item_aliases),
            "node_alias_count": len(node_aliases),
        },
        "items": {
            "missing_fields": collect_missing_fields(items),
            "alias_conflicts": collect_alias_conflicts(items),
            "dangling_aliases": collect_unused_alias_entries(items, item_aliases),
        },
        "nodes": {
            "missing_fields": collect_missing_fields(nodes),
            "alias_conflicts": collect_alias_conflicts(nodes),
            "dangling_aliases": collect_unused_alias_entries(nodes, node_aliases),
        },
    }


def build_wfm_report(wfm_item_index: dict, wfm_alias_index: dict) -> dict:
    return {
        "summary": {
            "item_count": len(wfm_item_index),
            "item_alias_count": len(wfm_alias_index),
        },
        "items": {
            "missing_fields": collect_missing_fields(wfm_item_index),
            "alias_conflicts": collect_alias_conflicts(wfm_item_index),
            "dangling_aliases": collect_unused_alias_entries(
                wfm_item_index, wfm_alias_index
            ),
        },
    }


def main() -> int:
    translation_index = read_json(GENERATED_DIR / "translation_index.json", {})
    alias_index = read_json(GENERATED_DIR / "alias_index.json", {})
    wfm_item_index = read_json(GENERATED_DIR / "wfm_item_index.json", {})
    wfm_alias_index = read_json(GENERATED_DIR / "wfm_alias_index.json", {})
    report = {
        "core": build_report(translation_index, alias_index),
        "wfm": build_wfm_report(wfm_item_index, wfm_alias_index),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
