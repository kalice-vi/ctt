# Round 9 — the CTT arm on the markdown catalog

> **Historical.** Ran on plugin 3.4.0, when CTT still exposed `ctt_workflow` and `ctt_task`.
> In 4.0.0 those tools are gone and the call counts below are of calls that cannot be made.
> Kept because the finding still stands: a catalog the model never reads cannot improve an
> artifact, whatever it contains.

**Verdict: the catalog is wired and the pipeline runs. The artifacts did not improve, and
the reason is not the catalog's content — the model never read it.**

## What ran

Three CTT arms, `CTT_CATALOG=markdown`, plugin 3.4.0, model `gpt-6-luna-silicloud` via `vilao`,
profile `bmcttsol`, 100 turns, 1200s budget. Briefs byte-identical to every previous round.

| arm | rc | timeout | elapsed | artifact | extra |
|---|---|---|---|---|---|
| village-ctt | 0 | no | 457.4s | `village.svg` 7,890 B | NOTES.md 1,358 B |
| city-ctt | 0 | no | 389.9s | `district.svg` 9,926 B | NOTES.md 1,833 B, `verify_map.py` 553 B |
| harbour-ctt | 0 | no | 236.5s | `harbour.svg` 8,122 B | NOTES.md 2,114 B |

All three produced their artifact on the first run, none timed out, and city-ctt wrote its
own checker. Comparators (`none`, `superpowers`) came from the frozen receipts and were not
rerun.

## Coverage — the vocabulary checker understates, vision is the judge

`check_arms.py` scores required terms as literal substrings, which reads as a regression:

| topic | none | superpowers | ctt-md (checker) | ctt-md (eyes) |
|---|---|---|---|---|
| village | 7/7 | 5/7 | **3/7** | **7/7** |
| city | 7/8 | 7/8 | 6/8 | present |
| harbour | 8/8 | 8/8 | 8/8 | 8/8 |

The village "3/7" is the checker's fault, not the artifact's. It looks for `healer`,
`merchant`, `forest`, `legend`; the picture labels them **HEARTH HERBS** (the healer),
**MARKET** (the merchant), pine clusters (the forest), and a legend box. Every required
element is drawn. Only the strings differ. `merchant` and `forest` do not appear even as
concepts in the other two arms either — this arm is at least as complete.

## The defect the architecture exists to fix is still there

Vision review of all three CTT artifacts, judged as pictures:

- **Projection clash — still present in all three.** Plan-view roads and plazas on the same
  frame as elevation-view buildings, trees and boats. This is exactly what
  `design-projection` and `review-visual` were written to prevent.
- **Paths do not end at thresholds — still present.** Roads stop in open ground instead of at
  doors, gates or steps.
- **Labels are now clean.** Village labels sit inside the frame and do not overlap; city has
  one collision (`QUAY TRAM` over the beacon). This is a genuine improvement over earlier
  rounds.

Measured with `measure_projection.py`: the tool cannot read projection from markup (a `<rect>`
is a rect in either projection) and prints zeros. Its own docstring says so. Vision remains
the judge; the measurement is not offered as a substitute.

## Root cause: the model's path never touches the catalog

Mission states for the three round-9 sessions (`profiles/bmcttsol/plugin-data/ctt/missions`):

    m-3e1ca93263f9  village   plan.steps=[]  route=NEW  ctt_workflow select=0 page=0
    m-35592337fce6  city      plan.steps=[]  route=NEW  ctt_workflow select=0 page=0
    m-0303f599af9d  harbour   plan.steps=[]  route=NEW  ctt_workflow select=0 page=0

The progress ledger shows the arms did this instead:

1. `skill_view(name="ctt:ctt")`
2. read `references/00-contract.md`, `references/04-design.md`, `references/06-verify.md`
   (`current_step_file` ends at `references/06-verify.md`)
3. write the SVG

They never called `ctt_workflow(action="select")` or `action="page"`. The reference count in
the plugin skill settles it:

    SKILL.md: "references/" x19     "workflows/" x0     "nodes/" x0     "md-catalog" x0

There are two documentation trees. The catalog I built is reachable through the workflow API;
the tree the model actually reads is the skill's `references/NN-*.md`. Optimizing nodes changes
nothing while the model is following the other tree. That is why round 9 is not better: the
arm was never given the guidance that was written for it.

## What this does not say

It does not say the markdown catalog is worse than JSON. Both catalogs answered the same
three-tier walk identically when driven directly, and the .md path is the one that is cheap to
read. It says the catalog is **not yet on the model's path**, so no arm has been run against
its guidance — this round measured the old references tree wearing a new catalog's name.

## Next, in order

1. Make `skills/ctt/SKILL.md` route the model through `ctt_workflow(action="select")` →
   `action="page"` → node guide, instead of `references/04-design.md`. The references tree
   stays as the contract and close material; the design/verify guidance moves to nodes.
2. Re-run round 9 unchanged. Same briefs, same budget, same catalog.
3. Only then does a comparison against `none` and `superpowers` mean anything.
