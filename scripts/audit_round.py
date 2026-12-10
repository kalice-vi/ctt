"""Read one bench round the way an auditor would: what the run did, in order, and why.

Three questions this answers for a round, and nothing else:

1. Which nodes did it open, in what order, and did it open them the way the table says?
2. Where did it stop, and what was in the model's reasoning at that point?
3. Did it checkpoint every node into the mission file, or read without writing?

The transcript is the source of truth, not the artifact. `reasoning` and `reasoning_content` carry
whatever the model said to itself; both are read because providers split them differently and a run
that looks silent in one column is usually verbose in the other.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from pathlib import Path

HOME = Path(os.path.expanduser("~")) / "AppData" / "Local" / "hermes"
DB = HOME / "profiles" / "bmskillsol" / "state.db"
RUNS = HOME / "cache" / "scratch" / "ctt-svg-village-20261128" / "animated-svg"


LOG_PATTERNS = ("arm-r%d.log", "arm-r%d-nogoal.log", "arm-r%d-goal.log",
                "arm-r%d-goalnode.log", "arm-r%d-goalsection.log",
                "arm-r%d-goal-smoke.log", "arm-r%d-3tier.log")


def receipt(round_no: int) -> dict | None:
    found = None
    for pat in LOG_PATTERNS:
        cand = HOME / "cache" / "scratch" / (pat % round_no)
        if cand.exists():
            found = cand
            break
    if found is None:
        return None
    p = found
    text = p.read_text(encoding="utf-8", errors="replace")
    head = text.split("EXIT=")[0].strip()
    if not head.startswith("{"):
        return {"_refused": head}
    try:
        d = json.loads(head)
    except ValueError:
        return {"_refused": head}
    d["_log"] = p
    return d


def window(rec: dict) -> tuple[float, float]:
    end = rec["_log"].stat().st_mtime
    return end - float(rec.get("elapsed_seconds") or 0) - 60, end + 60


def transcript(session_id: str) -> list[dict]:
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    rows = con.execute(
        "SELECT id, role, tool_name, content, reasoning, reasoning_content FROM messages "
        "WHERE session_id=? ORDER BY id", (session_id,)).fetchall()
    con.close()
    out = []
    for mid, role, tool, content, why, why2 in rows:
        think = (why or "") + ("\n" + why2 if why2 and why2 != why else "")
        out.append({"id": mid, "role": role, "tool": tool,
                    "content": content or "", "think": think.strip()})
    return out


def sessions_for(rec: dict) -> list[tuple[str, str]]:
    lo, hi = window(rec)
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    rows = con.execute(
        "SELECT id, source FROM sessions WHERE started_at BETWEEN ? AND ? ORDER BY started_at",
        (lo, hi)).fetchall()
    con.close()
    return rows


NODE_RE = re.compile(r"nodes/(?:required|optional)/([a-z0-9\-]+)")


def nodes_opened(msgs: list[dict]) -> list[str]:
    order = []
    for m in msgs:
        if m["tool"] in ("read_file", "skill_view"):
            for name in NODE_RE.findall(m["content"]):
                if not order or order[-1] != name:
                    order.append(name)
    return order


def checkpoints(mission: Path) -> list[str]:
    if not mission.exists():
        return []
    text = mission.read_text(encoding="utf-8", errors="replace")
    found = re.findall(r"^##\s*(?:Node|Step)\s*(\d+)[^\n]*", text, re.M)
    return found


def dump(round_no: int, show_think: int = 0) -> None:
    rec = receipt(round_no)
    print("=" * 78)
    print("round", round_no)
    if rec is None:
        print("  no receipt at all")
        return
    if "_refused" in rec:
        print("  refused:", rec["_refused"][:120])
        return
    work = Path(rec["work"])
    print("  %.0fs  timeout=%s  model=%s" % (float(rec.get("elapsed_seconds") or 0),
                                             rec.get("timeout"), rec.get("model")))
    mission_files = list((work / "mission").glob("*.md")) if (work / "mission").exists() else []
    for f in mission_files:
        print("  mission: %s (%d chars)" % (f.name, len(f.read_text(encoding='utf-8', errors='replace'))))

    for sid, source in sessions_for(rec):
        msgs = transcript(sid)
        if not msgs:
            continue
        tools = [m["tool"] for m in msgs if m["tool"]]
        print("\n  --- session %s (%s), %d messages, %d tool calls" % (sid[-12:], source, len(msgs), len(tools)))
        print("      tools:", ", ".join("%s×%d" % (t, tools.count(t)) for t in dict.fromkeys(tools)))
        nodes = nodes_opened(msgs)
        print("      nodes opened (%d): %s" % (len(nodes), " -> ".join(nodes) if nodes else "none"))
        if source in ("oneshot", "local"):
            for f in mission_files:
                cp = checkpoints(f)
                print("      checkpointed steps in %s: %s" % (f.name, cp or "NONE"))
        if show_think:
            print("      reasoning samples:")
            shown = 0
            for m in msgs:
                if m["think"] and len(m["think"]) > 80:
                    print("        [%s] %s" % (m["role"], m["think"][:show_think].replace("\n", " ")))
                    shown += 1
                    if shown >= 6:
                        break
    # where it stopped
    so = work / "stdout.log"
    if so.exists():
        tail = so.read_text(encoding="utf-8", errors="replace").strip()
        print("\n  --- final message to the harness (%d chars) ---" % len(tail))
        print("   ", tail[:700].replace("\n", "\n    "))


if __name__ == "__main__":
    rounds = [int(a) for a in sys.argv[1:] if a.isdigit()] or [150]
    think = 400 if "-t" in sys.argv else 0
    for r in rounds:
        dump(r, think)
