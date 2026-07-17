# Edge API Atlas 中文报告

生成时间：`2026-07-17T14:31:57.939287+00:00`

## node 22.22.1

**20 通过 · 0 失败 · 1 跳过 · 共 21 项**

| 状态 | 探针 | 分类 | 说明 |
| --- | --- | --- | --- |
| 通过 `pass` | `global.globalThis` | 基础环境 | 自引用保持稳定 |
| 通过 `pass` | `url.normalization` | URL | https://example.test/a/c?x=1 |
| 通过 `pass` | `url.search-params` | URL | 重复参数与表单空格均正确保留 |
| 通过 `pass` | `http.headers` | HTTP | 不区分大小写的追加行为符合预期 |
| 通过 `pass` | `http.request-clone` | HTTP | 请求正文在克隆后保持不变 |
| 通过 `pass` | `http.response-json` | HTTP | JSON 正文解码成功 |
| 通过 `pass` | `http.fetch-present` | HTTP | 仅检查是否存在；未发出网络请求 |
| 通过 `pass` | `encoding.text-roundtrip` | 编码 | UTF-8 往返转换符合预期 |
| 通过 `pass` | `encoding.base64` | 编码 | ASCII 往返转换符合预期 |
| 通过 `pass` | `crypto.random-values` | 密码学 | 已填充 32 字节 |
| 通过 `pass` | `crypto.sha256` | 密码学 | 已通过固定答案测试 |
| 通过 `pass` | `control.abort-signal` | 控制流 | 取消原因已正确传播 |
| 通过 `pass` | `streams.readable` | 流 | 入队、读取与关闭行为符合预期 |
| 通过 `pass` | `streams.transform` | 流 | 写入、转换与读取行为符合预期 |
| 通过 `pass` | `data.structured-clone` | 数据 | 深拷贝语义符合预期 |
| 通过 `pass` | `data.form-data` | 数据 | 重复字段已正确保留 |
| 通过 `pass` | `data.blob` | 数据 | 10 字节 |
| 通过 `pass` | `timing.promise-timer` | 计时 | 零延迟计时器已完成 |
| 通过 `pass` | `timing.performance` | 计时 | 读数有限且单调递增 |
| 通过 `pass` | `compression.gzip-roundtrip` | 压缩 | gzip 压缩与解压往返符合预期 |
| 跳过 `skip` | `url.url-pattern` | URL | 运行时未暴露 URLPattern |

> 可移植性探针不是标准认证；请结合具体运行时版本理解失败结果。
