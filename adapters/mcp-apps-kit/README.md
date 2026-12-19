# Optional Adapter: MCP Apps Interactive Kit (`mcp-apps-kit`)

Provides two self-contained, zero-CDN SEP-1865 MCP Apps (`text/html;profile=mcp-app`) tools:
- `mcp_apps_health_check`: Verifies `ui/initialize` handshake and `tools/call` round-trip refresh.
- `render_interactive_board`: Renders a filterable, searchable interactive status board card.

## Host Compatibility Note
- **Codex & Claude Code chats in Orca**: Render `ui://` MCP Apps inline natively.
- **Antigravity chats in Orca**: Use Orca's built-in inline HTML cards (`::orca-visual` via `ORCA_CHAT_SCRATCH_DIR`) rather than `ui://` MCP Apps.

## Setup
```bash
cd adapters/mcp-apps-kit
npm install
```
Then add `mcp-apps-kit` to your Codex or Claude MCP config (print the exact snippet via `python3 scripts/install.py --dry-run --with-mcp-apps`).
