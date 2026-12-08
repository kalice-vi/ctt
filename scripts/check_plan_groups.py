"""The P3 deletion table must be internally consistent.

Two readers found the same defect in different functions, and a third found the rule I wrote to fix
it was itself too strong. So the rule is checked rather than stated:

  1. no symbol appears in two DELETE columns - one function, one deleting group;
  2. if a group EDITS a symbol that another group DELETES, the editing group must run first
     (implementation order is G1 -> G7), because the deletion happens last.

Rule 2 is why `_open_page` is allowed to be edited by G3: nobody deletes it. A rule that forbade
editing a retained function would fail on the code as it actually is.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1] / "docs" / "REFACTOR-PLAN.md"
ROW = re.compile(r"^\|\s*(G[1-7])\s*\|(.*?)\|(.*?)\|\s*$", re.M)
TOKEN = re.compile(r"`([^`]+)`")          # a whole backticked token, e.g. ctt_runtime.py:goal_progress:2812


def _symbols(cell: str) -> list[str]:
    """The FUNCTION a token names - never the module it lives in.

    Two earlier versions of this function were wrong, and both looked fine:
      v1 matched `ctt_runtime` out of `ctt_runtime.py:goal_progress`, so the DELETE and EDIT columns
         were keyed by different kinds of name and the rules never actually met;
      v2 split on ':' and still returned the file, so the table was reported as failing everywhere.

    Neither was visible by reading the output. They surfaced because a violation was planted and
    the checker did not move.
    """
    names: list[str] = []
    for token in TOKEN.findall(cell):
        t = token.strip()
        if t.endswith(".py") or ".py:" not in t and "/" not in t and t.endswith(".py"):
            continue                                    # a bare module is not a function
        if ".py:" in t:
            t = t.split(".py:", 1)[1]                   # drop the module
        elif t.endswith(".py"):
            continue
        t = t.split("/")[-1]
        t = re.sub(r":\d+$", "", t)                     # drop a trailing line number
        t = t.split(":")[0]
        if t.isidentifier():
            names.append(t)
    return names


def main() -> int:
    text = PLAN.read_text(encoding="utf-8")
    deleted_by: dict[str, str] = {}
    edited_by: dict[str, list[str]] = {}
    problems: list[str] = []

    for group, delete_col, edit_col in ROW.findall(text):
        for name in _symbols(delete_col):
            if name in deleted_by and deleted_by[name] != group:
                problems.append("%s is deleted by both %s and %s" % (name, deleted_by[name], group))
            deleted_by[name] = group
        for name in _symbols(edit_col):
            edited_by.setdefault(name, []).append(group)

    for name, groups in edited_by.items():
        owner = deleted_by.get(name)
        if not owner:
            continue                                  # a retained function: no ordering constraint
        for group in groups:
            if int(group[1:]) > int(owner[1:]):
                problems.append("%s edits %s, which %s deletes, so the edit would land after the "
                                "deletion" % (group, name, owner))

    if problems:
        print("; ".join(problems))
        return 1
    print("%d deleted symbols, each owned once; %d edited symbols with a legal order"
          % (len(deleted_by), len(edited_by)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
