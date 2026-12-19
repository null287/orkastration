import { McpServer } from "@modelcontextprotocol/server";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";
import {
  RESOURCE_MIME_TYPE,
  registerAppResource,
  registerAppTool,
} from "@modelcontextprotocol/ext-apps/server";
import { z } from "zod";

const server = new McpServer({
  name: "mcp-apps-kit",
  version: "1.0.0",
});

const HEALTH_URI = "ui://mcp-apps-kit/health.html";
const BOARD_URI = "ui://mcp-apps-kit/board.html";

const HEALTH_HTML = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>MCP Apps 握手检测</title>
<style>
  :root {
    --bg: #f7f7f5; --card: #ffffff; --ink: #18181b; --muted: #52525b;
    --border: #e4e4e7; --accent: #2563eb; --ok: #15803d; --ok-bg: #dcfce7;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #111113; --card: #1c1c1f; --ink: #f4f4f5; --muted: #a1a1aa;
      --border: #27272a; --accent: #60a5fa; --ok: #4ade80; --ok-bg: #14532d;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 14px; font: 13px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--bg); color: var(--ink); }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }
  .row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
  .badge { font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 999px; background: var(--ok-bg); color: var(--ok); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; margin-top: 12px; }
  .kv { border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; }
  .k { font-size: 11px; color: var(--muted); }
  .v { font-size: 13px; font-weight: 600; margin-top: 2px; word-break: break-all; }
  button { margin-top: 12px; border: 1px solid var(--accent); background: var(--accent); color: #fff; border-radius: 8px; padding: 6px 12px; font-size: 12px; font-weight: 600; cursor: pointer; }
  button:disabled { opacity: 0.6; cursor: wait; }
  .meta { margin-top: 10px; font-size: 11px; color: var(--muted); }
</style>
</head>
<body>
  <div class="card">
    <div class="row">
      <strong>MCP Apps (SEP-1865) 交互渲染验收卡</strong>
      <span id="status" class="badge">等待宿主握手</span>
    </div>
    <div class="grid">
      <div class="kv"><div class="k">宿主</div><div class="v" id="host">-</div></div>
      <div class="kv"><div class="k">协议版本</div><div class="v" id="proto">-</div></div>
      <div class="kv"><div class="k">最近响应时间</div><div class="v" id="ts">-</div></div>
      <div class="kv"><div class="k">回环调用次数</div><div class="v" id="cnt">0</div></div>
    </div>
    <button id="refreshBtn" type="button">触发 tools/call 双向刷新</button>
    <div class="meta" id="log">正在向 Orca 宿主发送 ui/initialize…</div>
  </div>
<script>
(() => {
  let reqId = 1;
  let calls = 0;
  const pending = new Map();
  const $ = (id) => document.getElementById(id);

  function rpc(method, params) {
    const id = reqId++;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      window.parent.postMessage({ jsonrpc: "2.0", id, method, params }, "*");
    });
  }

  function applyResult(res) {
    const sc = res && res.structuredContent ? res.structuredContent : null;
    if (sc && sc.timestamp) $("ts").textContent = sc.timestamp;
    if (sc && typeof sc.refreshCount === "number") $("cnt").textContent = String(sc.refreshCount);
  }

  window.addEventListener("message", (ev) => {
    if (ev.source !== window.parent) return;
    const msg = ev.data;
    if (!msg || typeof msg !== "object") return;
    if (msg.id && pending.has(msg.id)) {
      const h = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) h.reject(msg.error);
      else h.resolve(msg.result);
      return;
    }
    if (msg.method === "ui/notifications/tool-result" && msg.params) {
      applyResult(msg.params);
      $("log").textContent = "已收到宿主推送的 tool-result。";
    }
  });

  async function init() {
    try {
      const res = await rpc("ui/initialize", {
        protocolVersion: "2026-01-26",
        appInfo: { name: "mcp-apps-kit-health", version: "1.0.0" },
        appCapabilities: { availableDisplayModes: ["inline"] }
      });
      $("status").textContent = "握手成功";
      $("host").textContent = res?.hostInfo ? (res.hostInfo.name + " " + (res.hostInfo.version || "")).trim() : "unknown";
      $("proto").textContent = res?.protocolVersion || "unknown";
      window.parent.postMessage({ jsonrpc: "2.0", method: "ui/notifications/initialized", params: {} }, "*");
      $("log").textContent = "已与宿主完成 ui/initialize 双向通道握手，可点击按钮实测 serverTools 回环。";
    } catch (err) {
      $("status").textContent = "握手异常";
      $("log").textContent = "ui/initialize 失败: " + JSON.stringify(err);
    }
  }

  $("refreshBtn").addEventListener("click", async () => {
    const btn = $("refreshBtn");
    btn.disabled = true;
    try {
      calls += 1;
      const out = await rpc("tools/call", { name: "mcp_apps_health_check", arguments: { pingSeq: calls } });
      applyResult(out);
      $("log").textContent = "双向 tools/call 成功（第 " + calls + " 次）。";
    } catch (err) {
      $("log").textContent = "tools/call 失败: " + JSON.stringify(err);
    } finally {
      btn.disabled = false;
    }
  });

  init();
})();
</script>
</body>
</html>`;

const BOARD_HTML = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>交互式看板</title>
<style>
  :root {
    --bg: #f7f7f5; --card: #ffffff; --ink: #18181b; --muted: #52525b;
    --border: #e4e4e7; --accent: #2563eb; --bar-bg: #e4e4e7;
    --done: #15803d; --done-bg: #dcfce7;
    --wip: #b45309; --wip-bg: #fef3c7;
    --todo: #475569; --todo-bg: #e2e8f0;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #111113; --card: #1c1c1f; --ink: #f4f4f5; --muted: #a1a1aa;
      --border: #27272a; --accent: #60a5fa; --bar-bg: #27272a;
      --done: #4ade80; --done-bg: #14532d;
      --wip: #fbbf24; --wip-bg: #451a03;
      --todo: #cbd5e1; --todo-bg: #1e293b;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 14px; font: 13px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--bg); color: var(--ink); }
  .wrap { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }
  h1 { margin: 0; font-size: 16px; }
  .sub { color: var(--muted); font-size: 12px; margin-top: 2px; }
  .metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-top: 12px; }
  .m { border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; }
  .ml { font-size: 11px; color: var(--muted); }
  .mv { font-size: 17px; font-weight: 700; margin-top: 2px; }
  .md { font-size: 11px; color: var(--accent); }
  .toolbar { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; align-items: center; }
  input { flex: 1; min-width: 140px; padding: 6px 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg); color: var(--ink); font-size: 12px; }
  .chip { padding: 4px 10px; border: 1px solid var(--border); border-radius: 999px; background: transparent; color: var(--ink); font-size: 12px; cursor: pointer; }
  .chip.active { background: var(--accent); border-color: var(--accent); color: #fff; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 12px; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); vertical-align: middle; }
  th { color: var(--muted); font-weight: 600; cursor: pointer; user-select: none; }
  .tag { display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 600; }
  .tag.done { background: var(--done-bg); color: var(--done); }
  .tag.wip { background: var(--wip-bg); color: var(--wip); }
  .tag.todo { background: var(--todo-bg); color: var(--todo); }
  .bar { width: 88px; height: 7px; background: var(--bar-bg); border-radius: 999px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }
  .bar > i { display: block; height: 100%; background: var(--accent); }
  .summary { margin-top: 10px; font-size: 12px; color: var(--muted); }
</style>
</head>
<body>
  <div class="wrap">
    <h1 id="title">交互式看板</h1>
    <div class="sub" id="subtitle">等待数据加载…</div>
    <div class="metrics" id="metrics"></div>
    <div class="toolbar">
      <input id="q" type="search" placeholder="筛选条目或说明…" />
      <button class="chip active" data-st="ALL">全部</button>
      <button class="chip" data-st="WIP">进行中</button>
      <button class="chip" data-st="DONE">已完成</button>
      <button class="chip" data-st="TODO">待处理</button>
    </div>
    <table>
      <thead><tr><th data-k="name">条目</th><th data-k="status">状态</th><th data-k="progress">进度</th><th>说明</th></tr></thead>
      <tbody id="tbody"></tbody>
    </table>
    <div class="summary" id="summary"></div>
  </div>
<script>
(() => {
  let state = { title: "交互式看板", subtitle: "", metrics: [], rows: [], summary: "" };
  let filterStatus = "ALL";
  let sortKey = "progress";
  let sortAsc = false;
  let reqId = 1;
  const $ = (id) => document.getElementById(id);

  function normStatus(s) {
    const t = String(s || "").toLowerCase();
    if (t.includes("完成") || t === "done" || t === "passed") return "DONE";
    if (t.includes("进行") || t.includes("处理") || t === "wip" || t === "in_progress") return "WIP";
    return "TODO";
  }

  function esc(v) {
    return String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }

  function render() {
    $("title").textContent = state.title || "交互式看板";
    $("subtitle").textContent = state.subtitle || "";
    $("summary").textContent = state.summary || "";
    $("metrics").innerHTML = (state.metrics || []).map((m) =>
      '<div class="m"><div class="ml">' + esc(m.label) + '</div><div class="mv">' + esc(m.value) + '</div>' +
      (m.delta ? '<div class="md">' + esc(m.delta) + '</div>' : '') + '</div>'
    ).join("");
    const q = ($("q").value || "").trim().toLowerCase();
    const list = (state.rows || []).filter((r) => {
      if (filterStatus !== "ALL" && normStatus(r.status) !== filterStatus) return false;
      if (!q) return true;
      return (String(r.name) + " " + String(r.status) + " " + String(r.note || "")).toLowerCase().includes(q);
    }).sort((a, b) => {
      const av = a[sortKey] ?? "", bv = b[sortKey] ?? "";
      if (typeof av === "number" && typeof bv === "number") return sortAsc ? av - bv : bv - av;
      return sortAsc ? String(av).localeCompare(String(bv)) : String(bv).localeCompare(String(av));
    });
    $("tbody").innerHTML = list.map((r) => {
      const st = normStatus(r.status);
      const cls = st === "DONE" ? "done" : st === "WIP" ? "wip" : "todo";
      const pct = Math.max(0, Math.min(100, Number(r.progress) || 0));
      return '<tr><td><strong>' + esc(r.name) + '</strong></td>' +
        '<td><span class="tag ' + cls + '">' + esc(r.status) + '</span></td>' +
        '<td><span class="bar"><i style="width:' + pct + '%"></i></span>' + pct + '%</td>' +
        '<td>' + esc(r.note || "") + '</td></tr>';
    }).join("") || '<tr><td colspan="4" style="color:var(--muted)">无匹配条目</td></tr>';
  }

  $("q").addEventListener("input", render);
  document.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      filterStatus = btn.dataset.st;
      render();
    });
  });
  document.querySelectorAll("th[data-k]").forEach((th) => {
    th.addEventListener("click", () => {
      const k = th.dataset.k;
      if (sortKey === k) sortAsc = !sortAsc;
      else { sortKey = k; sortAsc = true; }
      render();
    });
  });

  const pending = new Map();

  function rpc(method, params) {
    const id = reqId++;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      window.parent.postMessage({ jsonrpc: "2.0", id, method, params }, "*");
    });
  }

  window.addEventListener("message", (ev) => {
    if (ev.source !== window.parent) return;
    const msg = ev.data;
    if (!msg || typeof msg !== "object") return;
    if (msg.id && pending.has(msg.id)) {
      const h = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) h.reject(msg.error);
      else h.resolve(msg.result);
      return;
    }
    if (msg.method === "ui/notifications/tool-input" && msg.params?.arguments) {
      state = { ...state, ...msg.params.arguments };
      render();
    } else if (msg.method === "ui/notifications/tool-result" && msg.params?.structuredContent) {
      state = { ...state, ...msg.params.structuredContent };
      render();
    }
  });

  async function initBoard() {
    try {
      await rpc("ui/initialize", {
        protocolVersion: "2026-01-26",
        appInfo: { name: "mcp-apps-kit-board", version: "1.0.0" },
        appCapabilities: { availableDisplayModes: ["inline"] }
      });
      window.parent.postMessage({ jsonrpc: "2.0", method: "ui/notifications/initialized", params: {} }, "*");
    } catch (_) {
      // Wait cleanly if host does not reply in offline preview
    }
  }

  initBoard();
  render();
})();
</script>
</body>
</html>`;

