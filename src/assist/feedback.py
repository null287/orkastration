"""Read and record scoped independent acceptance receipts on demand. No prompt storage."""
import argparse
from contextlib import closing
import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path
from statistics import median
from uuid import UUID

from orca_paths import resolve_orca_data_dir
from stats import summarize


def compare(rows, task):
    groups = defaultdict(list)
    seen = set()
    for r in rows:
        if r.get("task") != task or r.get("synthetic", False):
            continue
        sid = str(UUID(r["session"]))
        if sid in seen:
            continue
        seen.add(sid)
        if r.get("verdict") not in ("passed", "failed", "blocked"):
            continue
        if not r.get("independent") or not r.get("evidence"):
            continue
        groups[(r["provider"], r["model"], r["effort"])].append(r)
    result = []
    for key, group in groups.items():
        valid = [r for r in group if r["verdict"] != "blocked"]
        n = len(valid)
        first = sum(r["verdict"] == "passed" and r.get("reworks") == 0 for r in valid)
        times = [
            r["elapsed_ms"]
            for r in valid
            if isinstance(r.get("elapsed_ms"), (float, int)) and r["elapsed_ms"] > 0
        ]
        known = [
            r["reworks"]
            for r in valid
            if isinstance(r.get("reworks"), int) and r["reworks"] >= 0
        ]
        result.append(
            dict(
                provider=key[0],
                model=key[1],
                effort=key[2],
                samples=n,
                blocked=len(group) - n,
                first_pass=first / n if n and len(known) == n else None,
                reworks=sum(known) if len(known) == n else None,
                median_ms=median(times) if times else None,
                eligible=n >= 5 and len(known) == n and len(times) == n,
            )
        )
    ranked = sorted(
        (x for x in result if x["eligible"]),
        key=lambda x: (-x["first_pass"], x["median_ms"]),
    )
    return dict(task=task, measured=result, tiebreak=ranked[0] if len(ranked) >= 2 else None)


def record(root, task, session, proof, verdict, reworks):
    """Only an independent reviewer supplies the verdict; never infer from exit code."""
    root = root.resolve(strict=True)
    proof = (root / proof).resolve(strict=True)
    if not proof.is_relative_to(root) or not proof.is_file() or proof.stat().st_size > 8_000_000:
        raise ValueError("Expected compact in-project evidence file")
    sid = str(UUID(session))
    if not re.fullmatch(r"[a-z0-9_-]{1,64}", task) or reworks < 0:
        raise ValueError("Invalid task type or rework count")
    path = resolve_orca_data_dir() / "agent-session-domain.db"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.execute("PRAGMA query_only=ON")
        r = summarize(db, [sid])[0]
        if r["status"] == "not_found" or (verdict == "passed" and r["status"] != "success"):
            raise ValueError("Missing completed session")
        elapsed = db.execute(
            """SELECT sum(json_extract(payload_json,'$.body.durationMs'))
               FROM journal_items
               WHERE root=1 AND kind='turn' AND session_id=?""",
            (sid,),
        ).fetchone()[0]
    folder = root / "work" / "orca-acceptance"
    folder.mkdir(parents=True, exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError("Refusing redirected receipt path")
    receipt = dict(
        task=task,
        session=sid,
        evidence=proof.relative_to(root).as_posix(),
        independent=True,
        provider=r["provider"],
        model=r["configured_model"],
        effort=r["configured_effort"],
        evidence_sha256=hashlib.sha256(proof.read_bytes()).hexdigest(),
        elapsed_ms=elapsed,
        reworks=reworks,
        verdict=verdict,
        tool_calls=r["tool_calls"],
    )
    with (folder / (sid + ".json")).open("x", encoding="utf8") as f:
        json.dump(receipt, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("project", type=Path)
    parser.add_argument("--reviewed", metavar="SESSION_UUID")
    parser.add_argument("--proof")
    parser.add_argument("--verdict", choices=["passed", "failed", "blocked"])
    parser.add_argument("--reworks", type=int)
    a = parser.parse_args()
    root = a.project.resolve(strict=True)
    if a.reviewed:
        if not a.proof or not a.verdict or a.reworks is None:
            parser.error("An independent verdict, rework count and evidence are required")
        record(root, a.task, a.reviewed, a.proof, a.verdict, a.reworks)
    rows = []
    acc_dir = root / "work" / "orca-acceptance"
    if acc_dir.exists():
        for f in acc_dir.glob("*.json"):
            if not f.resolve().is_relative_to(root) or f.stat().st_size > 65536:
                continue
            try:
                r = json.loads(f.read_text(encoding="utf-8-sig"))
                if not isinstance(r, dict) or str(UUID(r["session"])) != f.stem or r["task"] != a.task:
                    continue
                proof = (root / r["evidence"]).resolve()
                if (
                    proof.is_relative_to(root)
                    and proof.is_file()
                    and proof != f.resolve()
                    and proof.stat().st_size <= 8_000_000
                    and hashlib.sha256(proof.read_bytes()).hexdigest() == r["evidence_sha256"]
                    and all(isinstance(r[k], str) for k in ["provider", "model"])
                    and isinstance(r["effort"], (str, type(None)))
                ):
                    rows.append(r)
            except (ValueError, KeyError, TypeError, OSError, AttributeError):
                continue
    print(json.dumps(compare(rows, a.task), ensure_ascii=False))


if __name__ == "__main__":
    main()
