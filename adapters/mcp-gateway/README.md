# Optional Adapter: MCP Gateway Lazy Bridge (`mcpjungle-lazy`)

Hides heavy, infrequently used MCP servers (hundreds of tool schemas) behind **3 lightweight on-demand tools**:
- `gateway_status`
- `gateway_search_tools`
- `gateway_call_tool`

## Security & Reliability Properties
- Strictly loopback-only (`127.0.0.1`, `localhost`, `::1`); rejects non-HTTP(S) schemes, non-loopback hosts, embedded URL credentials, and HTTP redirects (`redirect: "error"`).
- Verifies both `/health` (`{"status":"ok"}`) and `/api/v0/servers` JSON array shape before treating a port as MCPJungle.
- Validates JSON-RPC response `id` and envelope structure on both plain JSON and SSE streams; never retries application/parameter errors (`-32601` / `-32602`) or mismatched-ID responses.
- Single-flight cold-start (`gatewayReadyPromise`) retains the live child handle across consecutive timeouts so duplicate gateway processes are never spawned; `MCPJUNGLE_AUTOSTART_TIMEOUT_MS` strictly bounds async wait and health probes (OS-level synchronous `spawn` call latency is outside JS timer control). Single-flight MCP session initialization (`initPromise`) prevents redundant handshakes under concurrency.

## Setup
1. Download an official release of [MCPJungle](https://github.com/mcpjungle/MCPJungle/releases) (`MPL-2.0`), verify its SHA-256 against upstream `checksums.txt`, and place the binary in `adapters/mcp-gateway/bin/mcpjungle` (or `.exe` on Windows, or point `MCPJUNGLE_BIN` to it).
2. Install Node dependencies:
   ```bash
   cd adapters/mcp-gateway
   npm install
   ```
3. Register heavy MCP servers against `http://127.0.0.1:8089` (see `examples/sample-server.json`).
4. Add `mcpjungle-lazy` to your MCP config (print the exact snippet via `python3 scripts/install.py --dry-run --with-gateway`).

## Rollback
1. Stop any running `mcpjungle` process.
2. Remove `mcpjungle-lazy` from `~/.gemini/config/mcp_config.json` and remove both `[mcp_servers.mcpjungle-lazy]` and `[mcp_servers.mcpjungle-lazy.env]` from `~/.codex/config.toml`.
3. Re-add any moved MCP servers directly if needed, then remove `adapters/mcp-gateway/data/` and `node_modules/`.
