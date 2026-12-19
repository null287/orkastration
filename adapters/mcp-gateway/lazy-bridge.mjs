import { McpServer } from "@modelcontextprotocol/server";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { z } from "zod";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const RAW_BASE = (process.env.MCPJUNGLE_URL || "http://127.0.0.1:8089").replace(/\/+$/, "");
const LOOPBACK_HOSTS = new Set(["127.0.0.1", "localhost", "::1", "[::1]"]);
const parsed = new URL(RAW_BASE);
if (!["http:", "https:"].includes(parsed.protocol)) {
  throw new Error(`Refusing unsupported MCPJUNGLE_URL protocol: ${parsed.protocol}`);
}
if (parsed.username || parsed.password) {
  throw new Error("Refusing MCPJUNGLE_URL containing embedded credentials");
}
if (!LOOPBACK_HOSTS.has(parsed.hostname)) {
  throw new Error(`Refusing non-loopback MCPJUNGLE_URL host: ${parsed.hostname}`);
}
const SAFE_BASE = `${parsed.protocol}//${parsed.host}${parsed.pathname.replace(/\/+$/, "")}`;

const MCP_ENDPOINT = `${SAFE_BASE}/mcp`;
const HEALTH_ENDPOINT = `${SAFE_BASE}/health`;
const SERVERS_ENDPOINT = `${SAFE_BASE}/api/v0/servers`;
const START_HINT =
  process.platform === "win32"
    ? "powershell -ExecutionPolicy Bypass -File ./start-gateway.ps1 -Background"
    : "./start-gateway.sh --background";
const AUTOSTART_ENABLED = process.env.MCPJUNGLE_AUTOSTART !== "0";
const REQUEST_TIMEOUT_MS = Math.max(
  1000,
  Number.parseInt(process.env.MCPJUNGLE_REQUEST_TIMEOUT_MS || "30000", 10) || 30000,
);
const HEALTH_TIMEOUT_MS = Math.max(
  100,
  Number.parseInt(process.env.MCPJUNGLE_HEALTH_TIMEOUT_MS || "2000", 10) || 2000,
);
const AUTOSTART_TIMEOUT_MS = Math.max(
  200,
  Number.parseInt(process.env.MCPJUNGLE_AUTOSTART_TIMEOUT_MS || "6000", 10) || 6000,
);
const DEFAULT_BIN = process.platform === "win32" ? path.join("bin", "mcpjungle.exe") : path.join("bin", "mcpjungle");
const GATEWAY_EXE = process.env.MCPJUNGLE_BIN || path.join(__dirname, DEFAULT_BIN);
const GATEWAY_DATA_DIR = process.env.MCPJUNGLE_DATA_DIR || path.join(__dirname, "data");
const GATEWAY_DB = path.join(GATEWAY_DATA_DIR, "mcpjungle.db");
const GATEWAY_PORT = parsed.port || (parsed.protocol === "https:" ? "443" : "80");

let sessionId = null;
let sessionReady = false;
let sessionEpoch = 0;
let initPromise = null;
let gatewayReadyPromise = null;
let activeChild = null;
let activeChildError = null;
let activeChildExit = null;
let rpcSeq = 1;

function assertLoopbackResponse(res) {
  if (res.url) {
    const finalUrl = new URL(res.url);
    if (!LOOPBACK_HOSTS.has(finalUrl.hostname)) {
      throw new Error(`Refusing non-loopback response origin: ${finalUrl.hostname}`);
    }
  }
}

async function fetchTextWithTimeout(url, options = {}, timeoutMs = REQUEST_TIMEOUT_MS) {
  const effectiveTimeout = Math.max(1, Math.floor(timeoutMs));
  const controller = new AbortController();
  let timedOut = false;
  let timer = null;
  const timeoutPromise = new Promise((_, reject) => {
    timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
      reject(new Error(`MCPJungle request timed out after ${effectiveTimeout}ms`));
    }, effectiveTimeout);
  });
  try {
    return await Promise.race([
      (async () => {
        const res = await fetch(url, { ...options, redirect: "error", signal: controller.signal });
        assertLoopbackResponse(res);
        const text = await res.text();
        return { res, text };
      })(),
      timeoutPromise,
    ]);
  } catch (err) {
    if (timedOut) {
      throw new Error(`MCPJungle request timed out after ${effectiveTimeout}ms`);
    }
    throw err;
  } finally {
    if (timer) clearTimeout(timer);
  }
}

function isPlainObject(val) {
  return Boolean(val) && typeof val === "object" && !Array.isArray(val);
}

