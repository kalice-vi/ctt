"""The internal goal: pages AND tier-1, and the output reviewer is the only judge of tier 1.

The goal a run is asked to hold is not "finish the steps". It is: every page of the workflow
opened, every tier-1 criterion graded done-review by the output reviewer, and then as much
tier 2 and tier 3 as the artifact can honestly carry. Each part has been lost in a way the
others did not catch:

- pages alone: a run that walks the workflow and writes a file passes while no criterion has
  been graded at all.
- tier-1 alone: a run that gets the easiest criterion graded passes while pages sit unread.
- tier-2 as a threshold: the goal becomes unsatisfiable in practice, because a criterion the
  artifact cannot honestly carry is still on the list, and a run that must meet it starts
  asserting instead of proving.
- **main grading itself**: the run records a passing check about its own artifact and calls
  the work done. That is the failure the reviewer split exists to make impossible, so it is
  asserted as its own case: `verification.checks` with verdict "pass" must not move the goal
  at all, and only `action="grade"` may.

The wording is part of the contract. Guidance that calls tier 2 "optional" is what a run
reads right before it decides to stop, so the trigger sentences are asserted too.

`_page_progress` is a closure inside register(), so these go through the real registered tool
and the real host hook - the shim that computes the goal and the note that states it, not a
copy of either.
"""

import json
import os
import pathlib
import sys
import tempfile
import unittest
from importlib import util as importlib_util
from unittest.mock import patch

B = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B))


def module(name, path):
    spec = importlib_util.spec_from_file_location(name, path)
    mod = importlib_util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_host_integration import HostContext  # noqa: E402


