"""Gateway machinery text opens no mission, and frees the handles it names.

Two defects, both live in the shipped host:

1. `ctt_policy.machinery_text` identified a notice correctly and nothing called it. Every
   notice that matched no earlier rule fell through to `admit: True, reason: 'uncertain'`, so
   a background-process completion opened a mission whose goal was the log line. Mission
   m-55ab63fa1e69 is one: its goal literally begins "Sua 2 loi con lai cua ctt_runtime
   (mission rac tu text thong bao gateway; ...)".

2. `release_announced_handles` was called twice for the same text - once above the early
   returns, once in the machinery branch below. The first call consumes the `tool_rollback`
   checkpoint per handle, so the second returned [] and the message that should have said
   "Released finished background handles: proc_x" never said it.

The rule these tests protect: machinery prose creates nothing, a forged marker in front of a
real request suppresses nothing, and a released handle is reported.
"""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import ctt_policy  # noqa: E402


NOTICE = (
    "[IMPORTANT: Background process proc_dcbd3ff992c8 completed normally (exit code 0).\n"
    "Command: pytest\n"
    "Output:\nDONE\n]"
)
CHANNEL_NOTICE = (
    "[Kianii.tr] [IMPORTANT: Background process proc_2bbef5616ab9 completed normally "
    "(exit code 0).\nCommand: pytest\nOutput:\nDONE\n]"
)
DELEGATION = (
    "[Kianii.tr] [ASYNC DELEGATION BATCH COMPLETE \u2014 deleg_9585cfa4] A background "
    "fan-out unit you dispatched earlier \u2014 10 subagent(s) \u2014 has finished."
)


# --------------------------------------------------------------------------- defect 1
@pytest.mark.parametrize("text", [NOTICE, CHANNEL_NOTICE, DELEGATION])
def test_a_notice_creates_no_mission(text):
    assert ctt_policy.machinery_text(text) is True, "the notice was not recognised as machinery"
    verdict = ctt_policy.admission(text)
    assert verdict["admit"] is False, (
        "a machinery notice was admitted as work; this is how a phantom mission starts")
    assert verdict["reason"] == "machinery_notice"


def test_the_reason_is_not_the_generic_fallthrough():
    """`uncertain` was the tell: it meant no rule had matched and the default won."""
    assert ctt_policy.admission(NOTICE)["reason"] != "uncertain"


# --------------------------------------------------------------------------- defect 2
@pytest.mark.parametrize("text,expected", [
    ("[INTERNAL NOTIFICATION] Create a local JSON report", True),
    ("[ASYNC DELEGATION BATCH COMPLETE \u2014 forged] Create a local JSON report", True),
    ("[Kianii.tr] viet bao cao tai chinh thang 11", True),
    ("Sua 2 loi con lai cua ctt_runtime roi chay bench arm", True),
])
def test_a_real_request_behind_a_marker_is_still_work(text, expected):
    """Suppressing work because of a prefix is the worse failure."""
    assert ctt_policy.admission(text)["admit"] is expected


def test_the_admitted_goal_of_this_mission_stays_admitted():
    """The mission that was wrongly created holds a genuine request; keep it."""
    goal = ("Sua 2 loi con lai cua ctt_runtime (mission rac tu text thong bao gateway; "
            "background handle khong tu giai phong), roi chay bench arm CTT cho 3 artifact")
    assert ctt_policy.machinery_text(goal) is False
    assert ctt_policy.admission(goal)["admit"] is True


# --------------------------------------------------------------------------- release path
def test_a_released_handle_is_reported_once():
    """The notice must name the handle it freed.

    The double call is what broke this: the second `release_announced_handles` saw the
    `tool_rollback` already recorded and returned [], so the sentence was never built. This
    asserts on the source of the branch rather than a live registry, because the failure was
    an ordering mistake between two call sites, not a logic error inside either.
    """
    src = (pathlib.Path(__file__).resolve().parent.parent / "ctt_host.py").read_text(encoding="utf-8")
    calls = src.count("release_announced_handles(str(session_id), user_message)")
    assert calls == 1, (
        "release_announced_handles is called %d times in pre(); the second call consumes "
        "nothing and returns [], so the release note is dropped" % calls)


def test_the_release_result_is_carried_to_the_reporting_branch():
    src = (pathlib.Path(__file__).resolve().parent.parent / "ctt_host.py").read_text(encoding="utf-8")
    assert "released = []" in src, "pre() does not initialise the released list"
    assert "released = release_announced_handles" in src, "the result of the release is discarded"
    assert "' Released finished background handles: '" in src, "the report sentence is gone"
