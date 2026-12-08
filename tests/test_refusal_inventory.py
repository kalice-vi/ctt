"""The inventory must match the code, or it is a document pretending to be evidence.

The output reviewer's first finding was that a list of "several removals" had been offered as an
inventory. Its second, unstated finding is the one this file answers: a hand-written table drifts
from the source the moment a deletion phase lands, and a drifted table reads *better* than the code
it describes.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
INVENTORY = REPO / "docs" / "REFUSAL-INVENTORY.md"

# The continuation-control symbols, named explicitly rather than pattern-matched: a broad pattern
# returns 412 hits, almost all input validation, and that number would make the inventory useless.
SYMBOLS = ("def close_task", "def grade", "_adopt_or_refuse", "def _merge_plan",
           "def machinery_text", "def is_continuation", "_WORKFLOW_REFUSAL", "def goal_progress",
           "def _refuse", "def record_intake", "def enable_pyramid", "done-review")
SOURCES = ("ctt_runtime.py", "ctt_workflows.py", "ctt_workflow_service.py", "ctt_host.py",
           "ctt_policy.py", "ctt_context.py")


def _found() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for name in SOURCES:
        path = REPO / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for symbol in SYMBOLS:
            if symbol in text:
                found.setdefault(symbol, set()).add(name)
    return found


def test_every_continuation_symbol_in_the_source_is_named_in_the_inventory():
    text = INVENTORY.read_text(encoding="utf-8")
    missing = sorted(s for s in _found() if s.replace("def ", "") not in text)

    assert not missing, "the code has continuation machinery the inventory does not name: %s" % missing


def test_the_inventory_does_not_claim_a_deletion_that_has_not_happened():
    """The plan forbids deleting before P2 passes. A table that reads as done is the risk."""
    text = INVENTORY.read_text(encoding="utf-8")

    assert "nothing is deleted yet" in text
    # the only row allowed to say "yes" is the wiring row, which is not a deletion
    assert text.count("| yes |") <= 1


def test_the_inventory_scopes_out_input_validation_with_a_number():
    """Without the scope line, 412 hits and 12 facilities look like the same claim."""
    text = " ".join(INVENTORY.read_text(encoding="utf-8").split())   # a line wrap is not a claim

    assert "412" in text
    assert "input validation" in text.lower()


def test_the_retained_facilities_have_a_stated_reason():
    """`grade` is the one a reader will challenge, so its reason is in the file."""
    text = INVENTORY.read_text(encoding="utf-8")

    assert "Why `grade` is retained" in text
    assert text.count("**retain**") >= 3, "the retained rows are not marked as retained"


def test_the_replacement_target_is_the_three_gates():
    text = INVENTORY.read_text(encoding="utf-8")

    for gate in ("`pages` gate", "`tier1` gate"):
        assert gate in text
    assert re.search(r"3 replace,\s*\*\*?3 delete", text) or "3 replace, 3 delete" in text