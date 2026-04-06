import os
import unittest

from core.renderers.text_image_renderer import TextImageRenderer


class TextImageRendererTests(unittest.TestCase):
    def test_render_to_files_splits_long_content_into_multiple_pages(self) -> None:
        renderer = TextImageRenderer()
        content = [{"type": "T1", "text": "长内容测试", "align": "center"}]
        for index in range(80):
            content.append({"type": "T2", "text": f"分组 {index + 1}"})
            content.append(
                {"type": "T3", "text": f"项目 {index + 1}", "meta": {"tag": "标签"}}
            )
            content.append(
                {"type": "T4", "text": "这是一段用于测试自动分页的长描述内容。" * 3}
            )

        paths = renderer.render_to_files(
            structured_content=content,
            image_name="pagination_test",
            render_config={
                "theme": "default",
                "header_title": "分页测试",
                "header_subtitle": "验证长内容分页输出",
                "updated_at": "12:00 北京时间",
                "status_tag": "Test",
                "page_max_height": 1200,
            },
        )

        self.assertGreater(len(paths), 1)
        for path in paths:
            self.assertTrue(os.path.exists(path))