registerAppResource(
  server,
  "MCP Apps Health Check View",
  HEALTH_URI,
  {
    description: "Interactive smoke-test card for verifying MCP Apps SEP-1865 handshake in Orca.",
    mimeType: RESOURCE_MIME_TYPE,
  },
  async () => ({
    contents: [
      {
        uri: HEALTH_URI,
        mimeType: RESOURCE_MIME_TYPE,
        text: HEALTH_HTML,
      },
    ],
  }),
);

registerAppResource(
  server,
  "Interactive Board View",
  BOARD_URI,
  {
    description: "Interactive filterable/sortable KPI and progress board rendered inline via MCP Apps.",
    mimeType: RESOURCE_MIME_TYPE,
  },
  async () => ({
    contents: [
      {
        uri: BOARD_URI,
        mimeType: RESOURCE_MIME_TYPE,
        text: BOARD_HTML,
      },
    ],
  }),
);

let totalHealthCalls = 0;

registerAppTool(
  server,
  "mcp_apps_health_check",
  {
    title: "MCP Apps 握手检测",
    description: "验证 Orca 是否成功渲染 SEP-1865 MCP Apps (ui://) 交互卡片，并支持界面内回环刷新。",
    inputSchema: z.object({
      pingSeq: z.number().int().min(0).optional().describe("可选刷新计数"),
    }),
    _meta: {
      ui: {
        resourceUri: HEALTH_URI,
      },
    },
  },
  async (args) => {
    totalHealthCalls += 1;
    const now = new Date().toISOString();
    const refreshCount = typeof args?.pingSeq === "number" ? args.pingSeq : totalHealthCalls;
    return {
      content: [
        {
          type: "text",
          text: `MCP Apps 握手检测就绪（UTC: ${now}，累计调用 ${refreshCount} 次）。支持 MCP Apps 的宿主将直接渲染交互检测卡。`,
        },
      ],
      structuredContent: {
        ok: true,
        timestamp: now,
        refreshCount,
      },
    };
  },
);