function validateJsonRpcResponse(msg, expectedId) {
  if (!isPlainObject(msg)) {
    throw new Error("MCPJungle returned non-object JSON-RPC payload");
  }
  if (expectedId !== null) {
    if (msg.id !== expectedId) {
      throw new Error(`MCPJungle JSON-RPC id mismatch: expected ${expectedId}, got ${String(msg.id)}`);
    }
    const hasResult = Object.prototype.hasOwnProperty.call(msg, "result") && msg.result !== undefined;
    const hasErrorKey = Object.prototype.hasOwnProperty.call(msg, "error") && msg.error !== undefined;
    if (hasErrorKey) {
      if (hasResult) {
        throw new Error(`MCPJungle JSON-RPC response for id ${expectedId} contains both result and error`);
      }
      if (
        !isPlainObject(msg.error) ||
        typeof msg.error.code !== "number" ||
        typeof msg.error.message !== "string"
      ) {
        throw new Error(`MCPJungle JSON-RPC response for id ${expectedId} has invalid error object`);
      }
    } else if (!hasResult) {
      throw new Error(`MCPJungle JSON-RPC response for id ${expectedId} missing result/error`);
    }
  }
  return msg;
}

function extractSseMessages(normalized) {
  const blocks = normalized.split(/\n{2,}/);
  const messages = [];
  for (const block of blocks) {
    const dataLines = [];
    for (const line of block.split("\n")) {
      if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).replace(/^ /, ""));
      }
    }
    if (!dataLines.length) continue;
    const payload = dataLines.join("\n").trim();
    if (!payload || payload === "[DONE]") continue;
    try {
      const parsedMsg = JSON.parse(payload);
      if (isPlainObject(parsedMsg)) {
        messages.push(parsedMsg);
      }
    } catch {
      // Ignore non-JSON SSE control frames
    }
  }
  return messages;
}

function parseMcpBody(text, contentType = "", expectedId = null) {
  const trimmed = (text || "").trim();
  if (!trimmed) {
    if (expectedId !== null) {
      throw new Error(`MCPJungle returned empty response body for JSON-RPC id ${expectedId}`);
    }
    return {};
  }
  const normalized = trimmed.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const looksLikeSse =
    contentType.toLowerCase().includes("text/event-stream") ||
    /^(?:event|data|id|retry):|^:/m.test(normalized);

  if (looksLikeSse) {
    const messages = extractSseMessages(normalized);
    if (expectedId !== null) {
      const matched = messages.find((m) => m.id === expectedId);
      if (!matched) {
        throw new Error(`MCPJungle SSE body missing matching JSON-RPC id ${expectedId}`);
      }
      return validateJsonRpcResponse(matched, expectedId);
    }
    if (messages.length > 0) {
      return messages[messages.length - 1];
    }
    throw new Error("MCPJungle SSE body contained no JSON-RPC message");
  }

  const data = JSON.parse(trimmed);
  return validateJsonRpcResponse(data, expectedId);
}

const TRANSPORT_SESSION_ERROR_RE =
  /^(?:(?:bad request|error)\s*:\s*)?(?:(?:invalid|unknown|expired|missing)\s+(?:mcp[-_\s]?)?session(?:\s+id)?|session\s+(?:not\s+found|expired|invalid|terminated|required)|(?:missing|invalid|unknown|expired)\s+mcp-session-id(?:\s+header)?|server\s+not\s+initialized)(?:\s*[.!])?\s*$/i;

function tryParseErrorEnvelope(text, contentType = "", expectedId = null) {
  const trimmed = (text || "").trim();
  if (!trimmed) return null;
  const normalized = trimmed.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const looksLikeSse =
    contentType.toLowerCase().includes("text/event-stream") ||
    /^(?:event|data|id|retry):|^:/m.test(normalized);
  if (looksLikeSse) {
    const msgs = extractSseMessages(normalized);
    if (!msgs.length) return null;
    if (expectedId !== null) {
      const matched = msgs.find((m) => m.id === expectedId);
      if (matched) return matched;
      const mismatched = msgs.find(
        (m) => Object.prototype.hasOwnProperty.call(m, "id") && m.id !== null && m.id !== undefined && m.id !== expectedId,
      );
      if (mismatched) return mismatched;
    }
    return msgs[msgs.length - 1];
  }
  try {
    const parsedObj = JSON.parse(trimmed);
    return isPlainObject(parsedObj) ? parsedObj : null;
  } catch {
    return null;
  }
}

