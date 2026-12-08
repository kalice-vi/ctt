"""A spawned child reviews; it does not take over the workflow.

`delegate_task` children inherit this plugin and run in their own process. Round 55 is the
measurement that produced this file: a plan reviewer spawned by the animated-SVG arm was given
an isolated mission of its own (correct - that is how child work is tracked), then re-ran
workflow selection in that mission and advanced `creative-asset` from `authority` through
`policy`, `contract`, `design-plan`, both reviews, `delivery-emit` and `workflow-audit`. The
mission that spawned it sat waiting for findings that were never coming, because the reviewer
was busy finishing the parent's walk.

Two things have to hold, and the second is the one that actually reaches a child in another
process: the child is told its boundary, and selection is refused if it tries anyway. The
marker is `parent_session_id`, which `ensure` already records for every spawned child and
which the host leaves empty for a top-level session - a flag written only by the child hook
was not reliably present by the time the child ran.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

STAGE = pathlib.Path(__file__).resolve().parents[1]


def _stage(name: str):
    spec = importlib.util.spec_from_file_location(f"stage_{name}", STAGE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    registry = _stage("ctt_runtime").Registry(tmp_path / "plugin-data" / "ctt")
    return registry


@pytest.fixture()
def service(runtime, tmp_path, monkeypatch):
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    built = _stage("ctt_workflow_service").WorkflowService(
        data_root=tmp_path / "plugin-data" / "ctt", bundle_root=STAGE)
    built.r = runtime
    return built


def test_a_delegated_child_cannot_select_a_workflow(runtime, service):
    parent = runtime.ensure("parent-session", "Generate an animated SVG", "turn-1")
    child = runtime.ensure("child-session", "Independently review this plan", "child:sa-0",
                           parent_session_id="parent-session")
    assert child["parent_session_id"] == "parent-session"
    with pytest.raises(ValueError, match="independent reader"):
        service.select(child, {"choice_id": "creative-asset"})


def test_a_top_level_session_is_not_treated_as_a_reader(runtime, service):
    parent = runtime.ensure("parent-session", "Generate an animated SVG", "turn-1")
    assert not str(parent.get("parent_session_id") or "").strip()
    # Not refused as a reader: whatever else fails, it must not be that.
    try:
        service.select(parent, {"choice_id": "creative-asset"})
    except Exception as error:  # noqa: BLE001 - the point is that it is not the reader refusal
        assert "independent reader" not in str(error), str(error)
