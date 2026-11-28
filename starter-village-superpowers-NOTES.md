# Bramblewick — NOTES

Files: `village.svg` (self-contained vector map, viewBox 0 0 1200 800), `NOTES.md` (this file).

## Visual intent

A late-afternoon, storybook top-down playfield for a low-fantasy starter village. The art direction uses a warm meadow gradient, terracotta/thatch/slate roofs, cool teal water, and dark layered forest canopies. Light reads from the upper left: every building, tree, well and wall has a soft offset shadow; lanterns, the forge and the quest stone add warm/cool glow points. Texture is built only from vector marks — cobble dots, cart ruts, grass tufts, wildflowers, shingles, stones, contour lines, reeds and smoke circles. No raster images, filters, scripts, web fonts or network references.

## Layout and affordances

- West entrance: sandy road enters at x=0, y~470 under a "WEST ROAD" signpost and two mile markers, then feeds straight into the green.
- East exit: road leaves the green toward a planked bridge over the stream at (1050, 640), ending at an "EAST GATE" signpost on the right edge. Bridge abutments frame the crossing so it reads as walkable.
- Central gathering point: stone-ringed village green at (590, 405) with a roofed well, notice board, benches and four lantern posts. All main roads terminate at its ring.
- Inn "The Hearth & Hare" (330, 225): large red roof, courtyard tables, awning and barrels; door faces the green.
- Smithy (862, 326): slate roof, glowing forge, anvil, sparks and iron stack; door faces the green.
- Healer's Garden (360, 570): thatch roof, fenced four-row herb beds, hanging dried herbs; door faces north toward its approach path.
- Market (750, 505): striped canopy over a counter with produce, cloth, pots, barrels and a handcart.
- Starter quest landmark: the glowing rune Waystone (903, 132) on the hillside, with a standing stone, cairn ring, pennant and sparkles; a path leads to it from the green.
- Boundaries: layered forest clusters around the edges with deliberate gaps at both exits, a winding stream with stones and reeds, and a contoured hillside at the top.
- Orientation: compact parchment legend bottom-left plus small plaque labels at each location, a compass rose top-left, and a thin double frame. Labels are few and short so the map stays readable as a playfield.
- For game use, the open circles of the green, the doors and the two signposted paths are natural hotspot anchors; the SVG has no click behaviour of its own.

## Verification performed

1. Parsed `village.svg` with Python's XML parser: valid XML, root is SVG, `viewBox="0 0 1200 800"`, 1,826 elements (all plain vector geometry: paths, polygons, rects, circles, ellipses, lines, text, gradients).
2. Checked all 11 gradient references resolve to defined IDs; found zero `image`, `script`, `foreignObject` or `use` elements, zero external `href`/`src`, and no data-URI rasters.
3. Confirmed all required place names are present in SVG text and that all 18 rendered text bounding boxes lie inside the 1200x800 canvas (verified via `getBBox()` in Chromium).
4. Opened the file from disk in Chromium at native 1200x800 and captured a render; pixel-signature checks confirmed distinct coloured regions for the stream (67.8% match), west road (79.4%), village green (82.8%), inn roof (45.1%), smithy roof (88.4%), healer roof (92.5%), legend parchment (83.8%) and forest canopy (27.2%). Dark-green intrusion into the west-road corridor was 1.1% (edge foliage only).
5. Adjusted the healer cottage and herb garden after the first render so they no longer touch the legend panel, and moved the east signpost label inward so it no longer clips at the canvas edge; re-rendered and re-checked after both changes.

Limitation: the image-analysis API was unavailable in this session (403 subscription error), so no model eyeball review of the rendered picture was possible. Visual verification was structural, positional and pixel-based rather than an aesthetic judgement by eye.
