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
      detail: typeof detail === "string" ? detail : "behavior matched",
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
    throw new SkipProbe(`${name} is not exposed`);
  }
  return globalThis[name];
}

function toHex(bytes) {
  return [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

const probes = [
  ["global.globalThis", "foundation", async () => {
    assert(globalThis.globalThis === globalThis, "globalThis is not self-referential");
    return "self reference is stable";
  }],
  ["url.normalization", "url", async () => {
    const url = new URL("../c?x=1", "https://example.test/a/b/");
    assert(url.href === "https://example.test/a/c?x=1", `unexpected href ${url.href}`);
    return url.href;
  }],
  ["url.search-params", "url", async () => {
    const params = new URLSearchParams("x=1&x=2&space=a+b");
    assert(params.getAll("x").join(",") === "1,2", "duplicate values were lost");
    assert(params.get("space") === "a b", "plus was not decoded as a space");
    return "duplicates and form spaces preserved";
  }],
  ["http.headers", "http", async () => {
    const HeadersCtor = requireGlobal("Headers");
    const headers = new HeadersCtor({ "X-Atlas": " one " });
    headers.append("x-atlas", "two");
    assert(headers.get("X-ATLAS") === "one, two", "header normalization differs");
    return "case-insensitive append matched";
  }],
  ["http.request-clone", "http", async () => {
    const RequestCtor = requireGlobal("Request");
    const request = new RequestCtor("https://example.test/probe", {
      method: "POST",
      body: "atlas",
    });
    const clone = request.clone();
    assert((await clone.text()) === "atlas", "cloned request body changed");
    return "body survived clone";
  }],
  ["http.response-json", "http", async () => {
    const ResponseCtor = requireGlobal("Response");
    const response = new ResponseCtor(JSON.stringify({ ok: true }), {
      headers: { "content-type": "application/json" },
    });
    const body = await response.json();
    assert(body.ok === true, "JSON response did not decode");
    return "JSON body decoded";
  }],
  ["http.fetch-present", "http", async () => {
    assert(typeof requireGlobal("fetch") === "function", "fetch is not callable");
    return "presence only; no network request made";
  }],
  ["encoding.text-roundtrip", "encoding", async () => {
    const Encoder = requireGlobal("TextEncoder");
    const Decoder = requireGlobal("TextDecoder");
    const text = "edge-api-atlas · 边缘";
    assert(new Decoder().decode(new Encoder().encode(text)) === text, "roundtrip changed");
    return "UTF-8 roundtrip matched";
  }],
  ["encoding.base64", "encoding", async () => {
    const btoaFn = requireGlobal("btoa");
    const atobFn = requireGlobal("atob");
    assert(atobFn(btoaFn("atlas")) === "atlas", "base64 roundtrip changed");
    return "ASCII roundtrip matched";
  }],
  ["crypto.random-values", "crypto", async () => {
    const cryptoObject = requireGlobal("crypto");
    const values = new Uint8Array(32);
    cryptoObject.getRandomValues(values);
    assert(values.some((value) => value !== 0), "random buffer remained all zero");
    return "32 bytes populated";
  }],
  ["crypto.sha256", "crypto", async () => {
    const cryptoObject = requireGlobal("crypto");
    assert(cryptoObject.subtle, "crypto.subtle is unavailable");
    const bytes = new TextEncoder().encode("atlas");
    const digest = new Uint8Array(await cryptoObject.subtle.digest("SHA-256", bytes));
    assert(
      toHex(digest) === "7c82602500857aa6ed0cf38c4c3e4ec645bdcaa82c00b9155eb08be100c778a9",
      "SHA-256 digest differs",
    );
    return "known-answer test matched";
  }],
  ["control.abort-signal", "control", async () => {
    const Controller = requireGlobal("AbortController");
    const controller = new Controller();
    controller.abort("atlas-stop");
    assert(controller.signal.aborted, "signal did not become aborted");
    assert(controller.signal.reason === "atlas-stop", "abort reason was lost");
    return "reason propagated";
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
    assert(first.value === "atlas" && !first.done, "first chunk differs");
    assert(second.done, "stream did not close");
    return "enqueue/read/close matched";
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
    assert(result.value === "EDGE", "transform output differs");
    return "write/transform/read matched";
  }],
  ["data.structured-clone", "data", async () => {
    const clone = requireGlobal("structuredClone");
    const source = { nested: { value: 1 }, list: [1, 2] };
    const copied = clone(source);
    copied.nested.value = 9;
    assert(source.nested.value === 1, "clone retained nested identity");
    assert(copied.list.join(",") === "1,2", "array changed");
    return "deep copy semantics matched";
  }],
  ["data.form-data", "data", async () => {
    const FormDataCtor = requireGlobal("FormData");
    const form = new FormDataCtor();
    form.append("tag", "edge");
    form.append("tag", "runtime");
    assert(form.getAll("tag").join(",") === "edge,runtime", "entries differ");
    return "duplicate fields preserved";
  }],
  ["data.blob", "data", async () => {
    const BlobCtor = requireGlobal("Blob");
    const blob = new BlobCtor(["edge", "-", "atlas"], { type: "text/plain" });
    assert(blob.type === "text/plain", "MIME type differs");
    assert((await blob.text()) === "edge-atlas", "blob text differs");
    return `${blob.size} bytes`;
  }],
  ["timing.promise-timer", "timing", async () => {
    const setTimeoutFn = requireGlobal("setTimeout");
    let fired = false;
    await new Promise((resolve) => setTimeoutFn(() => {
      fired = true;
      resolve();
    }, 0));
    assert(fired, "timer callback did not run");
    return "zero-delay timer completed";
  }],
  ["timing.performance", "timing", async () => {
    const performanceObject = requireGlobal("performance");
    const first = performanceObject.now();
    const second = performanceObject.now();
    assert(Number.isFinite(first) && second >= first, "clock is not monotonic");
    return "monotonic finite readings";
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
    assert(new TextDecoder().decode(output) === "edge-api-atlas", "gzip changed data");
    return "gzip compress/decompress matched";
  }],
  ["url.url-pattern", "url", async () => {
    const Pattern = requireGlobal("URLPattern");
    const pattern = new Pattern({ pathname: "/users/:id" });
    const match = pattern.exec("https://example.test/users/42");
    assert(match?.pathname?.groups?.id === "42", "path group did not match");
    return "named path group matched";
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
