import unittest

from edge_api_atlas.models import RuntimeDelta
from edge_api_atlas.report import (
    render_deltas,
    render_html,
    render_markdown,
    render_text,
)
from helpers import atlas, probe, runtime


class ReportRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.atlas = atlas(
            runtime(
                probes=(
                    probe("url.normalization", "pass", "matched"),
                    probe("url.url-pattern", "skip", "not exposed"),
                    probe("crypto.sha256", "fail", "digest differs"),
                )
            )
        )

    def test_text_contains_summary_and_evidence(self) -> None:
        output = render_text(self.atlas)
        self.assertIn("1 通过 / 1 失败 / 1 跳过", output)
        self.assertIn("crypto.sha256", output)
        self.assertIn("digest differs", output)

    def test_markdown_escapes_table_separator(self) -> None:
        report = atlas(runtime(probes=(probe(detail="left|right"),)))
        output = render_markdown(report)
        self.assertIn("left\\|right", output)
        self.assertIn("| 状态 | 探针 |", output)

    def test_html_is_self_contained_and_escaped(self) -> None:
        report = atlas(runtime(probes=(probe(detail="<script>alert(1)</script>"),)))
        output = render_html(report)
        self.assertIn("<!doctype html>", output)
        self.assertNotIn("<script>alert(1)</script>", output)
        self.assertIn("&lt;script&gt;", output)
        self.assertNotIn("https://", output)

    def test_html_groups_probe_categories(self) -> None:
        output = render_html(self.atlas)
        self.assertIn(">URL</h3>", output)
        self.assertIn(">密码学</h3>", output)

    def test_delta_renderer_marks_regressions(self) -> None:
        delta = RuntimeDelta(
            runtime="node",
            before_version="22",
            after_version="23",
            new_passes=("new",),
            regressions=("old",),
            changed=(("old", "pass", "fail"),),
            added=(),
            removed=(),
        )
        output = render_deltas((delta,))
        self.assertIn("[需关注]", output)
        self.assertIn("退化项：old", output)

    def test_empty_delta_renderer_is_explicit(self) -> None:
        self.assertEqual(
            render_deltas(()),
            "两份报告中没有共同的运行时。\n",
        )

    def test_html_uses_simplified_chinese_labels(self) -> None:
        output = render_html(self.atlas)
        self.assertIn('<html lang="zh-CN">', output)
        self.assertIn("可移植性 / 行为 / 证据", output)
        self.assertIn(">状态</th>", output)


if __name__ == "__main__":
    unittest.main()
