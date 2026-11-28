# The Tea Ride — key art notes

## Intent
One original, self-contained vector poster inspired by the public project *The Tea Ride*: a giant pelican carrying a young tea-drinking rider over a lantern-lit lake at sunset. The aim is a deliberate key-art frame — readable as a creature, a passenger, a beverage and a journey in a single glance — using woodblock-like flat colour blocks, carved line work and a warm restricted palette. No repository source, still or raster asset was copied; every shape is drawn geometry.

## Composition and navigation of the eye
1. Entry point: the raised white cup and its three steam wisps sit at roughly (700, 210), high-contrast against the darker plum sky.
2. Steam pulls the eye upward to the lantern string across the upper third, then the lanterns step the gaze right and down toward the small market stalls at the far shore.
3. The low sun behind the pelican forms a halo; the rider and bird stay legible as a dark/cream silhouette against it. From the rider the eye drops along the neck to the oversized two-part beak and pouch, which points right toward the market — the journey direction.
4. The near wing sweeps diagonally up-left; its carved feather lines return the eye to the body and rider, forming a loop that keeps the subject dominant.
5. The sun's reflection column in the lake runs from the horizon down into the foreground, ending among the reeds and the large hanging lantern at lower left.

Depth is built from three bands: atmospheric background (banded sky, sun, carved clouds, layered hills, distant birds), middle ground (market stalls, pier posts, lake and reflection), and foreground (wave strokes, near reeds, framing lantern, plate border). Lighting is consistent: a single warm low sun backlights the bird, and every lantern carries its own small radial glow.

## Exact checks performed
All checks ran on the final bytes in this directory.

- Read `BRIEF.md` to fix the deliverables and hard constraints.
- `xml.etree.ElementTree.parse` / `fromstring` on `tea-ride.svg`: parsed successfully; root is `{http://www.w3.org/2000/svg}svg`; `viewBox="0 0 1200 800"`.
- Enumerated the tree: 266 elements, all standard SVG geometry/defs (path, g, rect, circle, ellipse, gradient, clipPath, title, desc). File size 18,399 bytes.
- Resolved every `url(#...)` reference against the element IDs: 0 unresolved references.
- Regex scan for `<image>`, `<script>`, `<foreignObject>`, `<iframe>`, `<video>`, `<audio>`: 0 matches. No `@font-face`, no `<text>`.
- Network check: the only `http` string in the file is the SVG namespace URI `http://www.w3.org/2000/svg` (an identifier, not a fetch). In Chrome, `performance.getEntriesByType('resource')` returned `[]` when opening the file from disk — no external requests.
- Rendered the actual file in Chromium from `file:///.../tea-ride.svg` at a 1200×800 viewport: page loaded, SVG bounding box was exactly 1200×800, screenshot captured and inspected visually. Confirmed pelican with long beak/pouch, rider with cup and steam, sun halo, hanging lanterns, market stalls, lake, reflection, reeds and foreground lantern.
- Rendered the same file at 300×200 and inspected it: the pelican silhouette, beak, rider, cup and steam remain identifiable; fine detail compresses as expected.
- One bounded repair pass (webbed feet instead of peg legs, softened neck/body join, soft reflection cone under the sun) was applied, then the full parse/reference/forbidden-element/render/screenshot sequence was re-run on the repaired file.

## Limitations
- Visual quality was judged by direct inspection of rendered screenshots, not by a formal human study; "poster quality" is a subjective assessment.
- At 300×200 the pelican's eye, the rider's facial detail, individual feather strokes, distant stalls and fine ripples blur into texture. The core subject still reads; the small details do not.
- Verified in Chromium on Windows only. Firefox, Safari and mobile renderers were not tested.
- No text labels were included, so there is no font dependency; the artwork relies on silhouette and colour rather than typography.
- Process note: the CTT progressive-workflow selector returned a low-confidence, non-retryable decision, so the Standard-tier design → execute → verify path was followed directly from the CTT reference steps. This did not affect the artifacts.
