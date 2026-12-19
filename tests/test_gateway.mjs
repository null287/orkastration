import fs from "node:fs";
import path from "node:path";
import { EventEmitter } from "node:events";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const bridgePath = path.resolve(__dirname, "..", "adapters", "mcp-gateway", "lazy-bridge.mjs");
const src = fs.readFileSync(bridgePath, "utf8");
const body = src.slice(src.indexOf("const RAW_BASE"), src.indexOf("const server = new McpServer"));

function makeSandbox(fetchImpl, env = {}, spawnImpl = () => { throw new Error("unexpected spawn"); }) {
  return new Function(
    "process", "fetch", "fs", "spawn", "path", "__dirname",
    body + "; return { parseMcpBody, postMcp, ensureGatewayRunning, ensureSession, checkHealth, isSessionExpiredResponse };",
  )(
    { platform: process.platform, env: { MCPJUNGLE_URL: "http://127.0.0.1:8089", ...env } },
    fetchImpl,
    { existsSync: () => true, mkdirSync: () => {} },
    spawnImpl,
    { join: (...a) => a.join("/") },
    "fake",
  );
}

function assert(cond, msg) {
  if (!cond) throw new Error("ASSERT FAILED: " + msg);
}

// 1. Reject non-loopback hosts, unsupported protocols, and embedded credentials
for (const badUrl of [
  "https://example.invalid",
  "file:///etc/passwd",
  "http://localhost@example.invalid",
  "http://user:pass@127.0.0.1:8089",
]) {
  let threw = false;
  try { makeSandbox(async () => new Response(""), { MCPJUNGLE_URL: badUrl }); } catch { threw = true; }
  assert(threw, `must reject unsafe URL: ${badUrl}`);
}
console.log("PASS 1: unsafe URLs & embedded credentials rejected");

// 2. Strict 400/404 filtering: Invalid params, "missing session: title is required",
//    SSE with same-id -32602 followed by id-less expired, 404 same-id -32004 order not found,
//    and mismatched-ID 400 "session expired" MUST NEVER retry tools/call
{
  const cases = [
    { status: 400, body: (id) => JSON.stringify({ jsonrpc: "2.0", id, error: { code: -32602, message: "Invalid params", data: { field: "mcp-session-id" } } }), ct: "application/json" },
    { status: 400, body: (id) => `event: message\ndata: ${JSON.stringify({ jsonrpc: "2.0", id, error: { code: -32602, message: "Invalid params" } })}\n\nevent: message\ndata: ${JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32000, message: "session expired" } })}\n\n`, ct: "text/event-stream" },
    { status: 400, body: () => "missing session: title is required", ct: "text/plain" },
    { status: 400, body: () => "missing session title", ct: "text/plain" },
    { status: 400, body: () => "invalid sessionDuration value", ct: "text/plain" },
    { status: 400, body: () => "workspace not initialized", ct: "text/plain" },
    { status: 404, body: (id) => JSON.stringify({ jsonrpc: "2.0", id, error: { code: -32004, message: "order not found" } }), ct: "application/json" },
    { status: 404, body: () => "404 order not found", ct: "text/plain" },
    { status: 404, body: () => "404: order not found", ct: "text/plain" },
    { status: 400, body: () => JSON.stringify({ jsonrpc: "2.0", id: 99999, error: { code: -32000, message: "session expired" } }), ct: "application/json" },
  ];
  for (const c of cases) {
    let init = 0;
    let called = 0;
    const b = makeSandbox(async (_, o) => {
      const { id, method } = JSON.parse(o.body);
      if (method === "initialize") {
        init++;
        return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: {} }), {
          headers: { "mcp-session-id": "s1" },
        });
      }
      if (!id) return new Response(null, { status: 202 });
      called++;
      return new Response(c.body(id), { status: c.status, headers: { "content-type": c.ct } });
    });
    let threw = false;
    try { await b.postMcp("tools/call", { name: "demo" }); } catch { threw = true; }
    assert(threw && init === 1 && called === 1, `unexpected retry on case ${c.body(2)}: init=${init} called=${called}`);
  }
  console.log("PASS 2: application/param 400/404s, SSE same-id -32602, and mismatched-ID 400 never retry tools/call");
}

// 3. True transport 404/400 session expiry recovers with single re-handshake under 12-way concurrency
{
  let init = 0;
  let sidCounter = 0;
  const b = makeSandbox(async (_, o) => {
    const { id, method } = JSON.parse(o.body);
    if (method === "initialize") {
      init++;
      return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: {} }), {
        headers: { "mcp-session-id": "s" + (++sidCounter) },
      });
    }
    if (!id) return new Response(null, { status: 202 });
    if (o.headers["Mcp-Session-Id"] === "s1") {
      return new Response("session expired", { status: 404 });
    }
    return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: { sid: o.headers["Mcp-Session-Id"] } }));
  });
  const out = await Promise.all(Array.from({ length: 12 }, () => b.postMcp("tools/list", {})));
  assert(init === 2 && out.every((r) => r.sid === "s2"), `12-way recovery failed: init=${init}`);
  console.log("PASS 3: 12-way concurrent session expiry recovers with single re-handshake");
}

