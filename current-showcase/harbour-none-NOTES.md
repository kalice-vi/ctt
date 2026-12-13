# Kestrel Quay — production notes

## Visual intent

A compact, navigable harbour settlement at blue hour. The road arrives from the north ridge, bends through Lantern Market, and reaches the working quay; short spurs approach the inn, smithy, and chapel. Terraced homes climb the slope behind it. Cool dusk sky and distant headlands recede into a warm western afterglow at the left; the lighthouse and window light add small local amber points. Hand-drawn contour marks, block joints, cobbles, timber framing, roof seams, water lines, and scrub keep stone, wood, water, and hillside distinct without breaking the shared palette.

## Palette

Principal swatches (hex):

- Night sky: `#17243A`
- Distant ridge: `#293747`
- West-horizon afterglow: `#C2775D`
- Setting sun: `#F1B77D`
- Hillside: `#4B554B`
- Harbor surface: `#31535B`
- Deep water: `#172D3E`
- Quay stone: `#B89D78`
- Market paving: `#B6A083`
- Terracotta roof: `#A65F4C`
- Beacon/window amber: `#FFD681`
- Label ivory: `#F3DFB7`
- Label/outline ink: `#172638`

## Animation inventory

All motion uses inline SVG SMIL, repeats indefinitely, and has matching first and last key values.

1. **Harbor ripples — 7 s.** Four small waterline groups gently translate by at most 7 viewBox units while their opacity rises and falls. A still ripple arrangement replaces them for reduced motion.
2. **Moored fishing boat — 5.8 s.** The boat rocks by ±2° about its bow tie-off point. The shore line ends at that fixed pivot, so the rope remains attached throughout the rock. A static boat replaces it for reduced motion.
3. **Lighthouse beacon — 13 s.** Two aligned, translucent beam shapes sweep from −12° to +12° and back across open water. A steady, subdued beam replaces them for reduced motion.
4. **Market flag — 8.4 s.** The small stall flag changes shape to flutter in place. Its pole stays fixed; a still flag replaces it for reduced motion.

The periods are deliberately staggered (5.8, 7, 8.4, and 13 seconds). The `prefers-reduced-motion: reduce` CSS rule hides the moving layers and reveals static equivalents, retaining the map's readable landmarks and water texture.

## Verification performed

- Parsed `harbour.svg` as XML and checked the `0 0 1200 800` viewBox, SMIL inventory, loop endpoint values, local references, and absence of scripts or image elements.
- Opened the SVG directly from `file://` in Chromium. The browser rendered the standalone file; sampled motion-layer bounds changed between 0 and 1.5 seconds for the water, boat, beam, and flag.
- Emulated both `prefers-reduced-motion: no-preference` and `reduce` in Chromium: the former shows moving layers, while the latter hides them and shows the static alternatives.
- Checked label clearance against rendered SVG text bounds across 261 samples at 0.05-second intervals spanning the 13-second beacon cycle. The beam was tested as its actual transformed triangle; the flag, individual ripple paths, and boat were tested by their rendered bounds. No sampled motion intersects any of the nine labels.
- Confirmed every SMIL animation repeats indefinitely and its first and final `values` entries are identical. The browser checks were DOM/render checks rather than a pixel-diff review.
