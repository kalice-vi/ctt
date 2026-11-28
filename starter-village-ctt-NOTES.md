# Mossgate — village.svg notes

## Visual intent
Mossgate is designed as a welcoming low-fantasy starter hub: a lived-in crossroads village whose
heart is the **Everlight Oak**, an ancient tree with a lit hollow on a circular cobbled green.
The art direction is warm parchment-and-meadow: soft greens, ochre roads, terracotta/thatched
roofs, and golden window/lantern glow set against cool blue water and a mossy northern hillside.
Depth comes from stacked shadows, a textured grass and cobble pattern layer, roof shingle/thatch
patterns, canopy highlights, drifting chimney smoke, fireflies around the oak, and a gentle edge
vignette. Every landmark has a distinct silhouette and colour cue so it reads at a glance while
still looking like a place to explore rather than an infographic.

## Navigation and interaction affordances
- **Entrances/exits:** arched South Gate with a readable MOSSGATE sign (main entry point), a west
  forest trail, and an east road leaving the map — each has a directional arrow.
- **Paths:** a cobbled ring at the green with four clear spokes; spur paths reach the inn, forge,
  healer, market and quest stone. Two planked bridges carry roads over the Silverthread Stream, so
  every destination is reachable on foot without crossing water.
- **Points of interest:** The Hearth & Hare (inn, lit windows, patio, smoking chimney), The Forge
  (glowing hearth, anvil, firewood), Mugwort & Moss (healer cottage with three herb beds), Market
  Stall (striped awning, goods), and the Whispering Stone (glowing rune, stone ring, `!` marker).
- **Orientation:** compact integrated parchment legend (bottom-right), compass rose (top-left),
  title cartouche, and short serif labels placed off the paths. Labels use a light halo stroke so
  they stay legible over mixed terrain without dominating the map.

## Self-containment
Single `village.svg`, `viewBox="0 0 1200 800"` (landscape). All artwork is native SVG shapes,
gradients, patterns and one blur filter. No external images, web fonts, scripts, network URLs or
`xlink:href` to outside files; internal `#defs` references only. Font names are generic system
serif fallbacks, not embedded or remote assets.

## What was verified
- Parsed the final file with Python's XML parser: well-formed SVG root, `viewBox 0 0 1200 800`,
  1309 vector elements; structural scan found zero external references, zero URLs, no `<image>`,
  `<script>` or `foreignObject`, and all ten required place labels present.
- Opened the actual `village.svg` in a real browser at its native 1200x800 viewport and inspected
  full-frame screenshots plus zoomed crops. Confirmed all required landmarks, the stream with two
  correctly placed bridges, the gate/exit arrows, legend, compass and title are visible.
- Iterated on observed defects only: added an east-road bridge at the computed road/stream crossing
  (~792,432), moved the green labels onto clear grass, pulled the clipped edge label inside the
  canvas, and matched the legend's inn swatch to the building. Re-rendered and re-inspected after
  each change; the final frame passes visual review with no clipped or colliding labels.

Note: the host's CTT decision-API route was unavailable in this session (no inference credential),
so no model decision receipts were produced for its gate/verify/close phases. This does not affect
the SVG itself; the verification above is direct tool observation of the delivered artifact.
