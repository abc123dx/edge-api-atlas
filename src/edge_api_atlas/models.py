from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Literal

ProbeStatus = Literal["pass", "fail", "skip"]
VALID_STATUSES = {"pass", "fail", "skip"}


class ReportValidationError(ValueError):
    """Raised when a probe report does not match the stable schema."""


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReportValidationError(f"{field} must be a non-empty string")
    return value


@dataclass(frozen=True, slots=True)
class ProbeResult:
    probe_id: str
    category: str
    status: ProbeStatus
    duration_ms: float
    detail: str

    @classmethod
    def from_dict(cls, value: Any) -> ProbeResult:
        if not isinstance(value, dict):
            raise ReportValidationError("probe result must be an object")
        probe_id = _required_string(value.get("id"), "probe.id")
        category = _required_string(value.get("category"), "probe.category")
        status = value.get("status")
        if status not in VALID_STATUSES:
            raise ReportValidationError(
                f"probe.status must be one of {sorted(VALID_STATUSES)}"
            )
        duration_ms = value.get("durationMs")
        if (
            not isinstance(duration_ms, (int, float))
            or isinstance(duration_ms, bool)
            or duration_ms < 0
        ):
            raise ReportValidationError("probe.durationMs must be a non-negative number")
        detail = value.get("detail", "")
        if not isinstance(detail, str):
            raise ReportValidationError("probe.detail must be a string")
        return cls(probe_id, category, status, float(duration_ms), detail)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.probe_id,
            "category": self.category,
            "status": self.status,
            "durationMs": round(self.duration_ms, 3),
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class RuntimeReport:
    name: str
    version: str
    probes: tuple[ProbeResult, ...]

    @classmethod
    def from_dict(cls, value: Any) -> RuntimeReport:
        if not isinstance(value, dict):
            raise ReportValidationError("runtime report must be an object")
        if value.get("schemaVersion") != "1.0":
            raise ReportValidationError("unsupported runtime report schemaVersion")
        runtime = value.get("runtime")
        if not isinstance(runtime, dict):
            raise ReportValidationError("runtime must be an object")
        name = _required_string(runtime.get("name"), "runtime.name")
        version = _required_string(runtime.get("version"), "runtime.version")
        raw_probes = value.get("probes")
        if not isinstance(raw_probes, list) or not raw_probes:
            raise ReportValidationError("probes must be a non-empty array")
        probes = tuple(ProbeResult.from_dict(item) for item in raw_probes)
        ids = [probe.probe_id for probe in probes]
        if len(ids) != len(set(ids)):
            raise ReportValidationError("probe ids must be unique")
        return cls(name, version, probes)

    @property
    def summary(self) -> dict[str, int]:
        counts = {"pass": 0, "fail": 0, "skip": 0, "total": len(self.probes)}
        for probe in self.probes:
            counts[probe.status] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "summary": self.summary,
            "probes": [probe.to_dict() for probe in self.probes],
        }


@dataclass(frozen=True, slots=True)
class AtlasReport:
    generated_at: str
    reports: tuple[RuntimeReport, ...]

    @classmethod
    def create(
        cls,
        reports: Iterable[RuntimeReport],
        *,
        generated_at: str | None = None,
    ) -> AtlasReport:
        items = tuple(reports)
        if not items:
            raise ReportValidationError("an atlas needs at least one runtime report")
        names = [report.name for report in items]
        if len(names) != len(set(names)):
            raise ReportValidationError("runtime names must be unique")
        timestamp = generated_at or datetime.now(timezone.utc).isoformat()
        return cls(timestamp, items)

    @classmethod
    def from_dict(cls, value: Any) -> AtlasReport:
        if not isinstance(value, dict):
            raise ReportValidationError("atlas report must be an object")
        if value.get("schemaVersion") != "1.0":
            raise ReportValidationError("unsupported atlas schemaVersion")
        generated_at = _required_string(value.get("generatedAt"), "generatedAt")
        raw_reports = value.get("reports")
        if not isinstance(raw_reports, list):
            raise ReportValidationError("reports must be an array")
        reports = []
        for item in raw_reports:
            if not isinstance(item, dict):
                raise ReportValidationError("report must be an object")
            runtime_payload = {
                "schemaVersion": "1.0",
                "runtime": {
                    "name": item.get("name"),
                    "version": item.get("version"),
                },
                "probes": item.get("probes"),
            }
            reports.append(RuntimeReport.from_dict(runtime_payload))
        return cls.create(reports, generated_at=generated_at)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schemaVersion": "1.0",
            "generatedAt": self.generated_at,
            "reports": [report.to_dict() for report in self.reports],
        }


@dataclass(frozen=True, slots=True)
class RuntimeDelta:
    runtime: str
    before_version: str
    after_version: str
    new_passes: tuple[str, ...]
    regressions: tuple[str, ...]
    changed: tuple[tuple[str, str, str], ...]
    added: tuple[str, ...]
    removed: tuple[str, ...]

    @property
    def clean(self) -> bool:
        return not self.regressions and not self.removed


def compare_atlases(
    before: AtlasReport, after: AtlasReport
) -> tuple[RuntimeDelta, ...]:
    before_by_name = {report.name: report for report in before.reports}
    after_by_name = {report.name: report for report in after.reports}
    deltas: list[RuntimeDelta] = []
    for name in sorted(before_by_name.keys() & after_by_name.keys()):
        old = before_by_name[name]
        new = after_by_name[name]
        old_probes = {probe.probe_id: probe for probe in old.probes}
        new_probes = {probe.probe_id: probe for probe in new.probes}
        shared = sorted(old_probes.keys() & new_probes.keys())
        changed = tuple(
            (probe_id, old_probes[probe_id].status, new_probes[probe_id].status)
            for probe_id in shared
            if old_probes[probe_id].status != new_probes[probe_id].status
        )
        new_passes = tuple(
            probe_id
            for probe_id, old_status, new_status in changed
            if old_status != "pass" and new_status == "pass"
        )
        regressions = tuple(
            probe_id
            for probe_id, old_status, new_status in changed
            if old_status == "pass" and new_status != "pass"
        )
        deltas.append(
            RuntimeDelta(
                runtime=name,
                before_version=old.version,
                after_version=new.version,
                new_passes=new_passes,
                regressions=regressions,
                changed=changed,
                added=tuple(sorted(new_probes.keys() - old_probes.keys())),
                removed=tuple(sorted(old_probes.keys() - new_probes.keys())),
            )
        )
    return tuple(deltas)