class InternalGoal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        # A bare temp HERMES_HOME has no catalog marker, so the service would fall back to
        # the JSON catalogue and the walk would test guides this benchmark never runs.
        self.env = patch.dict(os.environ, {"HERMES_HOME": self.tmp.name,
                                           "CTT_CATALOG": "markdown"})
        self.env.start()
        self.addCleanup(self.env.stop)

        self.host = module("goal_host", B / "ctt_host.py")
        self.ctx = HostContext()
        self.host.register(self.ctx)
        self.r = self.host.registry()
        self.ctx.hooks["pre_llm_call"](
            session_id="s", user_message="draw a pelican on a bicycle",
            is_first_turn=True, turn_id="t", task_id="goal-s")
        self.state = self.r.resolve(session_id="s", host_task_id="goal-s")
        self.mid = self.state["mission_id"]
        self.r.append_decision(self.mid, {
            "request_id": "gate-goal", "step": "gate", "status": "succeeded",
            "actual_model": "gemini-decision-1", "inference_succeeded": True,
            "decision_valid": True, "test_mode": False,
            "result": {"decision": "NEW", "needs_review": False}})
        self.r.route_task(self.mid)
        self.tool = self.ctx.tools["ctt_workflow"]

    def call(self, action, **args):
        raw = self.tool({"action": action, **args}, session_id="s", task_id="goal-s")
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(out.get("ok"), "call %s failed: %s" % (action, out.get("error")))
        return out

    def select(self, workflow, family):
        self.call("menu")
        self.call("select", choice_id=family, rationale="Family covering the whole task.")
        self.call("select", choice_id=workflow,
                  rationale="Workflow covering this task's dependencies and outcomes.")

    def state_now(self):
        return self.r.get(self.mid)

    def set_plan(self, criteria):
        self.r.checkpoint(self.mid, "state_update",
                          {"plan": {"criteria": criteria}})

    def observe(self, *call_ids):
        """Record a real tool observation per id: verification only accepts ids it can trace.

        The command has to be one the runtime can prove read-only; an unclassified command
        counts as a possible edit and stales the checks observed before it.
        """
        for call_id in call_ids:
            self.r.record_tool(session_id="s", host_task_id="goal-s", tool_name="terminal",
                               args={"cmd": "sha256sum out.svg"},
                               result={"exit_code": 0, "output": "0" * 64},
                               tool_call_id=call_id)

    def set_checks(self, checks):
        """Main's own verification - deliberately NOT the goal's authority."""
        self.observe(*sorted({c["source_tool_call_id"] for c in checks}))
        self.r.checkpoint(self.mid, "verification",
                          {"result": "pass" if checks else None, "checks": checks})

    def grade(self, criteria, reviewer="independent-reviewer"):
        """The output reviewer's grade, through the real tool action."""
        self.observe(*sorted({c["source_tool_call_id"] for c in criteria
                              if c.get("source_tool_call_id")}))
        return self.call("grade", reviewer=reviewer, criteria=criteria)

    def walk_all(self):
        """Open page after page until the walk has no page left."""
        for _ in range(40):
            out = self.call("page")
            block = out.get("progress") or {}
            if not block.get("remaining"):
                return
            self.call("next", source_tool_call_ids=[])
        self.fail("the walk did not finish in 40 pages")

    def progress(self):
        """Open the current page and read the goal the tool itself reports."""
        out = self.call("page")
        goal = out.get("goal") or {}
        return goal, (out.get("note") or goal.get("trigger") or "")

    # ------------------------------------------------------------------ the goal

    def test_a_done_review_grade_must_cite_a_call_the_mission_observed(self):
        """The goal reads this record as the floor for done, so a grade that names a reviewer and
        cites a call that never happened is the fabrication path, not a formality. Same rule the
        verification writer already applies to a passing check."""
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        # No citation at all, and a citation nothing observed: both are unattributable.
        for row in ({"criterion_id": "c1", "verdict": "done-review"},
                    {"criterion_id": "c1", "verdict": "done-review",
                     "source_tool_call_id": "never-observed"}):
            with self.assertRaisesRegex(ValueError, "observed"):
                self.r.stamp_output_review(self.mid, {"reviewer": "independent-reviewer",
                                                      "criteria": [row]})
        self.assertEqual(self.progress()[0].get("tier1_met"), 0,
                         "a grade the run cannot trace to evidence must not grade the criterion")
        # A failed or unproven grade claims nothing, so it needs no citation.
        self.r.stamp_output_review(self.mid, {"reviewer": "independent-reviewer",
                                              "criteria": [{"criterion_id": "c1",
                                                            "verdict": "failed"}]})
        self.assertEqual(self.progress()[0].get("tier1_met"), 0)
        # Once the call is really observed, the same grade lands.
        self.observe("real-call")
        self.r.stamp_output_review(self.mid, {"reviewer": "independent-reviewer",
                                              "criteria": [{"criterion_id": "c1",
                                                            "verdict": "done-review",
                                                            "source_tool_call_id": "real-call"}]})
        self.assertEqual(self.progress()[0].get("tier1_met"), 1)

    def test_pages_alone_do_not_meet_the_goal(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}, {"id": "c2", "tier": 1}])
        self.walk_all()
        progress, note = self.progress()
        self.assertTrue(progress.get("pages_done"), "the walk should record every page")
        self.assertEqual(progress.get("tier1_met"), 0)
        self.assertFalse(progress.get("goal_met"),
                         "every page read with nothing graded is not a met goal")
        self.assertIn("tier-1", note.lower())

    def test_one_grade_does_not_close_a_two_criterion_tier1(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}, {"id": "c2", "tier": 1}])
        self.grade([{"criterion_id": "c1", "verdict": "done-review",
                     "source_tool_call_id": "g1"}])
        self.walk_all()
        progress, _note = self.progress()
        self.assertEqual(progress.get("tier1_met"), 1)
        self.assertFalse(progress.get("goal_met"))
        self.assertEqual(progress.get("tier1_open"), ["c2"])

    def test_tier1_alone_does_not_meet_a_goal_with_pages_unread(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        self.grade([{"criterion_id": "c1", "verdict": "done-review",
                     "source_tool_call_id": "g1"}])
        progress, _note = self.progress()      # open one page only
        self.assertEqual(progress.get("tier1_met"), 1)
        self.assertFalse(progress.get("pages_done"))
        self.assertFalse(progress.get("goal_met"),
                         "tier-1 graded with pages unread is not a met goal")

    def test_pages_and_tier1_meet_the_goal_without_any_tier2(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}, {"id": "c2", "tier": 2}])
        self.grade([{"criterion_id": "c1", "verdict": "done-review",
                     "source_tool_call_id": "g1"}])
        self.walk_all()
        progress, _note = self.progress()
        self.assertTrue(progress.get("goal_met"),
                        "an ungraded tier-2 criterion must not block the goal")
        self.assertEqual(progress.get("tier2_met"), 0)

    def test_the_met_goal_trigger_invites_tier2_and_tier3(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1},
                       {"id": "c2", "tier": 2}, {"id": "c3", "tier": 2},
                       {"id": "c4", "tier": 3}])
        self.grade([{"criterion_id": "c1", "verdict": "done-review",
                     "source_tool_call_id": "g1"},
                    {"criterion_id": "c2", "verdict": "done-review",
                     "source_tool_call_id": "g2"}])
        self.walk_all()
        progress, note = self.progress()
        self.assertTrue(progress.get("goal_met"))
        self.assertEqual(progress.get("tier2_met"), 1)
        self.assertEqual(progress.get("tier2_open"), ["c3"],
                         "the open tier-2 criterion stays visible, not hidden")
        self.assertEqual(progress.get("tier3"), 1,
                         "an approved tier-3 item is tracked, never owed")
        self.assertEqual(progress.get("tier3_met"), 0)
        # The trigger the user specified, in its own words.
        self.assertIn("allowed to stop", note,
                      "a met goal must say stopping is permitted")
        self.assertIn("tier 2", note.lower(),
                      "a met goal must send the run back to tier 2")
        self.assertIn("never asserting more", note,
                      "maximising tier 2 must not read as licence to claim")

    def test_the_unmet_goal_trigger_sends_the_run_back_to_the_pages(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        progress, note = self.progress()      # open one page, grade nothing
        self.assertFalse(progress.get("goal_met"))
        self.assertIn("not completed", note,
                      "an unmet goal must say so plainly")
        self.assertIn("pages", note.lower())
        self.assertIn("tier-1", note.lower())

    def test_a_grade_counts_under_the_plain_spellings_of_the_field(self):
        self.select("creative-asset", "creative")
        for key in ("criterion_id", "criterion", "criteria_id", "id"):
            self.set_plan([{"id": "c1", "tier": 1}])
            self.grade([{key: "c1", "verdict": "done-review",
                         "source_tool_call_id": "g1"}])
            progress, _note = self.progress()
            self.assertEqual(progress.get("tier1_met"), 1,
                             "a grade under %r was not attributed" % key)
            self.r.stamp_output_review(self.mid, {"reviewer": "reset", "criteria": []})

    # ------------------------------------------------- self-grading is not authority

    def test_main_own_passing_check_does_not_move_the_goal(self):
        """The whole point of the split: a run cannot certify its own artifact."""
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        self.set_checks([{"criterion_id": "c1", "verdict": "pass",
                          "source_tool_call_id": "t1"}])
        self.walk_all()
        progress, note = self.progress()
        self.assertEqual(progress.get("tier1_met"), 0,
                         "main's own verdict must not count as the reviewer's grade")
        self.assertFalse(progress.get("goal_met"),
                         "a self-certified artifact is not a met goal")
        self.assertIn("not completed", note)

    def test_a_grade_needs_a_reviewer_identity(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        raw = self.tool({"action": "grade",
                         "criteria": [{"criterion_id": "c1", "verdict": "done-review"}]},
                        session_id="s", task_id="goal-s")
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertFalse(out.get("ok"))
        self.assertIn("reviewer identity", out.get("error", ""))

    def test_a_grade_against_an_unplanned_criterion_is_refused(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        raw = self.tool({"action": "grade", "reviewer": "independent-reviewer",
                         "criteria": [{"criterion_id": "made-up",
                                       "verdict": "done-review"}]},
                        session_id="s", task_id="goal-s")
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertFalse(out.get("ok"))
        self.assertIn("not in the plan", out.get("error", ""))

    def test_a_verdict_other_than_done_review_is_refused(self):
        self.select("creative-asset", "creative")
        self.set_plan([{"id": "c1", "tier": 1}])
        raw = self.tool({"action": "grade", "reviewer": "independent-reviewer",
                         "criteria": [{"criterion_id": "c1", "verdict": "looks fine"}]},
                        session_id="s", task_id="goal-s")
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertFalse(out.get("ok"))
        self.assertIn("done-review", out.get("error", ""))


    def test_a_regrade_overrides_an_earlier_verdict_on_the_same_criterion(self):
        """The newest verdict for a criterion is the one that counts.

        The `grade` tool refuses any verdict but `done-review`, so a stale row cannot arrive
        through the public action - which is exactly why the index must not silently keep a
        first verdict when a record written another way carries two.
        """
        from ctt_runtime import _grade_index
        index = _grade_index({"criteria": [{"criterion_id": "c1", "verdict": "fail"},
                                           {"criterion_id": "c1", "verdict": "done-review"}]})
        self.assertEqual(index.get("c1"), "done-review")


if __name__ == "__main__":
    unittest.main(verbosity=2)