function isSessionExpiredResponse(status, text, contentType, usedSid, expectedId) {
  if (status !== 400 && status !== 404) return false;

  const envelope = tryParseErrorEnvelope(text, contentType, expectedId);
  if (envelope) {
    const hasId =
      Object.prototype.hasOwnProperty.call(envelope, "id") &&
      envelope.id !== null &&
      envelope.id !== undefined;
    if (expectedId !== null && hasId && envelope.id !== expectedId) {
      // Mismatched JSON-RPC response id must never trigger a retry.
      return false;
    }
    if (isPlainObject(envelope.error)) {
      // Application / parameter errors (-32601 Method not found, -32602 Invalid params)
      // or non-session JSON-RPC errors (e.g. -32004 order not found) must never retry.
      if (envelope.error.code === -32602 || envelope.error.code === -32601) {
        return false;
      }
      if (typeof envelope.error.message === "string") {
        return TRANSPORT_SESSION_ERROR_RE.test(envelope.error.message.trim());
      }
      return false;
    }
    if (typeof envelope.error === "string") {
      return TRANSPORT_SESSION_ERROR_RE.test(envelope.error.trim());
    }
    if (typeof envelope.message === "string") {
      return TRANSPORT_SESSION_ERROR_RE.test(envelope.message.trim());
    }
    return false;
  }

  const trimmed = (text || "").trim();
  if (!trimmed) {
    return status === 404 && usedSid !== null;
  }
  if (TRANSPORT_SESSION_ERROR_RE.test(trimmed)) {
    return true;
  }
  return status === 404 && usedSid !== null && /^(?:404(?:\s+page)?\s+not\s+found|page\s+not\s+found|not\s+found)\.?$/i.test(trimmed);
}

async function rawMcpFetch(payload, sid, timeoutMs = REQUEST_TIMEOUT_MS) {
  const headers = {
    "Content-Type": "application/json",
    Accept: "application/json, text/event-stream",
  };
  if (sid) headers["Mcp-Session-Id"] = sid;

  return fetchTextWithTimeout(
    MCP_ENDPOINT,
    {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    },
    timeoutMs,
  );
}

async function ensureSession(expiredEpoch = null) {
  if (sessionReady && (expiredEpoch === null || sessionEpoch !== expiredEpoch)) {
    return;
  }
  if (!initPromise) {
    const p = (async () => {
      sessionId = null;
      sessionReady = false;
      try {
        const initId = rpcSeq++;
        const { res: initRes, text: initText } = await rawMcpFetch(
          {
            jsonrpc: "2.0",
            id: initId,
            method: "initialize",
            params: {
              protocolVersion: "2025-03-26",
              capabilities: {},
              clientInfo: { name: "orkastration-mcp-gateway", version: "1.0.0" },
            },
          },
          null,
        );
        if (!initRes.ok) {
          throw new Error(`MCPJungle initialize HTTP ${initRes.status}`);
        }
        const initData = parseMcpBody(initText, initRes.headers.get("content-type") || "", initId);
        if (initData.error) {
          throw new Error(`MCPJungle initialize RPC ${initData.error.code}: ${initData.error.message}`);
        }
        const candidateSid = initRes.headers.get("mcp-session-id") || null;

        const { res: notifRes } = await rawMcpFetch(
          { jsonrpc: "2.0", method: "notifications/initialized", params: {} },
          candidateSid,
        );
        if (!notifRes.ok && notifRes.status !== 202 && notifRes.status !== 204) {
          throw new Error(`MCPJungle notify notifications/initialized HTTP ${notifRes.status}`);
        }

        sessionId = candidateSid;
        sessionReady = true;
        sessionEpoch += 1;
      } catch (err) {
        sessionId = null;
        sessionReady = false;
        throw err;
      }
    })();
    initPromise = p;
    try {
      return await p;
    } finally {
      if (initPromise === p) initPromise = null;
    }
  }
  return initPromise;
}

async function postMcp(method, params = {}, allowRetry = true) {
  await ensureSession();
  const usedSid = sessionId;
  const usedEpoch = sessionEpoch;
  const reqId = rpcSeq++;
  const { res, text } = await rawMcpFetch(
    { jsonrpc: "2.0", id: reqId, method, params },
    usedSid,
  );
  const contentType = res.headers.get("content-type") || "";
  if (!res.ok) {
    if (allowRetry && isSessionExpiredResponse(res.status, text, contentType, usedSid, reqId)) {
      await ensureSession(usedEpoch);
      if (sessionEpoch > usedEpoch && (usedSid !== null || sessionId !== null)) {
        return postMcp(method, params, false);
      }
    }
    throw new Error(`MCPJungle HTTP ${res.status}`);
  }

  const data = parseMcpBody(text, contentType, reqId);
  if (data.error) {
    throw new Error(`MCPJungle RPC ${data.error.code}: ${data.error.message}`);
  }

  const newSid = res.headers.get("mcp-session-id");
  if (newSid && sessionReady && sessionEpoch === usedEpoch && sessionId === usedSid) {
    sessionId = newSid;
  }

  return data.result;
}

