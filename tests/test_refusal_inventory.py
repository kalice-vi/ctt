"""The inventory must match the code, or it is a document pretending to be evidence.

The output reviewer's first finding was that a list of "several removals" had been offered as an
inventory. Its second, unstated finding is the one this file answers: a hand-written table drifts
from the source the moment a deletion phase lands, and a drifted table reads *better* than the code
it describes.
"""
from __future__ import annotations

import ast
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


def _code_names(text: str) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    return names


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


def test_a_row_that_claims_a_deletion_is_contradicted_by_nothing():
    """The old guard asserted "nothing is deleted yet", because the plan forbade deleting before P2
    passed. The user ruled directly and the deletions landed, so that premise is gone - and with it
    the only thing that made the table checkable. This is the stronger version: a row may only say
    *deleted* if the source no longer has the symbol, so a table cannot drift into claiming work it
    did not do."""
    text = INVENTORY.read_text(encoding="utf-8")
    assert "the deletions landed" in text, "the status line no longer says what happened"

    sources = "\n".join((REPO / name).read_text(encoding="utf-8")
                         for name in SOURCES if (REPO / name).exists())
    rows = [line for line in text.splitlines() if line.startswith("| ") and "**deleted**" in line]
    assert rows, "no row claims a deletion, which cannot be true after this commit"

    names = _code_names(sources)
    for row in rows:
        # Only the facility column is deleted. Its replacement names may still exist.
        symbol = re.fullmatch(r"`(\w+)`", row.split("|")[2].strip())
        assert symbol, row
        assert symbol[1] not in names, "deleted facility is still executable: %s" % symbol[1]


def test_the_summary_counts_the_rows_it_claims_to_count():
    """A prose count that drifts from the table is the same defect as the table drifting from the
    source, one level up."""
    text = INVENTORY.read_text(encoding="utf-8")
    deleted = sum(1 for line in text.splitlines()
                  if line.startswith("| ") and "**deleted**" in line)
    retained = sum(1 for line in text.splitlines()
                   if line.startswith("| ") and "**retain**" in line)
    assert deleted >= 5, "the five deletions are not marked"
    assert "%d deleted" % deleted in text, "the summary does not count the deleted rows"
    assert "%d retained" % retained in text, "the summary does not count the retained rows"
    numbered = [line for line in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", line)]
    assert len(numbered) == 12
    assert sum("**kept as measurement**" in row for row in numbered) == 1
    assert sum("**moved to stop time**" in row for row in numbered) == 1
    assert deleted + retained + 2 == len(numbered)


def test_scanner_ignores_comments_but_detects_definitions_references_and_calls():
    assert "close_task" not in _code_names('# close_task is deleted\n"""close_task"""\ndef finish(): pass\n')
    assert "close_task" in _code_names('def close_task(): pass\n')
    assert "close_task" in _code_names('registry.close_task()\n')
    assert "_WORKFLOW_REFUSAL" in _code_names('_WORKFLOW_REFUSAL = {}\n')
    assert "_WORKFLOW_REFUSAL" in _code_names('print(_WORKFLOW_REFUSAL)\n')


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


def test_the_replacement_is_named():
    """The refusals are gone; something has to carry what they did. The inventory names the gates
    and the goal, so a reader can go and check them instead of taking the deletion on faith."""
    text = INVENTORY.read_text(encoding="utf-8")

    for carrier in ("`pages`", "`tier1`", "`tiers`", "`reviewers`", "goal_progress",
                    "The goal's states"):
        assert carrier in text, "the inventory does not name %r as a carrier" % carrier