"""TDD: compact typed choice API for workflow gates and end-task reflection.

Fixture transports below are test doubles: a return from them is never real
inference and must stay flagged as such in the result and receipt.
"""
from __future__ import annotations

import importlib.util
import io
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "workflow_decisions_under_test", ROOT / "skills/ctt/decisions/decision_call.py"
)
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

FIT_OPTIONS = {
    "keep": "Reuse the shipped materials unchanged",
    "improve": "Revise a node or page",
    "create_child": "Author a small local candidate",
    "core_proposal": "Propose an upstream change",
    "insufficient_evidence": "Do not claim a fit",
}
GATE_OPTIONS = {"root": "Root workflow family", "research": "Research workflow"}


class FixtureTransport:
    live = False

    def __init__(self, choice="root", confidence=0.92):
        self.choice = choice
        self.confidence = confidence
        self.calls = []
        self.error = None

    def __call__(self, body):
        self.calls.append(json.loads(json.dumps(body, ensure_ascii=False)))
        if self.error:
            raise self.error
        qid = next(iter(body["questions"]))
        keys = list(body["questions"][qid]["criteria"])
        chosen = self.choice
        probs = {k: 0.0 for k in keys}
        if chosen in probs:
            probs[chosen] = self.confidence
            for other in keys:
                if other != chosen:
                    probs[other] = (1.0 - self.confidence) / (len(keys) - 1)
        else:
            probs = {chosen: 1.0}
        return {
            "answers": {
                qid: {
                    "type": "choice",
                    "choice": chosen,
                    "confidence": self.confidence,
                    "probabilities": probs,
                }
            },
            "usage": {"total_output_tokens": 0, "total_input_tokens": 42},
            "provider_request_id": "fixture-request",
        }


