import argparse
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "data" / "translations" / "source"
DEFAULT_REMOTE_BASE = "https://content.warframe.com/PublicExport/Manifest"
DEFAULT_FILES = [
    "ExportWeapons_zh.json",
    "ExportWarframes_zh.json",
    "ExportResources_zh.json",
    "ExportRelicArcane_zh.json",
    "ExportRegions_zh.json",
]
WFM_ITEMS_URL = "https://api.warframe.market/v2/items"


def ensure_source_dir() -> Path:
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    return SOURCE_DIR


def import_local_sources(
    import_dir: Path, target_dir: Path, file_names: list[str]
) -> list[Path]:
    copied = []
    for file_name in file_names:
        source = import_dir / file_name
        if not source.exists():
            continue
        destination = target_dir / file_name
        shutil.copyfile(source, destination)
        copied.append(destination)
    return copied


def download_remote_sources(
    base_url: str, target_dir: Path, file_names: list[str]
) -> list[Path]:
    downloaded = []
    for file_name in file_names:
        url = f"{base_url.rstrip('/')}/{file_name}"
        destination = target_dir / file_name
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                destination.write_bytes(response.read())
            downloaded.append(destination)
        except Exception:
            continue
    return downloaded


def download_wfm_items(target_dir: Path, url: str = WFM_ITEMS_URL) -> Path | None:
    destination = target_dir / "wfm_items.json"
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            destination.write_bytes(response.read())
        return destination
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Update translation source files")
    parser.add_argument(
        "--import-dir",
        type=Path,
        help="Import translation sources from local directory",
    )
    parser.add_argument(
        "--remote-base",
        default=DEFAULT_REMOTE_BASE,
        help="Remote base URL for translation exports",
    )
    parser.add_argument(
        "--remote",
        action="store_true",
        help="Download translation sources from remote URL",
    )
    parser.add_argument(
        "--wfm-items",
        action="store_true",
        help="Download Warframe Market item index source",
    )
    args = parser.parse_args()

    target_dir = ensure_source_dir()
    updated = []

    if args.import_dir:
        updated.extend(import_local_sources(args.import_dir, target_dir, DEFAULT_FILES))

    if args.remote:
        updated.extend(
            download_remote_sources(args.remote_base, target_dir, DEFAULT_FILES)
        )

    if args.wfm_items:
        wfm_items = download_wfm_items(target_dir)
        if wfm_items:
            updated.append(wfm_items)

    print(f"updated {len(updated)} files")
    for path in updated:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
