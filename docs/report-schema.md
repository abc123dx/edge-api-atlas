# Report schema

Edge API Atlas uses a small JSON document designed for diffs and automation.

## Top level

| Field | Type | Meaning |
| --- | --- | --- |
| `schemaVersion` | string | Currently `1.0` |
| `generatedAt` | RFC 3339 string | UTC creation time |
| `reports` | array | One entry per successfully probed runtime |

## Runtime report

| Field | Type | Meaning |
| --- | --- | --- |
| `name` | string | Stable runner key: `node`, `deno`, or `bun` |
| `version` | string | Runtime-reported version |
| `summary` | object | Pass, fail, skip, and total counts |
| `probes` | array | Ordered probe results |

## Probe result

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | Stable behavior identifier |
| `category` | string | Related API surface |
| `status` | string | `pass`, `fail`, or `skip` |
| `durationMs` | number | Probe-local wall-clock duration |
| `detail` | string | Short evidence or failure reason |

Unknown status values, duplicate probe IDs, negative durations, missing
versions, and unsupported schema versions are rejected.

The report intentionally excludes executable paths, environment variables,
hostnames, usernames, and filesystem locations.
