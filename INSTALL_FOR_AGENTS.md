# Agent Installation Guide (`INSTALL_FOR_AGENTS.md`)

> **Audience**: AI agents running inside Orca (Antigravity, Codex, Claude Code, etc.) when a user shares this **Orkastration** (`我靠协作`) GitHub repository URL (`README.md` / `README.zh-CN.md`) and asks you to install the multi-model collaboration architecture.

Follow these steps strictly in order. Do not skip backups, do not overwrite unrelated user rules, and do not enable paid upgrades or third-party binaries without explicit user confirmation.

---

## Optional decision support

Install only the routing instructions. This package does not supply decision clients, credentials, local weights or API access. Leave existing accounts and billing untouched. If no approved helper exists, use local checks. Report helper availability separately from doctor results. Only claim a live connection after verifying a real response to an authorized test.

## Prerequisites
- **Python >= 3.10** (standard library only; no `pip install` needed).
- **Node.js >= 20** (only required if enabling optional `adapters/mcp-gateway` or `adapters/mcp-apps-kit`).

## Step 1: Clone Into a Clean User Directory

Clone this repository into `~/.orkastration` (or another directory chosen by the user):

- **macOS / Linux**:
  ```bash
  git clone https://github.com/null287/orkastration.git "$HOME/.orkastration"
  ```
- **Windows (PowerShell)**:
  ```powershell
  git clone https://github.com/null287/orkastration.git "$HOME\.orkastration"
  ```

If the directory already exists and is clean, pull the latest verified commit instead of deleting user data.

## Step 2: Detect Installed Tools & Preview Changes (Read-Only)

Run detection and dry-run preview BEFORE writing any files:

```bash
python3 "$HOME/.orkastration/scripts/install.py" --detect
python3 "$HOME/.orkastration/scripts/install.py" --dry-run
```

*(On Windows PowerShell, use `python "$HOME\.orkastration\scripts\install.py" ...`.)*

Check the JSON output:
- Which CLIs are present (`orca`, `agy`, `codex`, `claude`, `node`, `ffmpeg`).
- Which target rule files will be created or updated.
- Confirm whether the user wants the **core kit only** (default) or also wants optional adapters (`--with-gateway` for MCPJungle lazy bridge, `--with-mcp-apps` for SEP-1865 interactive cards).

## Step 3: Execute Safe Installation (With Automatic Backup)

Once the user approves the preview (or has already explicitly asked to install):

```bash
python3 "$HOME/.orkastration/scripts/install.py" --install
```

What `--install` does safely:
1. Saves timestamped backups of every target file into `~/.orkastration/backups/<timestamp>/` before touching anything.
2. Installs `~/.gemini/config/rules/orkastration.md` (if Antigravity config exists or `--all-hosts` is passed) with `{{ASSIST_DIR}}` automatically resolved to the user's real cloned path.
3. Appends or updates ONLY the delimited `<!-- BEGIN ORKASTRATION --> ... <!-- END ORKASTRATION -->` block inside `~/.codex/AGENTS.md` (if Codex config exists or `--all-hosts` is passed), preserving all existing user instructions and exact newline bytes outside the markers.
4. Optionally prints copy-ready MCP config snippets when `--with-gateway` or `--with-mcp-apps` is passed (never silently overwrites secrets in `mcp_config.json` or `config.toml`).

## Step 4: Verify Installation With `doctor.py`

Run the built-in health check:

```bash
python3 "$HOME/.orkastration/scripts/doctor.py"
```

Report the exact result to the user:
- Passed checks (installed rules, script syntax, Orca CLI reachability, helper paths).
- Warnings or skipped optional components (e.g., `ffmpeg` not installed, optional MCP adapters not enabled).
- Remind the user that **new Orca chats** will automatically load the installed multi-model collaboration rules, and give the one-command rollback (`install.py --uninstall`).

## Step 5 (Optional): Run a 10-Second Read-Only Smoke Test

If the user wants live confirmation inside Orca (`ORCA_STRUCTURED_SESSION` is set), dispatch one minimal read-only worker in the current workspace (`--worktree current`), wait for `worker_done`, and verify with:

```bash
python3 "$HOME/.orkastration/src/assist/receipt.py" <task_id> <dispatch_id>
```

*(When sharing session latency metrics externally, pass `--anonymize` to `src/assist/stats.py` so session UUIDs are hashed. Note: `receipt.py`, `stats.py`, and `media.py` are strictly read-only; `feedback.py` is read-only when querying and only writes project-local acceptance receipts under `work/orca-acceptance/` when `--reviewed` is explicitly passed.)*

## Rollback / Uninstall

To cleanly remove all installed rule files and marked blocks:

```bash
python3 "$HOME/.orkastration/scripts/install.py" --uninstall
```

*(Note: if upgrading from an earlier pre-rename checkout, run the previous checkout's `--uninstall` first so legacy rule files or markers are cleanly removed before installing Orkastration.)*
