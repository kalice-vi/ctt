"""A plan may not assign one function to two deletion groups.

Five reads of the refactor plan found the same defect twice, in `close_task` and then in `checkpoint`:
the table named a function in one group while another group edited it, and a reader could not tell
which commit deleted what. Prose cannot keep that promise, so this reads the table and fails.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1] / "docs" / "REFACTOR-PLAN.md"
ROW = re.compile(r"^\|\s*(G[1-7])\s*\|(.*?)\|(.*?)\|\s*$", re.M)
SYMBOL = re.compile(r"`([a-zA-Z_][\w]*?)(?::(\d+))?`")


def main() -> int:
    text = PLAN.read_text(encoding="utf-8")
    owned: dict[str, str] = {}
    clashes: list[str] = []
    for group, delete_col, _edit_col in ROW.findall(text):
        for name, _line in SYMBOL.findall(delete_col):
            if name in owned and owned[name] != group:
                clashes.append("%s is deleted by both %s and %s" % (name, owned[name], group))
            owned[name] = group
    if clashes:
        print("; ".join(clashes))
        return 1
    print("%d symbols, each owned by exactly one deletion group" % len(owned))
    return 0


if __name__ == "__main__":
    sys.exit(main())
