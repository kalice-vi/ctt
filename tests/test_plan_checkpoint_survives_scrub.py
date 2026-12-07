"""A plan checkpoint must survive scrubbing, and secrets must still not.

Measured regression: three missions recorded `criteria: 0` while the plan carried four to six
graded criteria. The stored payload shows why - every field of every criterion was
'[truncated:depth]'. _scrub cut at depth eight, and a checkpoint nests deeper than that
(args.calls[0].arguments.payload.plan.criteria[n].statement sits at depth nine), so the merge
received a list of empty dicts and recorded nothing to review against.

The two properties below have to hold together: the payload keeps its content, and a secret at
any depth is still removed. Raising the ceiling only for the first would be a leak.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ctt_runtime as R


def plan_checkpoint(criteria):
    """The nesting a real ctt_task checkpoint arrives in."""
    return {
        "tool_name": "tool_call",
        "tool_call_id": "call_ba11c7fe64894581b7a37e745cf46799",
        "args": {
            "calls": [
                {
                    "arguments": {
                        "action": "checkpoint",
                        "event_key": "plan-frame",
                        "payload": {
                            "plan": {
                                "frame": ["harbour.svg", "NOTES.md"],
                                "core": "deliver both",
                                "criteria": criteria,
                            }
                        },
                    }
                }
            ]
        },
    }


def unpack(scrubbed):
    return scrubbed["args"]["calls"][0]["arguments"]["payload"]["plan"]["criteria"]


class PlanCheckpointSurvivesScrub(unittest.TestCase):
    def test_criteria_fields_survive_at_real_depth(self):
        criteria = [
            {
                "id": "c1",
                "tier": 1,
                "statement": "The harbour reads as one connected map",
                "observable": "routes join across the water",
                "relation_and_falsifier": "joined routes imply continuity; a gap falsifies it",
                "evidence": "rendered viewport",
            }
        ]
        got = unpack(R._scrub(plan_checkpoint(criteria), set()))[0]
        self.assertEqual(got, criteria[0])
        self.assertNotIn("[truncated:depth]", str(got))

    def test_six_criteria_all_survive(self):
        criteria = [
            {"id": f"c{i}", "tier": 1 if i < 3 else 2, "statement": f"criterion {i} holds"}
            for i in range(6)
        ]
        got = unpack(R._scrub(plan_checkpoint(criteria), set()))
        self.assertEqual(len(got), 6)
        self.assertEqual([c["id"] for c in got], [f"c{i}" for i in range(6)])

    def test_provenance_id_survives_advance_payload(self):
        # The walk rejects an advance whose tool_call_id is a marker instead of a real id.
        payload = {
            "args": {
                "calls": [
                    {
                        "arguments": {
                            "page_id": "design-plan",
                            "source_tool_call_ids": ["call_ba11c7fe64894581b7a37e745cf46799"],
                        }
                    }
                ]
            }
        }
        got = R._scrub(payload, set())["args"]["calls"][0]["arguments"]
        self.assertEqual(got["source_tool_call_ids"], ["call_ba11c7fe64894581b7a37e745cf46799"])


class SecretsStillGoDeep(unittest.TestCase):
    def test_secret_at_depth_nine_is_redacted(self):
        node = {"token": "sk-abc123"}
        for key in reversed("abcdefghi"):
            node = {key: node}
        out = R._scrub(node, set())
        for key in "abcdefghi":
            out = out[key]
        self.assertEqual(out["token"], R.REDACTED)

    def test_secret_inside_criteria_is_redacted(self):
        # The same deep container that must keep its statements must not keep a secret.
        criteria = [{"id": "c1", "statement": "holds", "api_key": "sk-live-9f8e7d6c5b4a"}]
        got = unpack(R._scrub(plan_checkpoint(criteria), set()))[0]
        self.assertEqual(got["api_key"], R.REDACTED)
        self.assertEqual(got["statement"], "holds")


if __name__ == "__main__":
    unittest.main()
