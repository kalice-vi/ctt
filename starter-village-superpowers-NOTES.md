# Bramblewatch — notes

## Visual intent

Bramblewatch is a small frontier settlement on the edge of the Whisperwood, built as a
1200x800 top-down playfield. A cobblestone village green is the hub: a lit basin at its
centre, benches on the cardinal edges, and radiating dirt roads to every point of interest.
The services are arranged so a new player can read the loop at a glance — inn (west),
smithy (east), herbalist and herb beds (southwest), market carts (southeast) — with the
quest-bearing First Beacon on a rocky rise to the north. The Whispering Brook curves down
the west side and across the south, crossed by a planked bridge at the main entrance;
the east trail leaves through a timber gate. Terraced hills, rock outcrops, mixed pine and
broadleaf canopy, reeds, stones and grass tufts form the natural boundary.

Art direction: warm parchment ground, sage greens, terracotta and slate roofs, teal water
and gold wayfinding accents. Layered shadows, soft sunlight from the northwest, a gentle
vignette, stippled terrain grain and cobble/pattern textures give depth without raster
assets. Offscreen details stay vector-only: gradients, patterns, filters and reusable
`<use>` symbols (trees, shrubs, lanterns, grass tufts).

## Interaction affordances

- Two clearly marked thresholds: "WELCOME" south gate with bridge, and "EAST TRAIL →" gate.
- "SOUTH ROAD →" and "EAST TRAIL" signage, plus a compass rose, orient the player.
- Roads physically connect the gates, the green and each service; the cottage off the east
  road has a short spur so no building floats unconnected.
- The First Beacon uses a dashed gold quest ring, a cyan glowing crystal and a red pennant.
- Lit lanterns and warm windows mark social/safe spots; the glowing basin marks the hub.
- A compact parchment legend in the top-right names the key icon types; building labels
  are short and placed beside their features rather than across the playfield.

## Verification performed

- XML parsed successfully with Python's `xml.etree.ElementTree`: root `viewBox="0 0 1200 800"`,
  504 elements, 49 `<use>` references, all resolving to local IDs; no `<image>`, `<script>`,
  `<foreignObject>` or `<style>` elements; no `@font-face`, data URIs, external `url()` refs
  or network URLs beyond the SVG namespace.
- Rendered offline in Chromium from a local `file://` URL at native 1200x800; the browser
  reported the correct title and page size, and a screenshot was captured and inspected
  both whole and in zoomed crops.
- Inspection found and fixed three issues: a bottom label sitting too close to the frame,
  the quest ring crowding the green, and a cottage with no connecting path. The final
  render was re-inspected: all required places, both exits, the legend and the connecting
  roads are visible, with no clipped text, unresolved references or broken shapes.

The SVG is illustration/map art: it contains no scripts or interaction code, so it is
ready to be used as a game map background or imported into a tile/level workflow.
