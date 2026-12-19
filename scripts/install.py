"""Cross-platform, backup-first installer for Orkastration."""
import argparse
import datetime
import json
import platform
import re
import shutil
import sys
from pathlib import Path

BEGIN_MARKER = "<!-- BEGIN ORKASTRATION -->"
END_MARKER = "<!-- END ORKASTRATION -->"
SEP_TAG_RE = re.compile(r"<!-- ORCA-SEP:(\d+):(\d+) -->")
MANAGED_FILE_MARKER = "<!-- MANAGED-BY: orkastration -->"
KIT_ROOT = Path(__file__).resolve().parents[1]
ASSIST_DIR = (KIT_ROOT / "src" / "assist").resolve()
TEMPLATES_DIR = KIT_ROOT / "templates"


def detect_env(home: Path) -> dict:
    clis = {
        name: shutil.which(name) is not None
        for name in ("orca", "agy", "codex", "claude", "python", "python3", "node", "npm", "ffmpeg", "gh")
    }
    hosts = {
        "antigravity_dir_exists": (home / ".gemini").exists(),
        "codex_dir_exists": (home / ".codex").exists(),
        "orca_bot_dir_exists": (home / ".orca" / "bots").exists(),
    }
    return {
        "os": platform.system(),
        "python": sys.version.split()[0],
        "kit_root": str(KIT_ROOT),
        "assist_dir": str(ASSIST_DIR),
        "home": str(home),
        "clis": clis,
        "hosts": hosts,
    }


def render_template(name: str) -> str:
    raw = (TEMPLATES_DIR / name).read_text(encoding="utf-8")
    return raw.replace("{{ASSIST_DIR}}", ASSIST_DIR.as_posix())


def read_raw_utf8(path: Path) -> str:
    """Read UTF-8 text without normalizing CRLF/LF bytes."""
    return path.read_bytes().decode("utf-8")


def write_raw_utf8(path: Path, text: str) -> None:
    """Write UTF-8 text preserving exact newline bytes."""
    path.write_bytes(text.encode("utf-8"))


def validate_markers(text: str) -> tuple[int, int] | None:
    """Return (begin_idx, end_idx_exclusive) if a single valid block exists, None if absent, or raise ValueError."""
    begins = [m.start() for m in re.finditer(re.escape(BEGIN_MARKER), text)]
    ends = [m.end() for m in re.finditer(re.escape(END_MARKER), text)]
    if not begins and not ends:
        return None
    if len(begins) != 1 or len(ends) != 1 or begins[0] >= ends[0]:
        raise ValueError(
            "Malformed or duplicate ORKASTRATION markers detected; refusing to modify file to protect existing rules."
        )
    return begins[0], ends[0]


