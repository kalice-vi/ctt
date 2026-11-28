# Bramblevale — map notes

Visual intent
- A welcoming, explorable low-level starter village rather than a logo: a circular cobbled green is the hub, with warmly lit roofs, a rune-lit standing stone, and a river/forest/hillside framing the play space.
- Coherent "lantern-lit autumn" direction: warm gold glows at the gate, forge, market, inn and quest marker contrast with the cool teal stream and layered green canopy. Depth comes from soft cast shadows, stacked canopy lobes, tiled roofs, cobble/dirt/grass textures and a subtle vignette.
- World-building details: the Hearth & Hare inn with courtyard seating and smoking chimney, a smithy with anvil and forge sparks, a fenced herb garden, a striped market stall, the Bramblevale gate arch, signposts, benches, well, fire pit, notice board and a compass rose.

Interaction affordances
- Three clearly distinguished routes: the cobbled South Gate road, the "Old Road" west trail, and the Eastgate stone bridge over the stream; a fourth footpath leads north to the Whispering Stone quest landmark with a `!` marker.
- Paths are drawn wide and kept free of trees; building doors and windows face the routes they serve. Every key place has a small pill label with an icon matching the parchment legend, so points of interest can be located without searching the artwork.
- The map is a static illustration: labels and legend are visual wayfinding only, with no scripts, clickable regions or animation.

Verification
- `village.svg` parses cleanly with Python's `xml.etree.ElementTree` (2,166 elements); viewBox is `0 0 1200 800`.
- No `<script>`, `<image>`, `<foreignObject>`, external `href`/`src`, or network references; only vector shapes, patterns, gradients, filters and generic system fonts.
- Opened offline in a browser at native 1200×800 and again scaled to 600×400: 0 parser errors, all ten named layer groups present, 34 text labels, and the whole composition renders at both sizes.
- Visually inspected at full size and in crops: all required features (entrances/exits, green, inn, smithy, herbalist, market stall, quest landmark, natural terrain) are visible, and labels and legend remain legible.

Open `village.svg` directly in any modern browser or vector editor.
