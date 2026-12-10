"""A round is one set of conditions, or it is not a round.

Round 64 recorded three repository commits and two plugin digests across its nine arms, and the
comparison read as one experiment. Nothing in any receipt said otherwise, because no receipt was
ever compared with another - each was checked only against the file it named.

The manifest is written by the first arm of a round and checked by every later one. A difference in
a condition the arm is answering refuses that arm instead of producing a number that cannot be
placed beside its siblings. Revision spread is recorded rather than refused, because a comparator
legitimately runs different code from a treatment - what must match is the question being asked.
"""

import importlib.util
import json
import tempfile
import unittest
import pathlib
import sys

import pytest

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "run_arm.py"


def _mod():
    spec = importlib.util.spec_from_file_location("run_arm_manifest", MODULE)
    module = importlib.util.module_from_spec(spec)
    argv = sys.argv
    sys.argv = ["run_arm.py", "--help"]
    try:
        spec.loader.exec_module(module)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return module


def _plan(arm="pelican-ctt", **over):
    plan = {"arm": arm, "topic": "pelican", "brief_sha256": "b" * 64, "model": "gpt-6-luna-silicloud",
            "provider": "vilao", "max_turns": 200, "run_budget": 1800,
            "repo_commit": "c" * 40, "plugin_source_sha256": "d" * 64}
    plan.update(over)
    return plan


def test_the_first_arm_freezes_the_round(tmp_path):
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"

    manifest = m.freeze_or_check_manifest(path, _plan())

    assert path.is_file()
    assert manifest["run_budget"] == 1800
    assert [a["arm"] for a in json.loads(path.read_text())["pelican"]["arms"]] == ["pelican-ctt"]


def test_a_matching_arm_joins_and_is_recorded(tmp_path):
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"
    m.freeze_or_check_manifest(path, _plan("pelican-ctt"))

    m.freeze_or_check_manifest(path, _plan("pelican-none", plugin_source_sha256=None,
                                           repo_commit="e" * 40))

    arms = json.loads(path.read_text())["pelican"]["arms"]
    assert [a["arm"] for a in arms] == ["pelican-ctt", "pelican-none"]
    # The comparator ran different code; that is recorded, not refused.
    assert arms[1]["plugin_source_sha256"] is None


def test_a_different_budget_is_refused_and_both_values_are_named(tmp_path):
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"
    m.freeze_or_check_manifest(path, _plan())

    with pytest.raises(SystemExit) as exc:
        m.freeze_or_check_manifest(path, _plan("city-ctt", run_budget=900))

    message = str(exc.value)
    assert "1800" in message and "900" in message, "a refusal must name both values, not just fail"
    assert "city-ctt" in message


def test_a_different_model_is_refused(tmp_path):
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"
    m.freeze_or_check_manifest(path, _plan())

    with pytest.raises(SystemExit):
        m.freeze_or_check_manifest(path, _plan("city-ctt", model="another-model"))


def test_a_different_brief_is_refused(tmp_path):
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"
    m.freeze_or_check_manifest(path, _plan())

    with pytest.raises(SystemExit):
        m.freeze_or_check_manifest(path, _plan("city-ctt", brief_sha256="f" * 64))


def test_the_catalogue_and_plugin_digest_are_not_frozen_conditions(tmp_path):
    """Comparators load no plugin; freezing the digest would refuse every real pair."""
    m = _mod()
    path = tmp_path / "round9" / "MANIFEST.json"
    m.freeze_or_check_manifest(path, _plan(catalog_sha256="a" * 64))

    # Must not raise: the comparators' absent catalogue and digest are expected.
    m.freeze_or_check_manifest(path, _plan("pelican-none", catalog_sha256=None,
                                           plugin_source_sha256=None))

class ARoundFreezesConditionsPerTopic(unittest.TestCase):
    """A round compares arms within a topic, and each topic has its own brief.

    Round 67 froze one brief for the whole round, so its third arm - a different topic - was
    refused for having a different brief, which is what a different topic necessarily has. The
    guard was right about what it protects and wrong about its scope: it stopped the measurement
    P2 depends on.
    """

    def setUp(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import run_arm
        self.ra = run_arm
        self.tmp = Path(tempfile.mkdtemp()) / "MANIFEST.json"
        self.base = {"model": "m", "provider": "p", "max_turns": 200, "run_budget": 1800,
                     "repo_commit": "abc", "plugin_source_sha256": None}

    def _run(self, topic, arm, brief, **over):
        plan = dict(self.base, topic=topic, arm=arm, brief_sha256=brief)
        plan.update(over)
        return self.ra.freeze_or_check_manifest(self.tmp, plan)

    def test_three_topics_in_one_round_are_all_accepted(self):
        for topic, brief in (("pelican", "AAA"), ("village", "BBB"), ("city", "CCC")):
            self._run(topic, topic + "-ctt", brief)

        self.assertEqual(sorted(json.loads(self.tmp.read_text())), ["city", "pelican", "village"])

    def test_the_same_topic_with_a_different_budget_is_refused(self):
        self._run("pelican", "pelican-ctt", "AAA")

        with self.assertRaises(SystemExit) as caught:
            self._run("pelican", "pelican-none", "AAA", run_budget=900)

        self.assertIn("topic 'pelican'", str(caught.exception))

    def test_the_same_topic_with_a_different_brief_is_refused(self):
        self._run("pelican", "pelican-ctt", "AAA")

        with self.assertRaises(SystemExit):
            self._run("pelican", "pelican-skill", "ZZZ")

    def test_arms_on_one_topic_are_recorded_together(self):
        self._run("pelican", "pelican-ctt", "AAA")
        self._run("pelican", "pelican-none", "AAA")

        doc = json.loads(self.tmp.read_text())
        self.assertEqual(len(doc["pelican"]["arms"]), 2)
