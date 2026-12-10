"""A receipt must be checked against the file it names, not trusted because it was written.

Eight rounds of drift were quoted as measurement: rounds 51, 54, 56, 57, 60, 61, 64 and 66 have a
receipt whose recorded size or hash does not match the file in its own run directory - the artifact
in some, a NOTES.md in others. The most quoted is round 61's pelican: 5813 bytes and sha 54c14024
in the receipt, 5959 bytes and e2aa9e85 on disk.

The settle re-read already in run_arm closes the window between hashing and writing, but it trusts
what it wrote. `verify_receipt` asks the file instead, which is the only way to notice that the
two have parted company. The first test below runs it against the real round-61 receipt: if it does
not report that mismatch, it would not have caught the defect it exists for.
"""

import hashlib
import importlib.util
import json
import pathlib
import sys

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "run_arm.py"
COHORT = pathlib.Path(
    r"C:/Users/Admin/AppData/Local/hermes/cache/scratch/"
    r"ctt-svg-village-20261128/animated-svg")


def _mod():
    spec = importlib.util.spec_from_file_location("run_arm_verify", MODULE)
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


def test_the_real_round_61_receipt_is_flagged():
    """The defect that started this: the check must find it in the actual files."""
    receipt_path = COHORT / "round61" / "pelican-ctt.json"
    run_dir = COHORT / "round61" / "runs" / "pelican-ctt"
    if not receipt_path.is_file() or not run_dir.is_dir():
        return  # cohort not present on this machine

    m = _mod()
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    problems = m.verify_receipt(receipt, run_dir)

    assert problems, "round 61's pelican-ctt receipt disagrees with disk and must be reported"
    sizes = [p for p in problems if p.get("problem") == "size"]
    assert any(p["file"].endswith(".svg") for p in sizes), (
        "the artifact size mismatch is the one the reviewer quoted: %r" % (problems,))


def test_a_faithful_receipt_produces_no_mismatch(tmp_path):
    m = _mod()
    work = tmp_path
    svg = work / "scene.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    notes = work / "NOTES.md"
    notes.write_text("intent", encoding="utf-8")

    def row(p):
        data = p.read_bytes()
        return {"name": p.name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    receipt = {"artifact": row(svg), "files": [row(svg), row(notes)]}

    assert m.verify_receipt(receipt, work) == []


def test_a_later_edit_to_a_companion_file_is_caught(tmp_path):
    """A NOTES.md edited after the receipt was written is drift, exactly like the artifact."""
    m = _mod()
    svg = tmp_path / "scene.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    notes = tmp_path / "NOTES.md"
    notes.write_text("intent", encoding="utf-8")
    recorded = {"name": "NOTES.md", "size": notes.stat().st_size,
                "sha256": hashlib.sha256(notes.read_bytes()).hexdigest()}
    notes.write_text("intent, plus a claim added afterwards", encoding="utf-8")

    problems = m.verify_receipt({"artifact": None, "files": [recorded]}, tmp_path)

    assert [p["problem"] for p in problems] == ["size", "sha256"]


def test_a_missing_file_is_reported_not_ignored(tmp_path):
    m = _mod()
    receipt = {"files": [{"name": "gone.svg", "size": 10, "sha256": "0" * 64}]}

    problems = m.verify_receipt(receipt, tmp_path)

    assert problems == [{"file": "gone.svg", "problem": "missing"}]


def test_an_unstated_field_is_not_a_claim(tmp_path):
    """Absence is not a mismatch: a receipt that says no hash must not be failed for having none."""
    m = _mod()
    svg = tmp_path / "scene.svg"
    svg.write_text("<svg/>", encoding="utf-8")

    assert m.verify_receipt({"files": [{"name": "scene.svg"}]}, tmp_path) == []