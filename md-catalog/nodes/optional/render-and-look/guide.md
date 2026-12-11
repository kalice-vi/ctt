# Render the whole artifact and inspect exact animation times

Use this node when a visual artifact needs an actual rendered check. Source validity and a successful
screenshot command do not prove readable composition or working motion.

## 1. Frame the whole document

Read the root dimensions and `viewBox`. Capture the entire artwork at its intended size or scale its
root explicitly for a smaller comparison. A fixed-width document inside a narrower browser window is
cropped; enlarging device scale gives sharper pixels, not more visible content.

Use a browser tool or a verified local browser executable. On Windows, give native programs absolute
`C:/...` paths rather than `/c/...` arguments. Inspect the PNG and confirm all four artwork edges before
grading. Separate intentional off-map exits from accidental viewport clipping.

## 2. Control motion preference and time

Use the same motion preference for every compared artifact. For ordinary playback emulate
`prefers-reduced-motion: no-preference`; test `reduce` separately if required. Do not infer the browser's
preference from its name or headless mode: read `matchMedia` or set it explicitly.

For SVG-native SMIL, evaluate this on the loaded SVG root:

```javascript
const svg = document.documentElement;
svg.pauseAnimations();
svg.setCurrentTime(0.37);
svg.getCurrentTime();
```

Capture after the requested time is confirmed. Repeat at non-equivalent phases of the actual period.
Changing `begin="0.37s"` delays the animation; it does not seek to 0.37 seconds. Do not edit the
artifact's animation attributes to manufacture a frame.

For CSS/Web Animations, pause the relevant `document.getAnimations()` entries and set their
`currentTime` in milliseconds, or use controlled browser playback. Record which timeline was sampled.

## 2b. A crop that came out blank is a failed check

A detail crop exists to show a region closely. If it is blank, you have cropped into empty canvas and
learned nothing — and the failure is silent, because the file exists, has a `.png` extension and is not
zero bytes. Measured: a run produced `render.png` at 497,829 B and `detail.png` at 3,280 B; the crop was
white with a sliver of border and contained no map at all.

Check the crop before you look at it:

- **Size against the full render.** A crop of a dense illustration that is under about 5% of the full
  render's bytes, or under 20 KB outright, is probably empty.
- **Crop in artwork coordinates.** `viewBox` scaling and `preserveAspectRatio` mean a screen pixel is not
  an artwork unit. Compute the crop from the rendered image, not from viewport offsets.
- **Name the region you intended** in artwork coordinates, and confirm the crop contains content that
  belongs to that region.

If the crop is blank, that is not a clean area of the drawing — it is a failed inspection. Re-crop and
check again. Never write a `saw:` line from a crop that failed this test.

## 3. Compare pixels, then judge the motion

Keep the original deliverable untouched. Capture initial and at least two other meaningful phases,
using identical viewport, scale and preference. Compare decoded pixels in the regions that should
move; also inspect static anchors and attachment points. Distinct hashes establish different frames,
not correct motion. Identical frames can be equal phases, reduced motion or a rendering error, not
necessarily a missing animation.

Inspect the pictures themselves for clipping, legibility, contact, layering and intended movement.
A coordinate check settles geometry; an image check settles what the geometry communicates.

## 4. Repair and look again

After a coherent artifact-repair batch, capture the changed artifact and inspect the affected regions.
One new capture may cover several changes. Mission and companion-note edits do not count as repairs
to the artwork. Record the real command or browser action, returned evidence, verdict and residual.

## 5. If capture fails

Record the exact command and returned error. Try a materially different available path, such as a
browser automation tool after a CLI screenshot failure. Do not assert one flag causes all timeouts,
raise timeouts repeatedly without diagnosis, or call rendering unavailable after one failed attempt.
If no permitted renderer works, report visual checks unverified and keep the task partial.
