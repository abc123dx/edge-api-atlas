from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .models import AtlasReport, ReportValidationError, compare_atlases
from .report import render_deltas, render_html, render_markdown, render_text
from .runners import (
    SUPPORTED_RUNTIMES,
    RuntimeProbeError,
    discover_runtimes,
    run_runtime,
)
from .storage import load_atlas, save_atlas, save_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="edge-api-atlas",
        description="Probe behavior-level Web API portability across JS runtimes.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    probe = subparsers.add_parser("probe", help="run the local probe suite")
    probe.add_argument(
        "--runtime",
        action="append",
        choices=(*SUPPORTED_RUNTIMES, "all"),
        default=[],
        help="runtime to probe; repeat for several (default: all installed)",
    )
    probe.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="per-runtime timeout in seconds (default: 15)",
    )
    probe.add_argument("--json", type=Path, help="write the stable JSON report")
    probe.add_argument("--html", type=Path, help="write a self-contained HTML report")
    probe.add_argument("--markdown", type=Path, help="write a Markdown report")
    probe.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when any probe fails",
    )

    compare = subparsers.add_parser("compare", help="compare two JSON reports")
    compare.add_argument("before", type=Path)
    compare.add_argument("after", type=Path)
    compare.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when a pass regresses or a probe is removed",
    )

    subparsers.add_parser("runtimes", help="show installed supported runtimes")
    return parser


def _run_probe(args: argparse.Namespace) -> int:
    if args.timeout <= 0:
        print("error: --timeout must be greater than zero", file=sys.stderr)
        return 2
    specs = discover_runtimes(args.runtime)
    if not specs:
        requested = ", ".join(args.runtime) if args.runtime else "node, deno, or bun"
        print(f"error: no requested runtime is installed ({requested})", file=sys.stderr)
        return 2
    reports = []
    for spec in specs:
        try:
            reports.append(run_runtime(spec, timeout_seconds=args.timeout))
        except RuntimeProbeError as exc:
            print(f"warning: {exc}", file=sys.stderr)
    if not reports:
        print("error: every runtime probe failed to execute", file=sys.stderr)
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
        print(f"error: could not load report: {exc}", file=sys.stderr)
        return 2
    deltas = compare_atlases(before, after)
    print(render_deltas(deltas), end="")
    unhealthy = any(not delta.clean for delta in deltas)
    return 1 if args.strict and unhealthy else 0


def _show_runtimes() -> int:
    found = {spec.name: spec.executable for spec in discover_runtimes(["all"])}
    for name in SUPPORTED_RUNTIMES:
        location = found.get(name)
        print(f"{name:<5} {'available: ' + location if location else 'not installed'}")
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
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