registerAppTool(
  server,
  "render_interactive_board",
  {
    title: "渲染交互式进度与对比看板",
    description: "通过 MCP Apps 在对话中内联渲染可搜索、按状态筛选、按列排序的 KPI 与项目进度看板。",
    inputSchema: z.object({
      title: z.string().min(1).describe("看板标题"),
      subtitle: z.string().optional().describe("副标题或口径说明"),
      metrics: z
        .array(
          z.object({
            label: z.string(),
            value: z.string(),
            delta: z.string().optional(),
          }),
        )
        .optional()
        .describe("顶部核心指标卡片"),
      rows: z
        .array(
          z.object({
            name: z.string(),
            status: z.string(),
            progress: z.number().min(0).max(100),
            note: z.string().optional(),
          }),
        )
        .describe("看板明细行"),
      summary: z.string().optional().describe("底部补充说明"),
    }),
    _meta: {
      ui: {
        resourceUri: BOARD_URI,
      },
    },
  },
  async (args) => {
    const lines = [
      `# ${args.title}`,
      args.subtitle ? args.subtitle : "",
      ...(args.rows || []).map(
        (r) => `- [${r.status}] ${r.name} (${r.progress}%)${r.note ? " — " + r.note : ""}`,
      ),
      args.summary ? `\n${args.summary}` : "",
    ].filter(Boolean);
    return {
      content: [{ type: "text", text: lines.join("\n") }],
      structuredContent: args,
    };
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
