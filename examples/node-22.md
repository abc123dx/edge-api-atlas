# Edge API Atlas report

Generated: `2026-07-17T14:31:57.939287+00:00`

## node 22.22.1

**20 pass · 0 fail · 1 skip · 21 total**

| Status | Probe | Category | Detail |
| --- | --- | --- | --- |
| PASS | `global.globalThis` | foundation | self reference is stable |
| PASS | `url.normalization` | url | https://example.test/a/c?x=1 |
| PASS | `url.search-params` | url | duplicates and form spaces preserved |
| PASS | `http.headers` | http | case-insensitive append matched |
| PASS | `http.request-clone` | http | body survived clone |
| PASS | `http.response-json` | http | JSON body decoded |
| PASS | `http.fetch-present` | http | presence only; no network request made |
| PASS | `encoding.text-roundtrip` | encoding | UTF-8 roundtrip matched |
| PASS | `encoding.base64` | encoding | ASCII roundtrip matched |
| PASS | `crypto.random-values` | crypto | 32 bytes populated |
| PASS | `crypto.sha256` | crypto | known-answer test matched |
| PASS | `control.abort-signal` | control | reason propagated |
| PASS | `streams.readable` | streams | enqueue/read/close matched |
| PASS | `streams.transform` | streams | write/transform/read matched |
| PASS | `data.structured-clone` | data | deep copy semantics matched |
| PASS | `data.form-data` | data | duplicate fields preserved |
| PASS | `data.blob` | data | 10 bytes |
| PASS | `timing.promise-timer` | timing | zero-delay timer completed |
| PASS | `timing.performance` | timing | monotonic finite readings |
| PASS | `compression.gzip-roundtrip` | compression | gzip compress/decompress matched |
| SKIP | `url.url-pattern` | url | URLPattern is not exposed |

> A portability probe is not a standards certification. Interpret failures in the context of the runtime version.
