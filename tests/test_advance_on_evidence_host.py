"""End-to-end: does the runtime actually ACCEPT an evidence-driven advance?

test_advance_on_evidence.py proves the service asks for the right advance using a recording
double. This file proves the other half, which is the half that can quietly fail in
production: the real Registry.checkpoint has its own preconditions - the page must be the
current one, the node must match the frozen page, `read_page` must name it, and any cited
tool_call_id must exist as a `tool_observed` event for THIS mission and must not have been
used by an earlier page. A service that writes a well-formed advance into a runtime that
refuses it is no better than no advance at all, and the refusal is swallowed by the host
hook's try/except so nothing would ever tell us.

This drives the real ctt_host hook: record the tool observation, then run the post-tool
transform that the host runs for every call, and assert the cursor moved by itself.
"""

import json
import os
import pathlib
import shutil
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


# The plugin registers skills, hooks and tools against the real host surface; inventing a
# stub here means testing a host that does not exist. Reuse the one the other host tests use.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_host_integration import HostContext  # noqa: E402


class AdvanceIsAcceptedByTheRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        # The real installs carry a `catalog` marker file saying `markdown`. A bare temp
        # HERMES_HOME has no marker, so resolve_catalog() returns None and the service
        # falls back to the JSON catalogue - five pages named 01-contract..05-delivery.
        # Without this the test walks the wrong catalogue and proves nothing about the
        # guides this benchmark actually runs.
        self.env = patch.dict(os.environ, {"HERMES_HOME": self.tmp.name,
                                           "CTT_CATALOG": "markdown"})
        self.env.start()
        self.addCleanup(self.env.stop)

        self.host = module("e2e_host", B / "ctt_host.py")
        self.ctx = HostContext()
        self.host.register(self.ctx)
        self.r = self.host.registry()
        self.ctx.hooks["pre_llm_call"](
            session_id="s", user_message="draw a pelican on a bicycle",
            is_first_turn=True, turn_id="t", task_id="host-s")
        self.state = self.r.resolve(session_id="s", host_task_id="host-s")
        self.mid = self.state["mission_id"]
        self.r.append_decision(self.mid, {
            "request_id": "gate-e2e", "step": "gate", "status": "succeeded",
            "actual_model": "gemini-decision-1", "inference_succeeded": True,
            "decision_valid": True, "test_mode": False,
            "result": {"decision": "NEW", "needs_review": False}})
        self.r.route_task(self.mid)
        self.tool = self.ctx.tools["ctt_workflow"]

    def call(self, action, **args):
        raw = self.tool({"action": action, **args}, session_id="s", task_id="host-s")
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(out.get("ok"), "call %s failed: %s" % (action, out.get("error")))
        return out

    def state_now(self):
        return self.r.get(self.mid)

    def select(self, workflow, family):
        self.call("menu")
        self.call("select", choice_id=family, rationale="Family covering the whole task.")
        leaf = self.call("select", choice_id=workflow,
                         rationale="Workflow covering this task's dependencies and outcomes.")
        return leaf

    def run_hook(self, tool_name, call_id, payload=None):
        """Exactly what the host does for a tool call, in the host's own order.

        post_tool_call is the hook that records the observation AND moves the cursor.
        transform_tool_result only rewrites the result text, and it deliberately ignores
        research tools whose selection is inactive - driving only the transform therefore
        proves nothing and passed while the cursor sat still (found by writing this test).
        """
        hook = self.ctx.hooks.get("post_tool_call")
        self.assertTrue(hook, "post_tool_call is not registered")
        return hook(session_id="s", task_id="host-s", tool_name=tool_name,
                    args={"label": call_id},
                    result=payload or {"content": "observed " + call_id},
                    tool_call_id=call_id)

    def current(self):
        return self.state_now()["pyramid"]["current_page"]

    def walk_to(self, page_id):
        """Reach a page and leave it OPEN, the way a run does before it does the work.

        Reading a page marks it read; the advance happens after the work. Arriving at the
        target means the previous page is recorded and the target is the cursor, untouched.
        """
        # `creative-asset` has no `research` row at all, so walking to it there could only
        # ever time out. Use the workflow whose plan actually carries the page.
        self.select("app-development-generic", "app-development")
        for _ in range(20):
            if self.current() == page_id:
                return
            self.call("page")
            self.call("next", source_tool_call_ids=[])
        self.fail("could not reach %r; the selected catalogue is not the markdown one" % page_id)

    def test_the_hook_is_registered_under_the_name_the_host_runs(self):
        """If the hook name is wrong the whole feature is dead code that tests still pass."""
        names = [n for n in self.ctx.hooks if "tool" in n]
        self.assertTrue(names, "no post-tool hook registered: %s" % list(self.ctx.hooks))

    def test_a_research_page_closes_itself_when_the_search_lands(self):
        """The r74 failure, reproduced and fixed.

        r74 read authority and contract, then wrote index.html. Here we walk to a page whose
        work is a web_search, run the search through the host hook, and require that the
        cursor moved on its own - with the runtime accepting the advance, not just the
        service proposing it.
        """
        self.walk_to("research")
        page = self.call("page")["page"]     # read it, as a run does, and stop there
        self.assertEqual(page["page_id"], "research")
        self.assertEqual(self.current(), "research")
        before = len(self.state_now()["pyramid"]["completed_pages"])

        self.run_hook("web_search", "call-search-1")

        after = self.state_now()
        pages = [p["page_id"] for p in after["pyramid"]["completed_pages"]]
        self.assertIn("research", pages,
                      "the search landed but the page stayed open - this is the r74 bug")
        self.assertEqual(len(after["pyramid"]["completed_pages"]), before + 1)
        self.assertNotEqual(self.current(), "research",
                            "the cursor must move off a page whose work just happened")

        record = after["pyramid"]["completed_pages"][-1]
        self.assertEqual(record["page_id"], "research")
        self.assertEqual(record["auto"], "evidence")
        self.assertEqual(record["source_tool_call_ids"], ["call-search-1"],
                         "the advance must cite the observation the runtime saw")

    def test_a_call_that_is_not_evidence_leaves_the_page_open(self):
        self.walk_to("research")
        self.call("page")
        self.assertEqual(self.current(), "research")

        self.run_hook("vision_analyze", "call-look-1")
        self.assertEqual(self.current(), "research",
                         "vision_analyze is not research evidence and must not advance it")
        pages = [p["page_id"] for p in self.state_now()["pyramid"]["completed_pages"]]
        self.assertNotIn("research", pages)

    def test_a_cited_id_the_mission_never_saw_is_refused_by_the_runtime(self):
        """The guard the service relies on: an invented citation cannot pass."""
        self.select("app-development-generic", "app-development")
        for _ in range(12):
            if self.current() == "research":
                break
            self.call("page")
            self.call("next", source_tool_call_ids=[])

        with self.assertRaises(ValueError):
            self.r.checkpoint(self.mid, "workflow_advance", {
                "page_id": "research", "node_id": "research",
                "next_page": "design-plan",
                "source_tool_call_ids": ["made-up-id"],
                "auto": "evidence",
            })


if __name__ == "__main__":
    unittest.main()
