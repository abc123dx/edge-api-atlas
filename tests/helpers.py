from edge_api_atlas.models import AtlasReport, ProbeResult, RuntimeReport


def probe(
    probe_id: str = "url.normalization",
    status: str = "pass",
    detail: str = "matched",
) -> ProbeResult:
    return ProbeResult(
        probe_id=probe_id,
        category=probe_id.split(".", 1)[0],
        status=status,  # type: ignore[arg-type]
        duration_ms=1.25,
        detail=detail,
    )


def runtime(
    name: str = "node",
    version: str = "22.0.0",
    probes: tuple[ProbeResult, ...] | None = None,
) -> RuntimeReport:
    return RuntimeReport(
        name=name,
        version=version,
        probes=probes or (probe(),),
    )


def atlas(*reports: RuntimeReport) -> AtlasReport:
    return AtlasReport.create(
        reports or (runtime(),),
        generated_at="2026-07-17T00:00:00+00:00",
    )
