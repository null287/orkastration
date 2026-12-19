"""Derive de-identified task statistics on demand. Read-only, never writes to Orca."""
import argparse
from contextlib import closing
import hashlib
import json
import sqlite3
from statistics import median
from uuid import UUID

from orca_paths import resolve_orca_data_dir


def summarize(db, ids, anonymize=False):
    results = []
    for sid in dict.fromkeys(str(UUID(i)) for i in ids):
        label = hashlib.sha256(sid.encode("utf-8")).hexdigest()[:12] if anonymize else sid
        meta = db.execute(
            """SELECT json_extract(record_json,'$.provider'),
                      json_extract(record_json,'$.options.model'),
                      json_extract(record_json,'$.options.effort')
               FROM agent_session_records WHERE session_id=?""",
            (sid,),
        ).fetchone()
        if not meta:
            results.append(dict(session=label, status="not_found"))
            continue
        turns = db.execute(
            """SELECT item_id,
                      json_extract(payload_json,'$.body.durationMs'),
                      json_extract(payload_json,'$.body.outcome'),
                      json_extract(payload_json,'$.body.state')
               FROM journal_items
               WHERE session_id=? AND root=1 AND kind='turn'
               ORDER BY ordinal""",
            (sid,),
        ).fetchall()
        tools = db.execute(
            """SELECT turn_item_id, count(*)
               FROM journal_items
               WHERE session_id=? AND kind='tool-call' AND root=1
               GROUP BY turn_item_id""",
            (sid,),
        ).fetchall()
        times = [
            ms for _, ms, _, state in turns
            if isinstance(ms, (int, float)) and ms >= 0 and state == "completed"
        ]
        tool_map = dict(tools)
        results.append(
            dict(
                session=label,
                provider=meta[0],
                configured_model=meta[1],
                configured_effort=meta[2],
                turns=len(turns),
                successful_turns=sum(t[2] == "success" for t in turns),
                tool_calls=sum(v for _, v in tools),
                median_ms=median(times) if times else None,
                status=(turns[-1][2] or turns[-1][3]) if turns else "unverified",
                latest_tools=tool_map.get(turns[-1][0], 0) if turns and None not in tool_map else None,
            )
        )
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="+", type=UUID)
    ap.add_argument(
        "--anonymize",
        action="store_true",
        help="Hash session UUIDs in output for safe sharing.",
    )
    args = ap.parse_args()
    path = resolve_orca_data_dir() / "agent-session-domain.db"
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            db.execute("PRAGMA query_only=ON")
            print(json.dumps(summarize(db, map(str, args.ids), anonymize=args.anonymize)))
    except (sqlite3.Error, OSError):
        ap.exit(1, "Orca metrics unavailable. Verify ORCA_USER_DATA_PATH or local Orca installation.\n")


if __name__ == "__main__":
    main()
