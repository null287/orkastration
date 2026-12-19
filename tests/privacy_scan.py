"""Generic zero-PII, zero-secret, and zero-binary scanner for public publishing."""
import hashlib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_PATTERNS = [
    ("windows_user_path", re.compile(r"[A-Za-z]:[/\\]+Users[/\\]+[^/\s\\\"']+", re.IGNORECASE)),
    ("macos_user_path", re.compile(r"/Users/(?!<user>|example|yourname)[A-Za-z0-9._-]+/")),
    ("real_task_id", re.compile(r"\btask_[0-9a-f]{12}\b")),
    ("real_dispatch_id", re.compile(r"\bctx_[0-9a-f]{12}\b")),
    ("real_run_id", re.compile(r"\brun_[0-9a-f]{12}\b")),
    ("real_uuid_v4", re.compile(r"\b(?!00000000-0000-4000-8000-)[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b", re.IGNORECASE)),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("google_key", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("auth_header", re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}", re.IGNORECASE)),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

FORBIDDEN_EXTENSIONS = {".exe", ".dll", ".db", ".sqlite", ".gguf", ".bin", ".bak", ".pem", ".key"}


def scan(extra_terms: list[str] | None = None) -> list[str]:
    terms = [t.strip().lower() for t in (extra_terms or []) if t.strip()]
    findings = []
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or "__pycache__" in path.parts or "node_modules" in path.parts:
            continue
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        # Only the visually reviewed, redacted receipt image is allowed.
        if rel == "docs/assets/review.png" and hashlib.sha256(path.read_bytes()).hexdigest() == "a808558bb67494f2c61fa225c7e1f669a81e58706ef69d19781300fa2126cc76":
            continue
        if path.suffix.lower() in FORBIDDEN_EXTENSIONS:
            findings.append(f"[BINARY/BACKUP] {rel}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            findings.append(f"[NON-UTF8] {rel}")
            continue

        if rel != "tests/privacy_scan.py":
            for name, rx in FORBIDDEN_PATTERNS:
                for m in rx.finditer(text):
                    line_no = text.count("\n", 0, m.start()) + 1
                    findings.append(f"[{name}] {rel}:{line_no}")
        lower = text.lower()
        for term in terms:
            if term in lower:
                findings.append(f"[extra_term] {rel}")
    return findings


if __name__ == "__main__":
    env_terms = os.environ.get("PRIVACY_EXTRA_TERMS", "").split(",")
    issues = scan(env_terms)
    if issues:
        print("PRIVACY SCAN FAILED:")
        for item in issues:
            print(" ", item)
        sys.exit(1)
    print("PASS: privacy_scan.py found 0 PII/secret/binary issues across repository.")
