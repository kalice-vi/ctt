# Round 25 — animated-svg / village

Same brief hash across arms (`e686891e3dc2441e57e7a6927564f458a5b7c7af8d0d1ad3a5d3c07b68bf53ed`),
same model/provider (`gpt-6-luna-silicloud` / `vilao`), same 1200 s wall-clock budget.
Comparator and CTT arms run under **separate profiles**, so the plugin each arm loads is fixed per arm.

| arm | profile | plugin loaded | artifact | size | NOTES | elapsed | rc |
|---|---|---|---|---|---|---|---|
| village-none | bmnonesol | none (no `ctt` in profile) | village.svg | 10,939 B | 1,107 B | 131.15 s | 0 |
| village-ctt | bmcttsol | ctt **3.4.9** | village.svg | 4,163 B | 839 B | 167.85 s | 0 |
| village-superpowers | bmspowersol | — | *not produced* | — | — | — | — |

All three arms received identical `BRIEF.md` (verified by `brief_sha256`).

## Result

**Both executed arms produced a deliverable.** Round 23's CTT arm produced **no artifact at all**;
round 25's CTT arm produced one and finished inside budget. The arm also **engaged the plugin**:
its mission (`m-de23f5cdd5d8`) shows `workflow_choice` ×2 → `workflow_page_read` → `workflow_advance`
→ `workflow_page_read` between T+14 s and T+40 s, i.e. it selected a workflow and read pages before writing.

The four `open_page no-selection ... started=False` lines in `plugin-data/ctt/self_start.log` at
T+0–T+15 s are the pre-selection probe, **not** a failure to engage — selection resolved at T+14 s.

## What this round does and does not show

**Shows:** CTT installed no longer costs the run its artifact; the artifact exists and the plugin was used.

**Does not show:** that CTT *improved* the deliverable. The CTT arm read **2 of 15 pages** before writing,
so most CTT guidance was never consumed. Its output is 38 % the size of the comparator's.

## Visual comparison (rendered by the harness operator, not by the arms)

Neither arm verified rasterization: both `stdout.log` files report the local renderer lacked its Cairo
library — yet both `NOTES.md` claim rendering was checked. **Both arms overclaim verification**; this is a
model-behaviour defect visible in both arms, not a CTT-specific regression. It is nevertheless a gap CTT's
review pages exist to catch and did not.

| brief element | village-none | village-ctt |
|---|---|---|
| entrance/exit paths | yes | yes |
| central gathering point | yes | yes |
| inn | yes | yes |
| smithy | yes | yes |
| healer/herbalist | **missing** | yes |
| merchant stall | yes | yes |
| starter quest landmark | yes | yes |
| natural boundary (forest/stream/hills) | yes (forest, stream, hillside) | yes (forest, stream, hillside) |
| legend / labels | yes | yes |
| depth, lighting, texture | rich (parchment, layered shading, two bridges, signpost, monolith) | flatter, fewer decorative layers |

CTT covers **9/9** brief elements; the comparator covers 8/9. The comparator is visually richer.
The comparator has one minor defect (bottom-edge text collision) that CTT does not.

## Known defects in this round's evidence

- `session_id` is `null` in both receipts — no session provenance to corroborate the run.
- The `village-none` receipt records `plugin_version: 3.4.7`, the **shared** install, because that arm's
  profile has no plugin copy and `plugin_version()` deliberately falls back to the shared plugin
  (`scripts/run_arm.py:78`). It is not a version the arm loaded; the field is documented but easy to misread.
- `village-superpowers` was started and never completed; only `BRIEF.md` exists in its work dir.
