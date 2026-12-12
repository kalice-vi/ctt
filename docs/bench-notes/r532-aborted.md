# r532 stopped at row 5: the part-count rule could not fix a seam

`--max-turns 320 --run-budget 9000` · killed at **4,945.95 s (55 %)** after **5 of 10 rows**

## Correction to an earlier version of this note

The first version said "no receipt". Wrong. The launcher writes a receipt on any exit and it did:
`returncode -1` (`4294967295`), `elapsed_seconds 4945.95`, artifact `village.svg` 31,296 B, sha256
`ca338cfc…`. What it did not write is a completed run — no delivery, no panel.

## What the run measured

| observation | value |
|---|---|
| renders produced | 10 |
| wide strokes | **17 → 21** (it added routes, merged none) |
| rounded rectangles carrying words | 27 → 11 → 10 |
| inspector grade on seams | **3/5 at preview 5, 3/5 at preview 8** |
| seams named by the reader | 5, then 3 at the same severity |

The count the rule optimised — sub-paths per stroke — stayed perfect at 1.00 the whole time, while the
count that describes the reader's experience went the wrong way. The artifact spread into *more*
separate strokes, not fewer, and no node in the catalog it was reading gave it permission to rebuild the
path layer as one network.

Two of the three rules worked: word-carrying frames fell from 27 to 10, and every stroke was a single
unbroken element. The third failure is the one that decides the picture, and it is structural.

## The validity problem this run exposes, which is mine

The receipt records `repo_commit cc89ad0` at start, `repo_commit_after_run ecddf92`, `repo_dirty true`,
and `catalog_sha256 3f542478fd930be6` — which does not match the catalog installed at the end of the run
(`1b5fba57fc4985c0`).

Because I synced the catalog into the plugin **three times while this run was in flight**
(`d3f9166`, `c17ef74`, `ecddf92`), the run read a catalog that changed underneath it. I cannot say which
of those four states it measured, so this run is not evidence about any particular rule version — it is
evidence that a live catalog edit during a run destroys attribution.

**The rule from here:** a run gets the catalog it starts with. Do not touch `md-catalog`, the plugin
mirror, or the skill mirror while an arm is running. Land catalog changes between rounds, verify the
hash before launching, and read `catalog_sha256` out of the receipt afterwards.

r533 was launched after the last sync with a clean worktree at HEAD `2fdbc5a`, plugin and repo both at
`1b5fba57fc4985c0e34a314d117582c28140f7b338c927817441f740a512bba2`. That one is attributable.

## Why it was stopped rather than finished

The run had the number (`21 wide strokes`) and the reader's words (an inspector naming seams) and could
act on neither, because the only repair the catalog offered was another edit to one of the pieces. At
55 % with five rows left and no legal move, the remaining 4,054 s would have bought more previews of the
same drawing.

The rebuild permission landed afterwards (`ecddf92`); r533 is the test of it.

## Honest state of this record

A **partial run**: 5 of 10 rows, killed, no delivery, no panel, and an un-attributable catalog state.
Evidence about a failure mode, not a score for a round, and it must not be counted as one.
