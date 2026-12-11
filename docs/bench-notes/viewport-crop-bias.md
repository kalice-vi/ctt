# The viewport was smaller than the document, and only some documents noticed

Third measurement defect in this series, found the same way as the first two: by checking a number
against an artifact instead of trusting the tool.

## What the renderer did

`scripts/render_frames.py` launched Chrome with `--window-size=1200,800` and never sent
`Emulation.setDeviceMetricsOverride`. The layout viewport came out **1184×705** — Chrome's window
minus its frame — and every blind-review PNG in round 531 was that size.

## Why that is not the same handicap for every artifact

An SVG document has two sizes: the intrinsic one on the `<svg>` element, and the viewBox. What happens
when the viewport is smaller than the intrinsic size depends on which of those the author wrote.

| arm | root element | result in a 1184×705 viewport |
|---|---|---|
| `village-none` | `viewBox` only | scales to fit the viewport — **complete** |
| `village-superpowers` | `width="1200" height="800"` | laid out at 1200×800 — **cropped** bottom and right |
| `village-three-tier` | `width="1200" height="800"` | laid out at 1200×800 — **cropped**, legend box gone |

The CTT artifact puts its legend at `y=704` inside a `height="35"` box, so the legend occupied pixels
739–739+ of an 800-tall document. The viewport ended at 705. The legend was never in the PNG.

Four of ten blind reviewers then wrote "no legend" in their verdicts, and they were right about the
picture. The artifact has a legend: `WALKABLE WAY`, a dashed path sample, and a seed icon.

## Why it favoured one arm

The defect did not subtract points from every arm equally — it subtracted them from the arms that
declared a fixed size and left the arm that did not untouched. An artifact that writes only `viewBox`
is *rewarded* for a style choice by a renderer bug. That is the worst kind of measurement error: not
noise, but a systematic bias correlated with something the brief never asked about.

## The fix

`fit_viewport()` reads the document's own `viewBox`, fits it into the 1200×800 box, and sends that as
`Emulation.setDeviceMetricsOverride` before navigation. Every artifact renders whole, at the same
scale factor, in the same box. Verified on all three: frames now 1200×800, and the CTT legend is
visible at the bottom right.

## The rule

**A viewport is part of the measurement, and it must be derived from the document, not from the
window.** Any screenshot harness that hardcodes a window size and does not override device metrics is
cropping an unknown subset of its inputs, and the subset it crops correlates with how the author
wrote the root element.

The same rule covers the earlier two: a tool that cannot fail is not a check (the white `detail.png`);
a check chosen by the artifact is not a check (the criteria list). All three are the same shape of
error — the instrument, not the artifact, deciding the score.

## What this does not explain

The crop explains "no legend". It does not explain a requirements gap of 4.00 against 4.70. After the
fix the CTT artifact still has a **one-entry** legend while both comparators have three entries. If the
next panel still ranks the untreated arm first, the finding is about the artifact and belongs to the
next build round; the measurement is now clean enough to say so.
