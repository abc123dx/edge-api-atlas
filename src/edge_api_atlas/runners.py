from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from importlib.resources import as_file, files
from pathlib import Path
from typing import Iterable

from .models import ReportValidationError, RuntimeReport

SUPPORTED_RUNTIMES = ("node", "deno", "bun")


class RuntimeProbeError(RuntimeError):
    """Raised when a runtime cannot execute or return a valid probe report."""


@dataclass(frozen=True, slots=True)
class RuntimeSpec:
    name: str
    executable: str

    def command(self, probe_path: Path) -> list[str]:
        if self.name == "deno":
            return [self.executable, "run", "--quiet", str(probe_path)]
        return [self.executable, str(probe_path)]


def discover_runtimes(requested: Iterable[str]) -> tuple[RuntimeSpec, ...]:
    names = list(requested)
    if not names or "all" in names:
        names = list(SUPPORTED_RUNTIMES)
    unknown = sorted(set(names) - set(SUPPORTED_RUNTIMES))
    if unknown:
        raise ValueError(f"不支持的运行时：{', '.join(unknown)}")
    found: list[RuntimeSpec] = []
    seen: set[str] = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        executable = shutil.which(name)
        if executable:
            found.append(RuntimeSpec(name, executable))
    return tuple(found)


def sanitized_environment() -> dict[str, str]:
    """Return only process settings required to launch a local runtime."""

    allowed = ("PATH", "SYSTEMROOT", "WINDIR", "TMPDIR", "TMP", "TEMP")
    environment = {key: os.environ[key] for key in allowed if key in os.environ}
    environment["NO_COLOR"] = "1"
    return environment


def _decode_report(stdout: str, expected_runtime: str) -> RuntimeReport:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeProbeError(f"{expected_runtime} 返回了无效 JSON") from exc
    try:
        report = RuntimeReport.from_dict(payload)
    except ReportValidationError as exc:
        raise RuntimeProbeError(
            f"{expected_runtime} 返回了无效报告：{exc}"
        ) from exc
    if report.name != expected_runtime:
        raise RuntimeProbeError(
            f"预期运行时为 {expected_runtime!r}，实际为 {report.name!r}"
        )
    return report


def run_runtime(spec: RuntimeSpec, *, timeout_seconds: float = 15.0) -> RuntimeReport:
    probe_resource = files("edge_api_atlas").joinpath("probe.mjs")
    with as_file(probe_resource) as probe_path:
        try:
            completed = subprocess.run(
                spec.command(probe_path),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
                env=sanitized_environment(),
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeProbeError(
                f"{spec.name} 探针在 {timeout_seconds:g} 秒后超时"
            ) from exc
        except OSError as exc:
            raise RuntimeProbeError(f"无法启动 {spec.name}：{exc}") from exc
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "无标准错误输出"
        raise RuntimeProbeError(
            f"{spec.name} 以状态码 {completed.returncode} 退出：{detail}"
        )
    return _decode_report(completed.stdout, spec.name)
