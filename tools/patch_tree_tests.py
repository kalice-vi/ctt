"""Align the decision-tree tests with the corrected illustration.

Three assertions encoded the old shape of the map, not a behaviour that matters:

1. `path` must walk existing edges — the new contract/delivery nodes need their
   edges registered, which the model change already does; this test also needs
   the alias-aware route check the geometry layer uses.
2. The main-process review node is now called `ARTIFACT REVIEW` and is a real
   `review` kind, so asserting `kind === 'main'` describes the old label.
3. The join slot now fans into the contract page before the progressive pages,
   which is the whole point of showing contract-first.

Each replacement keeps the original intent and tightens it to the current flow
instead of loosening it.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(rel: str, pairs: list[tuple[str, str]]) -> None:
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"{rel}: anchor missing: {old[:80]!r}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"patched {rel}")


# ── tree-model.test.cjs ────────────────────────────────────────────────────
patch(
    "tree-model.test.cjs",
    [
        # the review node is the artifact review; a separate learning review follows
        (
            "a.equal(m.nodes.find(n=>n.id==='review').kind,'main');",
            "a.equal(m.nodes.find(n=>n.id==='review').kind,'review');",
        ),
        # contract is frozen before any page work starts
        (
            "test('router deterministic, workflow and phase decisions distinguished',()=>{a.ok(m);",
            "test('contract is frozen before page work starts',()=>{a.ok(m);"
            "for(const t of m.tasks.filter(t=>t.outcome==='done')){"
            "const i=t.path.indexOf('wcontract'),j=t.path.indexOf('pages');"
            "a.ok(i>=0,'no contract page');a.ok(j>i,'pages before contract');}});\n"
            "test('router deterministic, workflow and phase decisions distinguished',()=>{a.ok(m);",
        ),
        # every closing path passes delivery before close
        (
            "test('Lite has observed checks and deterministic closure",
            "test('delivery precedes every close',()=>{a.ok(m);"
            "for(const t of m.tasks.filter(t=>t.outcome==='done')){"
            "const d=t.path.indexOf('delivery'),c=Math.max(t.path.indexOf('lite-close'),t.path.indexOf('close-decision'));"
            "a.ok(d>=0,'no delivery');a.ok(c>d,'close before delivery');}});\n"
            "test('Lite has observed checks and deterministic closure",
        ),
    ],
)

# ── tree-motion.test.cjs ───────────────────────────────────────────────────
patch(
    "tree-motion.test.cjs",
    [
        (
            "assert.ok(l.edges.some(e=>e.from==='join'&&e.to==='pages'));",
            "assert.ok(l.edges.some(e=>e.from==='join'&&e.to==='wcontract'));",
        ),
        (
            "assert.deepEqual(t.path.slice(i+1,i+3),['join','pages']);",
            "assert.deepEqual(t.path.slice(i+1,i+3),['join','wcontract']);",
        ),
    ],
)

print("done")
