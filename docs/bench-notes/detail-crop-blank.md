# The detail crop came out blank

r527 rendered `render.png` (497,829 B) and `detail.png` (3,280 B). The full render is a finished
artifact. The detail crop is a white field with a sliver of border along the top edge — 3 KB of PNG
that contains no map.

## Why this matters more than it looks

The node asks for a detail inspection after a repair batch. A run that crops into empty canvas and
looks at the result learns nothing, and — worse — can record `saw:` from a picture that shows nothing
without noticing. The failure is silent: the file exists, it has a `.png` extension, it is not
zero bytes.

`detail.png` at 3.3 KB against `render.png` at 498 KB is the tell. A legitimate detail crop of a
dense 1200×800 illustration cannot compress to 3 KB.

## What a crop must do

1. Crop from the **rendered artifact**, not from the page — a CSS-positioned or `preserveAspectRatio`
   shift means viewport coordinates are not artwork coordinates.
2. Crop a region that contains content. State the region in artwork coordinates, not pixels on screen.
3. Check the crop is not degenerate before looking at it: a PNG under about 20 KB for a dense
   illustration, or one whose mean channel variance is near zero, is blank. Compare its byte size
   against the full render; a crop should be a meaningful fraction, not 0.7% of it.
4. If the crop is blank, that is a failed check, not a clean region. Re-crop and check again.

## Fix to the node, not to this run

`nodes/optional/render-and-look` gains a step for the crop itself: verify it contains the region you
intended by comparing size and non-uniformity against the full render, and never record a `saw:` from a
crop that failed that test.

This is recorded before the run finishes so the run's own `build-verify` record can be graded against
it: if it claims a detail inspection, the picture it inspected is empty.
