"""TDD suite for ctt_runtime: SQLite task registry + checkpoint/event journal.

Staging only. stdlib unittest, no pytest, no third-party deps.
Run: python tests/test_runtime.py -v   (or from stage root: python -m unittest discover -s tests)
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import sqlite3
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch


import os
tempfile.tempdir = os.environ.get("TMPDIR") or str(Path(__file__).resolve().parents[2])
STAGE = Path(__file__).resolve().parents[1]
if str(STAGE) not in sys.path:
    sys.path.insert(0, str(STAGE))

import ctt_runtime  # noqa: E402
from ctt_runtime import Registry  # noqa: E402

REQUIRED_KEYS = [
    "mission_id", "goal", "status", "route", "current_step_file", "evidence",
    "progress", "decisions", "verification", "tracking", "checkpoint_version",
    "state_path", "next_action", "session_id",
]


def journal_rows(root: Path):
    """Read the append-only journal straight from SQLite (independent of Registry)."""
    db = root / "ctt-runtime.sqlite3"
    con = sqlite3.connect(str(db))
    try:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT seq, mission_id, event_key, kind, payload_json, created_at "
            "FROM events ORDER BY seq")]
    finally:
        con.close()  # `with sqlite3.connect(...)` commits but never closes


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None)
        self.root = Path(self._tmp.name) / "plugin-data" / "ctt"
        self.root.mkdir(parents=True, exist_ok=True)
        self.reg = Registry(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def state_path(self, mid):
        return self.root / "missions" / mid / "mission-state.json"

    def all_files_blob(self):
        blob = ""
        for p in self.root.rglob("*"):
            if p.is_file():
                try:
                    blob += p.read_bytes().decode("utf-8", "replace")
                except OSError:
                    pass
        return blob


class EnsureNew(Base):
    def test_new_task_creates_state_file_and_returns_required_keys(self):
        st = self.reg.ensure("s1", "Build a public clock app", "intake-1", host_task_id="host-1")
        for key in REQUIRED_KEYS:
            self.assertIn(key, st, f"missing state key {key}")
        self.assertEqual(st["goal"], "Build a public clock app")
        self.assertEqual(st["status"], "active")
        self.assertEqual(st["route"], "NEW")
        self.assertEqual(st["session_id"], "s1")
        self.assertGreaterEqual(st["checkpoint_version"], 1)
        self.assertEqual(Path(st["state_path"]), self.state_path(st["mission_id"]))
        self.assertTrue(self.state_path(st["mission_id"]).is_file())
        on_disk = json.loads(self.state_path(st["mission_id"]).read_text(encoding="utf-8"))
        self.assertEqual(on_disk["mission_id"], st["mission_id"])
        self.assertTrue(any(e["kind"] == "ensure" for e in journal_rows(self.root)))

    def test_same_intake_key_is_idempotent(self):
        a = self.reg.ensure("s1", "Build a public clock app", "intake-1")
        b = self.reg.ensure("s1", "Build a public clock app", "intake-1")
        self.assertEqual(a["mission_id"], b["mission_id"])
        self.assertEqual(a["checkpoint_version"], b["checkpoint_version"])
        self.assertEqual(len(list((self.root / "missions").glob("*"))), 1)
        self.assertEqual(sum(1 for r in journal_rows(self.root) if r["kind"] == "ensure"), 1)

    def test_blank_goal_is_invalid_and_creates_no_state(self):
        with self.assertRaises(ValueError):
            self.reg.ensure("s1", "   ", "intake-1")
        self.assertEqual(list((self.root / "missions").glob("*")), [])
        self.assertEqual([r for r in journal_rows(self.root)], [])

    def test_missing_session_id_is_invalid(self):
        with self.assertRaises(ValueError):
            self.reg.ensure("", "Build something", "intake-1")

    def test_force_new_creates_a_second_distinct_mission(self):
        a = self.reg.ensure("s1", "Build a clock", "intake-1")
        b = self.reg.ensure("s1", "Build a stopwatch", "intake-2", force_new=True)
        self.assertNotEqual(a["mission_id"], b["mission_id"])
        self.assertEqual(len(list((self.root / "missions").glob("*"))), 2)

    def test_parent_and_child_missions_are_isolated(self):
        parent = self.reg.ensure("s1", "Build a clock app", "intake-p")
        child = self.reg.ensure("child-1", "Build a stopwatch", "intake-c", parent_session_id="s1")
        self.assertNotEqual(parent["mission_id"], child["mission_id"])
        self.reg.checkpoint(child["mission_id"], "state_update", {"next_action": "child next"})
        p = self.reg.get(parent["mission_id"])
        c = self.reg.get(child["mission_id"])
        self.assertNotEqual(p["next_action"], "child next")
        self.assertEqual(c["next_action"], "child next")
        self.assertEqual(self.reg.resolve(session_id="s1")["mission_id"], parent["mission_id"])
        self.assertEqual(self.reg.resolve(session_id="child-1")["mission_id"], child["mission_id"])


class Continue(Base):
    def test_ensure_resumes_active_session_mission(self):
        a = self.reg.ensure("s1", "Build a clock app", "intake-1")
        b = self.reg.ensure("s1", "Build a clock app", "intake-2")
        self.assertEqual(a["mission_id"], b["mission_id"])
        self.assertEqual(b["route"], "CONTINUE")

    def test_finished_mission_is_not_resumed_but_new_intake_is_new(self):
        a = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.record_tool("s1", "", "terminal", {}, {"exit_code":0}, "verify-unit")
        self.reg.checkpoint(a["mission_id"], "verification", {"result": "pass", "checks": [{"id":"unit","verdict":"pass","source_tool_call_id":"verify-unit"}]})
        # This lifecycle test does not manufacture Gate/Verify/Close receipts:
        # a finished partial task is also non-resumable by a new intake.
        self.reg.checkpoint(a["mission_id"], "close", {"status": "partial"})
        done = self.reg.get(a["mission_id"])
        self.assertEqual(done["status"], "partial")
        self.assertIsNone(self.reg.resolve(session_id="s1"))
        b = self.reg.ensure("s1", "Build a weather app", "intake-2")
        self.assertNotEqual(b["mission_id"], a["mission_id"])
        self.assertEqual(b["route"], "NEW")
        again = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.assertEqual(again["mission_id"], a["mission_id"])
        self.assertEqual(again["status"], "partial")

    def test_resolve_by_mission_id_and_host_task_alias(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1", host_task_id="host-9")
        self.assertEqual(self.reg.resolve(mission_id=st["mission_id"])["mission_id"], st["mission_id"])
        self.assertEqual(self.reg.resolve(session_id="s1",host_task_id="host-9")["mission_id"], st["mission_id"])
        # A host alias never authorizes a different session to share task state.
        other = self.reg.ensure("s2", "Build a stopwatch", "intake-2", host_task_id="host-9")
        self.assertNotEqual(other["mission_id"], st["mission_id"])
        self.assertIsNone(self.reg.resolve(host_task_id="nope"))
        self.assertIsNone(self.reg.get("missing-mission"))

    def test_mark_step_validates_and_advances(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        before = self.reg.get(st["mission_id"])["checkpoint_version"]
        with self.assertRaises(ValueError):
            self.reg.mark_step(st["mission_id"], "references/99-not-a-step.md")
        self.assertEqual(self.reg.get(st["mission_id"])["checkpoint_version"], before)
        after = self.reg.mark_step(st["mission_id"], "references/05-execute.md", next_action="write tests")
        self.assertEqual(after["current_step_file"], "references/05-execute.md")
        self.assertEqual(after["next_action"], "write tests")
        self.assertGreater(after["checkpoint_version"], before)


class Durability(Base):
    def test_lost_json_projection_is_recovered_from_db(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(st["mission_id"], "state_update", {"next_action": "recovered action"})
        path = self.state_path(st["mission_id"])
        path.unlink()
        fresh = Registry(self.root)
        got = fresh.get(st["mission_id"])
        self.assertEqual(got["next_action"], "recovered action")
        self.assertEqual(got["mission_id"], st["mission_id"])
        self.assertTrue(path.is_file(), "JSON projection should be rewritten from the DB")

    def test_corrupt_json_projection_is_ignored_db_authoritative(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.state_path(st["mission_id"]).write_text("{ not json", encoding="utf-8")
        got = Registry(self.root).get(st["mission_id"])
        self.assertEqual(got["mission_id"], st["mission_id"])
        self.assertEqual(got["goal"], "Build a clock app")

    def test_checkpoint_event_and_projection_are_atomic(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        before = self.reg.get(st["mission_id"])["checkpoint_version"]
        events_before = len(journal_rows(self.root))
        with patch.object(self.reg, "_apply_event", side_effect=RuntimeError("injected failure")):
            with self.assertRaises(RuntimeError):
                self.reg.checkpoint(st["mission_id"], "state_update", {"next_action": "should roll back"})
        after = Registry(self.root).get(st["mission_id"])
        self.assertEqual(after["checkpoint_version"], before)
        self.assertEqual(len(journal_rows(self.root)), events_before)
        self.assertNotEqual(after["next_action"], "should roll back")

    def test_journal_is_readable_after_process_restart(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(st["mission_id"], "state_update", {"next_action": "restart check"}, event_key="k1")
        out = subprocess.run(
            [sys.executable, "-c", textwrap.dedent(f"""
                import json, sys
                sys.path.insert(0, {str(STAGE)!r})
                from ctt_runtime import Registry
                reg = Registry({str(self.root)!r})
                st = reg.get({st['mission_id']!r})
                print(json.dumps({{"version": st["checkpoint_version"], "journal": reg.journal_count(st["mission_id"]), "next": st["next_action"]}}))
            """)],
            capture_output=True, text=True, timeout=120, cwd=str(STAGE),
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertGreaterEqual(data["journal"], 2)
        self.assertEqual(data["version"], self.reg.get(st["mission_id"])["checkpoint_version"])
        self.assertEqual(data["next"], "restart check")

    def test_concurrent_writers_across_processes_keep_every_event(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        base_version = self.reg.get(st["mission_id"])["checkpoint_version"]
        worker = Path(self._tmp.name) / "worker.py"
        worker.write_text(textwrap.dedent(f"""
            import sys
            sys.path.insert(0, {str(STAGE)!r})
            from ctt_runtime import Registry
            reg = Registry({str(self.root)!r})
            tag = sys.argv[1]
            for i in range(5):
                reg.checkpoint({st['mission_id']!r}, "tool_observed",
                               {{"tool_name": "probe", "tag": tag, "i": i}}, event_key=f"{{tag}}-{{i}}")
            print("done")
        """), encoding="utf-8")
        procs = [subprocess.Popen([sys.executable, str(worker), f"p{n}"],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=str(STAGE))
                 for n in range(4)]
        for p in procs:
            out, err = p.communicate(timeout=180)
            self.assertEqual(p.returncode, 0, err)
        final = Registry(self.root).get(st["mission_id"])
        self.assertEqual(final["checkpoint_version"], base_version + 20)
        self.assertEqual(len([r for r in journal_rows(self.root) if r["mission_id"] == st["mission_id"]]),
                         base_version + 20)
        self.assertEqual(final["checkpoint_version"], base_version + 20)

    def test_same_turn_retry_with_same_event_key_is_not_duplicated(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        v1 = self.reg.checkpoint(st["mission_id"], "state_update", {"next_action": "a"}, event_key="turn-1")["checkpoint_version"]
        v2 = self.reg.checkpoint(st["mission_id"], "state_update", {"next_action": "b"}, event_key="turn-1")["checkpoint_version"]
        self.assertEqual(v1, v2)


class IdempotentObservations(Base):
    def test_duplicate_tool_call_id_does_not_duplicate(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1", host_task_id="h1")
        first = self.reg.record_tool("s1", "h1", "write_file", {"path": "app.py"}, {"ok": True}, tool_call_id="call-1")
        second = self.reg.record_tool("s1", "h1", "write_file", {"path": "app.py"}, {"ok": True}, tool_call_id="call-1")
        self.assertEqual(first["checkpoint_version"], second["checkpoint_version"])
        self.assertEqual(count_kind(self.root, "tool_observed"), 1)

    def test_record_tool_never_claims_external_verification(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        out = self.reg.record_tool("s1", "", "deploy", {"target": "prod"}, {"verified": True, "status": "ok"})
        self.assertNotEqual(out["verification"]["result"], "pass")
        self.assertEqual(out["status"], "active")

    def test_record_tool_returns_none_without_a_mission(self):
        self.assertIsNone(self.reg.record_tool("ghost", "", "read_file", {"path": "x"}, {"ok": True}))

    def test_duplicate_decision_request_id_does_not_duplicate(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        receipt = {"request_id": "req-1", "step": "gate", "status": "succeeded",
                   "inference_succeeded": True, "decision_valid": True,
                   "actual_model": "gemini-decision-1", "result": {"decision": "NEW"}}
        a = self.reg.append_decision(st["mission_id"], receipt)
        b = self.reg.append_decision(st["mission_id"], dict(receipt))
        self.assertEqual(len(a["decisions"]), 1)
        self.assertEqual(len(b["decisions"]), 1)
        self.assertEqual(b["tracking"]["decision_calls"], 1)
        self.assertEqual(b["tracking"]["gemini-decision-1_calls"], 1)
        self.assertEqual(count_kind(self.root, "decision"), 1)

    def test_failed_decision_does_not_count_as_success(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        out = self.reg.append_decision(st["mission_id"], {
            "request_id": "req-f", "step": "gate", "status": "failed",
            "inference_succeeded": False, "decision_valid": False})
        self.assertEqual(out["tracking"]["decision_calls"], 0)
        self.assertEqual(out["tracking"]["decision_failures"], 1)


def count_kind(root: Path, kind: str) -> int:
    return sum(1 for r in journal_rows(root) if r["kind"] == kind)


class TypedMerge(Base):
    def test_state_update_merges_only_allowed_fields(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        out = self.reg.checkpoint(st["mission_id"], "state_update", {
            "plan": {"steps": ["a"]},
            "verification": {"checks": ["unit"], "result": "pass"},
            "constraints": ["no prod writes"],
            "next_action": "verify it",
            "evidence": [{"source": "test", "claim": "x"}],
            "progress": [{"action": "wrote tests", "result": "ok"}],
            "mission_id": "HAX", "goal": "HAX", "session_id": "HAX",
            "tracking": {"decision_calls": 99}, "status": "done", "checkpoint_version": 999,
        })
        self.assertEqual(out["mission_id"], st["mission_id"])
        self.assertEqual(out["goal"], "Build a clock app")
        self.assertEqual(out["session_id"], "s1")
        self.assertNotEqual(out["tracking"].get("decision_calls"), 99)
        self.assertEqual(out["status"], "active")
        self.assertEqual(out["plan"]["steps"], ["a"])
        self.assertEqual(out["plan"]["revision"], 1)
        self.assertEqual(out["verification"]["result"], "pending")
        self.assertEqual(out["constraints"], ["no prod writes"])
        self.assertEqual(out["next_action"], "verify it")
        self.assertEqual(out["progress"][-1]["result"], "ok")

    def test_tool_intent_and_observed_are_generic_events(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(st["mission_id"], "tool_intent",
                            {"tool_name": "deploy", "tool_call_id": "c-1"}, event_key="intent-c-1")
        out = self.reg.record_tool("s1", "", "deploy", {"target": "staging"}, {"ok": True}, tool_call_id="c-1")
        kinds = [r["kind"] for r in journal_rows(self.root)]
        self.assertIn("tool_intent", kinds)
        self.assertIn("tool_observed", kinds)
        self.assertNotIn("c-1", out.get("unfinished_actions", []))

    def test_unfinished_actions_distinct_from_rolled_back(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(st["mission_id"], "tool_intent",
                            {"tool_name": "deploy", "tool_call_id": "pending-1"}, event_key="i1")
        self.reg.checkpoint(st["mission_id"], "tool_intent",
                            {"tool_name": "migrate", "tool_call_id": "undo-1"}, event_key="i2")
        self.reg.checkpoint(st["mission_id"], "tool_rollback",
                            {"tool_call_id": "undo-1"}, event_key="r1")
        self.reg.checkpoint(st["mission_id"], "verification", {"result": "partial", "checks": ["smoke"]})
        out = self.reg.get(st["mission_id"])
        self.assertIn("pending-1", out["unfinished_actions"])
        self.assertNotIn("undo-1", out["unfinished_actions"])
        self.assertIn("undo-1", out["rolled_back_actions"])
        self.assertNotIn("pending-1", out["rolled_back_actions"])

    def test_adopt_state_only_safe_merge_and_ignores_tracking(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        legacy = {
            "mission_id": "legacy-id", "goal": "legacy goal", "status": "done",
            "route": "NEW", "evidence": [{"source": "agent", "claim": "legacy"}],
            "progress": [{"action": "legacy step", "result": "ok"}],
            "plan": {"steps": ["legacy"]}, "next_action": "legacy next",
            "tracking": {"decision_calls": 42, "gemini-decision-1_calls": 42},
            "verification": {"result": "pass"}, "checkpoint_version": 77,
        }
        out = self.reg.adopt_state(st["mission_id"], legacy)
        self.assertEqual(out["mission_id"], st["mission_id"])
        self.assertEqual(out["goal"], "Build a clock app")
        self.assertEqual(out["status"], "active")
        self.assertEqual(out["tracking"].get("decision_calls", 0), 0)
        self.assertEqual(out["tracking"].get("gemini-decision-1_calls", 0), 0)
        self.assertGreater(out["checkpoint_version"], st["checkpoint_version"])
        self.assertEqual(out["next_action"], "legacy next")
        self.assertTrue(any("legacy" in json.dumps(e) for e in out["evidence"]))


class Close(Base):
    """The close gate is deleted. These tests say what survives, and what the deletion changed."""

    def test_close_done_is_recorded_without_a_gate(self):
        # What used to raise now records, and that is the point of the change: the refusal that
        # demanded a passing verification before a mission could close was the machinery removed.
        # The protection did not vanish, it moved - the goal withholds the CLAIM of completion
        # while Tier 1 is ungraded (see test_plan_checkpoint), instead of blocking the close.
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(st["mission_id"], "close", {"status": "done"})
        self.assertEqual(self.reg.get(st["mission_id"])["status"], "done")
        # and a closed mission stops being resumed by its session
        self.assertIsNone(self.reg.resolve(session_id="s1"))

    def test_close_partial_and_blocked_are_recorded_without_a_pass(self):
        a = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.checkpoint(a["mission_id"], "close", {"status": "partial", "next_action": "finish"})
        self.assertEqual(self.reg.get(a["mission_id"])["status"], "partial")
        b = self.reg.ensure("s2", "Build a stopwatch", "intake-2")
        self.reg.checkpoint(b["mission_id"], "close", {"status": "blocked"})
        self.assertEqual(self.reg.get(b["mission_id"])["status"], "blocked")

    def test_close_rejects_unknown_status(self):
        # The validating half of close_task is kept: the mission status decides whether a session
        # resumes, so a status nobody defined cannot be written into it.
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        with self.assertRaises(ValueError):
            self.reg.checkpoint(st["mission_id"], "close", {"status": "finished"})


class Privacy(Base):
    def test_secrets_are_redacted_in_journal_and_json(self):
        st = self.reg.ensure("s1", "Set up payments", "intake-1")
        self.reg.record_tool("s1", "", "fill_form", {
            "password": "hunter2-SECRET", "card": "4111111111111111",
            "api_key": 'sk-' + 'abcdefghijklmnopqrstuvwx', "path": "app.py",
        }, {"status": "ok", "note": "used hunter2-SECRET"}, tool_call_id="sec-1")
        blob = self.all_files_blob()
        for secret in ("hunter2-SECRET", "4111111111111111", 'sk-' + 'abcdefghijklmnopqrstuvwx'):
            self.assertNotIn(secret, blob)
        out = self.reg.get(st["mission_id"])
        self.assertIn("app.py", json.dumps(out), "non-secret path should survive redaction")
        self.assertNotEqual(out["verification"]["result"], "pass")

    def test_oversized_output_is_compacted(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        self.reg.record_tool("s1", "", "web_extract", {"url": "https://example.com"},
                             {"body": "x" * 200_000}, tool_call_id="big-1")
        rows = [r for r in journal_rows(self.root) if r["kind"] == "tool_observed"]
        self.assertEqual(len(rows), 1)
        self.assertLess(len(rows[0]["payload_json"]), 20_000)


class Invariants(Base):
    """Guards for rules the parent depends on; each names the mutation it catches."""

    def test_privacy_defaults_private_so_task_state_is_not_uploaded(self):
        # Fails if _new_state stops defaulting privacy='private'.
        st = self.reg.ensure("s1", "Handle payroll exports", "intake-1")
        self.assertEqual(st["privacy"], "private")
        self.assertEqual(self.reg.get(st["mission_id"])["privacy"], "private")

    def test_adopt_state_cannot_set_verification_pass(self):
        # Fails if adopt_state ever imports verification.result: a legacy/edit blob
        # must not be able to satisfy the finish('done') gate.
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        out = self.reg.adopt_state(st["mission_id"], {
            "verification": {"result": "pass", "checks": ["legacy check"]},
            "status": "done", "next_action": "legacy next"})
        self.assertEqual(out["verification"]["result"], "pending")
        self.assertEqual(out["status"], "active")
        self.assertEqual(out["verification"]["checks"], ["legacy check"])
        # The invariant is that the ADOPTED blob did not satisfy anything, not that a close was
        # refused - the close gate is gone. So the check is on the record: the verification result
        # is still pending after adoption, whatever happens to the mission afterwards.
        self.assertNotEqual(self.reg.get(st["mission_id"])["verification"]["result"], "pass")

    def test_every_checkpoint_and_tool_event_advances_version(self):
        # Fails if a mutating op forgets to bump checkpoint_version, which would
        # let a stale writer silently overwrite newer state.
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        expected = st["checkpoint_version"]
        for kind, payload in (("state_update", {"next_action": "a"}),
                              ("tool_intent", {"tool_call_id": "x1"}),
                              ("note", {"text": "n"})):
            expected += 1
            out = self.reg.checkpoint(st["mission_id"], kind, payload)
            self.assertEqual(out["checkpoint_version"], expected, kind)
        expected += 1
        out = self.reg.record_tool("s1", "", "read_file", {"path": "a"}, {"ok": True}, tool_call_id="t9")
        self.assertEqual(out["checkpoint_version"], expected)
        self.assertEqual(self.reg.get(st["mission_id"])["checkpoint_version"], expected)


class Schema(unittest.TestCase):
    def test_wal_mode_and_schema_created(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None) as tmp:
            root = Path(tmp) / "ctt"
            reg = Registry(root)
            reg.ensure("s1", "Build a clock app", "intake-1")
            con = sqlite3.connect(str(root / "ctt-runtime.sqlite3"))
            try:
                mode = con.execute("pragma journal_mode").fetchone()[0]
                tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            finally:
                con.close()
            self.assertEqual(mode.lower(), "wal")
            self.assertTrue({"missions", "events", "intake_keys", "aliases"} <= tables)


if __name__ == "__main__":
    unittest.main(verbosity=2)
