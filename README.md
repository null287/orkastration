<div align="center">

# Orca Multi-Model Kit

**A zero-PII, one-prompt multi-model collaboration starter kit for Orca**

Pair a flagship coordinator (**Gemini Neon**) with high-speed multimodal execution (**Gemini Helium**), an independent-quota code engine (**Codex Astra Medium**), clean cross-vendor adversarial audits (**Codex Astra High**), and deterministic local receipt verification.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Python-%3E%3D%203.10-3776AB.svg?logo=python&logoColor=white" alt="Python >= 3.10" />
  <img src="https://img.shields.io/badge/Node.js-%3E%3D%2020%20(Optional)-339933.svg?logo=node.js&logoColor=white" alt="Node.js >= 20 Optional" />
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-475569.svg" alt="Cross-Platform" />
  <img src="https://img.shields.io/badge/Orca-Native%20Orchestration-059669.svg" alt="Orca Native Orchestration" />
</p>

<p>
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p>
  <a href="#one-prompt-install-in-orca">One-Prompt Install</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#modality--task-routing">Routing &amp; Audit Loop</a> ·
  <a href="#whats-included">What's Included</a> ·
  <a href="#manual-quick-start">Manual Quick Start</a> ·
  <a href="#safety--license">Safety &amp; License</a>
</p>

</div>

---

## One-Prompt Install in Orca

Paste this single sentence directly into any Orca chat to have your agent inspect your environment, back up existing rules, install the kit, and run the health check:

```text
Please read https://github.com/null287/orca-multi-model-kit/blob/main/INSTALL_FOR_AGENTS.md and install this multi-model collaboration kit on my machine (preview first with --dry-run, back up existing rules, and run doctor.py after installing).
```

---

## Why This Kit Exists

Relying on a single model for every step hits three practical bottlenecks:

1. **Single-model blind spots**: A model reviewing its own edits rarely catches subtle protocol, concurrency, or logic regressions.
2. **Quota & latency mismatch**: Using a heavyweight flagship for long-document scans, parallel UI variations, or routine multi-file checks burns rate limits fast.
3. **MCP context bloat**: Preloading hundreds of rarely used tool schemas into every session degrades speed and wastes context budget.

---

## Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Orca Multi-Model Collaboration Architecture" width="100%" />
</p>

### Modality & Task Routing

```mermaid
flowchart LR
  U["User Request in Orca"] --> C{"Coordinator\n(Gemini 4 Neon High)"}
  C -->|"Simple Q&A / tiny edit"| D["Answer Directly"]
  C -->|"256K-1M docs · PPT drafts\nParallel Web/UI · Media"| H["Gemini Helium\n(Medium / High)"]
  C -->|"Code · Configs · Logs\nMulti-file verification"| A1["Codex GPT-6.3 Astra\n(Medium · Indep. Pool)"]
  C -->|"Deadlock / deep stall"| CB["Gemini 4 Carbon\n(High Escalation)"]
  H --> AU["Clean Read-Only Final Audit\n(Codex GPT-6.3 Astra High)"]
  A1 --> AU
  AU --> R["Local Receipt Gate\n(src/assist/receipt.py)"]
  R --> F["Coordinator Integrates & Delivers"]
```

### Supervised Dispatch & Two-Round Rework Cap

```mermaid
sequenceDiagram
  participant Owner as Owner (You)
  participant Lead as Coordinator (Neon High)
  participant Exec as Executor (Helium / Astra Med)
  participant Audit as Clean Auditor (Astra High)
  participant Gate as Local Gate (receipt.py)

  Owner->>Lead: Substantive task
  Lead->>Exec: worker-start (--worktree current)
  Exec-->>Lead: worker_done (artifacts + evidence)
  Lead->>Gate: Verify task_ / ctx_ & workspace ownership
  Lead->>Audit: Read-only adversarial audit (source + criteria)
  Audit-->>Lead: Blocking defects vs. non-blocking suggestions
  alt Blocking defects found (Round 1 or 2)
    Lead->>Exec: Fix blockers & re-verify (max 2 auto rounds)
    Lead->>Audit: Re-audit on same dispatch
  else Still blocked after Round 2
    Lead->>Owner: Stop auto-rework, do NOT mark passed, ask Owner to decide
  else Zero blockers
    Lead->>Gate: Verify final audit receipt
    Lead->>Owner: Concise delivery + quiet one-line receipt
  end
```

---

## What's Included

| Directory / File | Purpose | Dependencies |
|---|---|---|
| `INSTALL_FOR_AGENTS.md` | Deterministic agent installation playbook for paste-URL setup | None |
| `scripts/install.py` | Backup-first, byte-exact reversible installer (`--detect`, `--dry-run`, `--install`, `--uninstall`) | Python >= 3.10 (stdlib) |
| `scripts/doctor.py` | Pure read-only readiness check (syntax, Orca CLI, marker integrity; writes zero `.pyc`) | Python >= 3.10 (stdlib) |
| `templates/` | Role-based routing rules (`orca-multi-model.md`, `codex-agents-block.md`, `orca-bot-soul.md`, `IMPOSSIBLE.template.md`) | Markdown |
| `src/assist/` | Local helpers: read-only `receipt.py` (SQLite verification), `stats.py` (`--anonymize`), `media.py` (FFmpeg sampler), `orca_paths.py`, plus opt-in `feedback.py` (writes scoped acceptance receipts under `work/orca-acceptance/` only when `--reviewed` is passed) | Python >= 3.10 (optional FFmpeg) |
| `adapters/mcp-gateway/` | Optional 3-tool loopback lazy bridge for [MCPJungle](https://github.com/mcpjungle/MCPJungle) (`gateway_status`, `gateway_search_tools`, `gateway_call_tool`) | Node.js >= 20 (optional) |
| `adapters/mcp-apps-kit/` | Optional zero-CDN SEP-1865 MCP Apps interactive card server for Codex/Claude chats in Orca | Node.js >= 20 (optional) |
| `tests/` | Synthetic Python suite (`test_suite.py`), gateway adversarial tests (`test_gateway.mjs`), and zero-PII scanner (`privacy_scan.py`) | Python / Node.js |

---

## Manual Quick Start

Requires **Python >= 3.10** (standard library only; no `pip install` needed).

```bash
git clone https://github.com/null287/orca-multi-model-kit.git ~/.orca-multi-model-kit
python3 ~/.orca-multi-model-kit/scripts/install.py --detect
python3 ~/.orca-multi-model-kit/scripts/install.py --dry-run
python3 ~/.orca-multi-model-kit/scripts/install.py --install
python3 ~/.orca-multi-model-kit/scripts/doctor.py
```

*(On Windows PowerShell, use `python` and `$HOME\.orca-multi-model-kit\...`.)*

### Clean Uninstall

Removes managed rule files and strips the delimited block from `AGENTS.md` while preserving your original bytes and line endings (`LF` / `CRLF`):

```bash
python3 ~/.orca-multi-model-kit/scripts/install.py --uninstall
```

---

## Safety & License

- **Read-only local inspection**: `receipt.py`, `stats.py`, `doctor.py`, and `media.py` never modify Orca databases or upload local files.
- **No bundled third-party binaries**: Optional `MCPJungle` and npm dependencies are installed directly by the user from official upstream releases with checksum verification.
- **Zero-PII repository**: Automated scanner (`tests/privacy_scan.py`) checks for hardcoded home paths, real Orca IDs, UUIDv4 leaks, tokens, and binaries.
- **License**: Released under the [MIT License](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream dependency licenses and attributions.
