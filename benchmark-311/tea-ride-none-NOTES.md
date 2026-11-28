# The Tea Ride — key-art notes

## Intent
One original, self-contained vector frame inspired by the idea of the project, not copied from it: a giant pelican skimming a lake at dusk with a young rider calmly drinking tea. Warm woodblock-inspired palette (indigo and plum into rose and gold; cream bird, vermilion bill and pouch, orange lanterns), flat carved shapes, hatch/ripple/paper-grain patterns, and an ink keyline with corner ticks. Pure geometry: no text, no UI chrome.

## Composition and navigation of the eye
1. The pale sun and its soft concentric rings in the upper left are the brightest area; horizontal cloud bands and the rings carry the eye rightward.
2. The dark carved wingtip crosses the sun and funnels into the cream near wing, then to the rider at centre. The russet cap, blue coat, white cup and three steam curls form the focal cluster.
3. The steam leads up toward the lantern string; the sagging cord and repeated lanterns pull the eye across the upper right.
4. The pelican's long bill points toward the lantern-lit pier stall; the pier's posts drop the eye down to the water.
5. Broken gold reflection bars and ripple marks return the eye to the centre, while dark reeds in both lower corners close the frame.

Foreground: reeds, ripples and near water. Middle ground: pelican, rider and pier. Background: sun, cloud bands, distant hills, rooftops and sky. Lighting is consistent: the sun is behind and left of the subject, so warm rim light falls on the wing, neck and bill while the belly, pouch and water stay in cooler shadow.

## Checks actually performed
- Parsed `tea-ride.svg` with Python `xml.etree.ElementTree`: OK. Root is `svg`, `viewBox="0 0 1200 800"`, `width="1200"`, `height="800"`.
- Enumerated the drawing: 122 paths, 30 rects, 13 circles, 6 ellipses, 25 groups and 6 `<use>` instances; all gradients, patterns and clip paths are declared locally in `<defs>`.
- Resolved every `url(#id)` and `href="#id"` reference against the 16 declared IDs: 0 unresolved references.
- Scanned for prohibited content: no `<script>`, `foreignObject`, `<image>`, `<text>`, `<style>`, `iframe`, `data:` URI, event-handler attributes or `xlink:href`; no external URLs. The only `http://` string is the required SVG namespace URI `http://www.w3.org/2000/svg`.
- Opened the file in Chromium from disk via `file:///...` with the viewport set to 1200x800. The page and SVG both reported a 1200x800 layout; a screenshot was captured and visually inspected.
- Captured and inspected a 400x267 (33% zoom) render: the pelican's bill and pouch, the rider, and the cup with steam remained identifiable.
- Visual review drove three rounds of edits: solid concentric halo rings replaced dashed ones (they read as a diagram), a shoulder cap and fringed saddle clarified the wing/body and seat junctions, tail feathers received warm rim light against the dark hills, and the wingtip feathers were unified into one carved dark mass with incised lines. The final version was re-parsed, re-rendered and re-inspected after those edits.

## Limitations, honestly
- The 33% check was made just before the final wingtip shading edit; that edit changed fill and carved lines only, not silhouettes.
- Even at small size the seat is slightly ambiguous: the near wing passes beneath the rider, so the saddle can read as perched on the wing. The ride, cup and steam still read clearly.
- The far wing is smoother and less carved than the near wing — a mild, deliberate stylistic asymmetry that a stricter reviewer might call inconsistent.
- Verification was limited to the Chromium instance in this environment at 1200x800 and 400x267; no other browsers or devices were tested.
- No glyphs or labels are used, so the scene must carry the story without text.
