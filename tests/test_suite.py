"""Synthetic end-to-end tests for assist scripts, installer, and doctor."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSIST = ROOT / "src" / "assist"
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(ASSIST))

import feedback  # noqa: E402
import orca_paths  # noqa: E402
import receipt  # noqa: E402
import stats  # noqa: E402


def make_synthetic_dbs(base: Path):
    orch = sqlite3.connect(base / "orchestration.db")
    orch.executescript(
        """
        CREATE TABLE runs(id TEXT PRIMARY KEY, coordinator_orca_session_id TEXT);
        CREATE TABLE tasks(id TEXT PRIMARY KEY, run_id TEXT, status TEXT);
        CREATE TABLE dispatch_contexts(
            id TEXT PRIMARY KEY, run_id TEXT, task_id TEXT,
            creator_orca_session_id TEXT, assignee_orca_session_id TEXT,
            follow_up_of_dispatch_id TEXT, retry_of_dispatch_id TEXT
        );
        CREATE TABLE worker_dispatches(
            dispatch_id TEXT PRIMARY KEY, worktree_id TEXT,
            state TEXT, stage TEXT, start_options TEXT
        );
        CREATE TABLE messages(
            id TEXT PRIMARY KEY, run_id TEXT, type TEXT,
            read INTEGER, body TEXT, payload TEXT
        );
        CREATE TABLE message_dispatch_provenance(
            task_id TEXT, dispatch_id TEXT, message_id TEXT
        );
        """
    )
    journal = sqlite3.connect(base / "agent-session-domain.db")
    journal.executescript(
        """
        CREATE TABLE agent_session_records(session_id TEXT PRIMARY KEY, record_json TEXT);
        CREATE TABLE journal_items(
            session_id TEXT, item_id TEXT, turn_item_id TEXT,
            root INTEGER, kind TEXT, ordinal INTEGER, payload_json TEXT
        );
        """
    )

    ws = "ws-demo-0001::/workspace/demo"
    coord = "00000000-0000-4000-8000-000000000001"
    worker1 = "00000000-0000-4000-8000-000000000002"
    worker2 = "00000000-0000-4000-8000-000000000003"
    other_coord = "00000000-0000-4000-8000-000000000099"

    journal.executemany(
        "INSERT INTO agent_session_records VALUES(?,?)",
        [
            (coord, json.dumps({"location": {"workspaceId": ws}, "provider": "antigravity", "options": {"model": "gemini-4-neon", "effort": "high"}})),
            (worker1, json.dumps({"location": {"workspaceId": ws}, "provider": "codex", "options": {"model": "gpt-6.3-astra", "effort": "high"}})),
            (worker2, json.dumps({"location": {"workspaceId": ws}, "provider": "codex", "options": {"model": "gpt-6.3-astra", "effort": "medium"}})),
            (other_coord, json.dumps({"location": {"workspaceId": "ws-other"}, "provider": "antigravity", "options": {}})),
        ],
    )
    journal.executemany(
        "INSERT INTO journal_items VALUES(?,?,?,?,?,?,?)",
        [
            (worker1, "t1", None, 1, "turn", 1, json.dumps({"body": {"durationMs": 4200, "outcome": "success", "state": "completed"}})),
            (worker1, "tc1", "t1", 1, "tool-call", 2, "{}"),
        ],
    )

    orch.execute("INSERT INTO runs VALUES(?,?)", ("run_demo1", coord))
    orch.execute("INSERT INTO tasks VALUES(?,?,?)", ("task_demo1", "run_demo1", "completed"))
    orch.execute("INSERT INTO tasks VALUES(?,?,?)", ("task_demo2", "run_demo1", "completed"))
    orch.execute(
        "INSERT INTO dispatch_contexts VALUES(?,?,?,?,?,?,?)",
        ("ctx_demo1", "run_demo1", "task_demo1", coord, worker1, None, None),
    )
    orch.execute(
        "INSERT INTO dispatch_contexts VALUES(?,?,?,?,?,?,?)",
        ("ctx_retry1", "run_demo1", "task_demo1", coord, worker2, None, "ctx_demo1"),
    )
    orch.execute(
        "INSERT INTO worker_dispatches VALUES(?,?,?,?,?)",
        ("ctx_demo1", ws, "succeeded", "settled", json.dumps({"agent": "codex", "worktree": "current", "resolvedWorktreeId": ws})),
    )
    orch.execute(
        "INSERT INTO worker_dispatches VALUES(?,?,?,?,?)",
        ("ctx_retry1", ws, "succeeded", "settled", json.dumps({"agent": "codex", "worktree": "id:" + ws, "resolvedWorktreeId": ws})),
    )
    payload1 = json.dumps({"taskId": "task_demo1", "dispatchId": "ctx_demo1", "outcome": "succeeded", "workerSettings": {"runtime": {"model": "gpt-6.3-astra", "effort": "high"}}})
    payload2 = json.dumps({"taskId": "task_demo1", "dispatchId": "ctx_retry1", "outcome": "succeeded", "workerSettings": {"runtime": {"model": "gpt-6.3-astra", "effort": "medium"}}})
    orch.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)", ("msg_1", "run_demo1", "worker_done", 1, "All checks passed.", payload1))
    orch.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)", ("msg_2", "run_demo1", "worker_done", 1, "Retry passed.", payload2))
    orch.execute("INSERT INTO message_dispatch_provenance VALUES(?,?,?)", ("task_demo1", "ctx_demo1", "msg_1"))
    orch.execute("INSERT INTO message_dispatch_provenance VALUES(?,?,?)", ("task_demo1", "ctx_retry1", "msg_2"))
    orch.commit()
    journal.commit()
    return orch, journal, coord, other_coord, worker1


def test_receipt_stats_feedback():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        orch, journal, coord, other_coord, worker1 = make_synthetic_dbs(base)
        try:
            p_ok = receipt.placement(orch, journal, "task_demo1", "ctx_demo1", coord)
            assert p_ok["placement_verified"] is True
            v_ok = receipt.verify(orch, "task_demo1", "ctx_demo1")
            assert v_ok["verified"] is True and v_ok["runtime_model"] == "gpt-6.3-astra"

            p_retry = receipt.placement(orch, journal, "task_demo1", "ctx_retry1", coord)
            assert p_retry["placement_verified"] is True and p_retry["retry_of"] == "ctx_demo1"

            p_wrong = receipt.placement(orch, journal, "task_demo1", "ctx_demo1", other_coord)
            assert p_wrong["placement_verified"] is False and p_wrong["reason"] == "different_coordinator"

            s_anon = stats.summarize(journal, [worker1], anonymize=True)
            assert len(s_anon) == 1 and s_anon[0]["session"] != worker1 and s_anon[0]["median_ms"] == 4200
        finally:
            orch.close()
            journal.close()

        proj = base / "proj"
        proj.mkdir()
        proof = proj / "proof.txt"
        proof.write_text("independent verification ok", encoding="utf-8")
        old_env = os.environ.get("ORCA_USER_DATA_PATH")
        os.environ["ORCA_USER_DATA_PATH"] = str(base)
        try:
            assert orca_paths.resolve_orca_data_dir() == base
            feedback.record(proj, "code_audit", worker1, "proof.txt", "passed", 0)
            saved = proj / "work" / "orca-acceptance" / f"{worker1}.json"
            assert saved.exists()
        finally:
            if old_env is None:
                os.environ.pop("ORCA_USER_DATA_PATH", None)
            else:
                os.environ["ORCA_USER_DATA_PATH"] = old_env
    print("PASS: receipt.py, stats.py, feedback.py, orca_paths.py")


def test_install_doctor_uninstall():
    with tempfile.TemporaryDirectory() as td:
        fake_home = Path(td) / "home"
        test_backups = Path(td) / "test-backups"
        codex_dir = fake_home / ".codex"
        codex_dir.mkdir(parents=True)
        existing_agents = codex_dir / "AGENTS.md"
        original_user_bytes = b"  # My Personal Rules\r\n\r\n  Keep this indented line untouched.\r\n"
        existing_agents.write_bytes(original_user_bytes)

        dry = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "install.py"), "--dry-run", "--all-hosts", "--home", str(fake_home)],
            capture_output=True, text=True, check=True,
        )
        dry_data = json.loads(dry.stdout)
        assert dry_data["dry_run"] is True and len(dry_data["actions"]) == 2
        assert not (fake_home / ".gemini" / "config" / "rules" / "orca-multi-model.md").exists()

        inst = subprocess.run(
            [
                sys.executable, "-B", str(SCRIPTS / "install.py"),
                "--install", "--all-hosts", "--with-gateway", "--with-mcp-apps",
                "--backup-dir", str(test_backups),
                "--home", str(fake_home),
            ],
            capture_output=True, text=True, check=True,
        )
        inst_data = json.loads(inst.stdout)
        assert inst_data["backup_dir"] == str(test_backups.resolve())
        assert (test_backups / "AGENTS.md.bak").exists()
        assert "mcp-gateway" in inst_data["optional_snippets"]
        assert "mcp-apps-kit" in inst_data["optional_snippets"]

        # Verify existing user rules preserved and placeholder resolved
        updated_bytes = existing_agents.read_bytes()
        assert updated_bytes.startswith(original_user_bytes)
        updated_agents = updated_bytes.decode("utf-8")
        assert "<!-- BEGIN ORCA-MULTI-MODEL-KIT -->" in updated_agents
        assert "{{ASSIST_DIR}}" not in updated_agents

        # Idempotent re-install should not duplicate block
        subprocess.run(
            [
                sys.executable, "-B", str(SCRIPTS / "install.py"),
                "--install", "--all-hosts",
                "--backup-dir", str(test_backups),
                "--home", str(fake_home),
            ],
            capture_output=True, text=True, check=True,
        )
        assert existing_agents.read_text(encoding="utf-8").count("<!-- BEGIN ORCA-MULTI-MODEL-KIT -->") == 1

        # Doctor passes on isolated home
        doc = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--home", str(fake_home)],
            capture_output=True, text=True, check=True,
        )
        doc_data = json.loads(doc.stdout)
        assert doc_data["ok"] is True

        # Clean uninstall restores EXACT original user bytes (including leading indentation)
        subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "install.py"), "--uninstall", "--home", str(fake_home)],
            capture_output=True, text=True, check=True,
        )
        assert not (fake_home / ".gemini" / "config" / "rules" / "orca-multi-model.md").exists()
        restored_bytes = existing_agents.read_bytes()
        assert restored_bytes == original_user_bytes, f"restored mismatch: {restored_bytes!r}"

        # Byte-exact round-trip across 7 newline/whitespace variants (LF, CRLF, none, single, double, empty)
        for sample_bytes in [
            b"",
            b"hello",
            b"hello\n",
            b"hello\n\n",
            b"line1\r\nline2",
            b"line1\r\nline2\r\n",
            b"line1\r\nline2\r\n\r\n",
        ]:
            existing_agents.write_bytes(sample_bytes)
            subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "install.py"), "--install", "--all-hosts", "--backup-dir", str(test_backups), "--home", str(fake_home)],
                capture_output=True, text=True, check=True,
            )
            # Re-install idempotently before uninstalling
            subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "install.py"), "--install", "--all-hosts", "--backup-dir", str(test_backups), "--home", str(fake_home)],
                capture_output=True, text=True, check=True,
            )
            subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "install.py"), "--uninstall", "--home", str(fake_home)],
                capture_output=True, text=True, check=True,
            )
            assert existing_agents.read_bytes() == sample_bytes, f"byte mismatch for {sample_bytes!r}: got {existing_agents.read_bytes()!r}"

        # Unowned same-name Gemini rule must NOT be overwritten, reported ok by doctor, or deleted on uninstall
        agy_rule = fake_home / ".gemini" / "config" / "rules" / "orca-multi-model.md"
        agy_rule.parent.mkdir(parents=True, exist_ok=True)
        agy_rule.write_bytes(b"# User custom rule\n")
        refuse = subprocess.run(
            [
                sys.executable, "-B", str(SCRIPTS / "install.py"),
                "--install", "--all-hosts", "--backup-dir", str(test_backups), "--home", str(fake_home),
            ],
            capture_output=True, text=True,
        )
        assert refuse.returncode != 0
        assert agy_rule.read_bytes() == b"# User custom rule\n"

        doc_unowned = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--home", str(fake_home)],
            capture_output=True, text=True,
        )
        assert doc_unowned.returncode != 0 and json.loads(doc_unowned.stdout)["ok"] is False

        un_skip = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "install.py"), "--uninstall", "--home", str(fake_home)],
            capture_output=True, text=True, check=True,
        )
        assert agy_rule.exists() and agy_rule.read_bytes() == b"# User custom rule\n"
        assert any(c["action"] == "skipped_unowned_file" for c in json.loads(un_skip.stdout)["changes"])

        # Atomic uninstall & doctor check: valid managed Gemini rule + orphan BEGIN in AGENTS.md
        agy_rule.unlink()
        existing_agents.write_bytes(b"ok\n")
        subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "install.py"), "--install", "--all-hosts", "--backup-dir", str(test_backups), "--home", str(fake_home)],
            capture_output=True, text=True, check=True,
        )
        existing_agents.write_bytes(b"User header\n<!-- BEGIN ORCA-MULTI-MODEL-KIT -->\nUser body\n")
        bad_un = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "install.py"), "--uninstall", "--home", str(fake_home)],
            capture_output=True, text=True,
        )
        assert bad_un.returncode != 0
        assert agy_rule.exists(), "atomic uninstall failed: managed Gemini rule was deleted despite malformed AGENTS.md"
        doc_partial = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--home", str(fake_home)],
            capture_output=True, text=True,
        )
        assert doc_partial.returncode != 0 and json.loads(doc_partial.stdout)["ok"] is False

        # Empty marker pair in AGENTS.md must also fail doctor
        existing_agents.write_bytes(b"<!-- BEGIN ORCA-MULTI-MODEL-KIT -->\n<!-- END ORCA-MULTI-MODEL-KIT -->\n")
        doc_empty = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--home", str(fake_home)],
            capture_output=True, text=True,
        )
        assert doc_empty.returncode != 0 and json.loads(doc_empty.stdout)["ok"] is False

    print("PASS: install.py (--dry-run, --install, idempotency, --uninstall) & doctor.py")


if __name__ == "__main__":
    test_receipt_stats_feedback()
    test_install_doctor_uninstall()