// 4. Mismatched response ID must not overwrite sessionId; error:null rejected; CR-only SSE accepted
{
  let seen = [];
  let n = 0;
  const b = makeSandbox(async (_, o) => {
    const { id, method } = JSON.parse(o.body);
    if (method === "initialize") {
      return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: {} }), { headers: { "mcp-session-id": "good-s1" } });
    }
    if (!id) return new Response(null, { status: 202 });
    seen.push(o.headers["Mcp-Session-Id"]);
    n++;
    if (n === 1) {
      return new Response(JSON.stringify({ jsonrpc: "2.0", id: id + 1, result: {} }), { headers: { "mcp-session-id": "bad-s2" } });
    }
    return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: { ok: true } }));
  });
  let threw = false;
  try { await b.postMcp("tools/list", {}); } catch { threw = true; }
  assert(threw, "mismatched response id must throw");
  await b.postMcp("tools/list", {});
  assert(seen[1] === "good-s1", `session poisoned: ${seen[1]}`);

  let badErrThrew = false;
  try { b.parseMcpBody(JSON.stringify({ jsonrpc: "2.0", id: 1, error: null }), "application/json", 1); } catch { badErrThrew = true; }
  assert(badErrThrew, "error:null must throw");

  const sseOk = b.parseMcpBody('event: message\rdata: {"jsonrpc":"2.0","id":1,"result":{"v":7}}\r\r', "text/event-stream", 1);
  assert(sseOk.result.v === 7, "CR-only SSE must parse");
  console.log("PASS 4: mismatched response ID isolation, error:null rejection, CR-only SSE");
}

// 5. Concurrent ensureGatewayRunning shares initial probe (zero duplicate spawns!)
{
  let spawns = 0;
  let healthCalls = 0;
  const b = makeSandbox(
    async (u) => {
      if (u.endsWith("/health")) {
        healthCalls++;
        await new Promise((r) => setTimeout(r, 80));
        if (spawns === 0) throw new Error("ECONNREFUSED");
        return new Response(JSON.stringify({ status: "ok" }), { status: 200 });
      }
      return new Response(JSON.stringify([{ name: "demo", transport: "stdio" }]), { status: 200 });
    },
    { MCPJUNGLE_HEALTH_TIMEOUT_MS: "500", MCPJUNGLE_AUTOSTART_TIMEOUT_MS: "2000" },
    () => {
      spawns++;
      const ch = new EventEmitter();
      ch.unref = () => {};
      return ch;
    },
  );
  const [r1, r2, r3] = await Promise.all([
    b.ensureGatewayRunning(),
    b.ensureGatewayRunning(),
    b.ensureGatewayRunning(),
  ]);
  assert(r1.running && r2.running && r3.running, "all concurrent callers should observe running=true");
  assert(spawns === 1, `concurrent cold start spawned ${spawns} times instead of 1`);
  console.log(`PASS 5: concurrent cold start shared initial probe cleanly (spawns=${spawns}, healthCalls=${healthCalls})`);
}

// 6. Two consecutive timed-out 12-way batches retain alive child handle (ONLY 1 spawn!)
//    and tight 500ms budget stays bounded; sync spawn error still resets cleanly
{
  let slowSpawns = 0;
  const aliveChild = new EventEmitter();
  aliveChild.unref = () => {};
  const bSlow = makeSandbox(
    async (_, opts) => new Promise((_, reject) => {
      opts.signal.addEventListener("abort", () => reject(new Error("aborted")));
    }),
    { MCPJUNGLE_HEALTH_TIMEOUT_MS: "200", MCPJUNGLE_AUTOSTART_TIMEOUT_MS: "500" },
    () => { slowSpawns++; return aliveChild; },
  );
  const t0 = Date.now();
  const batch1 = await Promise.all(Array.from({ length: 12 }, () => bSlow.ensureGatewayRunning()));
  const elapsed = Date.now() - t0;
  assert(batch1.every((h) => !h.running), "slow probe batch 1 must fail");
  assert(elapsed <= 560, `500ms budget overran: ${elapsed}ms`);

  const batch2 = await Promise.all(Array.from({ length: 12 }, () => bSlow.ensureGatewayRunning()));
  assert(batch2.every((h) => !h.running), "slow probe batch 2 must fail");
  assert(slowSpawns === 1, `alive child was respawned across consecutive timeouts: spawns=${slowSpawns}`);

  // Once child exits, next call is allowed to spawn again
  aliveChild.emit("exit", 1, null);
  await bSlow.ensureGatewayRunning();
  assert(slowSpawns === 2, `expected respawn after child exit, got spawns=${slowSpawns}`);

  let syncSpawns = 0;
  const bSync = makeSandbox(
    async () => { throw new Error("ECONNREFUSED"); },
    { MCPJUNGLE_HEALTH_TIMEOUT_MS: "100", MCPJUNGLE_AUTOSTART_TIMEOUT_MS: "400" },
    () => { syncSpawns++; throw new Error("sync EACCES"); },
  );
  await bSync.ensureGatewayRunning();
  await bSync.ensureGatewayRunning();
  assert(syncSpawns === 2, `sync spawn error stuck promise: spawns=${syncSpawns}`);
  console.log(`PASS 6: alive child retained across consecutive 12-way timeouts (spawns=1), 500ms budget (${elapsed}ms), & sync spawn reset`);
}

// 7. checkHealth rejects /api/v0/servers returning JSON null
{
  const b = makeSandbox(async (u) => {
    if (u.endsWith("/health")) return new Response(JSON.stringify({ status: "ok" }), { status: 200 });
    return new Response("null", { status: 200 });
  });
  const h = await b.checkHealth();
  assert(!h.running, "servers=null must be rejected");
  console.log("PASS 7: non-array /api/v0/servers null rejected");
}
