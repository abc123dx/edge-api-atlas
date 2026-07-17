from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Never, Sequence, cast

from .models import AtlasReport, ReportValidationError, compare_atlases
from .report import render_deltas, render_html, render_markdown, render_text
from .runners import (
    SUPPORTED_RUNTIMES,
    RuntimeProbeError,
    discover_runtimes,
    run_runtime,
)
from .storage import load_atlas, save_atlas, save_text

ARGPARSE_TRANSLATIONS = (
    ("the following arguments are required:", "缺少必需参数："),
    ("unrecognized arguments:", "无法识别的参数："),
    ("invalid choice:", "无效选项："),
    ("expected one argument", "需要一个参数"),
    ("invalid int value:", "无效整数："),
    ("invalid float value:", "无效浮点数："),
    ("not allowed with argument", "不能与此参数同时使用"),
)


class ChineseArgumentParser(argparse.ArgumentParser):
    """保留命令兼容性的中文 argparse 展示层。"""

    def format_usage(self) -> str:
        return super().format_usage().replace("usage:", "用法：", 1)

    def format_help(self) -> str:
        return super().format_help().replace("usage:", "用法：", 1)

    def error(self, message: str) -> Never:
        for english, chinese in ARGPARSE_TRANSLATIONS:
            message = message.replace(english, chinese)
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: 错误：{message}\n")


def _localize_sections(parser: argparse.ArgumentParser) -> None:
    localized = cast(Any, parser)
    localized._positionals.title = "位置参数"
    localized._optionals.title = "选项"


def _add_chinese_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-h", "--help", action="help", help="显示此帮助信息并退出")


def build_parser() -> argparse.ArgumentParser:
    parser = ChineseArgumentParser(
        prog="edge-api-atlas",
        description="探测不同 JavaScript 运行时之间 Web API 的行为级可移植性。",
        add_help=False,
    )
    _add_chinese_help(parser)
    subparsers = parser.add_subparsers(
        title="子命令",
        dest="command",
        required=True,
        parser_class=ChineseArgumentParser,
    )
    _localize_sections(parser)

    probe = subparsers.add_parser(
        "probe",
        help="运行本地探针套件",
        description="在已安装的 JavaScript 运行时中执行无网络行为探针。",
        add_help=False,
    )
    _add_chinese_help(probe)
    probe.add_argument(
        "--runtime",
        action="append",
        choices=(*SUPPORTED_RUNTIMES, "all"),
        default=[],
        help="要探测的运行时；可重复指定（默认：全部已安装运行时）",
    )
    probe.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="每个运行时的超时秒数（默认：15）",
    )
    probe.add_argument("--json", type=Path, help="写入稳定的 JSON 报告")
    probe.add_argument("--html", type=Path, help="写入自包含的中文 HTML 报告")
    probe.add_argument("--markdown", type=Path, help="写入中文 Markdown 报告")
    probe.add_argument(
        "--strict",
        action="store_true",
        help="任何探针失败时以状态码 1 退出",
    )
    _localize_sections(probe)

    compare = subparsers.add_parser(
        "compare",
        help="比较两份 JSON 报告",
        description="按稳定探针 ID 比较两份 JSON 快照。",
        add_help=False,
    )
    _add_chinese_help(compare)
    compare.add_argument("before", type=Path, help="变更前报告")
    compare.add_argument("after", type=Path, help="变更后报告")
    compare.add_argument(
        "--strict",
        action="store_true",
        help="已有通过项退化或探针被移除时以状态码 1 退出",
    )
    _localize_sections(compare)

    runtimes = subparsers.add_parser(
        "runtimes",
        help="显示已安装的受支持运行时",
        description="列出 Node.js、Deno 与 Bun 的本地可用状态。",
        add_help=False,
    )
    _add_chinese_help(runtimes)
    _localize_sections(runtimes)
    return parser


def _run_probe(args: argparse.Namespace) -> int:
    if args.timeout <= 0:
        print("错误：--timeout 必须大于 0", file=sys.stderr)
        return 2
    specs = discover_runtimes(args.runtime)
    if not specs:
        requested = ", ".join(args.runtime) if args.runtime else "node, deno, or bun"
        print(f"错误：请求的运行时均未安装（{requested}）", file=sys.stderr)
        return 2
    reports = []
    for spec in specs:
        try:
            reports.append(run_runtime(spec, timeout_seconds=args.timeout))
        except RuntimeProbeError as exc:
            print(f"警告：{exc}", file=sys.stderr)
    if not reports:
        print("错误：所有运行时探针都执行失败", file=sys.stderr)
        return 2
    atlas = AtlasReport.create(reports)
    print(render_text(atlas), end="")
    if args.json:
        save_atlas(args.json, atlas)
    if args.html:
        save_text(args.html, render_html(atlas))
    if args.markdown:
        save_text(args.markdown, render_markdown(atlas))
    failed = any(report.summary["fail"] for report in reports)
    return 1 if args.strict and failed else 0


def _run_compare(args: argparse.Namespace) -> int:
    try:
        before = load_atlas(args.before)
        after = load_atlas(args.after)
    except (OSError, json.JSONDecodeError, ReportValidationError) as exc:
        print(f"错误：无法加载报告：{exc}", file=sys.stderr)
        return 2
    deltas = compare_atlases(before, after)
    print(render_deltas(deltas), end="")
    unhealthy = any(not delta.clean for delta in deltas)
    return 1 if args.strict and unhealthy else 0


def _show_runtimes() -> int:
    found = {spec.name: spec.executable for spec in discover_runtimes(["all"])}
    for name in SUPPORTED_RUNTIMES:
        location = found.get(name)
        print(f"{name:<5} {'可用：' + location if location else '未安装'}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "probe":
        return _run_probe(args)
    if args.command == "compare":
        return _run_compare(args)
    if args.command == "runtimes":
        return _show_runtimes()
    parser.error(f"未知命令：{args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
