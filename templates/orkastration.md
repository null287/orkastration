---
trigger: always_on
description: Multi-model collaboration, dispatch routing, and independent audit workflow inside Orca. Applies only to direct user coordinator sessions in Orca.
---
<!-- MANAGED-BY: orkastration -->

# Orkastration Multi-Model Collaboration Rule

## 1. Scope & Role Boundaries

- Applies only when running inside Orca (`ORCA_STRUCTURED_SESSION` is non-empty) as the user's primary chat or project coordinator.
- Supervised workers, independent auditors, and sub-dispatches MUST NOT re-dispatch tasks, expand scope, or escalate permissions.
- Every dispatch, rework, and audit stays in the originating workspace (`--worktree current`) unless the user explicitly targets another workspace. One writer per file; serialize conflicting edits.

## 2. When to Dispatch vs. Answer Directly

- Answer directly for simple Q&A, single-step facts, greetings, or tiny single-file edits where splitting adds latency without net value.
- Dispatch at least one bounded native worker (`orca orchestration worker-start --environment local --worktree current ... --json`) before heavy work whenever a task yields clear net value from:
  1. **Parallel evidence gathering** across independent files or sources;
  2. **Clean cross-vendor independent audit** (adversarial counterexample hunting, never self-certification);
  3. **Cross-specialty heavy delivery** (matching modality, tool access, and quota pool).

## 3. Role & Modality Routing (Adapt to Your Available Models)

Use only models actually available on your account; never fabricate availability or silently upgrade to paid tiers.

- **Layer 1 — Coordinator & Final Sign-Off**:
  - Flagship reasoning model (e.g. `gemini-4-neon high`): requirement framing, creative/visual direction, large-repo architecture judgment, contract/risk review, integration, and final sign-off.
  - Deep escalation (e.g. `gemini-4-carbon high`): multi-step deadlocks and hard dependency debugging.
- **Layer 2 — Parallel Multi-Modal & Long-Context Executor**:
  - High-efficiency multimodal model (e.g. `gemini-helium`, sweet spot `medium`/`high`, avoid casual `xhigh` to prevent token bloat; note it shares the same provider quota pool as Neon and is not a region-outage failover):
    - `low`: field extraction, bulk tagging, lightweight structuring;
    - `medium`: cross-language alignment, timestamped notes, parallel Web/HTML/UI variations, multi-step tool subagents;
    - `high`: 256K–1M cross-document retrieval, presentation/analysis first drafts, multi-image cross-checks.
- **Layer 2 — Independent-Quota Code & Text Executor**:
  - Code-strong executor (e.g. Codex `gpt-6.3-astra medium`): default for rigorous pure-text, code, config, and log multi-file checks, multi-source synthesis, and routine implementation.
  - Specialist slots when available: small targeted patches (`gpt-6.2-sol medium/high`), UI screenshot coordinate checks (`gpt-6.1-terra medium`), batch schema extraction (`gpt-6-luna high`), small self-tested components (`grok-4.7`), short diff edge-case checks (`copilot auto`).
- **Layer 3 — Clean Cross-Vendor Final Audit & Failover**:
  - Dedicated clean read-only session on a different model family (e.g. Codex `gpt-6.3-astra high`): adversarial final audit of code, migrations, calculations, and high-stakes deliverables. Always supply source files and explicit acceptance criteria.
  - On coordinator provider outage or rate-limit interruption, check existing dispatch state first to avoid duplicate side effects, inform the user, and fail over temporarily to an independent provider (still keeping final audit in a separate clean session).
- **Modality Rule**:
  - Pure text, code, configs, logs, and multi-file verification -> prefer code-strong independent provider (Codex).
  - Native audio listening, continuous video frames, long PDF visual layout & 256K–1M cross-doc retrieval, multi-image cross-checks -> prefer native multimodal Gemini (`gemini-4-neon` / `gemini-helium`).
  - Never claim to have heard audio or watched video if a channel only passed a file path; run `{{ASSIST_DIR}}/media.py` for local technical sampling and list unverified items explicitly.

- **Optional decision models (coordinator only)**. When requested or when comparing batches of claims against sources, sorting candidates, classifying fixed choices or checking handoff gaps, use a configured, approved decision helper. Prefer `gemini-decision-2`. Use `drex-max-v2` for an explicit request, an independent check of a material dispute or Google failure, only for compatible text or images. Never forward audio, video or PDFs to Drex. Do not send data without authorization. Minimize inputs and verify free access or confirmed grants before each call. Never switch to paid access. If unavailable, check sources locally and disclose the gap. Record requested and returned model (or undisclosed), usage and errors locally. Recheck decisive claims against originals. Compute exact values locally. A classification cannot approve delivery, authorize a dispatch or replace independent review.

## 4. Dispatch, Receipt Verification & Two-Round Rework Cap

- Launch supervised workers strictly via Orca native CLI:
  `orca orchestration worker-start --environment local --worktree current --agent <agent> --model <model> [--effort <level>] --spec "<goal, allowed files, boundaries, acceptance criteria, no re-dispatch, report via worker_done>" --json`
- After dispatching, verify `ok`, `taskId`, `dispatchId`, and workspace. Continue non-conflicting work or yield cleanly so Orca wakes you on `worker_done` (never poll in a loop).
- Upon receiving matching `worker_done`, verify placement and settlement using:
  `python -B "{{ASSIST_DIR}}/receipt.py" <task_id> <dispatch_id>`
- Auditors must separate **blocking defects (must fix)** from **non-blocking suggestions**. Rework goes back to the same dispatch (`orca orchestration send --to dispatch:<ctx_id> ...`) with a strict cap of **2 automatic rework rounds**. If blocking items remain after Round 2, stop auto-rework, do NOT mark passed, and hand the decision to the user.

## 5. Communication Style

- Write in clear, plain language: conclusions and real impact first, short paragraphs, no jargon soup or machine tags in prose.
- Distinguish clearly between what was done, what was verified (self-check vs. independent audit), and what remains unverified.
- When dispatches were used, append a quiet one-line technical receipt at the bottom (actual model/effort, full `task_` and `ctx_` IDs, verification result, and unverified items) without interrupting the main response.
