# Brinewick Harbour at Dusk

## Visual intent

A small west-facing cove, built from the working quay up through a fish market and into a terraced residential slope. The north road enters at the top edge and descends through the square to the quay; the inn, smithy, chapel, and landing paths open onto that route. The low sunset sits off the left edge: warm light reaches the western water and stone, while blue dusk fills the far hills and eastern slope. Long shadows fall down and to the right. Atmospheric ridges recede behind the town.

Stone is shown with block courses and worn paving; roofs use a shingle pattern; quay timbers, awnings, cargo, water grain, shoreline grasses, and hillside terrace walls use distinct marks so the town reads as one built place.

## Palette

Core palette (supporting shadows and material tints are small explicit variations of these anchors):

- Dusk ink and far sky: `#202B43`, `#526174`
- Land and slope: `#77837D`, `#68796F`, `#4D625F`
- Harbour water: `#587980`, `#345F6B`, `#203D52`
- Stone and path: `#D0B994`, `#E0C79F`, `#B79D7B`
- Timber and roof: `#8E694F`, `#B96F5C`, `#744C50`
- Lantern light and lettering: `#E6B06B`, `#F1D8AA`
- Sign shadow / label field: `#3B4853`, `#243347`

## Animations

All use SVG-native SMIL, `repeatCount="indefinite"`, and matching first/last values. The two water bands intentionally share a period; the other periods differ.

1. Water glints — two dash-offset loops, each **11 s** (`0;−28;0` and `0;18;0`); slow opposing shifts make the harbour surface move without disturbing the shore labels.
2. Moored cutter — **8.4 s**; rocks gently around the fixed bollard at `(431, 525)`. The mooring line and hull share the pivot, so the line stays attached at both ends.
3. Salt Lantern window — **5.8 s**; a modest opacity cycle (`.58;.95;.7;.58`) reads as a lived-in firelight, not a flashing signal.
4. Cape Lantern beam — **13 s**; a narrow wedge sweeps from −7° to +7° and back around `(228, 264)`, aimed out over the western water.

When `prefers-reduced-motion: reduce` is active, the `.motion` groups and animation elements are hidden. The static water texture, both boats, lighthouse and a faint stationary beam, and the inn's steady window light remain visible.

## Verification

- Parsed `harbour.svg` as XML. Checked that IDs are unique, all five animation elements repeat indefinitely and have identical first and last `values`, and there are no external `href`/`url()` references or script elements.
- Rendered the SVG offline in Edge at 1200×800 and at a 600×400 half-scale preview; visually checked the north-edge exit, connected route through the market to the quay, landmarks, and sign legibility.
- Compared the moving regions against the fixed labels: water glints stay below the coast; the beam sweeps left of all plaques; the cutter rocks in its own water berth with its line tied at the pivot; and the inn window cycle stays inside its window. No animated region crosses a label.
- Emulated `prefers-reduced-motion: reduce` in the browser and checked that the media query matches, all motion nodes are hidden, and the static boat group and beam remain displayed. In normal-motion emulation, the SVG timeline advanced by 1.2 seconds and the motion nodes remained displayed.
- The SVG uses only inline vector geometry, gradients, patterns, CSS, and native SVG animation; it contains no scripts, images, linked fonts, or network resources.
