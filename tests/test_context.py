"""TDD tests for the CTT independent context selector (staging).

Stdlib unittest only. All decision traffic goes through an injected fixture
transport, so nothing here touches the network and nothing is counted as
real inference.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path


import os
tempfile.tempdir = os.environ.get("TMPDIR") or str(Path(__file__).resolve().parents[2])
STAGE = Path(__file__).resolve().parents[1]
if str(STAGE) not in sys.path:
    sys.path.insert(0, str(STAGE))

from ctt_context import Controller, QuotaError, wire_questions  # noqa: E402


def qid_map(result):
    """question id -> candidate id for the relevance questions."""
    return dict(result.get("question_id_map", {}))


def sent_candidate_ids(calls):
    """Candidate ids actually sent, resolved through each call's own questions."""
    out = set()
    for call in calls:
        for _qid, spec in call["questions"].items():
            if spec.get("candidate_id"):
                out.add(spec["candidate_id"])
    return out


def cand(cid, text, **kw):
    d = {
        "id": cid,
        "text": text,
        "source": "skill://" + cid,
        "kind": "skill",
        "privacy": "public",
        "retrieved_at": "2026-11-20T00:00:00+00:00",
    }
    d.update(kw)
    return d


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class FixtureTransport:
    """Deterministic typed-answer fixture. Never real network."""

    live = False

    def __init__(self, answers=None, error=None, align=None, capture_wire=False):
        self.calls = []
        self.answers = answers or {}
        self.align = align or {}
        self.error = error
        self.capture_wire = capture_wire
        self.wire = []

    def __call__(self, payload):
        self.calls.append(json.loads(json.dumps(payload, ensure_ascii=False)))
        if self.capture_wire:
            self.wire.append({"questions": wire_questions(payload)})
        if self.error:
            raise self.error
        answers = {}
        for qid, spec in payload["questions"].items():
            cid = spec.get("candidate_id") or qid
            table = self.align if spec.get("contract") == "alignment" else self.answers
            spec_choice = table.get(cid) or table.get("*") or {"choice": "unclear", "confidence": 0.5}
            choice = spec_choice["choice"]
            conf = spec_choice.get("confidence", 0.9)
            keys = list(spec["criteria"])
            probs = {k: 0.0 for k in keys}
            if choice in probs:
                probs[choice] = conf
                rest = [k for k in keys if k != choice]
                for k in rest:
                    probs[k] = (1.0 - conf) / len(rest) if rest else 0.0
            answers[qid] = {
                "type": "choice",
                "choice": choice,
                "confidence": conf,
                "probabilities": probs,
            }
        self.calls_usage = {"total_input_tokens": 10}
        return {
            "answers": answers,
            "usage": {"total_input_tokens": 10, "total_tokens": 10},
            "provider_request_id": "fixture-1",
        }

    def sent_text(self):
        return json.dumps(self.calls, ensure_ascii=False)


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="cttctx-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        # copy real staging contracts/config into the isolated root
        for name in ("contracts.json", "context_config.json"):
            src = STAGE / name
            if src.is_file():
                shutil.copyfile(src, self.root / name)

    def ctrl(self, transport, config=None, root=None):
        controller = Controller(root or self.root, transport=transport, config=config)
        original_select = controller.select
        def public_fixture(*args, **kwargs):
            kwargs.setdefault("public_goal", True)
            return original_select(*args, **kwargs)
        controller.select = public_fixture
        return controller


