"""Read-only readiness check for an installed orca-multi-model-kit setup."""
import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]
ASSIST_DIR = KIT_ROOT / "src" / "assist"
BEGIN_MARKER = "<!-- BEGIN ORCA-MULTI-MODEL-KIT -->"
END_MARKER = "<!-- END ORCA-MULTI-MODEL-KIT -->"
MANAGED_FILE_MARKER = "<!-- MANAGED-BY: orca-multi-model-kit -->"


def check_py_syntax(paths: list[Path]) -> list[dict]:
    results = []
    for p in paths:
        try:
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            results.append({"file": p.name, "ok": True})
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            results.append({"file": p.name, "ok": False, "error": str(exc)})
    return results


def check_orca_cli() -> dict:
    exe = shutil.which("orca")
    if not exe:
        return {"installed": False, "reachable": False}
    try:
        proc = subprocess.run([exe, "status", "--json"], capture_output=True, text=True, timeout=8)
        if proc.returncode == 0 and proc.stdout.strip().startswith("{"):
            data = json.loads(proc.stdout)
            return {"installed": True, "reachable": bool(data.get("ok"))}
        return {"installed": True, "reachable": False, "exit_code": proc.returncode}
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return {"installed": True, "reachable": False, "error": type(exc).__name__}


def inspect_codex_block(text: str) -> dict:
    begins = [m.start() for m in re.finditer(re.escape(BEGIN_MARKER), text)]
    ends = [m.end() for m in re.finditer(re.escape(END_MARKER), text)]
    if not begins and not ends:
        return {"installed": False, "malformed": False}
    if len(begins) != 1 or len(ends) != 1 or begins[0] >= ends[0]:
        return {"installed": False, "malformed": True}
    inner = text[begins[0] + len(BEGIN_MARKER):ends[0] - len(END_MARKER)]
    inner_clean = re.sub(r"<!--\s*ORCA-SEP:\d+:\d+\s*-->", "", inner).strip()
    if not inner_clean or "{{ASSIST_DIR}}" in inner_clean:
        return {"installed": False, "malformed": True}
    return {"installed": True, "malformed": False}


def run_doctor(home: Path) -> dict:
    py_files = sorted(ASSIST_DIR.glob("*.py")) + sorted((KIT_ROOT / "scripts").glob("*.py"))
    compile_checks = check_py_syntax(py_files)

    agy_rule = home / ".gemini" / "config" / "rules" / "orca-multi-model.md"
    codex_agents = home / ".codex" / "AGENTS.md"

    agy_text = agy_rule.read_bytes().decode("utf-8") if agy_rule.exists() else ""
    codex_text = codex_agents.read_bytes().decode("utf-8") if codex_agents.exists() else ""

    agy_installed = (
        agy_rule.exists()
        and MANAGED_FILE_MARKER in agy_text
        and "{{ASSIST_DIR}}" not in agy_text
    )
    codex_state = inspect_codex_block(codex_text) if codex_agents.exists() else {"installed": False, "malformed": False}
    codex_installed = codex_state["installed"]
    has_corruption = codex_state["malformed"]

    report = {
        "ok": all(c["ok"] for c in compile_checks) and (agy_installed or codex_installed) and not has_corruption,
        "kit_root": str(KIT_ROOT),
        "python": sys.version.split()[0],
        "orca": check_orca_cli(),
        "rules": {
            "antigravity_rule": {"path": str(agy_rule), "installed": agy_installed},
            "codex_agents_block": {
                "path": str(codex_agents),
                "installed": codex_installed,
                "malformed": codex_state["malformed"],
            },
        },
        "scripts": compile_checks,
        "optional": {
            "node_available": shutil.which("node") is not None,
            "ffmpeg_available": shutil.which("ffmpeg") is not None,
            "gateway_deps_installed": (KIT_ROOT / "adapters" / "mcp-gateway" / "node_modules").exists(),
            "mcp_apps_deps_installed": (KIT_ROOT / "adapters" / "mcp-apps-kit" / "node_modules").exists(),
        },
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=None, help="Override target home directory (for testing).")
    args = parser.parse_args()
    home = args.home.resolve() if args.home else Path.home()
    report = run_doctor(home)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
