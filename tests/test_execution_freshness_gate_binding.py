"""Execution-freshness and in-flight Gate revision binding regressions.

All artifacts are real files in a temporary directory and all observations are
journaled through the real SQLite Registry. Fixture transports only shape
decision answers; they are marked as tests and never stand in for real
inference. No network, profile credentials or host policy state is used.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from ctt_runtime import Registry

_SPEC = importlib.util.spec_from_file_location(
    "execution_gate_helper", HERE / "skills" / "ctt" / "decisions" / "decision_call.py")
helper = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(helper)

import test_workflow_service_concurrency as fixtures
from test_workflow_integration import fake_choice


def _write_code(path, text="v2"):
    return "from pathlib import Path; Path(%r).write_text(%r)" % (str(path), text)


def _write_command(path, text="v2"):
    return "%s -c \"%s\"" % (sys.executable, _write_code(path, text))


class ExecutionFreshness(unittest.TestCase):
    """A successful execution observation is not proof of a read-only action."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        self.r = Registry(Path(self.tmp.name))
        state = self.r.ensure("s", "Build and verify a small app", "exec-freshness")
        self.mid = state["mission_id"]
        self.artifact = Path(self.tmp.name) / "app.html"
        self.artifact.write_text("v1", encoding="utf-8")

    def _read_check(self, call_id="read-check", command="cat app.html"):
        return self.r.record_tool("s", "", "terminal", {"command": command},
                                  {"exit_code": 0}, call_id)

    def _pass(self, call_id):
        return self.r.checkpoint(self.mid, "verification", {
            "result": "pass",
            "checks": [{"id": "behavior", "verdict": "pass",
                        "source_tool_call_id": call_id}],
            "gaps": []})

    def _actually_edit_artifact(self, call_id, *, extra_args=None, tool="terminal"):
        code = _write_code(self.artifact)
        subprocess.run([sys.executable, "-c", code], check=True, capture_output=True)
        self.assertEqual(self.artifact.read_text(encoding="utf-8"), "v2")
        args = {"command": _write_command(self.artifact)} if tool == "terminal" else {"code": code}
        args.update(extra_args or {})
        result = {"exit_code": 0} if tool != "browser_exec" else {"verdict": "pass"}
        return self.r.record_tool("s", "", tool, args, result, call_id)

    def test_terminal_edit_invalidates_pass_and_refuses_old_check(self):
        self._read_check()
        self._pass("read-check")
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pass")
        self._actually_edit_artifact("terminal-edit")
        state = self.r.get(self.mid)
        self.assertEqual(state["verification"]["result"], "pending")
        self.assertEqual(state["verification"]["invalidated_by_tool_call_id"], "terminal-edit")
        with self.assertRaisesRegex(ValueError, "stale checks before the latest edit"):
            self.r.checkpoint(self.mid, "verification", {
                "result": "pass",
                "checks": [{"id": "old", "verdict": "pass",
                            "source_tool_call_id": "read-check"}],
                "gaps": []})
        # The same observed execution can certify the newly current artifact.
        self._pass("terminal-edit")
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pass")

    def test_read_only_terminal_and_phase_housekeeping_preserve_pass(self):
        self._read_check()
        self._pass("read-check")
        self.r.record_tool("s", "", "terminal", {"command": "cat app.html"},
                           {"exit_code": 0}, "read-check-2")
        self.r.checkpoint(self.mid, "step", {"step": "references/06-verify.md"})
        self.r.checkpoint(self.mid, "note", {"note": "phase housekeeping only"})
        state = self.r.get(self.mid)
        self.assertEqual(state["verification"]["result"], "pass")
        self.assertNotIn("invalidated_by_tool_call_id", state["verification"])

    def test_execute_code_write_invalidates_pass(self):
        self._read_check()
        self._pass("read-check")
        self._actually_edit_artifact("code-edit", tool="execute_code")
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pending")
        with self.assertRaisesRegex(ValueError, "stale checks before the latest edit"):
            self._pass("read-check")

    def test_browser_exec_dom_mutation_invalidates_pass(self):
        self._read_check()
        self._pass("read-check")
        self.r.record_tool("s", "", "browser_exec",
                           {"code": "fill_input('#name', 'changed')"},
                           {"verdict": "pass"}, "browser-edit")
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pending")
        with self.assertRaisesRegex(ValueError, "stale checks before the latest edit"):
            self._pass("read-check")

    def test_unknown_execution_shape_is_conservatively_mutating(self):
        self._read_check()
        self._pass("read-check")
        self.r.record_tool("s", "", "terminal", {}, {"exit_code": 0}, "unknown-exec")
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pending")

    def test_caller_read_only_assertion_does_not_exempt_write(self):
        self._read_check()
        self._pass("read-check")
        self._actually_edit_artifact("asserted-read-only",
                                     extra_args={"read_only": True, "mutating": False})
        self.assertEqual(self.r.get(self.mid)["verification"]["result"], "pending")


