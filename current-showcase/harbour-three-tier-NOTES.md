# Brinewick harbour map — notes

## Visual intent
An original, invented, top-down orthographic game map of a sheltered harbour town at dusk. The north/top edge is the road to the next zone; a single continuous path passes the market square and public-building thresholds to the stone quay. Homes climb three receding slope bands. The quay and town share a warm limestone-and-terracotta material language, while the southern water remains cool and deep. Last light comes from the upper-left/west: warm roof and stone edges are lit from that side, shadows fall down-right, and the lighthouse beam sweeps only over open water. Roofs, boats, crates, figures, and routes are drawn in the same plan-view ground plane.

Surface marks are original vector geometry: staggered stone joints, roof and timber seams, blocky worn aprons, clustered foliage, broken water ripples, rope coils, and cargo. Plaques are integrated on the market paving or building roofs, not over the route or water. The seven integrated location signs use 16 px lettering on a 1200×800 viewBox, with high-contrast dark lettering on paper-colored plaques (the north sign uses pale lettering on dark timber). They were rendered at 600×400 as an 8 px downscale check.

All harbour geometry, symbols, labels, and textures in `harbour.svg` were authored from scratch for this fictional town. No reference artwork, imported images, external fonts, scripts, or network resources were used. The SVG uses inline vector shapes, local SVG definitions, and CSS animation. Text uses generic local system sans-serif fallbacks; no font file is embedded or fetched.

## Palette
Exact colour values used in the SVG, grouped by purpose:

- Deep ink, outlines, night water: `#182A35`, `#223B48`, `#1D485C`, `#273846`, `#402F32`
- Harbour water and moving/reflected marks: `#235469`, `#5C93A0`, `#86B5AE`, `#B0D0C9`
- Dusk haze and distant ridges: `#B58B7A`, `#87989A`, `#536A6E`, `#687766`, `#77816E`
- Slope, plants and shadowed ground: `#536B5E`, `#435D4C`, `#273F3D`, `#A3A47F`, `#B6B9A8`, `#A7A891`, `#A2A082`
- Quay stone, path and labels: `#A7957C`, `#655F5B`, `#C3A47C`, `#D4BE99`, `#EAD8B8`, `#F0E0C3`
- Timber, roofs, slate and warm light: `#6D4134`, `#9A5544`, `#C77D59`, `#E5B18A`, `#FFD58A`, `#596769`, `#6D7E7B`

The depth convention is lighter, cooler and lower contrast toward the upper ridge; the foreground quay and harbour use stronger value contrast. Warm lantern/beacon gold is reserved for small inhabited light sources.

## Animation inventory
All motion is CSS keyframes embedded in the SVG `<style>`; every animation has `infinite` repetition and its 0% and 100% values match. Durations are pairwise distinct.

1. Water shimmer (`.water-motion`, `water-current`) — 7.2 seconds. Several curved reflected-ripple strokes drift 7 SVG units horizontally and return to their initial position. Purpose: a restrained moving-water cue.
2. Tethered skiff rock (`.boat-motion`, `boat-rock`) — 9.4 seconds. The boat rotates from 0° to +1.25°, through 0° to −1.25°, then returns to 0° around the bow attachment at `(756, 620)`. Its mooring line remains static and meets that fixed pivot, so the tie stays connected while the stern rocks. Purpose: visible but slight tide movement.
3. Lighthouse beam (`.beam-motion`, `beam-sweep`) — 13.6 seconds. The water-clipped fan sweeps from −7° to +7° and returns to −7° around `(177, 473)`. Purpose: mark passing time on open water without crossing land labels.
4. Inn window fire (`.inn-window`, `inn-fire`) — 5.2 seconds. Opacity moves from 0.72 to 1.0 to 0.82 and returns to 0.72. Purpose: a small repeating sign of habitation.

Reduced motion: `@media (prefers-reduced-motion: reduce)` sets `.motion { animation: none !important; }`; each element remains visible in its still CSS state.

## Verification
### Checks performed

- Microsoft Edge opened the final SVG directly from `file://` with no network dependency. It rendered at 1200×800 and 600×400. Python's XML parser accepted the SVG root and `viewBox="0 0 1200 800"`.
- Source inspection found 27 unique SVG IDs with no duplicates, no unresolved local `href`/`url(#...)` references, no external `href` or CSS URL, no `<script>` or `<image>` elements, and four embedded CSS keyframe animations.
- In the browser, with `prefers-reduced-motion: no-preference`, I paused the CSS animations, set them to 0, captured a 1200×800 baseline, then set each in turn to its full declared duration while the others stayed at 0. RGBA pixel buffers for all four terminal frames were exactly identical to the baseline (`ImageChops` difference bbox: `None` for every pair). This checked the rendered first/last frame, not only matching source values.
- At non-equivalent phases, the 1200×800 pixel differences confirmed visible motion: water changed 6,670 pixels in bbox `(32,567)–(1200,776)`; boat 5,590 pixels in `(752,602)–(896,690)`; lighthouse beam 36,459 pixels in `(41,503)–(381,675)`; inn window 474 pixels in `(372,362)–(396,386)`. Computed intermediate values also showed water translation of 7 units, boat rotation, beam angle change, and window opacity reaching 1. Declared periods are pairwise distinct: 7.2, 9.4, 13.6, and 5.2 seconds.
- The boat's CSS transform origin and tether meet at `(756, 620)`. Browser CTM sampling showed the pivot stayed exactly `(756, 620)` at the 0% and 25% phases, so the static mooring line remains attached while the stern rocks.
- With the browser emulating `prefers-reduced-motion: reduce`, the media query matched, all four CSS animation names became `none`, `document.getAnimations()` returned zero active animations, and the inn, lighthouse, second boat, and stalls remained visible.
- For the label check, I measured transformed text bounding boxes at 1200×800 and checked them against their plaque bounds; all seven labels remain inside the viewport. I compared each pixel-difference bbox with those text boxes: water and boat changes are below every label; the beam starts at y=503 after its water clip and remains left of OLD QUAY; inn-window change is at y=362–386 below the LANTERN INN plaque. No animation-change bbox intersects a label. The 600×400 render scales the 16 px signs to 8 px.
- A separate qualitative image inspection could not be completed: the available vision-analysis service returned HTTP 429 during the visual-review attempt. The actual renders and DOM/geometry checks succeeded, but a human visual polish review remains unverified.
