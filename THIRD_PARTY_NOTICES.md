# Third-Party Notices & Attributions

This repository contains original templates, installer scripts, verification helpers, and local adapter bridges released under the MIT License (see `LICENSE`).

No third-party binaries, `node_modules`, model weights, or proprietary Orca runtime files are bundled in this repository. When users install optional adapters or dependencies from upstream registries, the following third-party licenses apply to those upstream packages:

---

## Optional Runtime Dependencies

### 1. MCPJungle (Optional External Gateway Binary)
- **Upstream**: `https://github.com/mcpjungle/MCPJungle`
- **License**: Mozilla Public License 2.0 (`MPL-2.0`)
- **Integration**: `adapters/mcp-gateway/lazy-bridge.mjs` communicates with a locally installed `mcpjungle` process over loopback HTTP (`127.0.0.1`) as an independent standalone file. Users download the official binary directly from upstream GitHub Releases and verify its checksum. If you redistribute MCPJungle binaries or modified MPL-covered files, you must comply with MPL-2.0 source-availability and notice terms.

### 2. Model Context Protocol SDKs (`@modelcontextprotocol/server`, `@modelcontextprotocol/core`, `@modelcontextprotocol/ext-apps`)
- **Upstream**: `https://github.com/modelcontextprotocol/typescript-sdk` and `https://github.com/modelcontextprotocol/ext-apps`
- **License**: Apache License 2.0 (`Apache-2.0`) with transitional MIT-licensed portions as documented in the upstream SDK `LICENSE` files; transitive dependencies include `Apache-2.0` (`@opentelemetry/api`) and `MIT` (`zod`), and some transitive packages may carry `ISC`.
- **Integration**: Referenced via `package.json` in `adapters/mcp-gateway/` and `adapters/mcp-apps-kit/` and installed locally by the user via `npm install`.

### 3. Zod (`zod`)
- **Upstream**: `https://github.com/colinhacks/zod`
- **License**: MIT License (`MIT`)

### 4. FFmpeg (Optional External CLI for `src/assist/media.py`)
- **Upstream**: `https://ffmpeg.org/`
- **License**: LGPL v2.1+ / GPL v2+ (depending on user-installed build)
- **Integration**: Invoked purely as an external local CLI via `PATH` when available; never bundled.

---

## Methodology & Conceptual Credits

- **Capability Boundary Log (`templates/IMPOSSIBLE.template.md`)** and high-ambition engineering loops are inspired by public engineering essays from **Addy Osmani** and **Lauren Tan**.
- **Orca** and **Google Antigravity** / **OpenAI Codex** / **Claude** are trademarks of their respective owners; this project is an independent community workflow kit and is not affiliated with or endorsed by those vendors.
