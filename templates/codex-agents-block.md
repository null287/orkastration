<!-- BEGIN ORCA-MULTI-MODEL-KIT -->
## Orca Multi-Model Collaboration (Managed by orca-multi-model-kit)

- **Scope**: Active only in Orca (`ORCA_STRUCTURED_SESSION` non-empty) for direct user coordinator chats. Supervised workers, independent auditors, and sub-dispatches execute only their assigned scope and must never re-dispatch.
- **Worktree Discipline**: Always dispatch with `--worktree current` inside the originating workspace unless the user explicitly targets another workspace. Single writer per file.
- **Role & Modality Split**:
  - Pure text, code, configs, logs, multi-file verification, and clean cross-vendor final audits -> Codex (`gpt-6.3-astra medium` for routine execution; `gpt-6.3-astra high` for heavy engineering, migrations, and read-only adversarial audits).
  - Native audio/video understanding, long PDF layout & 256K–1M cross-doc retrieval, multi-image cross-checks, creative/visual sign-off -> Gemini (`gemini-4-neon high` for coordination/sign-off; `gemini-helium medium/high` for fast parallel execution, PPT/analysis drafts, and Web/UI variations; avoid casual `xhigh`).
  - Never claim native audio/video inspection when only a file path was passed; use `{{ASSIST_DIR}}/media.py` for local technical sampling and list unverified items.
- **Receipt & Rework Gate**:
  - Verify matching `worker_done` receipts with `python -B "{{ASSIST_DIR}}/receipt.py" <task_id> <dispatch_id>`.
  - Separate blocking defects from non-blocking suggestions. Maximum **2 automatic rework rounds**; if blocking defects remain after Round 2, stop auto-rework, do not mark passed, and escalate to the user.
- **Output Hygiene**: Keep user-facing prose concise and plain; place compact dispatch receipts (`model/effort`, `task_`, `ctx_`, verdict, unverified items) on a single quiet footer line when workers were used.
<!-- END ORCA-MULTI-MODEL-KIT -->