class TestRelevance(Base):
    def test_multi_label_skills_independently_classified(self):
        t = FixtureTransport({"a": {"choice": "include"}, "b": {"choice": "exclude"}, "c": {"choice": "include"}})
        r = self.ctrl(t).select("build excel pivot", [cand("a", "pivot helper"), cand("b", "wedding speech"), cand("c", "excel ranges")])
        self.assertEqual([c["id"] for c in r["selected"]], ["a", "b", "c"])  # shadow keeps all
        self.assertEqual(r["recommended_dropped"], ["b"])
        self.assertEqual(r["question_count"], 3)
        self.assertEqual(r["request_count"], 1)
        q = t.calls[0]["questions"]
        m = qid_map(r)
        self.assertEqual(set(m.values()), {"a", "b", "c"})
        qa = next(k for k, v in m.items() if v == "a")
        self.assertIn("a", q[qa]["instructions"])
        self.assertEqual(q[qa]["type"], "choice")
        self.assertIn("include", q[qa]["criteria"])

    def test_multiquestion_payload_shape(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        self.ctrl(t).select("goal text", [cand("x1", "t1"), cand("x2", "t2")])
        payload = t.calls[0]
        self.assertIn("questions", payload)
        self.assertEqual(len(payload["questions"]), 2)
        blob = json.dumps(payload, ensure_ascii=False).lower()
        self.assertNotIn("generate", blob)
        self.assertNotIn("respond with json", blob)

    def test_uncertain_answer_retained(self):
        t = FixtureTransport({"a": {"choice": "unclear", "confidence": 0.4}})
        r = self.ctrl(t).select("g", [cand("a", "txt")])
        self.assertIn("a", r["uncertain_ids"])
        self.assertEqual([c["id"] for c in r["selected"]], ["a"])

    def test_low_confidence_exclude_is_not_a_confident_drop(self):
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.55}})
        cfg = self._active_cfg()
        r = self.ctrl(t, cfg).select("g", [cand("a", "txt")], mode="active")
        self.assertEqual([c["id"] for c in r["selected"]], ["a"])
        self.assertIn("a", r["uncertain_ids"])

    def _active_cfg(self):
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["active"] = {"enabled": True, "allowed_kinds": ["skill"], "require_public": True, "min_drop_confidence": 0.9}
        return cfg


class TestPrivacy(Base):
    def test_private_candidate_never_sent(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        private = cand("m1", "SECRET-MEMORY internal salary table", privacy="private", kind="memory")
        pub = cand("p1", "public docs page", privacy="public", kind="research")
        self.ctrl(t).select("g", [private, pub])
        self.assertNotIn("SECRET-MEMORY", t.sent_text())
        sent_ids = sent_candidate_ids(t.calls)
        self.assertNotIn("m1", sent_ids)
        self.assertIn("p1", sent_ids)

    def test_unknown_privacy_defaults_private(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        r = self.ctrl(t).select("g", [{"id": "u", "text": "UNKNOWN-TEXT-LEAK", "source": "s", "kind": "memory"}])
        self.assertEqual(r["selected"][0]["privacy"], "private")
        self.assertNotIn("UNKNOWN-TEXT-LEAK", t.sent_text())

    def test_private_sent_only_with_explicit_config_and_public_goal(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["allow_private_cloud"] = True
        cfg["policy_approved"] = True
        priv = cand("m1", "internal note", privacy="private", kind="memory")
        self.ctrl(t, cfg).select("g", [priv], public_goal=True)
        self.assertIn("m1", sent_candidate_ids(t.calls))
        # ...but not when the goal is not public
        t2 = FixtureTransport({"*": {"choice": "include"}})
        self.ctrl(t2, cfg).select("g", [priv], public_goal=False)
        self.assertNotIn("m1", sent_candidate_ids(t2.calls))

    def test_secret_in_goal_forces_local_only(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        r = self.ctrl(t).select("use key sk-" + 'abcdefghijklmnopqrstuvwx', [cand("p", "pub", privacy="public")], public_goal=True)
        self.assertEqual(t.calls, [])
        self.assertEqual(r["network_called"], 0)
        self.assertTrue(r["secret_detected"])
        self.assertFalse(r["public_goal"])

    def test_no_private_batching_without_consent(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        privs = [cand(f"m{i}", f"private-{i}", privacy="private", kind="memory") for i in range(3)]
        r = self.ctrl(t).select("g", privs)
        self.assertEqual(len(r["selected"]), 3)
        self.assertEqual([c for c in t.calls], [])


class TestModes(Base):
    def test_shadow_keeps_context_and_reports_recommendation(self):
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.99}, "b": {"choice": "include"}})
        r = self.ctrl(t).select("g", [cand("a", "x"), cand("b", "y")])
        self.assertEqual(r["mode"], "shadow")
        self.assertEqual([c["id"] for c in r["selected"]], ["a", "b"])
        self.assertEqual(r["dropped_ids"], [])
        self.assertEqual(r["recommended_dropped"], ["a"])

    def test_active_confident_drop_only(self):
        cfg = TestRelevance._active_cfg(self)
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.97}, "b": {"choice": "include", "confidence": 0.95}})
        r = self.ctrl(t, cfg).select("g", [cand("a", "x"), cand("b", "y")], mode="active")
        self.assertEqual(r["mode"], "active")
        self.assertEqual([c["id"] for c in r["selected"]], ["b"])
        self.assertEqual(r["dropped_ids"], ["a"])

    def test_active_mode_refused_for_private_candidates_falls_back_to_shadow(self):
        cfg = TestRelevance._active_cfg(self)
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.99}})
        r = self.ctrl(t, cfg).select("g", [cand("a", "x", privacy="private", kind="memory")], mode="active")
        self.assertEqual(r["mode"], "shadow")
        self.assertIn("active_refused", r)

    def test_provider_error_retains_everything(self):
        t = FixtureTransport(error=RuntimeError("decisions 503"))
        r = self.ctrl(t).select("g", [cand("a", "x"), cand("b", "y")])
        self.assertEqual([c["id"] for c in r["selected"]], ["a", "b"])
        self.assertEqual(set(r["uncertain_ids"]), {"a", "b"})
        self.assertEqual(r["inference_succeeded"], 0)
        self.assertEqual(r["network_called"], 1)
        self.assertEqual(r["decisions"][0]["status"], "failed")

    def test_bool_and_nonfinite_answers_are_invalid(self):
        class Bad(FixtureTransport):
            def __call__(self, payload):
                self.calls.append(payload)
                out = {}
                for qid, spec in payload["questions"].items():
                    keys = list(spec["criteria"])
                    if qid == "a":
                        out[qid] = {"type": "choice", "choice": keys[0], "confidence": True, "probabilities": {k: (1.0 if k == keys[0] else 0.0) for k in keys}}
                    else:
                        out[qid] = {"type": "choice", "choice": keys[0], "confidence": float("nan"), "probabilities": {k: (1.0 if k == keys[0] else 0.0) for k in keys}}
                return {"answers": out, "usage": {}}

        cfg = TestRelevance._active_cfg(self)
        r = self.ctrl(Bad(), cfg).select("g", [cand("a", "x"), cand("b", "y")], mode="active")
        self.assertEqual(sorted(c["id"] for c in r["selected"]), ["a", "b"])
        self.assertEqual(sorted(r["uncertain_ids"]), ["a", "b"])
        self.assertTrue(r["invalid_answers"])


