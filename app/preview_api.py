"""Local preview API for rendering real-time image samples."""

from __future__ import annotations

from pathlib import Path
import shutil
import re

from fastapi import FastAPI

from app.paths import project_path
from managers.bounty_manager import bounty_manager
from managers.translation_manager import translation_manager, translator
from core.renderers import text_image_renderer
from utils.time_utils import get_current_beijing_hour_minute


app = FastAPI(title="SuperLotus Preview API")
OUTPUT_DIR = project_path("preview_output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
async def startup() -> None:
    translation_manager.load_translations()
    translator.load_translations()
    if not bounty_manager.data_loaded:
        bounty_manager.load_data()


def _save(paths: list[str], prefix: str) -> list[str]:
    out = []
    for i, p in enumerate(paths, 1):
        sfx = f"_{i}" if len(paths) > 1 else ""
        t = OUTPUT_DIR / f"{prefix}{sfx}.png"
        shutil.copy2(p, t)
        out.append(str(t))
    return out


def _render(prefix: str, content: list[dict], config: dict) -> dict:
    paths = text_image_renderer.render_to_files(
        structured_content=content, image_name=prefix, render_config=config
    )
    saved = _save(paths, prefix)
    return {"image_paths": saved, "image_count": len(saved)}


def _now() -> str:
    return get_current_beijing_hour_minute()


def _spacer() -> dict:
    return {"type": "SPACER", "text": ""}


def _update_time() -> dict:
    return {
        "type": "UPDATE_TIME",
        "text": f"\u66f4\u65b0\u4e8e \u5317\u4eac\u65f6\u95f4 {_now()}",
        "align": "center",
    }


def _timer_color(raw: str) -> str:
    m_h = re.search(r"(\d+)\u5c0f\u65f6", raw)
    m_m = re.search(r"(\d+)\u5206", raw)
    total = 0
    if m_h:
        total += int(m_h.group(1)) * 60
    if m_m:
        total += int(m_m.group(1))
    if total <= 0:
        return "#FF7D8D"
    if total < 60:
        return "#FF7D8D"
    if total < 360:
        return "#FFC4D0"
    return "#A878D6"


def _simplify(raw: str) -> str:
    m_h = re.search(r"(\d+)\u5c0f\u65f6", raw)
    m_m = re.search(r"(\d+)\u5206", raw)
    parts = []
    if m_h:
        parts.append(f"{m_h.group(1)}h")
    if m_m:
        parts.append(f"{m_m.group(1)}m")
    return "".join(parts) if parts else raw


def _fissure_content() -> list[dict]:
    fissures = [
        (
            "\u53e4\u7eaa\u88c2\u7f1d",
            [
                (
                    "\u94a2\u94c1",
                    "\u4e2d\u65ad \u00b7 Olympus\uff08\u706b\u661f\uff09",
                    "\u5269\u4f591\u5c0f\u65f68\u5206",
                ),
                (
                    "\u94a2\u94c1",
                    "\u6551\u63f4 \u00b7 Pacific\uff08\u5730\u7403\uff09",
                    "\u5269\u4f5949\u520632\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u79fb\u52a8\u9632\u5fa1 \u00b7 Eurasia\uff08\u5730\u7403\uff09",
                    "\u5269\u4f5949\u520621\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u6355\u83b7 \u00b7 Ara\uff08\u706b\u661f\uff09",
                    "\u5269\u4f591\u5c0f\u65f611\u5206",
                ),
            ],
        ),
        (
            "\u524d\u7eaa\u88c2\u7f1d",
            [
                (
                    "\u94a2\u94c1",
                    "\u79fb\u52a8\u9632\u5fa1 \u00b7 Kiste\uff08\u7a40\u795e\u661f\uff09",
                    "\u5269\u4f5916\u520656\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u7834\u574f \u00b7 Thebe\uff08\u6728\u661f\uff09",
                    "\u5269\u4f5923\u520648\u79d2",
                ),
            ],
        ),
        (
            "\u4e2d\u7eaa\u88c2\u7f1d",
            [
                (
                    "\u666e\u901a",
                    "\u6355\u83b7 \u00b7 Abaddon\uff08\u6b27\u7f57\u5df4\uff09",
                    "\u5269\u4f5921\u520624\u79d2",
                ),
                (
                    "\u94a2\u94c1",
                    "\u9632\u5fa1 \u00b7 Stephano\uff08\u5929\u738b\u661f\uff09",
                    "\u5269\u4f591\u5c0f\u65f629\u5206",
                ),
                (
                    "\u94a2\u94c1",
                    "\u62e6\u622a \u00b7 Ose\uff08\u6b27\u7f57\u5df4\uff09",
                    "\u5269\u4f591\u5c0f\u65f618\u5206",
                ),
                (
                    "\u94a2\u94c1",
                    "\u4e2d\u65ad \u00b7 Laomedeia\uff08\u6d77\u738b\u661f\uff09",
                    "\u5269\u4f591\u5c0f\u65f626\u5206",
                ),
            ],
        ),
        (
            "\u540e\u7eaa\u88c2\u7f1d",
            [
                (
                    "\u94a2\u94c1",
                    "\u7834\u574f \u00b7 Cypress\uff08\u51a5\u738b\u661f\uff09",
                    "\u5269\u4f5920\u520645\u79d2",
                ),
                (
                    "\u94a2\u94c1",
                    "\u751f\u5b58 \u00b7 Nimus\uff08\u9a77\u795e\u661f\uff09",
                    "\u5269\u4f5918\u520657\u79d2",
                ),
                (
                    "\u94a2\u94c1",
                    "\u62e6\u622a \u00b7 Mithra\uff08\u865a\u7a7a\uff09",
                    "\u5269\u4f5936\u520610\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u751f\u5b58 \u00b7 Mot\uff08\u865a\u7a7a\uff09",
                    "\u5269\u4f591\u5c0f\u65f64\u5206",
                ),
            ],
        ),
        (
            "\u5b89\u9b42\u88c2\u7f1d",
            [
                (
                    "\u666e\u901a",
                    "\u4e2d\u65ad \u00b7 Tamu\uff08Kuva \u8981\u585e\uff09",
                    "\u5df2\u8fc7\u671f",
                ),
                (
                    "\u94a2\u94c1",
                    "\u6551\u63f4 \u00b7 Garus\uff08Kuva \u8981\u585e\uff09",
                    "\u5269\u4f5918\u520646\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u9632\u5fa1 \u00b7 Nabuk\uff08Kuva \u8981\u585e\uff09",
                    "\u5269\u4f591\u5c0f\u65f610\u5206",
                ),
                (
                    "\u666e\u901a",
                    "\u751f\u5b58 \u00b7 Taveuni\uff08Kuva \u8981\u585e\uff09",
                    "\u5269\u4f591\u5c0f\u65f628\u5206",
                ),
            ],
        ),
        (
            "\u94a2\u94c1\u88c2\u7f1d",
            [
                (
                    "\u666e\u901a",
                    "\u751f\u5b58 \u00b7 Circulus\uff08\u6708\u7403\uff09",
                    "\u5269\u4f5939\u520641\u79d2",
                ),
                (
                    "\u666e\u901a",
                    "\u5143\u7d20\u8f6c\u6362 \u00b7 \u5f02\u5316\u533a(\u706b\u536b\u4e8c)",
                    "\u5269\u4f5941\u52065\u79d2",
                ),
                (
                    "\u94a2\u94c1",
                    "\u751f\u5b58 \u00b7 Yuvarium\uff08\u6708\u7403\uff09",
                    "\u5269\u4f591\u5c0f\u65f633\u5206",
                ),
            ],
        ),
    ]
    content = []
    for tier_name, items in fissures:
        content.append({"type": "T2", "text": tier_name})
        for diff, desc, raw in items:
            simple = _simplify(raw)
            color = _timer_color(raw)
            tt = "steel" if diff == "\u94a2\u94c1" else "normal"
            content.append(
                {
                    "type": "T3",
                    "text": desc,
                    "meta": {
                        "tag": diff,
                        "tag_type": tt,
                        "right_text": simple,
                        "right_color": color,
                    },
                }
            )
    return content


def _sortie_content() -> list[dict]:
    return [
        {
            "type": "T1",
            "text": "\u7a81\u51fb\u4efb\u52a1",
            "meta": {"right_text": "\u666e\u901a 22h41m", "right_color": "#A878D6"},
        },
        {
            "type": "T3",
            "text": "\u79fb\u52a8\u9632\u5fa1 \u00b7 Ishtar\uff08\u91d1\u661f\uff09",
            "meta": {"right_text": "S1", "right_color": "#B89FC9"},
        },
        {
            "type": "T3",
            "text": "\u751f\u5b58 \u00b7 Callisto\uff08\u6728\u661f\uff09",
            "meta": {"right_text": "S2", "right_color": "#B89FC9"},
        },
        {
            "type": "T3",
            "text": "\u523a\u6740 \u00b7 Psamathe\uff08\u6d77\u738b\u661f\uff09",
            "meta": {"right_text": "S3", "right_color": "#B89FC9"},
        },
        _spacer(),
        {
            "type": "T1",
            "text": "\u6267\u884c\u5b98\u730e\u6740",
            "meta": {"right_text": "\u5269\u4f59 6h41m", "right_color": "#FFC4D0"},
        },
        {
            "type": "T3",
            "text": "\u6b7c\u706d \u00b7 Elara\uff08\u6728\u661f\uff09",
            "meta": {"right_text": "S1", "right_color": "#B89FC9"},
        },
        {
            "type": "T3",
            "text": "\u4e2d\u65ad \u00b7 Ananke\uff08\u6728\u661f\uff09",
            "meta": {"right_text": "S2", "right_color": "#B89FC9"},
        },
        {
            "type": "T3",
            "text": "\u523a\u6740 \u00b7 Themisto\uff08\u6728\u661f\uff09",
            "meta": {"right_text": "S3", "right_color": "#B89FC9"},
        },
    ]


def _nightwave_content() -> list[dict]:
    groups = [
        (
            "\u65e5\u5e38\u4efb\u52a1",
            [
                ("\u626b\u63cf15\u6b21\u7269\u4ef6\u6216\u654c\u4eba", 1000, "6h"),
                (
                    "\u4ec5\u88c5\u5907\u8fd1\u6218\u6b66\u5668\u5b8c\u6210\u4e00\u573a\u4efb\u52a1",
                    1000,
                    "1d6h",
                ),
                (
                    "\u51fa\u552e\u4ed3\u5e93\u7269\u54c1\u83b7\u53d6\u73b0\u91d1",
                    1000,
                    "2d6h",
                ),
            ],
        ),
        (
            "\u5468\u5e38\u4efb\u52a1",
            [
                ("\u5b8c\u621015\u9879\u4efb\u52a1", 4500, "6h"),
                ("\u51fb\u674030\u540d\u5353\u8d8a\u8005", 4500, "6h"),
                ("\u5165\u4fb510\u4e2a\u63a7\u5236\u53f0", 4500, "6h"),
                (
                    "\u4f7f\u7528\u6b81\u4e16\u673a\u7532\u51fb\u6740100\u540d\u654c\u4eba",
                    4500,
                    "6h",
                ),
            ],
        ),
        (
            "\u7cbe\u82f1\u5468\u5e38",
            [
                ("\u51fb\u6740100\u540d\u5353\u8d8a\u8005", 7000, "6h"),
                ("\u5b8c\u621020\u5206\u949f\u751f\u5b58\u4efb\u52a1", 7000, "6h"),
                (
                    "\u6b81\u4e16\u673a\u7532\u51fb\u6740100\u540d\u654c\u4eba",
                    7000,
                    "6h",
                ),
            ],
        ),
    ]
    content = []
    for group_name, items in groups:
        content.append({"type": "T2", "text": group_name})
        for i, (desc, standing, timer) in enumerate(items, 1):
            color = _timer_color(f"\u5269\u4f59{timer}")
            content.append(
                {
                    "type": "T3",
                    "text": f"{i}. {desc}",
                    "meta": {
                        "right_text": f"+{standing} {timer}",
                        "right_color": color,
                    },
                }
            )
    return content


def _plains_content() -> list[dict]:
    plains = [
        (
            "\u591c\u7075\u5e73\u91ce\uff08\u5e0c\u56fe\u65af\uff09",
            "\u767d\u5929",
            "\u5269\u4f5970\u520614\u79d2",
            "\u591c\u665a",
            "2026-04-06 02:28:26",
        ),
        (
            "\u5965\u5e03\u5c71\u8c37\uff08\u798f\u5c14\u56fe\u5a1c\uff09",
            "\u5bd2\u51b7\u671f",
            "\u5269\u4f592\u520611\u79d2",
            "\u6e29\u6696\u671f",
            "2026-04-06 01:20:24",
        ),
        (
            "\u9b54\u80ce\u4e4b\u5883\uff08\u53cc\u884d\u738b\u5883\uff09",
            "Fass\uff08\u6d3b\u8dc3\u671f\uff09",
            "\u5269\u4f5970\u520614\u79d2",
            "Vome\uff08\u5e73\u9759\u671f\uff09",
            "2026-04-06 02:28:26",
        ),
    ]
    content = []
    for name, status, remain, next_st, next_time in plains:
        simple = _simplify(remain)
        color = _timer_color(remain)
        tag_label = (
            "\u6d3b\u8dc3\u4e2d"
            if "\u767d\u5929" in status or "Fass" in status
            else "\u5bd2\u51b7\u4e2d"
        )
        content.append({"type": "T2", "text": name})
        content.append(
            {
                "type": "T3",
                "text": status,
                "meta": {
                    "tag": tag_label,
                    "tag_type": "normal",
                    "right_text": simple,
                    "right_color": color,
                },
            }
        )
        content.append(
            {"type": "T4", "text": f"\u5207\u6362\u81f3 {next_st} \u00b7 {next_time}"}
        )
    return content


def _research_content() -> list[dict]:
    return [
        {"type": "T1", "text": "\u79d1\u7814\u4efb\u52a1"},
        {"type": "T2", "text": "\u6df1\u5c42\u79d1\u7814"},
        {
            "type": "T3",
            "text": "1. \u6b7c\u706d\uff1a\u5bc6\u95ed\u88c5\u7532 \u00b7 \u6307\u6325\u578b\u91cd\u578b\u70ae\u5175 \u00b7 \u654c\u519b\u590d\u751f",
        },
        {
            "type": "T3",
            "text": "2. \u9632\u5fa1\uff1a\u5e26\u523a\u94a5\u7b26 \u00b7 \u575a\u4e0d\u53ef\u6467 \u00b7 \u7275\u8fde",
        },
        {
            "type": "T3",
            "text": "3. \u4e2d\u65ad\uff1a\u53cc\u91cd\u7206\u7834 \u00b7 \u6b7b\u540e\u51b2\u51fb \u00b7 \u6280\u80fd\u8d85\u8f7d",
        },
        {
            "type": "T4",
            "text": "\u98ce\u9669\u53d8\u91cf\uff1a\u8d85\u5b8f\u8870\u51cf \u00b7 \u8fc7\u654f\u53d7\u4f53 \u00b7 \u7834\u635f\u62a4\u7532 \u00b7 \u7f29\u77ed\u6280\u80fd",
        },
        _spacer(),
        {"type": "T2", "text": "\u65f6\u5149\u79d1\u7814"},
        {
            "type": "T3",
            "text": "1. \u4f20\u627f\u79cd\u6536\u5272\uff1a\u751f\u957f\u6fc0\u7d20 \u00b7 \u81ea\u7206\u866b\u7fa4 \u00b7 \u6b7b\u540e\u51b2\u51fb",
        },
        {
            "type": "T3",
            "text": "2. \u9632\u5fa1\uff1a\u566a\u97f3\u6291\u5236 \u00b7 \u70bd\u86c7\u519b\u7ade\u901f \u00b7 \u6fc0\u8fdb\u5192\u9669",
        },
        {
            "type": "T3",
            "text": "3. \u523a\u6740\uff1a\u70ed\u7194\u88c5\u7532\u677f \u00b7 \u81ea\u52a8\u8857\u673a \u00b7 \u91cd\u88c5\u4f5c\u6218",
        },
        {
            "type": "T4",
            "text": "\u98ce\u9669\u53d8\u91cf\uff1a\u80fd\u91cf\u7f29\u51cf \u00b7 \u65e0\u6cd5\u6cbb\u6108 \u00b7 \u643a\u5e26\u88c5\u5907\u9650\u5236 \u00b7 \u949d\u91cd\u5175\u5203",
        },
    ]


def _trader_content() -> list[dict]:
    return [
        {
            "type": "T1",
            "text": "\u865a\u7a7a\u5546\u4eba",
            "meta": {"right_text": "11d19h", "right_color": "#A878D6"},
        },
        {
            "type": "T3",
            "text": "Larunda\u4e2d\u7ee7\u7ad9\uff08\u6c34\u661f\uff09",
            "meta": {"tag": "\u5373\u5c06\u5230\u8bbf", "tag_type": "normal"},
        },
        {"type": "T4", "text": "\u5230\u8fbe\u65f6\u95f4\uff1a2026-04-17 21:00:00"},
    ]


@app.get("/preview/fissure")
async def fissure():
    return _render(
        "fissure",
        [_update_time(), _spacer()] + _fissure_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/sortie")
async def sortie():
    return _render(
        "sortie",
        [_update_time(), _spacer()] + _sortie_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/nightwave")
async def nightwave():
    return _render(
        "nightwave",
        [_update_time(), _spacer()] + _nightwave_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/plains")
async def plains():
    return _render(
        "plains",
        [_update_time(), _spacer()] + _plains_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/research")
async def research():
    return _render(
        "research",
        [_update_time(), _spacer()] + _research_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/trader")
async def trader():
    return _render(
        "trader",
        [_update_time(), _spacer()] + _trader_content(),
        {"page_max_height": 2500},
    )


@app.get("/preview/all")
async def all_cards():
    content = [_update_time()]
    content += [
        _spacer(),
        *_fissure_content(),
        _spacer(),
        *_sortie_content(),
        _spacer(),
        *_nightwave_content(),
        _spacer(),
        *_plains_content(),
        _spacer(),
        *_research_content(),
        _spacer(),
        *_trader_content(),
    ]
    return _render("all_cards", content, {"page_max_height": 5000})


@app.get("/preview/files")
async def files():
    fs = sorted(str(p) for p in OUTPUT_DIR.glob("*.png"))
    return {"files": fs, "count": len(fs)}
