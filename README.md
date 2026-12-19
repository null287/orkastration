```text
 ██████╗ ██████╗ ██╗  ██╗ █████╗ ███████╗████████╗██████╗  █████╗ ████████╗██╗ ██████╗ ███╗   ██╗
██╔═══██╗██╔══██╗██║ ██╔╝██╔══██╗██╔════╝╚══██╔══╝██╔══██╗██╔══██╗╚══██╔══╝██║██╔═══██╗████╗  ██║
██║   ██║██████╔╝█████╔╝ ███████║███████╗   ██║   ██████╔╝███████║   ██║   ██║██║   ██║██╔██╗ ██║
██║   ██║██╔══██╗██╔═██╗ ██╔══██║╚════██║   ██║   ██╔══██╗██╔══██║   ██║   ██║██║   ██║██║╚██╗██║
╚██████╔╝██║  ██║██║  ██╗██║  ██║███████║   ██║   ██║  ██║██║  ██║   ██║   ██║╚██████╔╝██║ ╚████║
 ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═╝ ╚═════╝ ╚═╝  ╚═══╝
```

<div align="center">

# Orkastration

**Zero-PII, one-prompt multi-model orchestration architecture for [Orca](https://github.com/null287/orkastration)**

*Coordinator + Dual-Engine Execution + Cross-Vendor Blind Audit + Local Receipt Gate*

**English** · [简体中文 (我靠协作)](./README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-2563eb.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](#manual-install-cli)
[![Node.js 20+ Optional](https://img.shields.io/badge/Node.js-20%2B%20Optional-16a34a.svg)](#optional-adapters)
[![Host: Orca Native](https://img.shields.io/badge/Host-Orca%20Native-0f172a.svg)](#architecture-top-to-bottom)
[![Zero-PII Verified](https://img.shields.io/badge/Zero--PII-Verified-059669.svg)](#safety--reversibility)

[Quick Start](#quick-start-paste-into-orca) · [Architecture](#architecture-top-to-bottom) · [Flow & Sequence](#visual-flow--sequence) · [CLI Walkthrough](#cli-walkthrough) · [Role Routing](#role--modality-routing) · [Repository Map](#repository-map) · [Safety](#safety--reversibility)

</div>

---

## Who does what?

Give Orca's main chat a goal, constraints and acceptance criteria. It answers simple questions directly. For parallel evidence collection, specialist work or an independent challenge, it delegates bounded tasks and checks the combined result.

**Try this after installation**

> Check this project's installation guide. Have one worker try it in a disposable directory and another independently compare the claims to the source. List discrepancies. Leave my real settings untouched.

- **Workers** inspect files or run tests within scope. One writer per file. Workers cannot delegate.
- **Decision models** can classify a batch of claims as supported, contradicted or unknown. The coordinator rechecks originals. An untested claim stays unknown.
- **Independent reviewers** get the original evidence and acceptance criteria. Use a clean read-only session from another provider where appropriate. Escalate unresolved blockers after two automatic rework rounds.
- **Local checks** verify task ownership and state. The coordinator still checks content and looks up interrupted work before retrying.

### Optional decision support

Installation adds routing rules only. Bring an approved helper and cloud access. No weights, credentials or billing changes are included. Prefer `gemini-decision-2`. For explicit requests, disputed results or Google outages, use `drex-max-v2` for compatible text or images only. Never send audio, video or PDFs directly to Drex. Send only authorized minimal inputs after confirming free access or grants. Otherwise review locally and disclose the gap.

### What the tests missed

All three suites passed before release, but an independent reviewer caught `task_id` in the example where the tool returned `task`. A parser using the example would miss the value. The review also caught backup ordering, uninstall wording and stale staged names. The first retest cleared all four issues and matched all 11 receipt fields and values.

![Reformatted screenshot of redacted local review excerpts in Chinese, first review and retest](./docs/assets/review.png)

A local snapshot spanning Dec 6–19, 2026 recorded 43 runs, 225 tasks and 240 dispatches (223 succeeded, 9 failed, 8 stopped). These include development tests. Dispatch states do not measure deliverable quality or time saved.

## Quick Start (Paste Into Orca)

Copy and send this single prompt in any Orca chat:

```text
Please read https://github.com/null287/orkastration/blob/main/INSTALL_FOR_AGENTS.md
and install Orkastration on my machine (preview with --dry-run, back up existing
rules first, install, and run doctor.py to verify).
```

Your Orca agent follows [`INSTALL_FOR_AGENTS.md`](./INSTALL_FOR_AGENTS.md) step by step: clone into `~/.orkastration`, inspect installed CLIs, preview target paths, back up existing files, install only managed markers/files, and verify readiness with `scripts/doctor.py`.

---

## Architecture (Top-to-Bottom)

Example with cross-provider review. Choose workers as needed and check available models and quotas locally. The flowchart below shows the optional decision branch.

```text
╔═════════════════════════════════════════════════════════════════════════════╗
║ LAYER 0  |  USER REQUEST                                                    ║
║ ═══════════════════════════════════════════════════════════════════════════ ║
║ Send a task or paste this GitHub URL into Orca.                             ║
║ Simple Q&A / tiny edits -> answered directly (zero dispatch overhead).      ║
╚═════════════════════════════════════════════════════════════════════════════╝
                                       │
               [ Substantial, multi-file, or high-stakes task ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LAYER 1  |  COORDINATOR  (e.g. gemini-4-neon high)                          │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - Frames scope, acceptance criteria, and --worktree current lock.           │
│ - Splits parallel work by modality & quota pool; never self-certifies.      │
│ - Escalates deadlocks (gemini-4-carbon high) or fails over on outage.       │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
         [ Bounded native dispatch: orca orchestration worker-start ]
                   ┌───────────────────┴───────────────────┐
                   ▼                                       ▼
┌────────────────────────────────────┐   ┌────────────────────────────────────┐
│ LAYER 2A | MULTIMODAL & LONG CTX   │   │ LAYER 2B | CODE & TEXT ENGINE      │
│ ────────────────────────────────── │   │ ────────────────────────────────── │
│ Model: gemini-helium (low/med/hi)  │   │ Model: Codex gpt-6.3-astra medium  │
│ - Native audio, video, long PDFs   │   │ - Multi-file code, config & logs   │
│ - 256K-1M cross-doc & multi-image  │   │ - Routine fixes & doc synthesis    │
│ - Parallel UI / PPT / analysis     │   │ - Specialists: sol / terra / luna  │
│ Note: shares Neon quota pool       │   │ Note: independent quota pool       │
└────────────────────────────────────┘   └────────────────────────────────────┘
                   │                                       │
                   └───────────────────┬───────────────────┘
                 [ Candidate artifacts + raw evidence paths ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LAYER 3  |  CLEAN CROSS-VENDOR BLIND AUDIT  (Opposite Vendor, Read-Only)    │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - Separate clean read-only session from another model family (e.g. Codex    │
│   gpt-6.3-astra high audits Gemini work; Gemini Neon audits Codex work).    │
│ - Hunts counterexamples from raw files; separates blockers vs. advice.      │
│ - Hard rework cap: max 2 auto rounds -> if blocked, stop & ask user.        │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                   [ Matching worker_done settlement event ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LAYER 4  |  LOCAL VERIFICATION GATE & OPTIONAL ADAPTERS                     │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - receipt.py (read-only) : verifies task / dispatch / coordinator / tree    │
│ - stats.py & media.py    : read-only latency (--anonymize) & FFmpeg         │
│ - feedback.py            : read-only compare; --reviewed writes JSON        │
│ - Optional adapters      : mcpjungle-lazy (3 tools, 127.0.0.1) & Apps       │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                      [ Verified pass -> final delivery ]
                                       ▼
╔═════════════════════════════════════════════════════════════════════════════╗
║ OUTPUT   |  PLAIN-LANGUAGE ANSWER + QUIET ONE-LINE RECEIPT                  ║
║ ═══════════════════════════════════════════════════════════════════════════ ║
║ Separates Done / Verified / Unverified clearly; zero machine-tag clutter.   ║
╚═════════════════════════════════════════════════════════════════════════════╝
```

---

## Visual Flow & Sequence

### Vertical Execution Graph (`flowchart TD`)

```mermaid
flowchart TD
    U["User Request in Orca"] --> D{"Simple Q&A or tiny edit?"}
    D -- "Yes" --> DIRECT["Answer Directly (Zero Dispatch Overhead)"]
    D -- "No: Multi-file / Cross-specialty / High-stakes" --> COORD["Layer 1: Coordinator (gemini-4-neon high)<br/>Scope + Acceptance Criteria + --worktree current"]

    COORD --> SPLIT{"Route by Modality & Quota Pool"}
    SPLIT -- "Audio / Video / Long PDF / 256K-1M / UI & PPT" --> T1["Layer 2A: Multimodal Engine<br/>gemini-helium (low / medium / high)<br/>Shares Neon pool"]
    SPLIT -- "Code / Config / Logs / Patches / UI Coords" --> T2["Layer 2B: Independent Code Engine<br/>Codex gpt-6.3-astra medium (or sol/terra/luna)<br/>Independent quota pool"]

    T1 --> MERGE["Collect Candidate Output + Raw Evidence"]
    T2 --> MERGE
    COORD -. "Optional batch checks" .-> DEC["gemini-decision-2 / drex-max-v2"]
    DEC -. "Recheck sources" .-> MERGE
    MERGE --> AUDIT["Layer 3: Cross-Vendor Blind Audit (Clean Read-Only)<br/>Opposite vendor family (Codex Astra High <-> Gemini Neon High)"]

    AUDIT --> GATE{"Blocking Defects?"}
    GATE -- "Yes (Round <= 2)" --> REWORK["Send Rework to Same Dispatch (--to dispatch:ctx_id)"]
    REWORK --> AUDIT
    GATE -- "Yes (After Round 2)" --> ESC["Stop Auto-Rework -> Hand Decision to User"]
    GATE -- "No Blocking Defects" --> RECEIPT["Layer 4: Local Gate (receipt.py / stats.py / media.py)<br/>+ Optional mcpjungle-lazy / mcp-apps-kit"]
    RECEIPT --> OUT["Deliver Plain-Language Result + Quiet One-Line Receipt"]
```

### Bounded Dispatch & Two-Round Rework Sequence

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant Coord as Coordinator (Neon High)
    participant Exec as Worker (Helium / Astra Medium)
    participant Dec as Decision helper
    participant Audit as Blind Auditor (Opposite Vendor, Read-Only)
    participant Local as Local Gate (receipt.py)

    User->>Coord: Submit complex task
    opt Authorized batch check
        Coord->>Dec: Minimal inputs and choices
        Dec-->>Coord: Labels for source review
    end
    Coord->>Exec: worker-start --worktree current (bounded spec)
    Exec-->>Coord: worker_done (artifacts + evidence paths)
    Coord->>Audit: Clean read-only audit (raw files + criteria)
    Audit-->>Coord: Blockers vs. non-blocking suggestions
    alt Blocking defects found (Round 1-2)
        Coord->>Exec: Fix blockers only
        Coord->>Audit: Re-audit on same dispatch (max 2 auto rounds)
        Audit-->>Coord: Updated verdict
    end
    alt Still blocked after Round 2
        Coord-->>User: Stop auto-rework & escalate (do NOT mark passed)
    else Zero blocking defects
        Coord->>Local: python -B receipt.py <task_id> <dispatch_id>
        Local-->>Coord: verified=true & placement_verified=true
        Coord-->>User: Plain-language delivery + 1-line technical receipt
    end
```

---

## CLI Walkthrough

What actually runs under the hood during a supervised cycle:

```bash
# 1. Dispatch a bounded worker in the current workspace (never switch worktree silently)
orca orchestration worker-start   --environment local --worktree current   --agent codex --model gpt-6.3-astra --effort medium   --spec "Inspect config files, report line-level findings, read-only, no re-dispatch." --json

# 2. After receiving matching worker_done, verify settlement against Orca's local SQLite DB
python3 ~/.orkastration/src/assist/receipt.py <task_id> <dispatch_id>

# 3. Optional: inspect anonymized latency statistics before sharing externally
python3 ~/.orkastration/src/assist/stats.py --anonymize <session_uuid>

# 4. Optional: compare historical pass rates (read-only) or record a verified verdict
python3 ~/.orkastration/src/assist/feedback.py code_audit /path/to/project
```

Sample JSON returned by `receipt.py` (strictly read-only):

```json
{
  "placement_verified": true,
  "run": "run_demo1",
  "follow_up_of": null,
  "task": "task_demo1",
  "dispatch": "ctx_demo1",
  "agent": "codex",
  "runtime_model": "gpt-6.3-astra",
  "effort": "high",
  "outcome": "succeeded",
  "verified": true,
  "content_review": "required"
}
```

---

## Role & Modality Routing

| Layer | Recommended Slot | Best Used For | Quota & Failover Notes |
|---|---|---|---|
| **Layer 1 · Coordinator** | `gemini-4-neon high` | Scoping, creative/visual sign-off, large-repo architecture, risk review, integration | Deep deadlock escalation: `gemini-4-carbon high` |
| **Layer 2A · Multimodal & Long Context** | `gemini-helium` (`low` / `medium` / `high`) | `low` extraction/tagging; `medium` cross-language, timestamps, parallel Web/UI; `high` 256K–1M cross-doc retrieval, PPT/analysis drafts, multi-image checks | Avoid casual `xhigh`; shares pool with Neon (not a region failover) |
| **Layer 2B · Code & Text Engine** | Codex `gpt-6.3-astra medium` | Multi-file code, config, and log audits, routine fixes, multi-source synthesis; specialists: `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`, `grok-4.7`, `copilot auto` | Independent quota pool from Gemini |
| **Layer 3 · Clean Blind Audit** | Codex `gpt-6.3-astra high` | Read-only cross-vendor final audit, migrations, calculations, high-stakes checks, and coordinator outage failover | Max **2 automatic rework rounds**; separate clean session for audit |
| **Layer 4 · Local Assist** | Python stdlib (`>= 3.10`) | `receipt.py`, `stats.py`, `media.py` (read-only); `feedback.py` (read-only compare; `--reviewed` writes project-local `work/orca-acceptance/*.json`) | Zero `pip` dependencies; cross-platform macOS / Linux / Windows |

> **Modality Honesty Rule**: If a channel only passes a file path for audio or video, never claim to have listened or watched frames. Run `src/assist/media.py` (uses external `ffmpeg` on `PATH` when available) for technical sampling and list unverified perceptual items explicitly.

---

## Repository Map

```text
orkastration/
├── README.md                        # English documentation (you are here)
├── README.zh-CN.md                  # 简体中文文档（Orkastration · 我靠协作）
├── INSTALL_FOR_AGENTS.md            # Step-by-step agent installation contract
├── LICENSE                          # MIT License
├── THIRD_PARTY_NOTICES.md           # Upstream license notices (no binaries bundled)
├── templates/
│   ├── orkastration.md              # Antigravity always-on routing & audit rule
│   ├── codex-agents-block.md        # Delimited Codex AGENTS.md block
│   ├── orca-bot-soul.md             # Optional cross-project coordinator Bot SOUL.md
│   └── IMPOSSIBLE.template.md       # Capability boundary & re-test tracker
├── scripts/
│   ├── install.py                   # Backup-first, byte-exact installer & uninstaller
│   └── doctor.py                    # Read-only health check (AST-only, zero .pyc)
├── src/assist/
│   ├── orca_paths.py                # Cross-platform Orca DB path resolver
│   ├── receipt.py                   # Read-only dispatch & settlement verifier
│   ├── stats.py                     # Read-only latency metrics (--anonymize supported)
│   ├── feedback.py                  # Read-only history query; --reviewed writes JSON
│   └── media.py                     # Read-only local FFmpeg technical sampler
├── adapters/
│   ├── mcp-gateway/                 # Optional loopback 3-tool MCPJungle lazy bridge
│   └── mcp-apps-kit/                # Optional zero-CDN SEP-1865 MCP Apps kit
└── tests/
    ├── test_suite.py                # Synthetic SQLite + installer/doctor round-trips
    ├── test_gateway.mjs             # 7-suite loopback/SSE/concurrency gateway tests
    └── privacy_scan.py              # Generic zero-PII, zero-secret, zero-binary scan
```

---

## Manual Install (CLI)

Requires **Python >= 3.10** (standard library only; no `pip install`).

```bash
git clone https://github.com/null287/orkastration.git ~/.orkastration
python3 ~/.orkastration/scripts/install.py --detect
python3 ~/.orkastration/scripts/install.py --dry-run
python3 ~/.orkastration/scripts/install.py --install
python3 ~/.orkastration/scripts/doctor.py
```

*(On Windows PowerShell, use `python` and `$HOME\.orkastration\...`.)*

### Clean Uninstall / Rollback

```bash
python3 ~/.orkastration/scripts/install.py --uninstall
```

Removes only files carrying `<!-- MANAGED-BY: orkastration -->` and strips only the `<!-- BEGIN ORKASTRATION --> ... <!-- END ORKASTRATION -->` block while restoring your original file's exact `LF`/`CRLF` and trailing newline bytes.

---

## Optional Adapters

Neither adapter is enabled by default; install only if needed (**Node.js >= 20**):

- **MCP Gateway Lazy Bridge** ([`adapters/mcp-gateway/README.md`](./adapters/mcp-gateway/README.md)): Keeps heavy, low-frequency MCP servers behind a loopback-only (`127.0.0.1`) MCPJungle gateway exposed through just 3 on-demand tools (`gateway_status`, `gateway_search_tools`, `gateway_call_tool`), with redirect blocking, strict JSON-RPC ID matching, and single-flight cold-start/session recovery.
- **MCP Apps Interactive Kit** ([`adapters/mcp-apps-kit/README.md`](./adapters/mcp-apps-kit/README.md)): Self-contained, zero-CDN SEP-1865 interactive cards (`mcp_apps_health_check`, `render_interactive_board`) for **Codex and Claude Code** chats in Orca. *(Antigravity chats in Orca use native `::orca-visual` HTML cards.)*

---

## Safety & Reversibility

- **Pre-Flight Validation & Backup-First Writes**: `--install` validates every target and backs up all existing targets before writing anything. On `--uninstall`, malformed or duplicate `AGENTS.md` markers abort before touching either file, while any unowned same-name Gemini rule file is safely skipped without deletion as valid managed blocks are stripped.
- **Byte-Exact Preservation**: Existing `AGENTS.md` content, indentation, `LF`/`CRLF` endings, and trailing newlines outside the managed block are restored byte-for-byte on uninstall.
- **Strict Local-Only Boundaries**: No telemetry, no bundled third-party binaries or `node_modules`, and no silent edits to secret-bearing MCP configs (optional adapter flags only print copy-ready snippets).
- **Verifiable Test Suites**: Run `python3 -B tests/test_suite.py`, `python3 -B tests/privacy_scan.py`, and `node tests/test_gateway.mjs` locally anytime.

## License

Released under the [MIT License](./LICENSE). See [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) for optional upstream dependency licenses and acknowledgments.