class TypedChoiceTests(unittest.TestCase):
    def test_compact_choice_returns_valid_fields_and_flagged_fixture_receipt(self):
        fixture = FixtureTransport(choice="root")
        result = dec.choose_options(
            options=GATE_OPTIONS,
            evidence={"gate_id": "root", "tier": "controlled"},
            phase="workflow_gate",
            mission_id="m-test",
            transport=fixture,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "root")
        self.assertEqual(result["result"]["decision"], "root")
        self.assertIn(result["decision"], GATE_OPTIONS)
        self.assertIsInstance(result["confidence"], float)
        self.assertIn("needs_review", result)
        self.assertEqual(result["phase"], "workflow_gate")
        self.assertFalse(result["real_inference"])
        self.assertTrue(result["test_mode"])
        receipt = result["receipt"]
        for key in (
            "request_id", "timestamp", "endpoint", "actual_model", "status",
            "answers", "probabilities", "usage", "input_fingerprint",
        ):
            self.assertIn(key, receipt)
        self.assertFalse(receipt["inference_succeeded"])
        self.assertEqual(receipt["phase"], "workflow_gate")
        self.assertTrue(receipt["test_mode"])
        body = fixture.calls[0]
        self.assertNotIn("generateContent", json.dumps(body))
        self.assertTrue(all(q["type"] == "choice" for q in body["questions"].values()))

    def test_input_fingerprint_binds_exact_menu_and_feature_contract(self):
        def run(evidence):
            fixture = FixtureTransport()
            return dec.choose_options(
                options=GATE_OPTIONS, evidence=evidence,
                phase="workflow_gate", mission_id="m-fp", transport=fixture,
            )["receipt"]["input_fingerprint"]

        first = run({"gate_id": "root", "tier": "controlled"})
        self.assertEqual(first, run({"gate_id": "root", "tier": "controlled"}))
        self.assertNotEqual(first, run({"gate_id": "root", "tier": "lite"}))
        self.assertEqual(len(first), 64)

    def test_options_exclude_raw_private_goal_and_secret_fields(self):
        fixture = FixtureTransport(choice="keep", confidence=0.88)
        result = dec.choose_options(
            options=FIT_OPTIONS,
            evidence={
                "goal": "Private salary reconciliation for Acme",
                "private_goal": "hidden company names",
                "api_key": "not-a-real-key-but-a-private-field",
                "tier": "standard",
            },
            phase="workflow_fit",
            mission_id="m-private",
            transport=fixture,
        )
        self.assertTrue(result["ok"])
        sent = json.dumps(fixture.calls[0], ensure_ascii=False)
        self.assertNotIn("Private salary reconciliation", sent)
        self.assertNotIn("hidden company names", sent)
        self.assertNotIn("not-a-real-key-but-a-private-field", sent)
        self.assertIn("standard", sent)

    def test_options_are_bounded_and_validated(self):
        for options in ({}, {"only": "one"}, {"bad id": "x"}, {"a:b": "x"}):
            with self.assertRaises(ValueError):
                dec.choose_options(options=options, evidence={}, phase="workflow_gate", mission_id="m-x", transport=FixtureTransport())
        with self.assertRaises(ValueError):
            dec.choose_options(
                options={f"o{i}": "x" for i in range(300)}, evidence={},
                phase="workflow_gate", mission_id="m-x", transport=FixtureTransport(),
            )

    def test_unknown_phase_is_rejected(self):
        with self.assertRaises(ValueError):
            dec.choose_options(options=GATE_OPTIONS, evidence={}, phase="generateContent", mission_id="m-x", transport=FixtureTransport())

    def test_invalid_choice_is_not_a_successful_selection(self):
        fixture = FixtureTransport(choice="invented")
        result = dec.choose_options(options={"a": "a", "b": "b"}, evidence={}, phase="workflow_gate", mission_id="m-x", transport=fixture)
        self.assertFalse(result["ok"])
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["receipt"]["status"], "failed")

    def test_low_confidence_is_flagged_for_review(self):
        fixture = FixtureTransport(choice="a", confidence=0.41)
        result = dec.choose_options(options={"a": "a", "b": "b"}, evidence={}, phase="workflow_gate", mission_id="m-x", transport=fixture)
        self.assertTrue(result["ok"])
        self.assertTrue(result["needs_review"])

    def test_nonfinite_confidence_from_fixture_is_rejected(self):
        base = FixtureTransport(choice="a")

        def broken(body):
            response = base(body)
            qid = next(iter(response["answers"]))
            response["answers"][qid]["confidence"] = math.nan
            return response

        result = dec.choose_options(options={"a": "a", "b": "b"}, evidence={}, phase="workflow_gate", mission_id="m-x", transport=broken)
        self.assertFalse(result["ok"])

    def test_no_active_profile_credential_fails_cleanly_without_network(self):
        with patch.object(dec, "get_credentials", side_effect=dec.CredentialUnavailable("unavailable")), patch.object(
            dec.urllib.request, "build_opener", side_effect=AssertionError("network")
        ):
            result = dec.choose_options(options=GATE_OPTIONS, evidence={}, phase="workflow_gate", mission_id="m-x")
        self.assertFalse(result["ok"])
        self.assertFalse(result["network_called"])
        self.assertIn("credential", result["error"].lower())

    def test_real_native_request_uses_decisions_endpoint(self):
        captured = []

        class Response(io.BytesIO):
            status = 200
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        class Opener:
            def open(self, request, timeout):
                captured.append(request)
                return Response(
                    json.dumps(
                        {
                            "answers": {
                                "workflow_gate": {
                                    "type": "choice",
                                    "choice": "root",
                                    "confidence": 0.95,
                                    "probabilities": {"root": 0.95, "research": 0.05},
                                }
                            },
                            "usage": {"total_output_tokens": 0},
                        }
                    ).encode()
                )

        with patch.object(dec, "get_credentials", return_value={"key": "unit-test-secret", "base_url": "https://generativelanguage.googleapis.com/v1beta", "source": "injected"}), patch.object(
            dec, "save_receipt", side_effect=lambda r, s: "fixture-receipt"
        ), patch.object(dec, "safe_json", side_effect=lambda x: json.dumps(x)), patch.object(
            dec.urllib.request, "build_opener", return_value=Opener()
        ):
            result = dec.choose_options(options=GATE_OPTIONS, evidence={}, phase="workflow_gate", mission_id="m-x")
        self.assertTrue(result["ok"])
        self.assertTrue(result["real_inference"])
        self.assertEqual(captured[0].full_url, "https://generativelanguage.googleapis.com/v1beta/decisions")
        self.assertEqual(captured[0].get_method(), "POST")
        self.assertEqual(json.loads(captured[0].data)["questions"]["workflow_gate"]["type"], "choice")

    def test_keyless_host_fallback_keeps_explicit_model_attribution(self):
        class HostResult:
            provider = "test-host"
            model = "actual-host-model"
            text = '{"choice":"root","confidence":0.8}'

        class Host:
            def complete(self, **kwargs):
                return HostResult()

        with patch.object(dec, "get_credentials", side_effect=dec.CredentialUnavailable("no key")), patch.object(
            dec, "save_receipt", side_effect=lambda r, s: "fixture-receipt"
        ), patch.object(dec, "safe_json", side_effect=lambda x: json.dumps(x)):
            result = dec.choose_options(
                options=GATE_OPTIONS, evidence={}, phase="workflow_gate",
                mission_id="m-x", allow_host_fallback=True, host_llm=Host(),
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "root")
        self.assertEqual(result["actual_model"], "actual-host-model")
        self.assertEqual(result["alias"], "host-auto")
        self.assertFalse(result["native_decisions"])
        self.assertFalse(result["test_mode"])
        self.assertTrue(result["needs_review"])

    def test_receipt_appends_to_authoritative_state_bridge(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "mission-state.json"
            state.write_text(json.dumps({"mission_id": "m-bridge", "decisions": [], "tracking": {}}), encoding="utf-8")
            with patch.object(dec, "data_dir", return_value=Path(tmp)):
                result = dec.choose_options(
                    options={"a": "a", "b": "b"}, evidence={}, phase="workflow_gate",
                    mission_id=state, transport=FixtureTransport(choice="b"),
                )
            rows = json.loads(state.read_text(encoding="utf-8"))["decisions"]
        self.assertTrue(result["ok"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["request_id"], result["request_id"])
        self.assertEqual(rows[0]["step"], "workflow_gate")

    def test_mission_id_resolves_to_profile_mission_state_path(self):
        path = dec.resolve_state_path("m-" + "0123456789ab")
        self.assertTrue(str(path).replace("\\", "/").endswith("missions/m-" + "0123456789ab/mission-state.json"))

    def test_reflection_accepts_all_fit_option_ids(self):
        result = dec.choose_options(
            options=FIT_OPTIONS, evidence={}, phase="workflow_fit",
            mission_id="m-x", transport=FixtureTransport(choice="insufficient_evidence"),
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "insufficient_evidence")
        self.assertEqual(result["phase"], "workflow_fit")

    def test_legacy_positional_form_is_still_accepted(self):
        result = dec.choose_options("m-legacy", "gate", GATE_OPTIONS, {"tier": "lite"}, transport=FixtureTransport())
        self.assertTrue(result["ok"])
        self.assertEqual(result["phase"], "workflow_gate")


if __name__ == "__main__":
    unittest.main(verbosity=2)
