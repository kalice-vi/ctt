"""Count how many of the thirteen workflow steps each arm actually read.

Arm A is measured from the CTT journal, which is the only honest source: what the runtime
observed, not what the transcript claims. Arm B has no runtime, so reading is measured from
the tool calls the harness captured, plus file mtimes if the transcript is unavailable.
"""
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = Path(os.environ.get(
    "CTT_RUNTIME_DB",
    str(HERE.parents[3] / "plugin-data" / "ctt" / "ctt-runtime.sqlite3")))

if not Path(DB).is_file():
    raise SystemExit(f"CTT runtime DB not found: {DB} (set CTT_RUNTIME_DB)")

STEPS = ["authority", "contract", "design-plan", "design-visual", "design-projection",
         "build-write", "build-verify", "test", "test-unverified", "review-process",
         "review-visual", "delivery", "delivery-emit"]


def ctt_reads(mission_id=None):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    if mission_id is None:
        row = c.execute("SELECT mission_id FROM events WHERE kind='workflow_choice' "
                        "ORDER BY seq DESC LIMIT 1").fetchone()
        mission_id = row[0] if row else None
    if not mission_id:
        return {"mission": None, "reads": [], "choices": [], "advances": []}
    reads = [json.loads(p)["page_id"] for k, p in
             c.execute("SELECT kind,payload_json FROM events WHERE mission_id=? "
                       "AND kind='workflow_page_read' ORDER BY seq", (mission_id,))]
    choices = [json.loads(p).get("choice_id") for k, p in
               c.execute("SELECT kind,payload_json FROM events WHERE mission_id=? "
                         "AND kind='workflow_choice' ORDER BY seq", (mission_id,))]
    advances = [json.loads(p).get("page_id") for k, p in
                c.execute("SELECT kind,payload_json FROM events WHERE mission_id=? "
                          "AND kind='workflow_advance' ORDER BY seq", (mission_id,))]
    return {"mission": mission_id, "reads": reads, "choices": choices, "advances": advances}


def md_reads(arm="pelican-none-md"):
    """No runtime: read the receipt transcript for file reads of the numbered step files."""
    r = HERE / "receipts" / f"{arm}.json"
    if not r.exists():
        return {"arm": arm, "reads": [], "note": "no receipt yet"}
    d = json.loads(r.read_text(encoding="utf-8"))
    blob = (d.get("stdout") or "") + (d.get("stderr") or "")
    found = sorted(set(re.findall(r"(\d\d)-([a-z-]+)\.md", blob)))
    pages = [f"{n}-{s}" for n, s in found]
    return {"arm": arm, "reads": pages, "count": len(pages),
            "elapsed": d.get("elapsed_seconds"), "rc": d.get("returncode"),
            "files": d.get("files")}


if __name__ == "__main__":
    a = ctt_reads()
    b = md_reads()
    print("=== CTT arm (runtime journal) — the honest source")
    print(f"  mission {a['mission']}  choices={a['choices']}  advances={a['advances']}")
    print(f"  pages read: {len(a['reads'])} -> {a['reads']}")
    print(f"  still missing: {len(STEPS)-len(a['reads'])}")
    print()
    print("=== none-md arm (plain files, no plugin) — from transcript")
    print(f"  {json.dumps(b, ensure_ascii=False)[:600]}")