async function checkHealth(timeoutMs = HEALTH_TIMEOUT_MS) {
  const deadline = Date.now() + Math.max(1, timeoutMs);
  try {
    const { res, text } = await fetchTextWithTimeout(
      HEALTH_ENDPOINT,
      { method: "GET" },
      Math.max(1, deadline - Date.now()),
    );
    if (!res.ok) return { running: false, status: res.status };
    let healthJson;
    try {
      healthJson = JSON.parse((text || "").trim());
    } catch {
      return { running: false, status: res.status, error: "Unexpected non-JSON /health response" };
    }
    if (!isPlainObject(healthJson) || healthJson.status !== "ok") {
      return { running: false, status: res.status, error: "Unexpected /health payload" };
    }

    const remaining = deadline - Date.now();
    if (remaining <= 0) {
      return { running: false, error: "MCPJungle identity check timed out" };
    }
    const { res: srvRes, text: srvText } = await fetchTextWithTimeout(
      SERVERS_ENDPOINT,
      { method: "GET" },
      remaining,
    );
    if (!srvRes.ok) {
      return {
        running: false,
        status: srvRes.status,
        error: "Target on port is not MCPJungle (/api/v0/servers rejected)",
      };
    }
    let serversJson;
    try {
      serversJson = JSON.parse((srvText || "").trim());
    } catch {
      return { running: false, status: srvRes.status, error: "Unexpected non-JSON /api/v0/servers response" };
    }
    const validServersShape =
      Array.isArray(serversJson) &&
      serversJson.every(
        (item) => isPlainObject(item) && typeof item.name === "string" && typeof item.transport === "string",
      );
    if (!validServersShape) {
      return { running: false, status: srvRes.status, error: "Unexpected /api/v0/servers shape" };
    }
    return { running: true, status: res.status, body: (text || "").trim() };
  } catch (err) {
    return { running: false, error: err instanceof Error ? err.message : String(err) };
  }
}

async function ensureGatewayRunning() {
  if (gatewayReadyPromise) return gatewayReadyPromise;
  const p = (async () => {
    const totalDeadline = Date.now() + AUTOSTART_TIMEOUT_MS;
    const initialBudget = Math.min(HEALTH_TIMEOUT_MS, Math.max(1, totalDeadline - Date.now()));
    const initial = await checkHealth(initialBudget);
    if (initial.running) return initial;
    if (!AUTOSTART_ENABLED || parsed.protocol !== "http:" || !fs.existsSync(GATEWAY_EXE)) {
      return initial;
    }
    if (Date.now() >= totalDeadline) {
      return initial;
    }
    try {
      if (!activeChild) {
        fs.mkdirSync(GATEWAY_DATA_DIR, { recursive: true });
        const cleanHost = parsed.hostname.replace(/^\[|\]$/g, "");
        const bindHost = cleanHost === "localhost" ? "127.0.0.1" : cleanHost;
        activeChildError = null;
        activeChildExit = null;
        const child = spawn(
          GATEWAY_EXE,
          ["start", "--host", bindHost, "--port", String(GATEWAY_PORT), "--sqlite-db-path", GATEWAY_DB],
          {
            detached: true,
            stdio: "ignore",
            windowsHide: true,
          },
        );
        activeChild = child;
        child.on("error", (err) => {
          activeChildError = err;
          if (activeChild === child) activeChild = null;
        });
        child.on("exit", (code, signal) => {
          activeChildExit = { code, signal };
          if (activeChild === child) activeChild = null;
        });
        child.unref();
      }

      let lastProbe = { running: false, error: "MCPJungle autostart timed out" };
      while (Date.now() < totalDeadline) {
        if (activeChildError) {
          const msg = activeChildError.message;
          activeChildError = null;
          return { running: false, error: `MCPJungle spawn failed: ${msg}` };
        }
        const remainingBeforeSleep = totalDeadline - Date.now();
        if (remainingBeforeSleep <= 0) break;
        const sleepMs = Math.min(200, remainingBeforeSleep);
        await new Promise((r) => setTimeout(r, sleepMs));
        if (activeChildError) {
          const msg = activeChildError.message;
          activeChildError = null;
          return { running: false, error: `MCPJungle spawn failed: ${msg}` };
        }
        const remaining = totalDeadline - Date.now();
        if (remaining <= 0) break;
        const probe = await checkHealth(Math.min(1000, remaining));
        if (probe.running) return probe;
        lastProbe = probe;
        if (activeChildExit !== null) {
          const info = activeChildExit;
          activeChildExit = null;
          return {
            running: false,
            error: `MCPJungle exited early (code=${String(info.code)}, signal=${String(info.signal)})`,
          };
        }
      }
      return lastProbe;
    } catch (err) {
      activeChild = null;
      return { running: false, error: err instanceof Error ? err.message : String(err) };
    }
  })();
  gatewayReadyPromise = p;
  try {
    return await p;
  } finally {
    if (gatewayReadyPromise === p) gatewayReadyPromise = null;
  }
}

