# Embervale village map — notes

## Visual intent

`village.svg` is an original 1200 x 800 top-down playfield for a 2D fantasy RPG. The art direction is warm autumn parchment and copper roofs against cool pine green and stream blue, with a consistent light direction (soft warm wash from the north-west, shadows offset down-right). Depth comes from layered terrain, roof overhangs, drop shadows under buildings and canopy, lantern halos, and subtle vector textures (grass tufts, cobblestones, roof shingles, water ripples, field furrows).

The composition centres on a cobbled village green and fountain, with the inn, smithy, healer's cottage, and trade stall arranged around it and connected by legible roads. The hill lookout in the north-west, pine forest and Echo Stones clearing in the east, stream with a plank bridge in the west, and fenced fields in the south-west give the playfield natural boundaries and distinct terrain zones.

## Interaction affordances

- Two clearly marked entry points: **South Gate** (arched gate, banners, torches) and **West Pass** (stone posts, torchlight, palisade notch). Both join the cobbled road network.
- Wide cobbled roads connect the entrances to the green and branch to every key building; the west road crosses the stream on a visible wooden bridge. Thin dashed trails lead north to cottages and east to the quest stones.
- The **Village Green** is the gathering point: circular cobbled ring, fountain, benches and lantern posts make it readable as a safe hub.
- Key places carry small parchment labels: The Copper Kettle (inn, hanging sign and patio), Ironvein Smithy (forge glow, chimney smoke, anvil), Moss-well Healer (herb beds, green roof), Trade Stall (striped awning, wares), and Echo Stones (glowing runes and flags, explicitly marked as the quest).
- A compact parchment legend in the lower right maps icon to place and marks the gates and bridge. Labels stay small so the map, not typography, dominates.

## Verification performed

- XML parsed successfully with Python `ElementTree`: root is SVG with `viewBox="0 0 1200 800"`; 106 paths, 69 circles, 19 ellipses, 68 rects, 44 `<use>` instances, 17 text labels, 3 reusable symbols, 2 blur filters.
- Opened the actual `village.svg` as a file URL in a real browser: it rendered at 1200 x 800 with no parser error, no `<image>`, `<script>`, `<foreignObject>`, `<style>` or `<iframe>` elements, and no non-local `href` or `url()` references. The only HTTP string in the file is the mandatory SVG namespace URI; no network fetch occurs.
- Serialized the rendered document, decoded it as an image and painted it to a 1200 x 800 canvas: 960,000 opaque pixels, 59,121 distinct colours, with region samples confirming water in the stream and fountain, dark greens in the forest, the parchment legend, roof copper, and tilled fields.
- Measured all 17 text bounding boxes in the browser: none overlap each other, and all key labels sit inside the canvas. The legend frame was enlarged after this check; the final re-render confirmed all 8 legend rows sit inside the frame.
- Re-ran the XML and render checks after the last geometry adjustment.

Limitation: the screenshot visual-inspection tool was unavailable in this session (image model returned a 403 subscription error), so composition was checked through browser DOM measurements and raster/color sampling rather than human-style image review. No external renderer (Inkscape/rsvg) was installed; rendering was verified in the browser's SVG engine.

## Dependencies

No embedded or external images, fonts, scripts, stylesheets, or network calls. Text uses common system serif families with a generic `serif` fallback. All artwork is native SVG geometry and patterns.
