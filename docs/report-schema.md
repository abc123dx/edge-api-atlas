# 报告 Schema

Edge API Atlas 使用一个适合 diff 与自动化的小型 JSON 文档。

## 顶层字段

| 字段 | 类型 | 含义 |
|---|---|---|
| `schemaVersion` | string | 当前为 `1.0` |
| `generatedAt` | RFC 3339 string | UTC 创建时间 |
| `reports` | array | 每个成功探测运行时对应一项 |

## 运行时报告

| 字段 | 类型 | 含义 |
|---|---|---|
| `name` | string | 稳定运行器 key：`node`、`deno` 或 `bun` |
| `version` | string | 运行时报告的版本 |
| `summary` | object | `pass`、`fail`、`skip` 与 `total` 计数 |
| `probes` | array | 有序探针结果 |

## 探针结果

| 字段 | 类型 | 含义 |
|---|---|---|
| `id` | string | 稳定的行为标识符 |
| `category` | string | 相关 API 范畴；值保持兼容 |
| `status` | string | `pass`、`fail` 或 `skip` |
| `durationMs` | number | 探针局部耗时 |
| `detail` | string | 简短的中文证据或失败原因 |

未知状态值、重复探针 ID、负耗时、缺失版本与不支持的 schema 版本都会被拒绝。

报告有意排除可执行文件路径、环境变量、主机名、用户名和文件系统位置。
