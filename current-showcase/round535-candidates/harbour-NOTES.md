# Brackenwake Harbour at Last Light

## Visual intent

A compact playable map of a western inlet town at the last amber light. It is drawn in one strict top-down plan projection: buildings are roof footprints, boats are plan silhouettes, and streets, aprons, thresholds, and quay all share the same ground plane. The North Road enters at the top, descends from the upper residential terraces, crosses the open market paving, and reaches the opened stone-quay threshold. Short approach lanes meet the inn, forge, chapel, and terrace-house doors.

Depth comes from three layers: a low-contrast distant ridge at the north edge, contour-banded olive terraces with gardens and roof clusters, then the sharply textured foreground quay and deep bay. The low setting sun is outside the lower-left edge; warm reflection enters the left side of the water, while roof shadows fall up and right. The Eastwatch lighthouse sends a fixed fan of light toward open water to the east/southeast; its lantern pulses locally to mark time.

Surface marks are all native vectors: grass speckles and contour courses, staggered masonry and coping on the quay, shingle and timber roof patterns, individually paved square stones, lower-left-lit multi-stop canopy gradients, and broken water glints with varied lengths and elliptical wake rings. Place-name plaques are attached to terrain or structures rather than placed as a floating legend. All ten labels use bold 20 px text at the 1200×800 viewBox (10 px at the 600×400 check).

## Palette

Defined dusk palette anchors (exact hex values):

- Distant ridge / shadow: `#243549`, `#293A4A`
- Upper land / terraces: `#35495A`, `#4B625A`, `#68745C`
- Harbour water, deepening outward: `#345665`, `#203F53`, `#142C42`
- Stone quay / paving: `#A99A7F`, `#B6A17E`, `#E1CDA7`, `#574F4E`
- Timber roofs and inn: `#9D5F4F`, `#9A675A`
- Foliage: `#263D3C`, `#334B43`
- Setting glow / lamp: `#E9A76D`, `#F2C47D`, `#FFD184`
- Label ink / plaque: `#F5E6C7`, `#243442`

Additional local vector details use restrained neighboring tints of these material families; the SVG keeps every color inline and uses no external palette or image resource.

## Animation inventory

All four are inline CSS keyframe animations in the SVG `<style>`, repeat indefinitely, and have distinct periods:

| Motion | CSS target / period | Purpose and loop values |
|---|---|---|
| Water glints | `.water-current` / `8.6 s` | Short broken highlights shift across open water; `stroke-dashoffset` is `0 → -30 → 0`. |
| Moored skiff | `.boat-rock` / `7.4 s` | A gentle `-2.8° → +2.8° → -2.8°` rock about the bow; the mooring rope ends at that same fixed bow pivot and the quay. |
| Lighthouse signal | `.lantern-core` / `12.8 s` | Lantern brightens and dims (`opacity .64 → 1 → .64`) over its steady outward beam. |
| Inn pennant | `.inn-flag` / `9.6 s` | The flag breathes from `-3° → +4° → -3°`, a small local sign of habitation. |

The periods are pairwise different. In every keyframe rule the declared `0%` and `100%` styles are the same. `@media (prefers-reduced-motion: reduce)` sets `animation: none !important` on all four targets; the underlying art remains visible at its readable base pose.

## Verification

- Parsed the final file as XML with Python's `xml.etree.ElementTree`; the root is SVG with `viewBox="0 0 1200 800"`. It contains two boat groups, ten visible place labels, and unique IDs. There are no `<script>`, `<image>`, or `<foreignObject>` elements; no external `href`, CSS import, web font, or non-local `url(...)` reference. Paint patterns and gradients use internal `url(#id)` references only.
- Opened the standalone file offline in Microsoft Edge and rendered at `1200×800` and `600×400`. Independent visual review of both sizes found the two boats distinct and unclipped, the lighthouse and market readable, the MARKET plaque clear of stalls and the road, and a continuous road-to-square-to-quay route. Building approaches meet the depicted thresholds. The final reviewer noted the central square junction is visually busy, but still connected and passed the route criterion.
- For an actual timing check, used Edge DevTools Protocol to emulate `prefers-reduced-motion: no-preference`, paused each CSS animation, and sampled its computed property at `0`, `duration/2`, and `duration`. Start and end values compared equal for all four; midpoint differed for each: water `0px / -30px / 0px`, boat rotation `-2.8° / +2.8° / -2.8°`, lantern `.64 / 1 / .64`, and flag `-3° / +4° / -3°`. Durations read back as `8.6`, `7.4`, `12.8`, and `9.6` seconds. I also captured and decoded PNGs at each phase, cropping to the moving region: start-to-mid changed 610 water pixels, 1,706 skiff pixels, 536 lantern pixels, and 792 flag pixels; start-to-end changed 0 pixels for each crop.
- Repeated the browser check with `prefers-reduced-motion: reduce`: all four computed animation names were `none` and durations `0s`; all ten text labels remained present. The system default in this environment also reports reduced motion, so normal motion was explicitly tested with the browser emulation override.
- Checked label clearance against conservative animation bounds read from the SVG coordinates, including the rotating flag/skiff extremes and the full water-glint path, then inspected the full- and half-size renders. None of the animated bounds intersects a label plaque; no motion swings over the labels.
- No task files were written outside this directory.

## Workflow audit

records: 10 of 10
skipped: none
friction: `browser_exec` could not start because browser-harness returned `PermissionError` for its default port file; `vision_analyze` in the parent session returned a model/API 404. Edge headless/CDP and image-enabled delegated reviews provided working alternatives.
delegation: none abstained; the input, visual, and output reviewers returned results.
contradiction: none found in the selected workflow guidance.
blocker: browser-harness was unavailable in this session; the local Edge/DevTools route completed render and motion checks, leaving no unresolved task blocker.
cost: three full output-review rounds plus repeated rendered visual checks consumed the most time; they found and corrected label-size and texture issues before the final pass.
