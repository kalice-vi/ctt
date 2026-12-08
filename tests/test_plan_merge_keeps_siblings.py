"""A later checkpoint must not destroy an earlier one's plan facts.

Measured, not imagined: after the input and output review loops had been recorded
under plan.review_loops, a checkpoint writing the process loop as
{"plan": {"review_loops": {"process": ...}}} left the plan carrying
review_loops == ["process"] alone. The delivery page requires the plan to show
both reviews, so the run would have presented itself as reviewed once - with a
record that agreed, because the record is what got overwritten.

The cause is a shallow merge: {**prior, **supplied} replaces a whole sub-mapping
whenever any sibling key is written. These tests fail on that behaviour and pass
once nested mappings merge.
"""

import importlib.util
import pathlib

import pytest

MODULE = pathlib.Path(__file__).resolve().parents[1] / "ctt_runtime.py"


def _registry():
    spec = importlib.util.spec_from_file_location("ctt_runtime_under_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Registry


def test_a_sibling_key_does_not_destroy_the_review_loops():
    Registry = _registry()
    previous = {
        "review_loops": {
            "input": {"loops": [{"verdict": "FAIL"}], "planned": 1, "ran": 1},
            "output": {"loops": [{"verdict": "FAIL"}], "planned": 1, "ran": 1},
        },
        "criteria_ids": ["defects-fixed"],
    }
    merged = Registry._merge_plan(previous, {"review_loops": {"process": {"loops": [{"verdict": "FAIL"}]}}})

    assert set(merged["review_loops"]) == {"input", "output", "process"}, (
        "a checkpoint that records the process loop dropped the input and output loops; "
        "the delivery page requires the plan to carry both reviews"
    )
    assert merged["review_loops"]["input"]["loops"][0]["verdict"] == "FAIL"


def test_the_supplied_value_still_wins_for_the_key_it_names():
    Registry = _registry()
    previous = {"review_loops": {"input": {"ran": 1}}}
    merged = Registry._merge_plan(previous, {"review_loops": {"input": {"ran": 2, "why_stopped": "one loop"}}})

    assert merged["review_loops"]["input"] == {"ran": 2, "why_stopped": "one loop"}


def test_an_explicit_empty_mapping_still_clears():
    Registry = _registry()
    previous = {"review_loops": {"input": {"ran": 1}}}
    merged = Registry._merge_plan(previous, {"review_loops": {}})

    assert merged["review_loops"] == {}


def test_lists_are_replaced_rather_than_merged():
    Registry = _registry()
    previous = {"criteria_ids": ["a", "b"]}
    merged = Registry._merge_plan(previous, {"criteria_ids": ["c"]})

    assert merged["criteria_ids"] == ["c"]


def test_untouched_keys_survive():
    Registry = _registry()
    previous = {"core": "ship it", "by_tier": {"1": 8}, "review_loops": {"input": {"ran": 1}}}
    merged = Registry._merge_plan(previous, {"verdict": "partial"})

    assert merged["core"] == "ship it"
    assert merged["by_tier"] == {"1": 8}
    assert merged["review_loops"] == {"input": {"ran": 1}}
    assert merged["verdict"] == "partial"
