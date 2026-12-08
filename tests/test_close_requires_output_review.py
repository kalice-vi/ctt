"""A run may not decide that its own work is done.

`verification.result` is written by the run under test. Until this guard existed it was also the
only thing `close(status="done")` asked for, so a run could record a passing verification and close
having been graded by nobody. The reviewer's grade lives in a separate slot
(`pyramid.output_review`, written only by the reviewer path) and close never read it.

Measured case: the pelican CTT arm reached 11/11 pages and emitted `pelican.svg` while
`verification.result` was still `pending` with `checks: []`, and no grade was ever recorded - its
NOTES.md instead said "Structural checks confirmed two spoke groups, inline CSS animations ..."
about checks it had run on itself. That artifact was graded by the benchmark and nobody else.

The rule these tests pin: a plan that commits criteria has already said how it will be judged, so
only the output reviewer decides whether they were met, and `done` waits for that verdict. A plan
committing no criteria is unaffected - no commitment, nothing to enforce.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctt_runtime import Registry, _ungraded_commitments  # noqa: E402


def _state(criteria=None, graded=None):
    return {
        "plan": {"criteria": criteria or []},
        "pyramid": {"output_review": {"criteria": graded or []}},
    }


class UngradedCommitments(unittest.TestCase):
    def test_a_plan_with_no_committed_criteria_enforces_nothing(self):
        self.assertEqual(_ungraded_commitments(_state()), set())

    def test_criteria_with_no_grade_are_all_ungraded(self):
        got = _ungraded_commitments(_state(
            criteria=[{"id": "a"}, {"id": "b"}]))
        self.assertEqual(got, {"a", "b"})

    def test_a_partial_grade_leaves_the_rest_ungraded(self):
        got = _ungraded_commitments(_state(
            criteria=[{"id": "a"}, {"id": "b"}],
            graded=[{"criterion_id": "a", "verdict": "done-review"}]))
        self.assertEqual(got, {"b"})

    def test_a_failed_grade_does_not_count_as_met(self):
        got = _ungraded_commitments(_state(
            criteria=[{"id": "a"}],
            graded=[{"criterion_id": "a", "verdict": "fail"}]))
        self.assertEqual(got, {"a"})

    def test_every_criterion_graded_met_leaves_nothing_ungraded(self):
        got = _ungraded_commitments(_state(
            criteria=[{"id": "a"}, {"id": "b"}],
            graded=[{"criterion_id": "a", "verdict": "done-review"},
                    {"criterion_id": "b", "verdict": "done-review"}]))
        self.assertEqual(got, set())


class CloseRefusesSelfCertification(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None)
        self.root = Path(self._tmp.name) / "plugin-data" / "ctt"
        self.root.mkdir(parents=True, exist_ok=True)
        self.reg = Registry(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_passing_verification_does_not_substitute_for_a_grade(self):
        st = self.reg.ensure("s1", "Build a clock app", "intake-1")
        mid = st["mission_id"]
        self.reg.checkpoint(mid, "state_update", {
            "plan": {"core": "a clock app exists",
                     "frame": ["clock"],
                     "criteria": [{"id": "clock-runs", "statement": "the clock runs"}]}})
        self.reg.record_tool("s1", "", "terminal", {}, {"exit_code": 0}, "verify-x")
        self.reg.checkpoint(mid, "verification", {
            "result": "pass",
            "checks": [{"criterion_id": "clock-runs", "verdict": "pass",
                        "source_tool_call_id": "verify-x"}]})

        with self.assertRaisesRegex(ValueError, "no done-review from the output reviewer"):
            self.reg.close_task(mid, "done")

    def test_a_plan_without_criteria_still_closes_on_a_passing_verification(self):
        st = self.reg.ensure("s2", "Build a clock app", "intake-2")
        mid = st["mission_id"]
        # A passing verification needs a check citing a tool call that actually ran, so the
        # runtime itself will not take a bare "pass". Give it a real one, then assert the
        # *grade* guard is not what refuses: no committed criteria means nothing to enforce.
        self.reg.record_tool("s2", "", "terminal", {}, {"exit_code": 0}, "verify-y")
        self.reg.checkpoint(mid, "verification", {
            "result": "pass",
            "checks": [{"criterion_id": "anything", "verdict": "pass",
                        "source_tool_call_id": "verify-y"}]})

        try:
            self.reg.close_task(mid, "done")
        except ValueError as exc:
            self.assertNotIn("no done-review from the output reviewer", str(exc))


if __name__ == "__main__":
    unittest.main()