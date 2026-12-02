# Matched-window re-measurement of the pelican arms

The published pelican numbers compared arms captured over **different time windows**.
`tools/render_anim.mjs` resolved the capture length per arm:

```js
const resolvedSeconds = SECONDS > 0 ? SECONDS
  : (detected > 0.2 ? Math.min(Math.max(detected, 4), 8) : 4);
```

Each arm's own detected cycle was clamped into 4..8 s, so an arm with a 1.1 s cycle was
captured for 4 s and an arm with a 24 s cycle for 8 s. Frame counts were 49 against 97 across
artifacts, and `motion_energy` / `motion_bbox_frac` / `loop_seam` were then compared between
windows of different length. That comparison is not meaningful, whatever it says.

## The fix

`render_anim.mjs` now takes `--win N` and uses it verbatim for every arm, reporting
`seconds_source: "win"` and `window_matched: true`. Without `--win` the old per-arm behaviour
is kept but labelled `per_arm_window`, so a caller cannot mistake it for a matched comparison.
`detected_seconds` still reports each arm's own loop length, because that is a property of the
artifact rather than of the measurement.

## Matched re-measurement: 24 s, 8 fps, 193 frames per arm

Same three artifacts, one shared window:

| | pelican-none | pelican-superpowers | pelican-ctt |
|---|---|---|---|
| frames | 193 | 193 | 193 |
| motion energy mean | 2.199 | **2.604** | **1.773** |
| motion energy max | 3.974 | 2.759 | 2.336 |
| static frame fraction | 0.0 | 0.0 | 0.0 |
| loop seam | 2.034 | 2.835 | **1.588** |
| seam spike ratio | 1.86 | **1.03** | 1.29 |
| motion area mean | 4.93 % | 4.71 % | **4.11 %** |
| motion area max | 8.75 % | 4.90 % | 5.11 % |

**The ranking does not change.** CTT moves the least and over the smallest area. It does win
the raw loop-seam figure (1.588) and sits between the two on seam-spike ratio, so its motion is
not broken — it is simply the least and the smallest, and by eye the least well drawn.

## What this corrects in the published record

`README.md` states CTT scored highest on motion energy (3.43) and that "the number rewards the
defect" — three groups carrying both a `transform=` attribute and a CSS class whose keyframes
set `transform:`, tearing the wing and both legs off the body.

That defect is **gone** from the current artifact. Scanning it directly:

```
elements with both transform= and a transform-setting class : 0
CSS classes that set transform:                              none (0)
```

So the old 3.43 was measured on a different artifact that had the bug, and the current CTT
artifact is *lower* than both comparators on motion, not higher. The README's explanation of the
metric was right about that old artifact and no longer describes this one. The ranking of the
drawing itself — CTT weakest — stands on its own, confirmed by matched numbers and by vision on
the frames.

## Files

- `matched-24s/<arm>/frame-*.png` — 193 frames each, same window
- `matched-24s/<arm>/<arm>.gif`, `<arm>.mp4`
- `matched-24s/<arm>/<arm>.json` — the per-arm metrics above

Comparator sources: `archive-r330/runs-330/pelican-{none,superpowers}` (the artifacts the
published comparison used). CTT source: `runs/pelican-ctt`.
