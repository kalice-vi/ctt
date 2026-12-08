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

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctt_runtime import (Registry, _approved_criteria, _input_criteria_review,  # noqa: E402
                        _ungraded_commitments, _unruled_exam, goal_progress)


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

# --------------------------------------------------------------------------------------------------
# The exam cannot be set by the candidate. The plan's criteria are written by the run that will be
# judged by them, so when a workflow places an input review before the build, that reviewer rules
# on them - approve, amend, add or drop - and only its set is gradeable.
# --------------------------------------------------------------------------------------------------

def _reviewed(ids):
    return {"plan": {"criteria": [{"id": i} for i in ids],
                     "review_loops": {"input": {"loops": [
                         {"n": 1, "criteria_review": {
                             "reviewer": "sa-0-input",
                             "criteria": [{"id": i} for i in ids]}}]}}}}


class TheInputReviewerRuling(unittest.TestCase):
    def test_no_ruling_is_none_not_an_empty_verdict(self):
        state = {"plan": {"criteria": [{"id": "a"}]}}
        self.assertIsNone(_input_criteria_review(state))
        self.assertIsNone(_approved_criteria(state),
                          "an absence of review must not read as 'approved nothing'")

    def test_a_ruling_yields_the_approved_set(self):
        self.assertEqual(_approved_criteria(_reviewed(["a", "b"])), {"a", "b"})

    def test_a_dropped_criterion_stops_being_required(self):
        # The arm committed two criteria; the input reviewer accepted one of them.
        state = _reviewed(["a"])
        state["plan"]["criteria"] = [{"id": "a"}, {"id": "b"}]
        self.assertEqual(_approved_criteria(state), {"a"})
        graded = {"pyramid": {"output_review": {"criteria": [
            {"criterion_id": "a", "verdict": "done-review"}]}}}
        state.update(graded)
        self.assertEqual(_ungraded_commitments(state), set(),
                         "a criterion the reviewer dropped must not keep the run open")

    def test_an_added_criterion_starts_being_required(self):
        # The reviewer demanded a criterion the arm had not written.
        state = _reviewed(["a", "c"])
        state["plan"]["criteria"] = [{"id": "a"}]
        graded = {"pyramid": {"output_review": {"criteria": [
            {"criterion_id": "a", "verdict": "done-review"}]}}}
        state.update(graded)
        self.assertEqual(_ungraded_commitments(state), {"c"},
                         "a criterion the reviewer added must be met before done")

    def test_the_loop_list_form_is_read_the_same_as_a_bare_record(self):
        a = _reviewed(["a"])
        b = {"plan": {"criteria": [{"id": "a"}],
                      "review_loops": {"input": {"criteria_review":
                          {"reviewer": "sa-0-input", "criteria": [{"id": "a"}]}}}}}
        self.assertEqual(_approved_criteria(a), _approved_criteria(b))


class TheExamMustBeAgreed(unittest.TestCase):
    """The four cases `_unruled_exam` has to tell apart.

    Kept as a unit test on the helper rather than an end-to-end close: a real selection is built by
    the catalogue, and `get()` discards one written straight into the state file. Testing the
    helper tests the decision; testing a fabricated selection would test the fixture.
    """

    @staticmethod
    def _state(steps, criteria, ruling=None):
        plan = {"criteria": [{"id": c} for c in criteria]}
        if ruling is not None:
            plan["review_loops"] = {"input": {"loops": [
                {"criteria_review": {"reviewer": "sa-0", "criteria": [{"id": c} for c in ruling]}}]}}
        return {"plan": plan, "pyramid": {"selection": {"steps": steps}}}

    def test_criteria_with_an_input_page_and_no_ruling_are_unruled(self):
        self.assertEqual(
            _unruled_exam(self._state(["authority", "review-input"], ["a", "b"])), {"a", "b"})

    def test_a_ruling_settles_it(self):
        self.assertEqual(
            _unruled_exam(self._state(["authority", "review-input"], ["a"], ruling=["a"])), set())

    def test_a_workflow_with_no_input_page_owes_nothing(self):
        self.assertEqual(_unruled_exam(self._state(["authority", "design-plan"], ["a"])), set())

    def test_no_committed_criteria_owes_nothing(self):
        self.assertEqual(_unruled_exam(self._state(["authority", "review-input"], [])), set())


class TheNoticeNamesTheUnruledExam(unittest.TestCase):
    """The gate is at close, but the notice must arrive while the review can still be paid for.

    Measured: round 67's first arm reached build-write with five pages done and plan.review_loops
    empty, and round 61's arm finished its walk with no input review at all. A refusal at close is
    correct and too late - the budget that would have bought the review is already spent.

    Order matters, and a test caught it: unread pages come first. A review cannot rule on criteria
    until the pages that state the requirements have been read, and a notice that names the exam to
    a run which has not read its own requirements sends it further off course.
    """

    @staticmethod
    def _state(steps, criteria, ruling=None, read=False):
        plan = {"criteria": [{"id": c} for c in criteria]}
        if ruling is not None:
            plan["review_loops"] = {"input": {"loops": [
                {"criteria_review": {"reviewer": "sa-0",
                                     "criteria": [{"id": c} for c in ruling]}}]}}
        pyramid = {"selection": {"steps": steps, "first_page": steps[0]}}
        if read:
            pyramid["completed_pages"] = list(steps)
        return {"goal": "g", "status": "active", "checkpoint_version": 1, "plan": plan,
                "pyramid": pyramid, "progress": [], "evidence": [],
                "verification": {"checks": [], "result": "pending"}}

    def test_unread_pages_come_before_the_exam(self):
        out = goal_progress(self._state(["authority", "review-input"], ["a", "b"]))

        assert "pages unread" in out["trigger"]
        assert "input review has not ruled" not in out["trigger"]

    def test_with_the_pages_read_the_unruled_exam_is_named(self):
        out = goal_progress(self._state(["authority", "review-input"], ["a", "b"], read=True))

        assert "input review has not ruled on the 2 committed criteria" in out["trigger"]

    def test_a_ruling_returns_the_notice_to_what_else_is_owed(self):
        out = goal_progress(self._state(["authority", "review-input"], ["a"], ruling=["a"], read=True))

        assert "input review has not ruled" not in out["trigger"]

    def test_a_workflow_without_an_input_page_is_unchanged(self):
        out = goal_progress(self._state(["authority", "design-plan"], ["a"], read=True))

        assert "input review has not ruled" not in out["trigger"]