class TestScopeAndMandatory(Base):
    def test_mandatory_is_pinned_and_never_asked_or_dropped(self):
        cfg = TestRelevance._active_cfg(self)
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.99}})
        r = self.ctrl(t, cfg).select("g", [cand("a", "x", mandatory=True), cand("b", "y")], mode="active")
        self.assertEqual([c["id"] for c in r["selected"]], ["a", "b"])
        self.assertNotIn("a", sent_candidate_ids(t.calls))
        self.assertEqual(r["mandatory_ids"], ["a"])

    def test_expired_scope_excluded_deterministically(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        old = cand("old", "stale", scope={"expires_at": "2000-01-01T00:00:00+00:00"})
        other = cand("ot", "task mismatch", scope={"task_id": "other-task"})
        r = self.ctrl(t).select("g", [old, other, cand("ok", "fine")], task_id="t1")
        self.assertEqual([c["id"] for c in r["selected"]], ["ok"])
        self.assertEqual(set(r["exclusions_ids"]), {"old", "ot"})
        reasons = {e["id"]: e["reason"] for e in r["exclusions"]}
        self.assertEqual(reasons["old"], "expired")
        self.assertEqual(reasons["ot"], "scope_task_mismatch")
        asked = sent_candidate_ids(t.calls)
        self.assertEqual(asked, {"ok"})  # excluded candidates never sent


class TestLivePath(Base):
    def test_excerpt_content_is_sent_as_evidence(self):
        # A relevance decision without the candidate text is meaningless:
        # the excerpt must ride in the input evidence, keyed by candidate id.
        t = FixtureTransport({"*": {"choice": "include"}})
        r = self.ctrl(t).select("g", [cand("a", "PIVOT-TABLE-CONTENT"),
                                      cand("m", "PRIVATE-BODY", privacy="private", kind="memory")])
        blob = json.dumps(t.calls, ensure_ascii=False)
        self.assertIn("PIVOT-TABLE-CONTENT", blob)
        self.assertNotIn("PRIVATE-BODY", blob)
        self.assertIn("a", json.loads(t.calls[0]["input"])["candidates"])
        self.assertNotIn("m", json.loads(t.calls[0]["input"])["candidates"])

    def test_wire_payload_has_only_api_fields(self):
        # Decisions API rejects unknown question parameters (candidate_id, quote)
        from ctt_context import wire_questions

        t = FixtureTransport({"*": {"choice": "include"}}, align={"*": {"choice": "neutral"}},
                             capture_wire=True)
        self.ctrl(t).select("g", [cand("a", "x"),
                                  {"id": "r", "text": "s", "source": "https://e.x", "kind": "research",
                                   "privacy": "public", "quote": "q"}])
        self.assertTrue(t.wire)
        for call in t.wire:
            for qid, spec in call["questions"].items():
                self.assertEqual(set(spec), {"type", "instructions", "criteria"})
                self.assertRegex(qid, r"^[A-Za-z0-9_-]{1,64}$")

    def test_question_ids_match_api_pattern_and_map_back(self):
        # API: question IDs must be 1-64 chars matching [A-Za-z0-9_-]+
        import re as _re

        t = FixtureTransport({"*": {"choice": "include"}}, align={"*": {"choice": "neutral", "confidence": 0.8}})
        weird = [cand("skill:with/colon", "a", kind="skill"),
                 {"id": "https://e.x/page?id=1", "text": "snip", "source": "https://e.x",
                  "kind": "research", "privacy": "public", "quote": "snip"}]
        r = self.ctrl(t).select("g", weird)
        qids = [q for c in t.calls for q in c["questions"]]
        self.assertTrue(qids)
        for qid in qids:
            self.assertRegex(qid, r"^[A-Za-z0-9_-]{1,64}$")
        self.assertEqual(len(set(qids)), len(qids))
        self.assertEqual([c["id"] for c in r["selected"]], ["skill:with/colon", "https://e.x/page?id=1"])
        self.assertEqual(set(r["question_id_map"].values()), {"skill:with/colon", "https://e.x/page?id=1"})
        self.assertIn("https://e.x/page?id=1", r["alignment"])  # judged separately, keyed by candidate id

    def test_live_transport_counts_inference_and_marks_not_test_mode(self):
        class Live(FixtureTransport):
            live = True

        t = Live({"*": {"choice": "include"}})
        r = self.ctrl(t).select("g", [cand("a", "x")])
        self.assertEqual(r["test_mode"], False)
        self.assertEqual(r["inference_succeeded"], 1)
        self.assertEqual(r["network_called"], 1)

    def test_public_goal_sends_public_web_snippets_only(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        pub = {"id": "w1", "text": "public search snippet about python", "source": "https://docs.python.org/x",
               "kind": "research", "privacy": "public", "quote": "python docs"}
        mem = {"id": "m9", "text": "my private note", "source": "memory://n", "kind": "memory"}
        r = self.ctrl(t).select("how do I install python", [pub, mem], public_goal=True)
        self.assertTrue(r["public_goal"])
        asked = sent_candidate_ids(t.calls)
        self.assertIn("w1", asked)
        self.assertNotIn("m9", asked)
        self.assertIn("m9", r["unsent_private_ids"])
        self.assertEqual([c["id"] for c in r["selected"]], ["w1", "m9"])


class TestProvenanceAndCache(Base):
    def test_provenance_content_hash_and_source_preserved(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        c = cand("a", "exact excerpt text", source="file:///doc.md")
        r = self.ctrl(t).select("g", [c])
        got = r["selected"][0]
        self.assertEqual(got["source"], "file:///doc.md")
        self.assertEqual(got["excerpt"], "exact excerpt text")
        self.assertEqual(got["hash"], sha("exact excerpt text"))

    def test_cache_hit_not_counted_and_invalidated_by_content_or_contract(self):
        t1 = FixtureTransport({"*": {"choice": "include"}})
        c1 = self.ctrl(t1)
        first = c1.select("g", [cand("a", "text v1")])
        self.assertEqual(first["request_count"], 1)
        t2 = FixtureTransport({"*": {"choice": "include"}})
        second = self.ctrl(t2).select("g", [cand("a", "text v1")])
        self.assertEqual(second["request_count"], 0)
        self.assertEqual(second["network_called"], 0)
        self.assertTrue(second["cached"])
        self.assertEqual(t2.calls, [])
        # changed source content -> new key -> real request
        t3 = FixtureTransport({"*": {"choice": "include"}})
        third = self.ctrl(t3).select("g", [cand("a", "text v2")])
        self.assertEqual(third["request_count"], 1)
        self.assertFalse(third["cached"])
        self.assertEqual(len(t3.calls), 1)
        # changed contract version -> invalidated
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        contracts = json.loads((STAGE / "contracts.json").read_text(encoding="utf-8"))
        contracts["contracts"]["relevance"]["version"] = "relevance.v9"
        self._rehash(contracts)
        alt = Path(tempfile.mkdtemp(prefix="cttctx2-"))
        self.addCleanup(shutil.rmtree, alt, True)
        (alt / "contracts.json").write_text(json.dumps(contracts), encoding="utf-8")
        t5 = FixtureTransport({"*": {"choice": "include"}})
        c5 = Controller(alt, transport=t5, config=cfg)
        c5.select("g", [cand("a", "text v1")], public_goal=True)
        self.assertEqual(len(t5.calls), 1)

    @staticmethod
    def _rehash(doc):
        body = json.dumps(doc["contracts"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        doc["spec_hash"] = hashlib.sha256(body.encode("utf-8")).hexdigest()

    def test_tampered_contract_hash_is_rejected(self):
        contracts = json.loads((STAGE / "contracts.json").read_text(encoding="utf-8"))
        contracts["contracts"]["relevance"]["question_template"] = "tampered {candidate_id}"
        alt = Path(tempfile.mkdtemp(prefix="cttctx3-"))
        self.addCleanup(shutil.rmtree, alt, True)
        (alt / "contracts.json").write_text(json.dumps(contracts), encoding="utf-8")
        t = FixtureTransport()
        with self.assertRaises(Exception):
            Controller(alt, transport=t, config={"mode": "shadow"}).select("g", [cand("a", "x")])


class TestQuota(Base):
    def test_rpm_reservation_blocks_second_call(self):
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["quota"] = {"rpm": 1, "tpm": 100000, "rpd": 100, "max_inflight": 2}
        t = FixtureTransport({"*": {"choice": "include"}})
        first = self.ctrl(t, cfg).select("g", [cand("a", "x")])
        self.assertEqual(first["network_called"], 1)
        t2 = FixtureTransport({"*": {"choice": "include"}})
        second = self.ctrl(t2, cfg).select("g2", [cand("b", "y")])
        self.assertEqual(t2.calls, [])
        self.assertEqual(second["network_called"], 0)
        self.assertTrue(second["quota_denied"])
        self.assertEqual([c["id"] for c in second["selected"]], ["b"])

    def test_shared_sqlite_inflight_across_threads(self):
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["quota"] = {"rpm": 50, "tpm": 100000, "rpd": 100, "max_inflight": 1}

        class Slow(FixtureTransport):
            def __call__(self, payload):
                import time
                time.sleep(0.4)
                return super().__call__(payload)

        results = {}
        exceptions = []

        def run(name, goal):
            tr = Slow({"*": {"choice": "include"}})
            try: results[name] = Controller(self.root, transport=tr, config=cfg).select(goal, [cand("a", "x")], public_goal=True)
            except Exception as error: exceptions.append(str(error))

        threads = [threading.Thread(target=run, args=(f"w{i}", f"g{i}")) for i in range(3)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual(exceptions, [])
        self.assertEqual(len(results), 3)
        denied = [k for k, v in results.items() if v["quota_denied"]]
        ok = [k for k, v in results.items() if not v["quota_denied"]]
        self.assertTrue(ok)
        self.assertTrue(denied)
        for v in results.values():
            self.assertEqual([c["id"] for c in v["selected"]], ["a"])

    def test_quota_exceeded_class_exists(self):
        self.assertTrue(issubclass(QuotaError, Exception))


class TestGroupingAndAdapters(Base):
    def test_groups_capped_by_count_and_tokens(self):
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["grouping"] = {"max_candidates": 4, "max_input_tokens": 4000}
        t = FixtureTransport({"*": {"choice": "include"}})
        cands = [cand(f"c{i}", "word " * 40) for i in range(13)]
        r = self.ctrl(t, cfg).select("g", cands)
        self.assertEqual(len(r["selected"]), 13)
        self.assertEqual(r["question_count"], 13)
        self.assertEqual(r["request_count"], 4)  # ceil(13/4)
        for call in t.calls:
            self.assertLessEqual(len(call["questions"]), 4)
            self.assertLessEqual(call["input_estimate_tokens"], 4000)

    def test_token_pressure_splits_group_before_count_cap(self):
        cfg = json.loads((STAGE / "context_config.json").read_text(encoding="utf-8"))
        cfg["grouping"] = {"max_candidates": 10, "max_input_tokens": 400}
        t = FixtureTransport({"*": {"choice": "include"}})
        cands = [cand(f"d{i}", "tok " * 200) for i in range(4)]  # ~200 tokens each
        r = self.ctrl(t, cfg).select("g", cands)
        self.assertEqual(r["question_count"], 4)
        self.assertGreater(r["request_count"], 1)
        for call in t.calls:
            self.assertLessEqual(call["input_estimate_tokens"], 400)

    def test_adapters_are_shape_generic(self):
        # adapters: memory stays private/local, research + skill are public
        t = FixtureTransport({"*": {"choice": "include"}})
        mem = {"id": "mem1", "text": "memory body", "source": "memory://x", "kind": "memory"}
        res = {"id": "r1", "text": "snippet", "source": "https://e.x", "kind": "research", "privacy": "public", "quote": "q", "revision": "r2", "extra": {"deep": 1}}
        sk = cand("s1", "skill body")
        r = self.ctrl(t).select("g", [mem, res, sk])
        self.assertEqual(sorted(c["id"] for c in r["selected"]), ["mem1", "r1", "s1"])
        for entry in r["selected"]:
            self.assertEqual(set(entry) >= {"id", "source", "excerpt", "hash", "kind", "mandatory", "privacy"}, True)
        self.assertEqual(len(t.calls), 1)

    def test_source_alignment_is_separate_and_not_universal_truth(self):
        t = FixtureTransport({"*": {"choice": "include"}}, align={"r1": {"choice": "contradiction", "confidence": 0.9}})
        c = cand("r1", "The sky is green.", kind="research", privacy="public", quote="sky green", source="https://e.x")
        r = self.ctrl(t).select("what colour is the sky", [c])
        self.assertEqual([x["id"] for x in r["selected"]], ["r1"])
        self.assertEqual(r["alignment"]["r1"], "contradiction")
        # separate contract question, not applied to skill candidates, no global rewrite
        align_calls = [call for call in t.calls
                       if any(spec.get("candidate_id") == "r1" and q != next(k for k, v in qid_map(r).items() if v == "r1")
                              for q, spec in call["questions"].items())]
        self.assertEqual(len(align_calls), 1)
        self.assertNotIn("align:", json.dumps(r["selected"]))

    def test_no_deletion_of_underlying_memory(self):
        t = FixtureTransport({"a": {"choice": "exclude", "confidence": 0.99}})
        src = [cand("a", "keep me", privacy="private", kind="memory")]
        snapshot = json.dumps(src, sort_keys=True)
        cfg = TestRelevance._active_cfg(self)
        r = self.ctrl(t, cfg).select("g", src, mode="active")
        self.assertEqual(json.dumps(src, sort_keys=True), snapshot)
        # private candidates are never sent, so active mode falls back to shadow
        self.assertEqual(r["mode"], "shadow")
        self.assertEqual([c["id"] for c in r["selected"]], ["a"])
        self.assertTrue(r["no_deletion"])

    def test_budget_and_counts_reported(self):
        t = FixtureTransport({"*": {"choice": "include"}})
        r = self.ctrl(t).select("g", [cand("a", "x" * 400)])
        for key in ("selected", "dropped_ids", "uncertain_ids", "decisions", "receipts", "network_called",
                    "mode", "request_count", "question_count", "token_estimate", "context_budget", "test_mode"):
            self.assertIn(key, r)
        self.assertEqual(r["context_budget"], 6000)
        self.assertEqual(r["test_mode"], True)
        self.assertEqual(r["inference_succeeded"], 0)

    def test_receipt_sink_gets_full_result_and_flags(self):
        sink = {}
        t = FixtureTransport({"*": {"choice": "include"}})
        Controller(self.root, transport=t, receipt_sink=sink.update, config=None).select("g", [cand("a", "x")], task_id="tk1")
        self.assertTrue(sink)
        self.assertEqual(sink["task_id"], "tk1")
        self.assertIs(sink["test_mode"], True)
        self.assertEqual(sink["inference_succeeded"], 0)
        self.assertIn("selected", sink)


if __name__ == "__main__":
    unittest.main(verbosity=2)