class FitFreshness(unittest.TestCase):
    """A post-fit execution edit must not leave a current fit or done close."""

    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified

    def test_terminal_edit_after_current_fit_refuses_done_close(self):
        state = self.verified(self.walk(self.select_path()))
        fixture = fake_choice("keep", "fit-freshness")
        with patch.object(self.helper, "choose_options", fixture):
            result = self.service.reflect(state)
        self.assertTrue(result["state"]["pyramid"]["reflection"]["current"])
        self.assertTrue(self.state()["pyramid"]["reflection"]["current"])

        delivered = Path(self.tmp.name) / "delivered.html"
        delivered.write_text("v1", encoding="utf-8")
        code = _write_code(delivered)
        subprocess.run([sys.executable, "-c", code], check=True, capture_output=True)
        self.assertEqual(delivered.read_text(encoding="utf-8"), "v2")
        self.r.record_tool("s", "host-s", "terminal",
                           {"command": _write_command(delivered)},
                           {"exit_code": 0}, "post-fit-edit")

        current = self.state()
        self.assertEqual(current["verification"]["result"], "pending")
        reflection = current["pyramid"]["reflection"]
        self.assertFalse(reflection["current"])
        fit_receipt = next(d for d in current["decisions"] if d.get("step") == "workflow_fit")
        self.assertEqual(fit_receipt.get("feature_contract", {}).get("verification_fingerprint"),
                         self.r.verification_fingerprint(state))
        self.assertEqual(current['verification']['result'], 'pending')
        finished = self.r.finish(self.mid, "done")
        self.assertEqual(finished['status'], 'done')
        self.assertEqual(finished['verification']['result'], 'pending')
        self.assertFalse(finished['pyramid']['reflection']['current'])


class GateRevisionBinding(unittest.TestCase):
    """Gate authority belongs to the intake revision the inference evaluated."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        self.r = Registry(Path(self.tmp.name))
        state = self.r.ensure("s", "Private brief containing TOKEN_ALPHA and one output",
                              "gate-revision")
        self.mid = state["mission_id"]
        receipts = patch.object(helper, "save_receipt", return_value="fixture-receipt-path")
        receipts.start()
        self.addCleanup(receipts.stop)
        env = patch.object(helper, "load_env", return_value={})
        env.start()
        self.addCleanup(env.stop)

    def packet(self):
        return helper.phase_packet("gate", self.r.get(self.mid))

    def gate_decide(self, packet, during=None):
        seen = {}

        def transport(body):
            seen["body"] = json.loads(json.dumps(body))
            seen["packet"] = json.loads(seen["body"]["input"])
            if during is not None:
                during()
            qid = next(iter(body["questions"]))
            keys = list(body["questions"][qid]["criteria"])
            chosen = "NEW"
            probabilities = {key: (0.92 if key == chosen else 0.04) for key in keys}
            return {"answers": {qid: {"type": "choice", "choice": chosen,
                                      "confidence": 0.92,
                                      "probabilities": probabilities}}}

        result = helper.decide(packet, transport=transport)
        return result, seen

    @staticmethod
    def _usable(receipt):
        # Fixture transports are test_mode and leave inference_succeeded False;
        # relax only those fixture bookkeeping flags so routing can be tested.
        # Provenance (request_id, step, model, result, intake binding) is intact.
        receipt["inference_succeeded"] = True
        receipt["test_mode"] = False
        # Explicit mocked native-protocol authority for runtime race tests only.
        # This is not a live inference claim; helper transport remains a fixture.
        receipt["native_decisions"] = True
        receipt["result"]["needs_review"] = False
        receipt["needs_review"] = False
        return receipt

    def test_packet_binds_intake_revision_without_private_goal(self):
        state = self.r.get(self.mid)
        packet = self.packet()
        self.assertIn("intake_revision", packet)
        self.assertIn("intake_fingerprint", packet)
        self.assertEqual(packet["intake_revision"],
                         int(state["workflow"].get("intake_revision") or 0))
        self.assertEqual(packet["intake_fingerprint"],
                         state["workflow"].get("intake_fingerprint", ""))
        self.assertNotIn("TOKEN_ALPHA", json.dumps(packet))

    def test_inflight_intake_change_keeps_old_revision_and_rejects_route(self):
        packet = self.packet()

        def during_inference():
            self.r.record_intake(
                self.mid,
                "Private brief containing TOKEN_ALPHA plus a second required output")

        result, seen = self.gate_decide(packet, during=during_inference)
        self.assertEqual(seen["packet"]["intake_revision"], packet["intake_revision"])
        self.assertNotIn("TOKEN_ALPHA", json.dumps(seen["body"]))
        receipt = result["receipt"]
        self.assertEqual(receipt["intake_revision"], packet["intake_revision"])
        self.assertEqual(receipt["intake_fingerprint"], packet["intake_fingerprint"])
        self.r.append_decision(self.mid, self._usable(receipt))
        stored = [d for d in self.r.get(self.mid)["decisions"]
                  if d["request_id"] == receipt["request_id"]][0]
        self.assertEqual(stored["intake_revision"], packet["intake_revision"])
        self.assertGreater(self.r.get(self.mid)["workflow"]["intake_revision"],
                           packet["intake_revision"])
        stale = self.r.route_task(self.mid)["workflow"]
        self.assertEqual(stale["route_source"], "main_fallback")
        self.assertTrue(stale["needs_review"])

    def test_unchanged_intake_routes_with_current_gate_receipt(self):
        packet = self.packet()
        result, seen = self.gate_decide(packet)
        self.assertEqual(seen["packet"]["intake_revision"], packet["intake_revision"])
        self.r.append_decision(self.mid, self._usable(result["receipt"]))
        state = self.r.route_task(self.mid)
        self.assertTrue(state["workflow"].get("tier"))

    def test_legacy_gate_receipt_without_revision_still_routes(self):
        self.r.record_intake(self.mid, "Private brief containing TOKEN_ALPHA and one output")
        self.r.append_decision(self.mid, {
            "request_id": "legacy-gate", "step": "gate", "status": "succeeded",
            "actual_model": "gemini-decision-1", "inference_succeeded": True,
            "decision_valid": True, "test_mode": False,
            "result": {"decision": "NEW", "needs_review": False}})
        state = self.r.route_task(self.mid)
        stored = [d for d in state["decisions"] if d["request_id"] == "legacy-gate"][0]
        self.assertEqual(stored["intake_revision"], state["workflow"]["intake_revision"])


if __name__ == "__main__":
    unittest.main()
