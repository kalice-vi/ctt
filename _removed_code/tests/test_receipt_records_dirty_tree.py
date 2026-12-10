"""A receipt must say whether the commit it names was the tree the arm ran.

An independent process review raised this as a candidate rather than a finding: `repo_commit`
records HEAD, but nothing records whether the working tree was dirty, so a commit sha can name a
revision whose plugin modules were edited on disk. The receipt then looks precise and is not.

`_repo_state()` answers both questions. An unreadable tree yields an unknown state (None), never a
clean one - a receipt that cannot tell must say so rather than imply the tree matched the commit.
"""

import importlib.util
import pathlib
import re
import subprocess
import sys

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "run_arm.py"


def _mod():
    spec = importlib.util.spec_from_file_location("run_arm_repo_state", MODULE)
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


class _Fake:
    def __init__(self, out):
        self.stdout = out


def _stub(monkeypatch, commit, porcelain):
    def run(cmd, **kw):
        if "rev-parse" in cmd:
            return _Fake(commit)
        if "status" in cmd:
            return _Fake(porcelain)
        return _Fake("")
    monkeypatch.setattr(subprocess, "run", run)


def test_a_clean_tree_says_clean(monkeypatch):
    m = _mod()
    _stub(monkeypatch, "a" * 40 + "\n", "")

    state = m._repo_state()

    assert state["repo_commit"] == "a" * 40
    assert state["repo_dirty"] is False
    assert state["repo_dirty_paths"] == []


def test_an_edited_tree_names_the_paths_that_differ(monkeypatch):
    m = _mod()
    _stub(monkeypatch, "b" * 40 + "\n", " M ctt_runtime.py\n?? tests/new_test.py\n")

    state = m._repo_state()

    assert state["repo_dirty"] is True
    assert state["repo_dirty_paths"] == ["ctt_runtime.py", "tests/new_test.py"]


def test_an_unreadable_tree_is_unknown_not_clean(monkeypatch):
    m = _mod()

    def boom(*a, **k):
        raise OSError("git not found")
    monkeypatch.setattr(subprocess, "run", boom)

    state = m._repo_state()

    assert state["repo_dirty"] is None, "an unreadable tree must not be reported as clean"
    assert state["repo_commit"] == ""


def test_the_real_repository_answers_in_the_expected_shape():
    m = _mod()

    state = m._repo_state()

    if not state["repo_commit"]:
        return  # not a git checkout in this environment; nothing to assert
    assert re.fullmatch(r"[0-9a-f]{40}", state["repo_commit"])
    assert isinstance(state["repo_dirty"], bool)
    assert isinstance(state["repo_dirty_paths"], list)