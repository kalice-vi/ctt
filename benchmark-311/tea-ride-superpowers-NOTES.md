# The Tea Ride — NOTES

## Intent
One original, self-contained key-art illustration: a young tea drinker riding a giant pelican across a woodblock-inspired twilight lake. The artwork is hand-authored SVG geometry (paths, gradients, patterns, reusable lantern/leaf symbols); no source imagery or raster stills from the project were used. `viewBox="0 0 1200 800"`, landscape, with a thin poster frame and restrained grain for a print feel.

## Composition and navigation of the eye
The pelican's cream body and dark-clad rider sit on a left-to-right flight axis, outlined against the large warm sun — the first read even at thumbnail size. From the rider's face the eye goes to the raised cup and its white steam, then forward along the S-curve neck to the head, eye and orange pouch. The lantern string and upper sky carry the eye back across the frame; the sun's broken reflection leads down to the water, then right to the lantern-lit pier and back to the dark reeds in the foreground corners. Depth is built in three layers: atmospheric background (gradient sky, carved bands, sun rings, clouds, distant headlands), middle ground (market awnings, lake, pier, bird and rider), foreground (silhouetted reeds and poster border). Lighting is coherent: one low sun from the right supplies warm rim light on the pelican and a dashed reflection on the lake; lanterns supply small local points of the same warm hue.

## Exact checks performed
- XML parse with Python `xml.etree.ElementTree`: OK; root is the SVG namespace element; `viewBox="0 0 1200 800"`; `width="1200" height="800"`; 221 elements; 19,747 bytes.
- Static constraint scan: no `<image>`, `data:image`, `<script>`, `foreignObject`, `<style>`, `@font-face`, `xlink:href`, or inline event handlers; no unresolved `url(#…)` / `href="#…"` references (10 internal refs, all defined). The only `http://` string is the mandatory `xmlns="http://www.w3.org/2000/svg"` namespace declaration; there are no fetchable URLs.
- Offline render from disk in headless Google Chrome 157.0.8103.79: `file:///…/tea-ride.svg`, `--headless=new --disable-gpu --screenshot --window-size=1200,800`, exit 0; PNG 365,990 bytes, visually inspected. A repeat render with `--disable-background-networking --host-resolver-rules="MAP * ~NOTFOUND"` produced a byte-identical PNG (SHA-256 `500ff42b5072766e2b5ce82f4803b84a0194236aab509b770f9a7b9403add27a`), confirming no network dependency affects the output.
- Reduced-size render: the SVG embedded at 360×240 px in a temporary local HTML file, screenshotted in the same Chrome (85,752-byte PNG). The pelican/rider silhouette, cup and steam remain readable; no new artifacts.
- Zoom inspection of enlarged crops (pelican head/pouch, rider, wing/tail). Corrections made during review: replaced a blocky neck shading overlay with a thin rim light plus small carved marks, replaced the pouch hatch tab with curved shading strokes, added a saddle cloth to anchor the rider, and slimmed the tail root. Final crops and the full poster were re-rendered and re-inspected after each correction.
- All work stayed in this directory. Temporary verification scripts, HTML wrapper and PNG previews were removed; only `BRIEF.md`, `tea-ride.svg` and `NOTES.md` remain.

## Limitations (honest)
- The woodblock character is a vector approximation: hatch patterns, flat carved bands and grain, not a scanned or simulated print texture.
- Tail feathers remain deliberately angular at close zoom; the small pouch highlight reads as a subtle mark when enlarged. These are stylistic choices, not rendering failures.
- Only headless Chromium (Chrome 157) was used for rendering checks; other SVG renderers were not tested.
- No visible text labels are used; the only words are the SVG `<title>`/`<desc>` metadata, avoiding any font dependency.
