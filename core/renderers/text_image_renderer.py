"""Unified text-to-image renderer for command responses."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import math
import re
import tempfile

from PIL import Image, ImageDraw, ImageFont

from app.paths import project_path


StructuredLine = dict[str, Any]


@dataclass(slots=True)
class RenderBlock:
    type: str
    text: str
    align: str = "left"
    meta: dict[str, Any] | None = None


class TextImageRenderer:
    WIDTH = 1080
    PAGE_MAX_HEIGHT = 2500
    OUTER_PAD = 28
    CARD_RADIUS = 18
    CONTENT_PAD_X = 28
    CONTENT_PAD_Y = 26
    CONTENT_WIDTH = WIDTH - OUTER_PAD * 2 - CONTENT_PAD_X * 2
    SECTION_GAP = 14
    MODULE_GAP = 24
    ROW_RADIUS = 12
    TAG_HEIGHT = 30

    BG = "#181226"
    CARD = "#251B38"
    CARD_HOVER = "#2D2143"
    INNER = "#2E2244"
    INNER_ALT = "#312445"
    BORDER = "#3A2A55"
    DIVIDER = "#652C97"
    TITLE = "#FFDBDD"
    TEXT = "#F8F0FC"
    SUBTEXT = "#B89FC9"
    GROUP = "#A878D6"
    TIMER_URGENT = "#FF7D8D"
    TIMER_WARN = "#FFC4D0"
    TIMER_SAFE = "#A878D6"
    STEEL_TAG_BG = "#FFDBDD"
    STEEL_TAG_FG = "#181226"
    NORMAL_TAG_BG = "#8A6FB0"
    NORMAL_TAG_FG = "#FFFFFF"
    STATUS_TAG_BG = "#3A2A55"
    STATUS_TAG_FG = "#FFDBDD"

    def __init__(self) -> None:
        self._font_path = project_path("resources", "fonts", "MiSans-Regular.ttf")
        self._font_bold_path = project_path("resources", "fonts", "MiSans-Demibold.ttf")
        self._emoji_font_path = Path(r"C:\Windows\Fonts\seguiemj.ttf")

    def render_to_file(
        self,
        *,
        structured_content: list[StructuredLine] | None = None,
        plain_text: str | None = None,
        image_name: str = "response",
        render_config: dict[str, Any] | None = None,
    ) -> str:
        return self.render_to_files(
            structured_content=structured_content,
            plain_text=plain_text,
            image_name=image_name,
            render_config=render_config,
        )[0]

    def render_to_files(
        self,
        *,
        structured_content: list[StructuredLine] | None = None,
        plain_text: str | None = None,
        image_name: str = "response",
        render_config: dict[str, Any] | None = None,
    ) -> list[str]:
        config = render_config or {}
        blocks = self._build_blocks(
            structured_content=structured_content, plain_text=plain_text
        )
        pages = self._paginate_blocks(blocks, config)

        temp_dir = Path(tempfile.gettempdir()) / "superlotus_rendered"
        temp_dir.mkdir(parents=True, exist_ok=True)

        file_paths: list[str] = []
        total_pages = len(pages)
        for index, page_blocks in enumerate(pages, 1):
            image = self._render_page(page_blocks, index, total_pages)
            suffix = f"_{index}" if total_pages > 1 else ""
            file_path = temp_dir / f"{self._sanitize_filename(image_name)}{suffix}.png"
            image.save(file_path, format="PNG")
            file_paths.append(str(file_path))
        return file_paths

    def _build_blocks(
        self,
        *,
        structured_content: list[StructuredLine] | None,
        plain_text: str | None,
    ) -> list[RenderBlock]:
        if structured_content:
            return [
                RenderBlock(
                    type=str(item.get("type", "T4")),
                    text=str(item.get("text", "")),
                    align=str(item.get("align", "left")),
                    meta=item.get("meta")
                    if isinstance(item.get("meta"), dict)
                    else None,
                )
                for item in structured_content
            ]

        lines = [
            line.rstrip() for line in (plain_text or "").splitlines() if line.strip()
        ]
        if not lines:
            return [RenderBlock(type="T4", text="暂无内容")]

        blocks = [RenderBlock(type="T1", text=lines[0])]
        for index, line in enumerate(lines[1:], 1):
            blocks.append(
                RenderBlock(type=self._infer_line_type(line, index), text=line)
            )
        return blocks

    def _infer_line_type(self, line: str, index: int) -> str:
        normalized = line.strip()
        if index == 1 and len(normalized) <= 36:
            return "T2"
        if normalized.startswith("【") and normalized.endswith("】"):
            return "T2"
        if re.match(r"^\d+[\.、]", normalized):
            return "T3"
        return "T4"

    def _paginate_blocks(
        self, blocks: list[RenderBlock], config: dict[str, Any]
    ) -> list[list[RenderBlock]]:
        fonts = self._fonts()
        max_height = (
            config.get("page_max_height", self.PAGE_MAX_HEIGHT)
            - self.OUTER_PAD * 2
            - self.CONTENT_PAD_Y * 2
        )
        pages: list[list[RenderBlock]] = []
        current_page: list[RenderBlock] = []
        current_height = 0

        for block in blocks:
            height = self._measure_block(block, fonts)["height"]
            height += self._gap_after(block.type)
            if current_page and current_height + height > max_height:
                pages.append(current_page)
                current_page = []
                current_height = 0
            current_page.append(block)
            current_height += height

        if current_page:
            pages.append(current_page)
        return pages or [[RenderBlock(type="T4", text="暂无内容")]]

    def _render_page(
        self, blocks: list[RenderBlock], page_index: int, total_pages: int
    ) -> Image.Image:
        fonts = self._fonts()
        layouts = [self._measure_block(block, fonts) for block in blocks]
        total_height = self.OUTER_PAD * 2 + self.CONTENT_PAD_Y * 2
        total_height += sum(
            layout["height"] + self._gap_after(layout["block"].type)
            for layout in layouts
        )

        image = Image.new("RGB", (self.WIDTH, total_height), self.BG)
        draw = ImageDraw.Draw(image)
        self._draw_shell(draw, total_height)

        y = self.OUTER_PAD + self.CONTENT_PAD_Y
        current_module_open = False
        for layout in layouts:
            block = layout["block"]
            if block.type == "SPACER":
                current_module_open = False
                y += layout["height"]
                continue
            if block.type == "UPDATE_TIME":
                self._draw_update_time(draw, y, block.text)
                y += layout["height"] + self._gap_after(block.type)
                continue
            if block.type == "T1":
                current_module_open = True
                self._draw_module_header(draw, y, layout)
            elif block.type == "T2":
                self._draw_group_row(draw, y, layout)
            elif block.type == "T3":
                self._draw_content_row(draw, y, layout)
            else:
                self._draw_subtext(draw, y, layout)
            y += layout["height"] + self._gap_after(block.type)

        return image

    def _draw_shell(self, draw: ImageDraw.ImageDraw, total_height: int) -> None:
        box = (
            self.OUTER_PAD,
            self.OUTER_PAD,
            self.WIDTH - self.OUTER_PAD,
            total_height - self.OUTER_PAD,
        )
        draw.rounded_rectangle(box, radius=self.CARD_RADIUS, fill=self.CARD)
        draw.rounded_rectangle(
            box, radius=self.CARD_RADIUS, outline=self.BORDER, width=1
        )

    def _draw_update_time(self, draw: ImageDraw.ImageDraw, y: int, text: str) -> None:
        font = self._font(14)
        text_width = self._text_length(text, font)
        x = (self.WIDTH - text_width) / 2
        self._draw_text(draw, (x, y), text, font, self.SUBTEXT)

    def _draw_module_header(
        self, draw: ImageDraw.ImageDraw, y: int, layout: dict[str, Any]
    ) -> None:
        block = layout["block"]
        font = layout["font"]
        left = self.OUTER_PAD + self.CONTENT_PAD_X
        right = self.WIDTH - self.OUTER_PAD - self.CONTENT_PAD_X

        header_box = (left - 8, y - 8, right + 8, y + layout["height"] - 2)
        draw.rounded_rectangle(header_box, radius=12, fill=self.INNER)
        self._draw_text(draw, (left, y), block.text, font, self.TITLE)

        right_text = block.meta.get("right_text") if block.meta else None
        if right_text:
            right_font = self._bold(22)
            right_color = str(block.meta.get("right_color", self.TIMER_SAFE))
            right_width = self._text_length(str(right_text), right_font)
            self._draw_text(
                draw,
                (right - right_width, y + 2),
                str(right_text),
                right_font,
                right_color,
            )

        divider_y = y + layout["height"] - 8
        draw.line((left, divider_y, right, divider_y), fill=self.DIVIDER, width=1)

    def _draw_group_row(
        self, draw: ImageDraw.ImageDraw, y: int, layout: dict[str, Any]
    ) -> None:
        left = self.OUTER_PAD + self.CONTENT_PAD_X
        right = self.WIDTH - self.OUTER_PAD - self.CONTENT_PAD_X
        draw.rounded_rectangle(
            (left - 2, y - 2, right + 2, y + layout["height"] + 6),
            radius=10,
            fill=self.INNER_ALT,
        )
        self._draw_text(
            draw, (left + 12, y + 4), layout["block"].text, layout["font"], self.GROUP
        )

    def _draw_content_row(
        self, draw: ImageDraw.ImageDraw, y: int, layout: dict[str, Any]
    ) -> None:
        block = layout["block"]
        left = self.OUTER_PAD + self.CONTENT_PAD_X
        right = self.WIDTH - self.OUTER_PAD - self.CONTENT_PAD_X
        row_box = (left, y, right, y + layout["height"] + 2)
        draw.rounded_rectangle(row_box, radius=self.ROW_RADIUS, fill=self.INNER)

        text_x = left + 16
        text_y = y + 10
        if block.meta and block.meta.get("tag"):
            tag_text = str(block.meta["tag"])
            tag_type = str(block.meta.get("tag_type", "normal"))
            tag_width = self._draw_tag(draw, (text_x, y + 9), tag_text, tag_type)
            text_x += tag_width + 12

        display_text = block.text

        text_font = layout["font"]
        right_text = str(block.meta.get("right_text", "")) if block.meta else ""
        right_width = 0
        if right_text:
            right_font = self._bold(21)
            right_width = self._text_length(right_text, right_font)
            right_color = str(block.meta.get("right_color", self.TIMER_SAFE))
            self._draw_text(
                draw,
                (right - 18 - right_width, text_y),
                right_text,
                right_font,
                right_color,
            )

        available_width = right - text_x - right_width - 42
        wrapped = self._wrap_text(
            display_text, text_font, max(int(available_width), 100)
        )
        current_y = text_y
        for line in wrapped:
            self._draw_text(draw, (text_x, current_y), line, text_font, self.TEXT)
            current_y += self._line_height(line, text_font) + 4

    def _draw_subtext(
        self, draw: ImageDraw.ImageDraw, y: int, layout: dict[str, Any]
    ) -> None:
        left = self.OUTER_PAD + self.CONTENT_PAD_X + 8
        self._draw_text(
            draw, (left, y), layout["block"].text, layout["font"], self.SUBTEXT
        )

    def _draw_tag(
        self,
        draw: ImageDraw.ImageDraw,
        position: tuple[int, int],
        text: str,
        tag_type: str,
    ) -> int:
        font = self._font(16)
        padding_x = 10
        padding_y = 4
        bbox = font.getbbox(text)
        width = math.ceil((bbox[2] - bbox[0]) + padding_x * 2)
        height = max(math.ceil((bbox[3] - bbox[1]) + padding_y * 2), self.TAG_HEIGHT)
        x, y = position

        if tag_type == "steel":
            bg, fg = self.STEEL_TAG_BG, self.STEEL_TAG_FG
        elif tag_type == "status":
            bg, fg = self.STATUS_TAG_BG, self.STATUS_TAG_FG
        else:
            bg, fg = self.NORMAL_TAG_BG, self.NORMAL_TAG_FG

        draw.rounded_rectangle((x, y, x + width, y + height), radius=6, fill=bg)
        self._draw_text(draw, (x + padding_x, y + padding_y + 1), text, font, fg)
        return width

    def _measure_block(
        self, block: RenderBlock, fonts: dict[str, ImageFont.FreeTypeFont]
    ) -> dict[str, Any]:
        if block.type == "SPACER":
            return {"block": block, "font": None, "height": self.MODULE_GAP}
        if block.type == "UPDATE_TIME":
            font = self._font(14)
            return {
                "block": block,
                "font": font,
                "height": self._line_height(block.text, font) + 2,
            }

        font = fonts[block.type]
        if block.type == "T1":
            height = self._line_height(block.text or " ", font) + 26
            return {"block": block, "font": font, "height": height}

        if block.type == "T2":
            height = self._line_height(block.text or " ", font) + 18
            return {"block": block, "font": font, "height": height}

        if block.type == "T3":
            right_text = str(block.meta.get("right_text", "")) if block.meta else ""
            right_width = self._bold(21).getlength(right_text) if right_text else 0
            tag_width = 0
            if block.meta and block.meta.get("tag"):
                tag_font = self._font(16)
                tag_width = math.ceil(
                    self._text_length(str(block.meta["tag"]), tag_font) + 20
                )
            available_width = self.CONTENT_WIDTH - tag_width - right_width - 70
            wrapped = self._wrap_text(block.text, font, max(int(available_width), 120))
            line_height = 0
            for line in wrapped:
                line_height += self._line_height(line, font) + 4
            height = max(line_height + 20, 58)
            return {"block": block, "font": font, "height": height}

        wrapped = self._wrap_text(block.text, font, self.CONTENT_WIDTH - 20)
        line_height = 0
        for line in wrapped:
            line_height += self._line_height(line, font) + 3
        return {"block": block, "font": font, "height": max(line_height + 4, 24)}

    def _gap_after(self, block_type: str) -> int:
        if block_type == "SPACER":
            return 0
        if block_type == "UPDATE_TIME":
            return 8
        if block_type == "T1":
            return 14
        if block_type == "T2":
            return 10
        if block_type == "T4":
            return 6
        return self.SECTION_GAP

    def _wrap_text(
        self, text: str, font: ImageFont.FreeTypeFont, max_width: int
    ) -> list[str]:
        if not text:
            return [""]
        lines: list[str] = []
        for paragraph in text.split("\n"):
            paragraph = paragraph.strip()
            if not paragraph:
                lines.append("")
                continue
            current = ""
            for char in paragraph:
                candidate = f"{current}{char}"
                if current and self._text_length(candidate, font) > max_width:
                    lines.append(current)
                    current = char
                else:
                    current = candidate
            if current:
                lines.append(current)
        return lines or [""]

    def _fonts(self) -> dict[str, ImageFont.FreeTypeFont]:
        return {
            "T1": self._bold(28),
            "T2": self._bold(20),
            "T3": self._bold(19),
            "T4": self._font(15),
        }

    def _font(self, size: int) -> ImageFont.FreeTypeFont:
        try:
            return ImageFont.truetype(str(self._font_path), size)
        except OSError:
            return ImageFont.load_default()

    def _emoji_font(self, size: int) -> ImageFont.FreeTypeFont:
        try:
            if self._emoji_font_path.exists():
                return ImageFont.truetype(str(self._emoji_font_path), size)
        except OSError:
            pass
        return self._font(size)

    def _bold(self, size: int) -> ImageFont.FreeTypeFont:
        try:
            return ImageFont.truetype(str(self._font_bold_path), size)
        except OSError:
            return self._font(size)

    def _char_font(
        self, char: str, base_font: ImageFont.FreeTypeFont
    ) -> ImageFont.FreeTypeFont:
        if self._is_emoji_char(char):
            return self._emoji_font(getattr(base_font, "size", 16))
        return base_font

    def _is_emoji_char(self, char: str) -> bool:
        code = ord(char)
        return (
            0x1F300 <= code <= 0x1FAFF
            or 0x2600 <= code <= 0x27BF
            or 0xFE00 <= code <= 0xFE0F
        )

    def _text_length(self, text: str, base_font: ImageFont.FreeTypeFont) -> float:
        return sum(self._char_font(char, base_font).getlength(char) for char in text)

    def _line_height(self, text: str, base_font: ImageFont.FreeTypeFont) -> int:
        heights = []
        for char in text or " ":
            font = self._char_font(char, base_font)
            bbox = font.getbbox(char or " ")
            heights.append(bbox[3] - bbox[1])
        return (
            max(heights)
            if heights
            else (base_font.getbbox(" ")[3] - base_font.getbbox(" ")[1])
        )

    def _draw_text(
        self,
        draw: ImageDraw.ImageDraw,
        position: tuple[float, float],
        text: str,
        base_font: ImageFont.FreeTypeFont,
        fill: str,
    ) -> None:
        current_x, y = position
        for char in text:
            font = self._char_font(char, base_font)
            draw.text((current_x, y), char, font=font, fill=fill)
            current_x += font.getlength(char)

    def _sanitize_filename(self, image_name: str) -> str:
        return (
            re.sub(r"[^a-zA-Z0-9_\-\u4e00-\u9fff]+", "_", image_name).strip("_")
            or "response"
        )


text_image_renderer = TextImageRenderer()
