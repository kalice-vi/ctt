"""TDD: public Hermes credential route for the shipped CTT decision transport.

Fixture scopes and HTTP doubles below are test injections, never real inference.
No credential file is opened by the code under test.
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STAGE = str(ROOT)
if STAGE not in sys.path:
    sys.path.insert(0, STAGE)

spec = importlib.util.spec_from_file_location(
    "workflow_credentials_decisions", ROOT / "skills/ctt/decisions/decision_call.py"
)
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

CONFIG = {
    "default_alias": "gemini-decision-1",
    "timeout": 1,
    "allow_host_fallback": True,
    "aliases": {
        "gemini-decision-1": {
            "api_mode": "decisions",
            "model": "gemini-decision-1",
            "api_key_env": "GEMINI_API_KEY",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
        }
    },
}
INPUT = {
    "privacy": "public",
    "step": "material_choice",
    "question": "Which route?",
    "goal": "Build a clock",
    "criteria": {"NEW": "New actionable task", "SKIP": "Trivial answer only"},
    "route_map": {
        "NEW": "references/02-research.md",
        "SKIP": "close",
    },
}


class Response(io.BytesIO):
    status = 200
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class PublicCredentialTests(unittest.TestCase):
    def test_mapping_scope_supplies_key_without_a_credential_file(self):
        creds = dec.get_credentials(secret_scope={"GEMINI_API_KEY": "unit-test-secret"})
        self.assertEqual(creds["key"], "unit-test-secret")
        self.assertEqual(creds["source"], "injected")
        self.assertNotIn("unit-test-secret", json.dumps({k: v for k, v in creds.items() if k != "key"}))

    def test_get_secret_object_scope_is_supported(self):
        class Scope:
            def get_secret(self, name, default=None):
                return "unit-test-secret" if name == "GEMINI_API_KEY" else default

        creds = dec.get_credentials(secret_scope=Scope())
        self.assertEqual(creds["key"], "unit-test-secret")
        self.assertEqual(creds["source"], "injected")

    def test_callable_scope_is_supported(self):
        creds = dec.get_credentials(secret_scope=lambda name: "unit-test-secret" if name == "GEMINI_API_KEY" else None)
        self.assertEqual(creds["key"], "unit-test-secret")

    def test_standalone_without_host_scope_fails_cleanly(self):
        with patch.dict(sys.modules, {"agent": None, "agent.secret_scope": None}):
            with self.assertRaises(dec.CredentialUnavailable):
                dec.get_credentials()
            result = dec.decide(INPUT, config=CONFIG, host_llm=object())
        self.assertFalse(result["ok"])
        self.assertFalse(result["network_called"])

    def test_transport_uses_public_scope_key_header(self):
        captured = []

        class Opener:
            def open(self, request, timeout):
                captured.append(request)
                return Response(
                    json.dumps(
                        {
                            "answers": {
                                "route": {
                                    "type": "choice",
                                    "choice": "NEW",
                                    "confidence": 0.9,
                                    "probabilities": {"NEW": 0.9, "SKIP": 0.1},
                                }
                            },
                            "usage": {"total_output_tokens": 0},
                        }
                    ).encode()
                )

        with patch.object(dec, "get_credentials", return_value={"key": "unit-test-secret", "base_url": "https://generativelanguage.googleapis.com/v1beta", "source": "injected"}), patch.object(
            dec, "save_receipt", side_effect=lambda r, s: "fixture-receipt"), patch.object(
            dec, "safe_json", side_effect=lambda x: json.dumps(x)
        ), patch.object(dec.urllib.request, "build_opener", return_value=Opener()):
            result = dec.decide(
                INPUT,
                config=CONFIG,
                secret_scope={"GEMINI_API_KEY": "unit-test-secret"},
            )
        self.assertTrue(result["ok"])
        self.assertEqual(dict(captured[0].header_items()).get("X-goog-api-key"), "unit-test-secret")
        self.assertEqual(captured[0].full_url, "https://generativelanguage.googleapis.com/v1beta/decisions")

    def test_context_default_transport_accepts_injected_scope(self):
        from ctt_context import _default_transport_factory

        captured = []

        class Opener:
            def open(self, request, timeout):
                captured.append(request)
                return Response(b'{"answers":{"a":{"type":"choice","choice":"include","confidence":0.9}}, "usage":{}}')

        transport = _default_transport_factory(secret_scope={"GEMINI_API_KEY": "unit-test-secret"})
        with patch.object(dec.urllib.request, "build_opener", return_value=Opener()):
            transport(
                {
                    "model": "gemini-decision-1",
                    "input": "{}",
                    "questions": {"a": {"type": "choice", "instructions": "q", "criteria": {"include": "y", "exclude": "n"}}},
                }
            )
        self.assertEqual(dict(captured[0].header_items()).get("X-goog-api-key"), "unit-test-secret")
        self.assertTrue(captured[0].full_url.endswith("/v1beta/decisions"))

    def test_context_controller_forwards_scope_to_default_factory(self):
        from ctt_context import Controller

        scope = {"GEMINI_API_KEY": "unit-test-secret"}
        with __import__('tempfile').TemporaryDirectory(dir=__import__('os').environ.get('TMPDIR')) as root:
            controller = Controller(Path(root), secret_scope=scope)
            self.assertIs(controller.secret_scope, scope)

    def test_source_contains_no_runtime_credential_file_reads(self):
        forbidden = ("'.env'", "auth.json", "load_env_file", ".splitlines()")
        for path in (ROOT / "skills/ctt/decisions/decision_call.py", ROOT / "ctt_context.py"):
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, text, f"{path.name} still reads {token}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
