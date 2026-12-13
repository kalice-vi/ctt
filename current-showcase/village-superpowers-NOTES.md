# Bellwether Hollow — visual and verification notes

Visual intent: a warm, twilight-leaning fen settlement gathered around the Starbell, a shard of sky-iron said to ring before storms. Moss-green clearings, copper roofs, old stone, lantern light and the blue Glassrun give the place a distinct palette and a lived-in, hand-painted map feel.

Play affordances: the broad, pale packed-earth road is the primary route from the west entrance, through the central green and shrine, across Moonbridge, and out on the north road. Narrow connected lanes lead to the inn, herb garden, smithy and market. The bridge, road edges, doorstep clearings, signpost and lanterns make crossings, entrances and the central gathering point easy to read. Building nameplates and the small walkable-way / dusk-lantern key locate important places without turning the map into a text panel.

Verified: `village.svg` is well-formed XML with a 0 0 1200 800 viewBox; it opened and rendered from the local file in a browser (764 × 429 viewport). The SVG contains 312 vector elements, with no `<image>` or `<script>` elements, no external URL references, and all 55 local `use` references resolve to defined IDs. Required landmark and route labels are present. The map uses inline vector geometry, gradients, patterns and system-font fallbacks; no network resources are needed.
