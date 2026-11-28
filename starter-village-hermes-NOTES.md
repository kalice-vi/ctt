# Mosswick Hollow — notes

Visual intent
- A self-contained, original 1200x800 top-down RPG playfield in a warm storybook style: cobblestone square and fountain as the hub, ochre paths radiating to named destinations, a blue stream crossed by a plank bridge, a terraced hillside, and dense forest framing the map.
- Landmarks: Hearth & Hare inn (terracotta roof, string lights, courtyard tables), smithy (slate roof, lit forge, anvil, chimney smoke), herbalist (moss roof, planted beds, drying herbs), striped market stall, and the First Dawn Stone — a rune-lit monolith in a standing-stone ring on the hill. Cottages, paddock, laundry, cart, woodpile and trough add everyday life.
- Depth and lighting come from soft shadows, overlapping canopy layers, warm window/forge/lantern glows, a cool glow around the quest runes, a morning sun wash and a light edge vignette. Roof shingles, cobbles, grass tufts and water ripples are SVG patterns.

Interaction affordances
- Four signposted exits: SOUTH ROAD through a stone gate, NORTH TRAIL, HILL PATH to the quest stone, MILL PATH over the footbridge.
- Every key building has a door facing a path; branch paths physically connect to the square and its fountain. Short leader paths reach the herbalist door and eastern cottage.
- Small parchment nameplates mark the six key places, a compact map-key panel sits bottom-right, and the legend explains that cobbles lead to the square. Labels sit on roofs or open ground so facades, forge and roads stay visible.

Verification
- Parsed as XML (ElementTree): well-formed, root viewBox `0 0 1200 800`, 1035 elements, 348 vector `<use>` instances.
- Static scan: no scripts, images, data URIs, stylesheets, network URLs or external font imports; the only URL is the SVG namespace. All `url(#...)` and `href="#..."` references resolve to IDs defined in the file.
- Rendered offline in Chromium from a local HTML wrapper: the SVG image loaded with natural dimensions 1200x800 and a screenshot was captured. Browser text-box checks found no label clipped by the viewport; the only text-box intersections were the one-letter icon badges inside their own labels.
- Visual QA pass on an earlier render found the west trail hidden under the herbalist house and labels covering doors/forge/road; the herbalist was moved north, its drying rack and sign repositioned, a door spur added, labels moved onto roofs/open ground, type enlarged, the vignette lightened, edge trees inset, and props added in the eastern gap. The final file was re-rendered after these fixes.