const server = new McpServer({
  name: "mcpjungle-lazy",
  version: "1.0.0",
});

server.registerTool(
  "gateway_status",
  {
    title: "Check MCPJungle gateway status",
    description: "Check loopback MCPJungle gateway status, total registered tools, and server prefix counts.",
    inputSchema: z.object({}),
  },
  async () => {
    const health = await ensureGatewayRunning();
    if (!health.running) {
      return {
        content: [
          {
            type: "text",
            text: `MCPJungle gateway is not running at ${SAFE_BASE}.\nStart command: ${START_HINT}`,
          },
        ],
      };
    }
    await ensureSession();
    const list = await postMcp("tools/list", {});
    const tools = Array.isArray(list?.tools) ? list.tools : [];
    const byPrefix = {};
    for (const t of tools) {
      const prefix = String(t.name || "").includes("__")
        ? String(t.name).split("__")[0]
        : "(root)";
      byPrefix[prefix] = (byPrefix[prefix] || 0) + 1;
    }
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(
            {
              gateway: SAFE_BASE,
              running: true,
              totalTools: tools.length,
              servers: byPrefix,
            },
            null,
            2,
          ),
        },
      ],
    };
  },
);

server.registerTool(
  "gateway_search_tools",
  {
    title: "Search gateway tools on demand",
    description:
      "Search registered MCPJungle tools by keyword or server prefix and return compact schemas without preloading all tools.",
    inputSchema: z.object({
      query: z.string().optional().describe("Keyword matching tool name or description"),
      server: z.string().optional().describe("Optional server prefix filter"),
      limit: z.number().int().min(1).max(30).optional().describe("Maximum returned items (default 10)"),
    }),
  },
  async ({ query, server: serverPrefix, limit }) => {
    const health = await ensureGatewayRunning();
    if (!health.running) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: `MCPJungle gateway is not running at ${SAFE_BASE}. Start it with: ${START_HINT}`,
          },
        ],
      };
    }
    await ensureSession();
    const list = await postMcp("tools/list", {});
    const allTools = Array.isArray(list?.tools) ? list.tools : [];
    const q = (query || "").trim().toLowerCase();
    const pfx = (serverPrefix || "").trim().toLowerCase();
    const maxItems = limit ?? 10;

    const matched = allTools.filter((t) => {
      const name = String(t.name || "").toLowerCase();
      const desc = String(t.description || "").toLowerCase();
      if (pfx && !name.startsWith(pfx + "__") && name !== pfx) return false;
      if (!q) return true;
      return name.includes(q) || desc.includes(q);
    });

    const out = matched.slice(0, maxItems).map((t) => ({
      name: t.name,
      description: String(t.description || "").slice(0, 240),
      inputSchema: t.inputSchema || {},
    }));

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(
            {
              totalRegistered: allTools.length,
              matchedCount: matched.length,
              returned: out.length,
              tools: out,
            },
            null,
            2,
          ),
        },
      ],
    };
  },
);

server.registerTool(
  "gateway_call_tool",
  {
    title: "Invoke a backend gateway tool",
    description: "Forward a tool name and JSON arguments to the loopback MCPJungle gateway. Search tools first to verify exact schema.",
    inputSchema: z.object({
      name: z.string().min(1).describe("Full tool name inside MCPJungle (e.g. demo__search)"),
      arguments: z.record(z.string(), z.unknown()).optional().describe("Arguments object passed to the target tool"),
    }),
  },
  async ({ name, arguments: toolArgs }) => {
    const health = await ensureGatewayRunning();
    if (!health.running) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: `MCPJungle gateway is not running at ${SAFE_BASE}. Start it with: ${START_HINT}`,
          },
        ],
      };
    }
    await ensureSession();
    return postMcp("tools/call", {
      name,
      arguments: toolArgs || {},
    });
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
