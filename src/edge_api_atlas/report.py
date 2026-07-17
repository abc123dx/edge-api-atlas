from __future__ import annotations

from collections import defaultdict
from html import escape

from .models import AtlasReport, RuntimeDelta

STATUS_GLYPHS = {"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}


def render_text(atlas: AtlasReport) -> str:
    lines = [
        "Edge API Atlas",
        f"Generated: {atlas.generated_at}",
        "",
    ]
    for report in atlas.reports:
        summary = report.summary
        lines.append(
            f"{report.name} {report.version}  "
            f"{summary['pass']} pass / {summary['fail']} fail / "
            f"{summary['skip']} skip"
        )
        lines.append("-" * 78)
        for probe in report.probes:
            lines.append(
                f"{STATUS_GLYPHS[probe.status]:4}  "
                f"{probe.probe_id:<30} {probe.detail}"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_markdown(atlas: AtlasReport) -> str:
    lines = [
        "# Edge API Atlas report",
        "",
        f"Generated: `{atlas.generated_at}`",
        "",
    ]
    for report in atlas.reports:
        summary = report.summary
        lines.extend(
            [
                f"## {report.name} {report.version}",
                "",
                (
                    f"**{summary['pass']} pass · {summary['fail']} fail · "
                    f"{summary['skip']} skip · {summary['total']} total**"
                ),
                "",
                "| Status | Probe | Category | Detail |",
                "| --- | --- | --- | --- |",
            ]
        )
        for probe in report.probes:
            detail = probe.detail.replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| {probe.status.upper()} | `{probe.probe_id}` | "
                f"{probe.category} | {detail} |"
            )
        lines.append("")
    lines.extend(
        [
            "> A portability probe is not a standards certification. "
            "Interpret failures in the context of the runtime version.",
            "",
        ]
    )
    return "\n".join(lines)


def _runtime_card(name: str, version: str, summary: dict[str, int]) -> str:
    total = summary["total"]
    rate = 0 if total == 0 else round(summary["pass"] / total * 100)
    return f"""
      <article class="runtime-card">
        <div>
          <span class="eyebrow">RUNTIME</span>
          <h2>{escape(name)} <small>{escape(version)}</small></h2>
        </div>
        <div class="score" aria-label="{rate} percent passed">{rate}<sup>%</sup></div>
        <div class="counts">
          <span class="pass">{summary['pass']} pass</span>
          <span class="fail">{summary['fail']} fail</span>
          <span class="skip">{summary['skip']} skip</span>
        </div>
      </article>
    """


def render_html(atlas: AtlasReport) -> str:
    cards = "".join(
        _runtime_card(report.name, report.version, report.summary)
        for report in atlas.reports
    )
    sections: list[str] = []
    for report in atlas.reports:
        categories: dict[str, list[str]] = defaultdict(list)
        for probe in report.probes:
            categories[probe.category].append(
                f"""
                <tr>
                  <td><span class="badge {escape(probe.status)}">{probe.status}</span></td>
                  <td><code>{escape(probe.probe_id)}</code></td>
                  <td>{escape(probe.detail)}</td>
                  <td class="duration">{probe.duration_ms:.2f} ms</td>
                </tr>
                """
            )
        category_tables = []
        for category, rows in sorted(categories.items()):
            category_tables.append(
                f"""
                <section class="probe-group">
                  <h3>{escape(category)}</h3>
                  <div class="table-wrap">
                    <table>
                      <thead><tr><th>Status</th><th>Probe</th><th>Evidence</th><th>Time</th></tr></thead>
                      <tbody>{''.join(rows)}</tbody>
                    </table>
                  </div>
                </section>
                """
            )
        sections.append(
            f"""
            <section class="runtime-section">
              <div class="section-title">
                <span>{escape(report.name)}</span>
                <small>{escape(report.version)}</small>
              </div>
              {''.join(category_tables)}
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Edge API Atlas report</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #07101d;
      --panel: #0d1929;
      --panel-2: #111f32;
      --line: #20314a;
      --text: #eef6ff;
      --muted: #8ea3bd;
      --cyan: #54d8d0;
      --blue: #62a8ff;
      --violet: #a08cff;
      --green: #55d58b;
      --red: #ff7485;
      --amber: #f2bf61;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background:
        radial-gradient(circle at 15% 0%, rgba(84,216,208,.12), transparent 30rem),
        radial-gradient(circle at 88% 8%, rgba(160,140,255,.11), transparent 28rem),
        var(--bg);
      color: var(--text);
      font: 15px/1.55 Inter, ui-sans-serif, system-ui, -apple-system, sans-serif;
    }}
    main {{ width: min(1180px, calc(100% - 32px)); margin: 0 auto; padding: 64px 0 80px; }}
    header {{ display: grid; gap: 14px; margin-bottom: 34px; }}
    .eyebrow {{ color: var(--cyan); font-size: 11px; font-weight: 800; letter-spacing: .18em; }}
    h1 {{ margin: 0; font-size: clamp(36px, 7vw, 72px); line-height: .98; letter-spacing: -.045em; }}
    header p {{ margin: 0; max-width: 720px; color: var(--muted); font-size: 17px; }}
    .generated {{ font-family: ui-monospace, monospace; color: #7188a5; font-size: 12px; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(260px,1fr)); gap: 14px; }}
    .runtime-card {{
      display: grid; grid-template-columns: 1fr auto; gap: 18px;
      padding: 22px; background: linear-gradient(145deg,rgba(17,31,50,.96),rgba(10,23,38,.96));
      border: 1px solid var(--line); border-radius: 18px; box-shadow: 0 18px 50px rgba(0,0,0,.2);
    }}
    .runtime-card h2 {{ margin: 4px 0 0; text-transform: capitalize; }}
    .runtime-card h2 small {{ display: block; color: var(--muted); font: 12px ui-monospace,monospace; }}
    .score {{ color: var(--cyan); font-size: 42px; font-weight: 750; line-height: 1; }}
    .score sup {{ font-size: 14px; }}
    .counts {{ grid-column: 1/-1; display: flex; gap: 8px; flex-wrap: wrap; }}
    .counts span, .badge {{
      padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 750; text-transform: uppercase;
    }}
    .pass {{ color: var(--green); background: rgba(85,213,139,.1); }}
    .fail {{ color: var(--red); background: rgba(255,116,133,.1); }}
    .skip {{ color: var(--amber); background: rgba(242,191,97,.1); }}
    .runtime-section {{ margin-top: 46px; }}
    .section-title {{ display: flex; align-items: baseline; gap: 10px; margin-bottom: 18px; font-size: 28px; font-weight: 740; text-transform: capitalize; }}
    .section-title small {{ color: var(--muted); font: 12px ui-monospace,monospace; }}
    .probe-group {{ margin: 20px 0; }}
    .probe-group h3 {{ color: var(--blue); font-size: 12px; letter-spacing: .12em; text-transform: uppercase; }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--line); border-radius: 14px; background: rgba(13,25,41,.86); }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 13px 15px; text-align: left; border-bottom: 1px solid rgba(32,49,74,.7); }}
    th {{ color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .08em; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    code {{ color: #d6e7ff; font: 12px ui-monospace,SFMono-Regular,monospace; }}
    .duration {{ white-space: nowrap; color: var(--muted); font: 12px ui-monospace,monospace; }}
    footer {{ margin-top: 48px; padding-top: 22px; border-top: 1px solid var(--line); color: var(--muted); }}
    @media (max-width: 620px) {{ main {{ padding-top: 38px; }} th:nth-child(4),td:nth-child(4) {{ display:none; }} }}
  </style>
</head>
<body>
  <main>
    <header>
      <span class="eyebrow">PORTABILITY / BEHAVIOR / EVIDENCE</span>
      <h1>Edge API Atlas</h1>
      <p>Behavior-level probes for the common Web APIs that portable JavaScript expects across edge runtimes.</p>
      <span class="generated">Generated {escape(atlas.generated_at)}</span>
    </header>
    <section class="cards">{cards}</section>
    {''.join(sections)}
    <footer>
      This report is a reproducible portability snapshot, not an official standards certification.
      No network request is made by the probe suite.
    </footer>
  </main>
</body>
</html>
"""


def render_deltas(deltas: tuple[RuntimeDelta, ...]) -> str:
    if not deltas:
        return "No runtime exists in both reports.\n"
    lines = ["Edge API Atlas comparison", ""]
    for delta in deltas:
        verdict = "clean" if delta.clean else "attention"
        lines.append(
            f"{delta.runtime}: {delta.before_version} -> {delta.after_version} [{verdict}]"
        )
        if delta.new_passes:
            lines.append(f"  new passes: {', '.join(delta.new_passes)}")
        if delta.regressions:
            lines.append(f"  regressions: {', '.join(delta.regressions)}")
        if delta.added:
            lines.append(f"  added probes: {', '.join(delta.added)}")
        if delta.removed:
            lines.append(f"  removed probes: {', '.join(delta.removed)}")
        if not delta.changed and not delta.added and not delta.removed:
            lines.append("  no status or probe-set changes")
    return "\n".join(lines) + "\n"
