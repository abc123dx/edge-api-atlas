class SkipProbe extends Error {}

const now = () =>
  globalThis.performance && typeof globalThis.performance.now === "function"
    ? globalThis.performance.now()
    : Date.now();

function runtimeIdentity() {
  if (globalThis.Deno?.version?.deno) {
    return { name: "deno", version: globalThis.Deno.version.deno };
  }
  if (globalThis.Bun?.version) {
    return { name: "bun", version: globalThis.Bun.version };
  }
  if (globalThis.process?.versions?.node) {
    return { name: "node", version: globalThis.process.versions.node };
  }
  return { name: "unknown", version: "unknown" };
}

async function runProbe(id, category, operation) {
  const started = now();
  try {
    const detail = await operation();
    return {
      id,
      category,
      status: "pass",
      durationMs: Math.max(0, now() - started),
      detail: typeof detail === "string" ? detail : "行为符合预期",
    };
  } catch (error) {
    return {
      id,
      category,
      status: error instanceof SkipProbe ? "skip" : "fail",
      durationMs: Math.max(0, now() - started),
      detail: error instanceof Error ? error.message : String(error),
    };
  }
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function requireGlobal(name) {
  if (typeof globalThis[name] === "undefined") {
    throw new SkipProbe(`运行时未暴露 ${name}`);
  }
  return globalThis[name];
}

function toHex(bytes) {
  return [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

const probes = [
  ["global.globalThis", "foundation", async () => {
    assert(globalThis.globalThis === globalThis, "globalThis 未正确自引用");
    return "自引用保持稳定";
  }],
  ["url.normalization", "url", async () => {
    const url = new URL("../c?x=1", "https://example.test/a/b/");
    assert(url.href === "https://example.test/a/c?x=1", `href 与预期不符：${url.href}`);
    return url.href;
  }],
  ["url.search-params", "url", async () => {
    const params = new URLSearchParams("x=1&x=2&space=a+b");
    assert(params.getAll("x").join(",") === "1,2", "重复参数值丢失");
    assert(params.get("space") === "a b", "加号未解码为空格");
    return "重复参数与表单空格均正确保留";
  }],
  ["http.headers", "http", async () => {
    const HeadersCtor = requireGlobal("Headers");
    const headers = new HeadersCtor({ "X-Atlas": " one " });
    headers.append("x-atlas", "two");
    assert(headers.get("X-ATLAS") === "one, two", "Header 规范化行为不同");
    return "不区分大小写的追加行为符合预期";
  }],
  ["http.request-clone", "http", async () => {
    const RequestCtor = requireGlobal("Request");
    const request = new RequestCtor("https://example.test/probe", {
      method: "POST",
      body: "atlas",
    });
    const clone = request.clone();
    assert((await clone.text()) === "atlas", "克隆后的请求正文发生变化");
    return "请求正文在克隆后保持不变";
  }],
  ["http.response-json", "http", async () => {
    const ResponseCtor = requireGlobal("Response");
    const response = new ResponseCtor(JSON.stringify({ ok: true }), {
      headers: { "content-type": "application/json" },
    });
    const body = await response.json();
    assert(body.ok === true, "JSON 响应未正确解码");
    return "JSON 正文解码成功";
  }],
  ["http.fetch-present", "http", async () => {
    assert(typeof requireGlobal("fetch") === "function", "fetch 不可调用");
    return "仅检查是否存在；未发出网络请求";
  }],
  ["encoding.text-roundtrip", "encoding", async () => {
    const Encoder = requireGlobal("TextEncoder");
    const Decoder = requireGlobal("TextDecoder");
    const text = "edge-api-atlas · 边缘";
    assert(new Decoder().decode(new Encoder().encode(text)) === text, "往返转换后文本发生变化");
    return "UTF-8 往返转换符合预期";
  }],
  ["encoding.base64", "encoding", async () => {
    const btoaFn = requireGlobal("btoa");
    const atobFn = requireGlobal("atob");
    assert(atobFn(btoaFn("atlas")) === "atlas", "Base64 往返转换后数据发生变化");
    return "ASCII 往返转换符合预期";
  }],
  ["crypto.random-values", "crypto", async () => {
    const cryptoObject = requireGlobal("crypto");
    const values = new Uint8Array(32);
    cryptoObject.getRandomValues(values);
    assert(values.some((value) => value !== 0), "随机缓冲区仍全部为零");
    return "已填充 32 字节";
  }],
  ["crypto.sha256", "crypto", async () => {
    const cryptoObject = requireGlobal("crypto");
    assert(cryptoObject.subtle, "crypto.subtle 不可用");
    const bytes = new TextEncoder().encode("atlas");
    const digest = new Uint8Array(await cryptoObject.subtle.digest("SHA-256", bytes));
    assert(
      toHex(digest) === "7c82602500857aa6ed0cf38c4c3e4ec645bdcaa82c00b9155eb08be100c778a9",
      "SHA-256 摘要与预期不符",
    );
    return "已通过固定答案测试";
  }],
  ["control.abort-signal", "control", async () => {
    const Controller = requireGlobal("AbortController");
    const controller = new Controller();
    controller.abort("atlas-stop");
    assert(controller.signal.aborted, "signal 未进入 aborted 状态");
    assert(controller.signal.reason === "atlas-stop", "取消原因丢失");
    return "取消原因已正确传播";
  }],
  ["streams.readable", "streams", async () => {
    const Readable = requireGlobal("ReadableStream");
    const stream = new Readable({
      start(controller) {
        controller.enqueue("atlas");
        controller.close();
      },
    });
    const reader = stream.getReader();
    const first = await reader.read();
    const second = await reader.read();
    assert(first.value === "atlas" && !first.done, "首个数据块与预期不符");
    assert(second.done, "Stream 未关闭");
    return "入队、读取与关闭行为符合预期";
  }],
  ["streams.transform", "streams", async () => {
    const Transform = requireGlobal("TransformStream");
    const transform = new Transform({
      transform(chunk, controller) {
        controller.enqueue(String(chunk).toUpperCase());
      },
    });
    const writer = transform.writable.getWriter();
    const reader = transform.readable.getReader();
    const readPromise = reader.read();
    await writer.write("edge");
    const result = await readPromise;
    await writer.close();
    assert(result.value === "EDGE", "转换输出与预期不符");
    return "写入、转换与读取行为符合预期";
  }],
  ["data.structured-clone", "data", async () => {
    const clone = requireGlobal("structuredClone");
    const source = { nested: { value: 1 }, list: [1, 2] };
    const copied = clone(source);
    copied.nested.value = 9;
    assert(source.nested.value === 1, "克隆对象仍保留嵌套引用");
    assert(copied.list.join(",") === "1,2", "数组发生变化");
    return "深拷贝语义符合预期";
  }],
  ["data.form-data", "data", async () => {
    const FormDataCtor = requireGlobal("FormData");
    const form = new FormDataCtor();
    form.append("tag", "edge");
    form.append("tag", "runtime");
    assert(form.getAll("tag").join(",") === "edge,runtime", "表单条目与预期不符");
    return "重复字段已正确保留";
  }],
  ["data.blob", "data", async () => {
    const BlobCtor = requireGlobal("Blob");
    const blob = new BlobCtor(["edge", "-", "atlas"], { type: "text/plain" });
    assert(blob.type === "text/plain", "MIME 类型与预期不符");
    assert((await blob.text()) === "edge-atlas", "Blob 文本与预期不符");
    return `${blob.size} 字节`;
  }],
  ["timing.promise-timer", "timing", async () => {
    const setTimeoutFn = requireGlobal("setTimeout");
    let fired = false;
    await new Promise((resolve) => setTimeoutFn(() => {
      fired = true;
      resolve();
    }, 0));
    assert(fired, "计时器回调未执行");
    return "零延迟计时器已完成";
  }],
  ["timing.performance", "timing", async () => {
    const performanceObject = requireGlobal("performance");
    const first = performanceObject.now();
    const second = performanceObject.now();
    assert(Number.isFinite(first) && second >= first, "时钟不是单调递增");
    return "读数有限且单调递增";
  }],
  ["compression.gzip-roundtrip", "compression", async () => {
    const Compression = requireGlobal("CompressionStream");
    const Decompression = requireGlobal("DecompressionStream");
    const input = new TextEncoder().encode("edge-api-atlas");
    const compressed = new Blob([input])
      .stream()
      .pipeThrough(new Compression("gzip"))
      .pipeThrough(new Decompression("gzip"));
    const output = new Uint8Array(await new Response(compressed).arrayBuffer());
    assert(new TextDecoder().decode(output) === "edge-api-atlas", "gzip 改变了原始数据");
    return "gzip 压缩与解压往返符合预期";
  }],
  ["url.url-pattern", "url", async () => {
    const Pattern = requireGlobal("URLPattern");
    const pattern = new Pattern({ pathname: "/users/:id" });
    const match = pattern.exec("https://example.test/users/42");
    assert(match?.pathname?.groups?.id === "42", "路径分组未匹配");
    return "命名路径分组匹配成功";
  }],
];

const results = [];
for (const [id, category, operation] of probes) {
  results.push(await runProbe(id, category, operation));
}

const output = {
  schemaVersion: "1.0",
  runtime: runtimeIdentity(),
  probes: results,
};

globalThis.console.log(JSON.stringify(output));
