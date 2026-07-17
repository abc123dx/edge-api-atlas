# Edge API Atlas

> A local, behavior-level compatibility atlas for JavaScript edge runtimes.

Edge API Atlas runs the same network-free Web API probes in Node.js, Deno, and
Bun, then turns the evidence into stable JSON, readable Markdown, or a
self-contained HTML dashboard.

It answers a more useful question than “does this global exist?”:
**does the observable behavior needed by portable code actually match?**

```text
21 behavioral probes · 9 API categories · zero network requests
```

## Why this exists

Server-side JavaScript is no longer one runtime. Edge functions, local tooling,
and serverless platforms expose overlapping browser-style APIs, but small
behavioral differences can still break portable code.

The [WinterTC Minimum Common Web Platform API][wintertc] defines a shared
baseline for non-browser JavaScript runtimes. Edge API Atlas is an independent
engineering tool inspired by that work. It is **not** an official conformance
suite or certification.

## What it probes

| Area | Behavior examples |
| --- | --- |
| URL | relative URL normalization, repeated search parameters, `URLPattern` |
| HTTP | header normalization, request cloning, JSON responses, `fetch` presence |
| Encoding | UTF-8 and Base64 round trips |
| Crypto | `getRandomValues`, SHA-256 known-answer test |
| Streams | readable stream lifecycle and transform behavior |
| Data | structured clone, `FormData`, `Blob` |
| Control | abort state and abort reasons |
| Timing | timer completion and monotonic `performance.now()` |
| Compression | gzip compression/decompression round trip |

Optional APIs are reported as `skip`, not silently treated as passes. The
probe never sends a network request.

## Quick start

Requirements: Python 3.11+ and at least one of Node.js, Deno, or Bun.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .

edge-api-atlas runtimes
edge-api-atlas probe --runtime node
```

Create all three report formats:

```bash
edge-api-atlas probe \
  --runtime all \
  --json reports/atlas.json \
  --markdown reports/atlas.md \
  --html reports/atlas.html
```

`--runtime all` probes every supported runtime that is installed and reports
missing runtimes without downloading anything.

## Compare runtime versions

The JSON schema is deliberately stable so two snapshots can be compared:

```bash
edge-api-atlas compare before.json after.json
edge-api-atlas compare before.json after.json --strict
```

Strict comparison exits with status `1` when a previous pass regresses or a
probe disappears. Strict probing does the same when the current run contains
a failed probe.

## Output model

```json
{
  "schemaVersion": "1.0",
  "generatedAt": "2026-07-17T00:00:00+00:00",
  "reports": [
    {
      "name": "node",
      "version": "22.22.1",
      "summary": { "pass": 20, "fail": 0, "skip": 1, "total": 21 },
      "probes": []
    }
  ]
}
```

Each probe includes a stable ID, category, status, duration, and concise
behavioral evidence. See [`docs/report-schema.md`](docs/report-schema.md).

## Architecture

```mermaid
flowchart LR
    CLI["Python CLI"] --> D["Runtime discovery"]
    D --> N["Node"]
    D --> DE["Deno"]
    D --> B["Bun"]
    N --> P["Shared ESM probe"]
    DE --> P
    B --> P
    P --> V["Schema validation"]
    V --> J["JSON"]
    V --> M["Markdown"]
    V --> H["Self-contained HTML"]
```

The Python orchestrator launches each runtime with a minimized environment,
validates its result, and renders reports. The shared ESM probe avoids
runtime-specific test implementations that could hide differences.

## Safety and privacy

- No probe performs a network request.
- The child runtime receives a minimized environment, not the full parent
  environment.
- Reports contain runtime names, versions, probe outcomes, and timings only.
- The suite never reads source files, credentials, browser profiles, or user
  data.

## Development

```bash
./scripts/check.sh
```

The check script compiles the Python package, runs the complete unit suite, and
executes a real Node.js integration probe when Node is available.

## Scope and limitations

- Presence checks are used only where making a real request would violate the
  network-free guarantee.
- Timing values are diagnostic, not a benchmark.
- Cloudflare `workerd` requires a configuration-driven host process and is not
  launched directly in v0.1.0.
- A pass here does not replace a runtime's official standards testing.
- The project tracks the practical WinterTC portability surface; it does not
  claim word-for-word coverage of the standard.

## Project status

`v0.1.0` is an early, reproducible portability snapshot. Probe IDs and the
top-level JSON schema are stable within the `0.1.x` series.

## License

MIT. See [`LICENSE`](LICENSE).

[wintertc]: https://min-common-api.proposal.wintertc.org/