def format_managed_block(block: str, nl: str, pre_len: int, post_len: int) -> str:
    normalized = block.strip("\r\n").replace("\r\n", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != BEGIN_MARKER or lines[-1] != END_MARKER:
        raise ValueError("Template block missing required BEGIN/END markers")
    sep_line = f"<!-- ORCA-SEP:{pre_len}:{post_len} -->"
    return nl.join([lines[0], sep_line, *lines[1:]])


def upsert_marked_block(existing: str, block: str) -> str:
    span = validate_markers(existing)
    nl = "\r\n" if "\r\n" in existing else "\n"
    if span is not None:
        start, end = span
        existing_block = existing[start:end]
        m = SEP_TAG_RE.search(existing_block)
        pre_len, post_len = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        formatted = format_managed_block(block, nl, pre_len, post_len)
        return existing[:start] + formatted + existing[end:]

    if not existing:
        sep = ""
    elif existing.endswith(nl + nl):
        sep = ""
    elif existing.endswith(nl):
        sep = nl
    else:
        sep = nl + nl
    trail = nl
    formatted = format_managed_block(block, nl, len(sep), len(trail))
    return existing + sep + formatted + trail


def remove_marked_block(existing: str) -> tuple[str, bool]:
    span = validate_markers(existing)
    if span is None:
        return existing, False
    start, end = span
    existing_block = existing[start:end]
    m = SEP_TAG_RE.search(existing_block)
    before = existing[:start]
    after = existing[end:]
    if m:
        pre_len, post_len = int(m.group(1)), int(m.group(2))
        if pre_len > 0 and len(before) >= pre_len and set(before[-pre_len:]) <= {"\r", "\n"}:
            before = before[:-pre_len]
        if post_len > 0 and len(after) >= post_len and set(after[:post_len]) <= {"\r", "\n"}:
            after = after[post_len:]
    else:
        if after.startswith("\r\n"):
            after = after[2:]
        elif after.startswith("\n"):
            after = after[1:]
    return before + after, True


def plan_targets(home: Path, all_hosts: bool) -> list[dict]:
    actions = []
    if all_hosts or (home / ".gemini").exists() or shutil.which("agy"):
        actions.append(
            {
                "host": "antigravity",
                "mode": "write_file",
                "path": home / ".gemini" / "config" / "rules" / "orkastration.md",
                "template": "orkastration.md",
            }
        )
    if all_hosts or (home / ".codex").exists() or shutil.which("codex"):
        actions.append(
            {
                "host": "codex",
                "mode": "marked_block",
                "path": home / ".codex" / "AGENTS.md",
                "template": "codex-agents-block.md",
            }
        )
    return actions


def backup_file(target: Path, backup_dir: Path) -> str | None:
    if not target.exists():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    safe_name = target.name + ".bak"
    dest = backup_dir / safe_name
    counter = 1
    while dest.exists():
        dest = backup_dir / f"{target.name}.{counter}.bak"
        counter += 1
    shutil.copy2(target, dest)
    return str(dest)


def run_install(
    home: Path,
    dry_run: bool,
    all_hosts: bool,
    with_gateway: bool,
    with_mcp_apps: bool,
    backup_dir_override: Path | None = None,
    force: bool = False,
) -> dict:
    actions = plan_targets(home, all_hosts)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    backup_dir = backup_dir_override.resolve() if backup_dir_override else (KIT_ROOT / "backups" / stamp)
    results = []

    # Phase 1: pre-validate ALL targets before mutating any file on disk.
    prepared = []
    for act in actions:
        target: Path = act["path"]
        content = render_template(act["template"])
        if target.exists():
            existing_text = read_raw_utf8(target)
            if act["mode"] == "write_file" and MANAGED_FILE_MARKER not in existing_text and not force:
                raise ValueError(
                    f"Refusing to overwrite unmanaged file '{target}'. Re-run with --force only if you want to replace it."
                )
            if act["mode"] == "marked_block":
                validate_markers(existing_text)
        prepared.append((act, target, content))

    # Phase 2: back up ALL existing targets BEFORE writing any file on disk.
    backups: list[str | None] = []
    for _act, target, _content in prepared:
        backups.append(None if dry_run else backup_file(target, backup_dir))

    # Phase 3: apply (or report dry-run plan) only after all preflight checks & backups succeeded.
    for (act, target, content), backup_path in zip(prepared, backups):
        entry = {
            "host": act["host"],
            "mode": act["mode"],
            "path": str(target),
            "existed": target.exists(),
            "backup": backup_path,
            "status": "planned" if dry_run else "pending",
        }
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            if act["mode"] == "write_file":
                write_raw_utf8(target, content)
            else:
                old = read_raw_utf8(target) if target.exists() else ""
                new_text = upsert_marked_block(old, content)
                write_raw_utf8(target, new_text)
            entry["status"] = "installed"
        results.append(entry)

    snippets = {}
    if with_gateway:
        bridge = (KIT_ROOT / "adapters" / "mcp-gateway" / "lazy-bridge.mjs").resolve().as_posix()
        snippets["mcp-gateway"] = {
            "note": "Run 'npm install' in adapters/mcp-gateway first, then add this entry to your MCP config.",
            "gemini_mcp_config_entry": {
                "mcpjungle-lazy": {
                    "command": "node",
                    "args": [bridge],
                    "env": {"MCPJUNGLE_URL": "http://127.0.0.1:8089"},
                }
            },
        }
    if with_mcp_apps:
        srv = (KIT_ROOT / "adapters" / "mcp-apps-kit" / "server.mjs").resolve().as_posix()
        snippets["mcp-apps-kit"] = {
            "note": "Run 'npm install' in adapters/mcp-apps-kit first, then add this entry to Codex/Claude MCP config.",
            "mcp_server_entry": {
                "mcp-apps-kit": {"command": "node", "args": [srv]}
            },
        }

    return {
        "dry_run": dry_run,
        "backup_dir": str(backup_dir) if (not dry_run and any(r["backup"] for r in results)) else None,
        "actions": results,
        "optional_snippets": snippets,
    }


def run_uninstall(home: Path, dry_run: bool) -> dict:
    agy_rule = home / ".gemini" / "config" / "rules" / "orkastration.md"
    codex_agents = home / ".codex" / "AGENTS.md"

    # Phase 1: pre-validate ALL targets before deleting or modifying any file.
    agy_action = None
    if agy_rule.exists():
        text = read_raw_utf8(agy_rule)
        agy_action = "delete" if MANAGED_FILE_MARKER in text else "skip"

    codex_updated = None
    if codex_agents.exists():
        old = read_raw_utf8(codex_agents)
        updated, changed = remove_marked_block(old)
        if changed:
            codex_updated = updated

    # Phase 2: apply uninstall changes only after all validations passed.
    removed = []
    if agy_action == "delete":
        if not dry_run:
            agy_rule.unlink()
        removed.append({"path": str(agy_rule), "action": "would_delete" if dry_run else "deleted"})
    elif agy_action == "skip":
        removed.append({"path": str(agy_rule), "action": "skipped_unowned_file"})

    if codex_updated is not None:
        if not dry_run:
            write_raw_utf8(codex_agents, codex_updated)
        removed.append({"path": str(codex_agents), "action": "would_strip_block" if dry_run else "stripped_block"})

    return {"dry_run": dry_run, "changes": removed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--detect", action="store_true", help="Detect OS, CLIs, and target host directories.")
    group.add_argument("--dry-run", action="store_true", help="Preview installation changes without writing.")
    group.add_argument("--install", action="store_true", help="Back up existing files and install rules.")
    group.add_argument("--uninstall", action="store_true", help="Remove installed rule files and marked blocks.")
    parser.add_argument("--all-hosts", action="store_true", help="Install templates for both Antigravity and Codex.")
    parser.add_argument("--with-gateway", action="store_true", help="Print MCPJungle lazy-bridge config snippet.")
    parser.add_argument("--with-mcp-apps", action="store_true", help="Print MCP Apps kit config snippet.")
    parser.add_argument("--force", action="store_true", help="Allow overwriting an existing unmanaged rule file (still backed up).")
    parser.add_argument("--backup-dir", type=Path, default=None, help="Override backup directory path.")
    parser.add_argument("--home", type=Path, default=None, help="Override target home directory (for testing).")
    args = parser.parse_args()

    home = args.home.resolve() if args.home else Path.home()
    try:
        if args.detect:
            out = detect_env(home)
        elif args.dry_run:
            out = run_install(home, True, args.all_hosts, args.with_gateway, args.with_mcp_apps, args.backup_dir, args.force)
        elif args.install:
            out = run_install(home, False, args.all_hosts, args.with_gateway, args.with_mcp_apps, args.backup_dir, args.force)
        else:
            out = run_uninstall(home, False)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False))
        return 1

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
