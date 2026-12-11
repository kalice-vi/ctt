# r531 village, measured uncropped: the CTT artifact is last 9 times out of 10

The first panel on this round was invalid — the renderer cropped every PNG to 1184×705 and destroyed the
CTT artifact's legend box. This is the re-run on a corrected renderer: all three frames 1200×800, full
document, same renderer, same scale, same seed, all ten answers valid.

## Result

| arm | requirements | craft | inspection | mean | first-place | last-place |
|---|---|---|---|---|---|---|
| `village-superpowers` | **4.90** | **4.80** | **4.20** | **4.63** | **7** | 0 |
| `village-none` | 4.60 | 4.40 | 4.00 | 4.33 | 3 | 1 |
| `village-three-tier` | 4.10 | 3.90 | 3.30 | 3.77 | **0** | **9** |

Decision rule, declared before the panel: first-place ≥ 7/10 **and** requirements lead ≥ 1.0.

- CTT first-place: **0 of 10**. Required 7.
- CTT requirements: 4.10, **behind** the leader by 0.80. Required to lead by 1.0.
- Verdict: **condition 1 not met.** Not close, and not in the direction the goal needs.

## It is worse, not better, than the cropped panel suggested

| panel | CTT req | leader req | CTT last-place |
|---|---|---|---|
| cropped (invalid) | 4.00 | 4.70 | 5 of 10 |
| uncropped (valid) | 4.10 | 4.90 | **9 of 10** |

Fixing the crop raised CTT by 0.10 and the leader by 0.20. The crop was suppressing everyone; removing it
let the comparators pull further ahead. The defect was real, the fix was correct, and neither changed the
conclusion — it made it sharper.

## What the ten reviewers actually say about C

Nine of ten put C last, and the reasons converge on geometry rather than content. Quoting the panel:

- *"the segmented paths cluster tightly around the plaza and create ambiguous intersections for play"*
- *"pill-shaped path segments overlap awkwardly at junctions and terminate unclearly near the cairn"*
- *"paths look like overlapping capsule segments rather than continuous navigable routes"*
- *"the supposed inn lacks clear visual or textual inn identification"*
- *"the heavy badge-and-border treatment makes it read more like a polished board or UI map than an
  explorable playfield"*
- *"the forest boundary is sparse, the western entrance is abrupt"*

Every one of those is a drawing defect. None of them is a workflow defect, and none is a measurement
artifact — the frames were verified whole before this panel ran.

## The uncomfortable part

Round 531's artifact is the first in this series to satisfy the workflow's own criteria list: ten of ten
rows, no duplicate checkpoint, a legend present, `build-verify` walking criterion ids, an independent
output review closing on a render. By the workflow's internal measure it is the best run so far.

By the only measure that matters for condition 1 — a blind reader's judgment of the picture — it is the
worst of the three arms on the same model with the same budget.

That gap is the finding. The CTT workflow made the process correct and the artifact worse. Ten rows of
checking, a full criteria list, and a legend that exists produced an over-furnished diagram: badges,
capsule paths, stacked borders. The untreated arm wrote a simpler drawing and beat it on every dimension
because the drawing read as a place rather than as a chart.

A workflow that optimises its own compliance and loses the artifact is not finished. The next round's
change is not another process rule — it is a rule about what the picture is allowed to look like.

## Evidence

`docs/bench-evidence/r531-village-uncropped/` — `A.svg`, `B.svg`, `C.svg`, three 1200×800 PNGs, and
`reviews.json` with all ten verdicts and the letter mapping.
