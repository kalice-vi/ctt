"""One-off: bring the decision-tree illustration in line with the real workflow.

The map used to show only selection → pages → checks → close. The current
creative-asset (and every other catalogue) workflow is
contract → domain nodes → delivery, with contract frozen before work and a
delivery/evidence step before close. This script rewrites tree-model.js so the
illustration shows those two real phases and names the artifact review for what
it is.
"""
from __future__ import annotations

from pathlib import Path

P = Path(__file__).resolve().parents[1] / "tree-model.js"
s = P.read_text(encoding="utf-8")

REPLACEMENTS = [
    # taller canvas, one extra row for delivery
    (
        "const duration=43.5,W=1800,H=1760,contactSeconds=.15;",
        "const duration=44,W=1800,H=1880,contactSeconds=.15;",
    ),
    # contract page right after workflow selection
    (
        "node('join','WORKFLOW SELECTED','One page at a time',800,955,260,'code');\n"
        "node('pages','PROGRESSIVE PAGES','Read one node → do work → next',800,1085,320,'work');",
        "node('join','WORKFLOW SELECTED','One page at a time',800,955,260,'code');\n"
        "node('wcontract','CONTRACT PAGE','Freeze criteria and a measurable proxy',800,1020,360,'check');\n"
        "node('pages','PROGRESSIVE PAGES','Read one node → do work → next',800,1120,320,'work');",
    ),
    ("420,1085,290,'decision')", "420,1120,290,'decision')"),
    ("80,1085,250,'work')", "80,1120,250,'work')"),
    (
        "'ARTIFACT CHECKS','Actual files, tests and readback',800,1185,320,'check')",
        "'ARTIFACT CHECKS','Actual files, tests and readback',800,1215,320,'check')",
    ),
    (
        "'FIX / RECHECK','One illustrative loop, bounded',1220,1185,300,'work')",
        "'FIX / RECHECK','One illustrative loop, bounded',1220,1215,300,'work')",
    ),
    (
        "'VERIFY DECISION','Standard / Controlled only',1220,1285,300,'decision')",
        "'VERIFY DECISION','Standard / Controlled only',1220,1300,300,'decision')",
    ),
    (
        "'MAIN PROCESS REVIEW','keep / improve / core proposal',800,1370,320,'main')",
        "'ARTIFACT REVIEW','Separate reviewer, read-only',800,1380,340,'review')",
    ),
    ("'KEEP','No reusable weakness found',420,1455,250,'choice')",
     "'KEEP','No finding left open',400,1465,250,'choice')"),
    ("'PROPOSE IMPROVEMENT','Passive local guide',940,1455,270,'main')",
     "'PROPOSE IMPROVEMENT','Passive local guide',980,1465,270,'main')"),
    ("'CANDIDATE CHECKS','Observed, hash-bound',1220,1455,250,'check')",
     "'CANDIDATE CHECKS','Observed, hash-bound',1260,1465,250,'check')"),
    ("'SEPARATE REVIEW','Real substantive review',1530,1455,250,'review')",
     "'SEPARATE REVIEW','Real substantive review',1570,1465,250,'review')"),
    ("'ACTIVATE OR RETAIN','Not guaranteed automatic reuse',1530,1550,280,'review')",
     "'ACTIVATE OR RETAIN','Not guaranteed automatic reuse',1570,1650,280,'review')"),
    # delivery sits between review and close, on the path every task takes
    (
        "node('lite-close'",
        "node('delivery','DELIVERY','Evidence table, gaps named',600,1560,320,'check');\n"
        "node('lite-close'",
    ),
    ("'LITE CLOSE','Deterministic, evidence-linked',420,1550,300,'code')",
     "'LITE CLOSE','Deterministic, evidence-linked',330,1740,300,'code')"),
    ("'CLOSE DECISION','done / partial / blocked',900,1550,280,'decision')",
     "'CLOSE DECISION','done / partial / blocked',860,1740,280,'decision')"),
    ("'DONE WITH EVIDENCE','Completed work and current checks',900,1670,310,'done')",
     "'DONE WITH EVIDENCE','Completed work and current checks',860,1820,310,'done')"),
    ("'RETAIN PROPOSAL','Unvalidated changes stay partial',1530,1670,280,'wait')",
     "'RETAIN PROPOSAL','Unvalidated changes stay partial',1570,1820,280,'wait')"),
]

EDGES_OLD = (
    "['join','pages'],['pages','check'],['pages','material-decision'],"
    "['material-decision','research'],['research','pages'],['check','fix'],"
    "['fix','pages'],['check','verify-decision'],['verify-decision','fix'],"
    "['verify-decision','review'],['check','review'],['review','keep'],"
    "['review','proposal'],['proposal','candidate-check'],"
    "['candidate-check','independent-review'],['independent-review','activate'],"
    "['activate','retained'],['activate','close-decision'],['keep','lite-close'],"
    "['keep','close-decision'],['lite-close','done'],['close-decision','done']"
)
EDGES_NEW = (
    "['join','wcontract'],['wcontract','pages'],['pages','check'],"
    "['pages','material-decision'],['material-decision','research'],"
    "['research','pages'],['check','fix'],['fix','pages'],"
    "['check','verify-decision'],['verify-decision','fix'],"
    "['verify-decision','review'],['check','review'],['review','keep'],"
    "['review','proposal'],['proposal','candidate-check'],"
    "['candidate-check','independent-review'],['independent-review','activate'],"
    "['activate','retained'],['activate','delivery'],['keep','delivery'],"
    "['delivery','lite-close'],['delivery','close-decision'],"
    "['lite-close','done'],['close-decision','done']"
)

for old, new in REPLACEMENTS:
    if old not in s:
        raise SystemExit(f"missing anchor: {old[:70]!r}")
    s = s.replace(old, new)

if EDGES_OLD not in s:
    raise SystemExit("edge list anchor missing")
s = s.replace(EDGES_OLD, EDGES_NEW)

# every synthetic task now visits the contract page and the delivery step
s = s.replace("path.push('check');", "path.push('wcontract','check');")
old_tail = "path.push(tier==='lite'?'lite-close':'close-decision','done');"
if old_tail not in s:
    raise SystemExit("tail anchor missing")
s = s.replace(
    old_tail,
    "path.push('delivery',tier==='lite'?'lite-close':'close-decision','done');",
)

P.write_text(s, encoding="utf-8")
print(f"tree-model.js updated: {len(s)} bytes")
