<div align="center">

# Edge API Atlas

**JavaScript 边缘运行时的本地、行为级兼容性图谱。**

![简体中文](https://img.shields.io/badge/界面-简体中文-EF4444?style=flat-square)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square)
![WinterTC](https://img.shields.io/badge/WinterTC-Web_API-54D8D0?style=flat-square)
![无网络请求](https://img.shields.io/badge/网络请求-0-19C37D?style=flat-square)
![MIT License](https://img.shields.io/badge/license-MIT-2F80ED?style=flat-square)

</div>

Edge API Atlas 在 Node.js、Deno 与 Bun 中执行同一套无网络 Web API 探针，并将证据
输出为稳定 JSON、易读 Markdown 或自包含 HTML 看板。

它回答的不是“这个全局对象是否存在”，而是更实用的问题：
**可移植代码依赖的可观察行为是否真的一致？**

```text
21 个行为探针 · 9 类 API · 0 次网络请求
```

> 当前版本：`v0.1.1`。界面和文档以简体中文为主；命令名、探针 ID、分类值、
> `pass/fail/skip` 状态值与 JSON schema/key 保持兼容。

## 为什么需要它

服务端 JavaScript 已经不再只有一种运行时。边缘函数、本地工具与 Serverless 平台
都提供重叠的浏览器风格 API，但细微的行为差异仍可能破坏可移植代码。

[WinterTC Minimum Common Web Platform API][wintertc] 为非浏览器 JavaScript 运行时
定义了共享基线。Edge API Atlas 受此工作启发，是一个独立工程工具，**不是**官方
一致性套件或认证。

## 探测范围

| 分类 | 行为示例 |
|---|---|
| URL | 相对 URL 规范化、重复查询参数、`URLPattern` |
| HTTP | Header 规范化、请求克隆、JSON 响应、`fetch` 存在性 |
| 编码 | UTF-8 与 Base64 往返 |
| 密码学 | `getRandomValues`、SHA-256 固定答案测试 |
| 流 | Readable Stream 生命周期与 Transform 行为 |
| 数据 | structured clone、`FormData`、`Blob` |
| 控制流 | Abort 状态与原因 |
| 计时 | 计时器完成、`performance.now()` 单调性 |
| 压缩 | gzip 压缩/解压往返 |

可选 API 缺失时记为 `skip`，不会被误报为通过。探针不会发出网络请求。

## 快速开始

需要 Python 3.11+，以及 Node.js、Deno 或 Bun 中的至少一个：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .

edge-api-atlas runtimes
edge-api-atlas probe --runtime node
```

生成全部三种文件报告：

```bash
edge-api-atlas probe \
  --runtime all \
  --json reports/atlas.json \
  --markdown reports/atlas.md \
  --html reports/atlas.html
```

`--runtime all` 会探测所有已安装的受支持运行时，不下载缺失运行时。

## 比较运行时版本

JSON schema 保持稳定，因此可以比较两个快照：

```bash
edge-api-atlas compare before.json after.json
edge-api-atlas compare before.json after.json --strict
```

严格比较会在已有通过项退化或探针消失时以状态码 `1` 退出。严格探测会在当前运行
包含失败项时同样返回 `1`。

## 输出模型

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

每个探针都包含稳定 ID、分类、状态、耗时与简短的中文行为证据。
详见 [`docs/report-schema.md`](docs/report-schema.md)。

## 架构

```mermaid
flowchart LR
    CLI["Python CLI"] --> D["运行时发现"]
    D --> N["Node.js"]
    D --> DE["Deno"]
    D --> B["Bun"]
    N --> P["共享 ESM 探针"]
    DE --> P
    B --> P
    P --> V["Schema 校验"]
    V --> J["JSON"]
    V --> M["中文 Markdown"]
    V --> H["自包含中文 HTML"]
```

Python 编排器使用最小化环境启动每个运行时，校验返回结果并渲染报告。共享 ESM
探针避免运行时专用测试实现掩盖真实平台差异。

## 安全与隐私

- 探针不会发出网络请求。
- 子运行时只接收最小化环境，不继承完整父进程环境。
- 报告只包含运行时名称、版本、探针结果与耗时。
- 套件不读取源文件、凭据、浏览器配置或用户数据。

## 开发

```bash
./scripts/check.sh
```

检查脚本会编译 Python 包、运行完整单元测试，并在 Node.js 可用时执行真实集成探针。

## 范围与限制

- 只有在真实调用会破坏无网络保证时才使用存在性检查。
- 耗时仅用于诊断，不代表基准测试。
- Cloudflare `workerd` 需要配置驱动的宿主进程，`v0.1.1` 不直接启动它。
- 本项目的通过结果不能替代运行时官方标准测试。
- 项目跟踪实用的 WinterTC 可移植性表面，不声称逐字覆盖标准。

## 项目状态

`v0.1.1` 是早期但可复现的中文可移植性快照。探针 ID 和顶层 JSON schema 在
`0.1.x` 系列中保持稳定。

## 许可证

MIT，详见 [`LICENSE`](LICENSE)。

[wintertc]: https://min-common-api.proposal.wintertc.org/
