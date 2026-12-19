"""Verify a local Orca Task/Dispatch receipt (read-only, without consuming mail)."""
import argparse
import json
import os
import re
import sqlite3

from orca_paths import resolve_orca_data_dir


def workspace_of(journal, sid):
    row = journal.execute(
        "SELECT json_extract(record_json,'$.location.workspaceId') "
        "FROM agent_session_records WHERE session_id=?",
        (sid,),
    ).fetchone()
    return row[0] if row else None


def placement(db, journal, task, dispatch, caller):
    """Verify the receiving structured chat belongs to this exact coordinator."""
    def fail(reason):
        return {"placement_verified": False, "reason": reason}

    if not caller:
        return fail("unknown_origin")
    row = db.execute(
        """
        SELECT r.coordinator_orca_session_id,d.creator_orca_session_id,
               d.assignee_orca_session_id,w.worktree_id,
               json_extract(w.start_options,'$.resolvedWorktreeId'),
               json_extract(w.start_options,'$.worktree'),r.id,
               d.follow_up_of_dispatch_id,d.retry_of_dispatch_id
        FROM dispatch_contexts d JOIN runs r ON r.id=d.run_id
        JOIN worker_dispatches w ON w.dispatch_id=d.id
        JOIN tasks t ON t.id=d.task_id AND t.run_id=d.run_id
        WHERE d.task_id=? AND d.id=?
        """,
        (task, dispatch),
    ).fetchone()
    if row is None:
        return fail("unknown_dispatch")
    owner, creator, assignee, actual, resolved, selector, run, parent, retry_of = row
    if owner != caller or creator != caller:
        return fail("different_coordinator")
    expected = workspace_of(journal, caller)
    if not expected or not assignee or not actual or not resolved:
        return fail("placement_incomplete")
    if expected != actual or resolved != actual:
        return fail("different_workspace")
    if parent:
        prior = db.execute(
            """
            SELECT 1 FROM dispatch_contexts d
            JOIN worker_dispatches w ON w.dispatch_id=d.id
            WHERE d.id=? AND d.run_id=? AND d.creator_orca_session_id=?
              AND w.worktree_id=? AND d.id<>?
            """,
            (parent, run, caller, expected, dispatch),
        ).fetchone()
        if not prior or selector not in ("current", "id:" + expected):
            return fail("follow_up_mismatch")
    if retry_of:
        prior = db.execute(
            """
            SELECT 1 FROM dispatch_contexts d
            JOIN worker_dispatches w ON w.dispatch_id=d.id
            WHERE d.id=? AND d.task_id=? AND d.run_id=?
              AND d.creator_orca_session_id=? AND w.worktree_id=? AND d.id<>?
            """,
            (retry_of, task, run, caller, expected, dispatch),
        ).fetchone()
        if not prior or selector not in ("current", "id:" + expected):
            return fail("retry_mismatch")
    if not parent and not retry_of and selector != "current":
        return fail("not_current")
    if assignee == caller or workspace_of(journal, assignee) != expected:
        return fail("worker_workspace_unconfirmed")
    result = {"placement_verified": True, "run": run, "follow_up_of": parent}
    if retry_of:
        result["retry_of"] = retry_of
    return result


def verify(db, task, dispatch):
    if not re.fullmatch(r"task_[a-zA-Z0-9_-]+", task) or not re.fullmatch(r"ctx_[a-zA-Z0-9_-]+", dispatch):
        return {"verified": False, "reason": "bad_id"}
    rows = db.execute(
        """
        SELECT t.run_id,t.status,w.state,w.stage,m.read,m.body,
               json_extract(m.payload,'$.taskId'),json_extract(m.payload,'$.dispatchId'),
               json_extract(m.payload,'$.outcome'),json_extract(w.start_options,'$.agent'),
               json_extract(m.payload,'$.workerSettings.runtime.model'),
               json_extract(m.payload,'$.workerSettings.runtime.effort')
        FROM tasks t JOIN message_dispatch_provenance p ON p.task_id=t.id
        JOIN worker_dispatches w ON w.dispatch_id=p.dispatch_id
        JOIN messages m ON m.id=p.message_id AND m.run_id=t.run_id
        WHERE t.id=? AND w.dispatch_id=? AND m.type='worker_done' LIMIT 2
        """,
        (task, dispatch),
    ).fetchall()
    if len(rows) != 1:
        return {
            "verified": False,
            "reason": "missing_or_ambiguous_report",
            "report_count": "multiple" if rows else "zero",
        }
    run, status, state, stage, seen, body, tid, did, outcome, agent, model, effort = rows[0]
    result = dict(
        run=run,
        task=task,
        dispatch=dispatch,
        agent=agent,
        runtime_model=model,
        effort=effort,
        outcome=outcome,
        verified=False,
        content_review="required",
    )
    for ok, reason in [
        ((task, dispatch) == (tid, did), "id_mismatch"),
        (outcome == "succeeded", "worker_not_successful"),
        ((status, state, stage) == ("completed", "succeeded", "settled"), "unsettled"),
        (bool(seen), "unread"),
        (isinstance(body, str) and bool(body.strip()), "empty_report"),
    ]:
        if not ok:
            return {**result, "reason": reason}
    return {**result, "verified": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("dispatch")
    parser.add_argument(
        "--placement-only",
        action="store_true",
        help="Check workspace identity only. Does not establish completion.",
    )
    args = parser.parse_args()
    stage = "open_orchestration"
    try:
        data_dir = resolve_orca_data_dir()
        path = data_dir / "orchestration.db"
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            db.execute("PRAGMA query_only=ON")
            stage = "open_journal"
            journal = sqlite3.connect(
                (data_dir / "agent-session-domain.db").as_uri() + "?mode=ro",
                uri=True,
                timeout=2,
            )
            try:
                journal.execute("PRAGMA query_only=ON")
                stage = "placement"
                result = placement(
                    db,
                    journal,
                    args.task,
                    args.dispatch,
                    os.environ.get("ORCA_AGENT_SESSION_ID"),
                )
                if not args.placement_only and result["placement_verified"]:
                    stage = "verify"
                    result.update(verify(db, args.task, args.dispatch))
            finally:
                journal.close()
        finally:
            db.close()
    except (sqlite3.Error, OSError, KeyError, ValueError) as error:
        result = dict(
            verified=False,
            reason="unavailable",
            error=type(error).__name__,
            stage=stage,
            sqlite_error=getattr(error, "sqlite_errorname", None),
        )
    print(json.dumps(result, ensure_ascii=True))
    key = "placement_verified" if args.placement_only else "verified"
    return 0 if result.get(key) else 1


if __name__ == "__main__":
    raise SystemExit(main())
