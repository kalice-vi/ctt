# r529: the first complete walk — ten of ten rows, and the defect that survived all three runs

`python scripts/run_arm.py village-three-tier --round 529`
`--max-turns 320 --run-budget 9000` · elapsed **7,536 s** of 9,000 · rc 0 · 305 tool calls
`village.svg` 29,305 B · sha256 `42c7041…` · matches the receipt

## What changed, and what it bought

| | r527 | r528 | **r529** |
|---|---|---|---|
| rows completed | 4 / 10 | 4 / 10, plus 2 recorded open | **10 / 10** |
| stopped on | 100-iteration cap | 5,400 s budget | finished |
| elapsed | 2,439 s | 4,538 s | 7,536 s |
| mission-file reads | 14 | 14 | **1** |
| criteria | 13 T1 + 2 T2 | 14 T1 + 7 T2 | 6 T1 + 4 T2 |
| output reviewer | none | none | **ran, independent** |

The two rules added between r528 and r529 did what they were written for:

**Read the mission file once per row.** Fourteen reads of the same file became one. At this model a
tool call costs tens of seconds, so that alone is minutes.

**A review loop closes on a render, never on an edit.** r529's row 6 says: *"added a compact label
chip/leader… rerouted the northeast road… removed entrance-side obstructions, then rendered the changed
bytes and obtained a second independent review."* That is the sequence r528 skipped, and r528's artifact
was measurably worse for skipping it.

## `build-verify` now walks the criteria

r528's verify was a confident list of checks chosen from what it had built, and it passed a criterion
the file failed. r529's verify names every criterion id with its own observation:

```
landmark-set: six distinct labels (…); route-network: southwest and northeast edge paths reach
the green, fill/casing widths 34/42, four service thresholds visibly open; terrain-boundary: 23
canopy uses along margins…; offline-vector: XML parse OK, root 1200×800 and viewBox 0 0 1200 800,
314 elements, 30 internal refs all resolve, zero external refs…; map-key: six 14-unit labels plus
title and N only…; … all ten criteria observed
```

"All ten criteria observed" is the sentence the previous rule could not produce.

## The defect that survived every run: no legend

Three consecutive runs, same brief. The brief asks for *"a small integrated legend or labels so a
player can locate the key places"*.

| run | `<text>` nodes in delivered SVG | legend present |
|---|---|---|
| r527 | 11 | no |
| r528 | 11 | no |
| r529 | 7 | no |

Each run wrote criteria about labels. None wrote a criterion about a legend. r529's `map-key` criterion
is explicit about what it wants — six labels at 12+ units, consistent style, no collisions — and a
legend is not in it. The independent reviewer in row 3 rewrote the criterion into a tighter, more
observable form and, in doing so, dropped the noun.

A grader confirms it independently: **requirements 3/5**, and the deduction is the missing key. The rest
of that grade is good — craft 4/5, close inspection 4/5, with paths reaching doors cleanly and no
cropping.

That is `4cc9ffe`, committed after this run started: before accepting a revised criteria set, list the
brief's explicit items in the brief's own words, map each to a criterion id, and re-check after any
rewrite — merging allowed, dropping forbidden. **r529 is evidence for that rule, not a test of it.**

## Remaining defects in this run

- **Row 9 was checkpointed twice.** Two different `- [x] 9 level-up` blocks at lines 233 and 246 with
  different content — the first a `found:`/`missed_because:` analysis, the second a `did:`/`saw:`
  account of the same row. Not a false tick, but a duplicated record, and it makes row counting by
  `grep -c '^- \[x\]'` wrong. The checkpoint rule says one block per row and does not say what to do
  when a row produces analysis and then action.
- **Composition is centre-left weighted.** The grader names large empty green in the two right
  quadrants; the river and tree line take the left third.
- **The northeast exit still ends in open ground** with loose crates, rather than at a map edge or gate.

## Where this leaves the goal

**Condition 2: met for this run.** Three tiers descended in order (`gates/root.md` →
`gates/creative.md` → `creative-assets` → node), an input reviewer ran with a real verdict, an output
reviewer ran independently, and all ten rows carry records in order.

**Condition 1: not met.** One topic, and this artifact scores 3/5 on requirements because of a
requirement the workflow dropped. It cannot be "notably better" than the untreated arms while missing
something they were asked for.

**Condition 3: one structural defect remains** — the duplicated checkpoint block.

**Condition 4: not started.** It depends on 1–3.
