# Orca Multi-Model Kit

A lightweight, zero-PII starter kit for running **multi-model AI collaboration inside Orca** — pairing a flagship coordinator (e.g. Gemini Neon) with high-speed execution models (e.g. Gemini Helium / Codex Astra Medium) and clean, cross-vendor independent final audits (e.g. Codex Astra High).

> **Paste one URL into Orca to install:**
> Copy and send the message below directly inside an Orca chat:
>
> ```text
> Please read https://github.com/null287/orca-multi-model-kit/blob/main/INSTALL_FOR_AGENTS.md and install this multi-model collaboration kit on my machine (preview first with --dry-run, back up existing rules, and run doctor.py after installing).
> ```

---

## Why This Kit Exists

Running everything on a single model hits three real-world walls:

1. **Single-model blind spots**: A model auditing its own edits rarely catches subtle protocol, concurrency, or logic bugs.
2. **Quota & speed mismatch**: Using the heaviest flagship for bulk reading, parallel prototyping, or long-document triage burns rate limits fast.
3. **Context bloat from heavy MCP servers**: Loading hundreds of rarely used tool definitions into every chat slows responses and wastes context.

This kit turns Orca's native orchestration (`orca orchestration worker-start`) into a repeatable, auditable 3-layer workflow:

```text
Layer 1 · Coordinator & Final Judgment (e.g. Gemini Neon High / Carbon High)
          Splits work, owns direction & visual/creative sign-off, integrates results.
             │
             ├──► Layer 2 · Fast Multi-Modal / Long-Context Executor (e.g. Gemini Helium Low/Med/High)
             │              1M cross-doc retrieval, PPT/analysis drafts, parallel Web/UI variations.
             │
             ├──► Layer 2 · Independent-Quota Code & Text Executor (e.g. Codex Astra Medium / Sol / Terra)
             │              Rigorous multi-file code/config/log audits, patches, UI coordinate checks.
             │
             └──► Layer 3 · Clean Cross-Vendor Final Audit (e.g. Codex Astra High)
                            Read-only adversarial review (max 2 auto-rework rounds, then owner decides)
                            + deterministic local receipt verification (receipt.py).
```

## What Is Included

- **Agent-Ready One-Prompt Installer (`INSTALL_FOR_AGENTS.md`, `scripts/install.py`, `scripts/doctor.py`)**:
  - Auto-detects OS (Windows / macOS / Linux) and installed CLIs (`orca`, `agy`, `codex`, `claude`, `python`, `node`).
  - Automatically backs up existing user rules before injecting clean, clearly delimited rule blocks (`--uninstall` restores cleanly).
  - Resolves all helper script paths dynamically at install time — zero hardcoded usernames or machine paths.
- **Role-Based Routing Templates (`templates/`)**:
  - `orca-multi-model.md`: Antigravity `always_on` collaboration rule.
  - `codex-agents-block.md`: Marked routing block for Codex `AGENTS.md`.
  - `orca-bot-soul.md`: Optional cross-project coordinator bot template.
  - `IMPOSSIBLE.template.md`: Reusable capability-boundary tracker inspired by Addy Osmani.
- **Read-Only Verification & Telemetry Helpers (`src/assist/`, requires Python >= 3.10)**:
  - `receipt.py`: Verifies Orca `task_` / `ctx_` workspace ownership, follow-up/retry provenance, and settled `worker_done` receipts directly from local SQLite (read-only).
  - `stats.py`: Derives turn latency and tool-call counts on demand (pass `--anonymize` to hash session UUIDs before sharing).
  - `feedback.py`: Records scoped independent-review outcomes per project (`work/orca-acceptance/`) for objective tie-breaking.
  - `media.py`: Extracts local audio RMS dBFS and 1fps mean RGB samples via external FFmpeg when a model channel only receives file paths.
- **Optional Adapters (`adapters/`)**:
  - `adapters/mcp-gateway/`: Hardened 3-tool lazy bridge (`gateway_status`, `gateway_search_tools`, `gateway_call_tool`) for [MCPJungle](https://github.com/mcpjungle/MCPJungle) (loopback-only, no redirects, strict JSON-RPC ID validation, single-flight session & cold-start state machine).
  - `adapters/mcp-apps-kit/`: Zero-CDN SEP-1865 MCP Apps interactive card server for Codex/Claude sessions in Orca (`mcp_apps_health_check` + `render_interactive_board`).

## Manual Quick Start (Requires Python >= 3.10)

```bash
git clone https://github.com/null287/orca-multi-model-kit.git ~/.orca-multi-model-kit
python3 ~/.orca-multi-model-kit/scripts/install.py --detect
python3 ~/.orca-multi-model-kit/scripts/install.py --dry-run
python3 ~/.orca-multi-model-kit/scripts/install.py --install
python3 ~/.orca-multi-model-kit/scripts/doctor.py
```

To remove all injected rule blocks and restore clean defaults:

```bash
python3 ~/.orca-multi-model-kit/scripts/install.py --uninstall
```

## Safety & Privacy Guarantees

- **Read-only local inspection**: `receipt.py`, `stats.py`, and `media.py` never write to Orca databases or upload local files.
- **No bundled third-party binaries**: Optional `MCPJungle` and npm dependencies are installed directly by the user from official upstream releases with SHA-256 verification.
- **No personal data**: Zero hardcoded home paths, account names, tokens, or real session IDs.

## License

MIT License — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
