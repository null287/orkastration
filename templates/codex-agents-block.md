<!-- BEGIN ORKASTRATION -->
## Orkastration Multi-Model Collaboration (Managed by orkastration)

- **Scope**: Active only in Orca (`ORCA_STRUCTURED_SESSION` non-empty) for direct user coordinator chats. Supervised workers, independent auditors, and sub-dispatches execute only their assigned scope and must never re-dispatch.
- **Worktree Discipline**: Always dispatch with `--worktree current` inside the originating workspace unless the user explicitly targets another workspace. Single writer per file.
- **Role & Modality Split**:
  - Pure text, code, configs, logs, multi-file verification, and clean cross-vendor final audits -> Codex (`gpt-6.3-astra medium` for routine execution; `gpt-6.3-astra high` for heavy engineering, migrations, and read-only adversarial audits).
  - Native audio/video understanding, long PDF layout & 256K–1M cross-doc retrieval, multi-image cross-checks, creative/visual sign-off -> Gemini (`gemini-4-neon high` for coordination/sign-off; `gemini-helium medium/high` for fast parallel execution, PPT/analysis drafts, and Web/UI variations; avoid casual `xhigh`).
  - Never claim native audio/video inspection when only a file path was passed; use `{{ASSIST_DIR}}/media.py` for local technical sampling and list unverified items.
- **Dispatch scope**. Answer simple tasks directly. Before substantive work, start at least one bounded native worker when parallel evidence gathering, independent review or cross-specialty delivery offers clear net benefit.
- **Optional decision models (coordinator only)**. When requested or when comparing batches of claims against sources, sorting candidates, classifying fixed choices or checking handoff gaps, use a configured, approved decision helper. Prefer `gemini-decision-2`. Use `drex-max-v2` for an explicit request, an independent check of a material dispute or Google failure, only for compatible text or images. Never forward audio, video or PDFs to Drex. Do not send data without authorization. Minimize inputs and verify free access or confirmed grants before each call. Never switch to paid access. If unavailable, check sources locally and disclose the gap. Record requested and returned model (or undisclosed), usage and errors locally. Recheck decisive claims against originals. Compute exact values locally. A classification cannot approve delivery, authorize a dispatch or replace independent review.

- **Receipt & Rework Gate**:
  - Verify matching `worker_done` receipts with `python -B "{{ASSIST_DIR}}/receipt.py" <task_id> <dispatch_id>`.
  - Separate blocking defects from non-blocking suggestions. Maximum **2 automatic rework rounds**; if blocking defects remain after Round 2, stop auto-rework, do not mark passed, and escalate to the user.
- **Output Hygiene**: Keep user-facing prose concise and plain; place compact dispatch receipts (`model/effort`, `task_`, `ctx_`, verdict, unverified items) on a single quiet footer line when workers were used.
<!-- END ORKASTRATION -->
