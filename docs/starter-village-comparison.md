# Three isolated starter-village SVG designs

These are fresh matched reruns of the same fantasy RPG brief in three separately configured Hermes profiles with the same `qwen3.8-flash` main model. The brief SHA-256 was `e686891e3dc2441e57e7a6927564f458a5b7c7af8d0d1ad3a5d3c07b68bf53ed`; each arm used a separate work directory and the same 100-turn / 900-second ceiling. The CTT arm used committed source `cb8151e0ae1ba6588b39a9adf76d01762dc5420d` (plugin 3.1.0 / bundled skill 5.1.0).

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Bramblevale — Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-hermes.svg)](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-hermes.svg) | [![Bramblewatch — Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-superpowers.svg)](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-superpowers.svg) | [![Mossgate — CTT](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-ctt.svg)](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-ctt.svg) |
| [Original SVG](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-hermes.svg) · [agent notes](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-hermes-NOTES.md) | [Original SVG](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-superpowers.svg) · [agent notes](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-superpowers-NOTES.md) | [Original SVG](https://raw.githubusercontent.com/kalice-vi/ctt/64aab67e78bb67e044a49f002708367f81c11477/starter-village-ctt.svg) · [agent notes](https://github.com/kalice-vi/ctt/blob/64aab67e78bb67e044a49f002708367f81c11477/starter-village-ctt-NOTES.md) |

## The brief and conditions

> Create an original, game-usable top-down map illustration of a welcoming starter village for a 2D fantasy RPG. Deliver a single self-contained `village.svg` (suggested viewBox `0 0 1200 800`). It should read as an explorable playfield, with distinguishable entrances/exits, a central gathering point, inn, smithy, healer/herbalist, merchant stall, starter-quest landmark, natural boundary/terrain, navigable paths and accessible entrances. Use coherent art direction, depth, lighting, textures, decorative details and a small integrated legend or labels. Genuine offline-rendering vector geometry; no external images/fonts/scripts/network dependencies. Include `NOTES.md` describing visual intent, affordances and checks.

- Hermes only: 475.87 seconds, 70 session messages, 36 tool calls, 49,135 input tokens and 32,162 output tokens; SVG size 173,931 bytes, 2,166 XML elements. The map is titled `Bramblevale`.
- Superpowers: 554.40 seconds, 74 session messages, 42 tool calls, 66,403 input tokens and 34,209 output tokens; SVG size 34,843 bytes, 504 XML elements. The map is titled `Bramblewatch`.
- CTT: 536.06 seconds, 85 session messages, 45 tool calls, 103,472 input tokens and 32,616 output tokens; SVG size 103,350 bytes, 1,309 XML elements. The map is titled `Mossgate`.

## Independent checks, failures and limits

All three SVGs parsed as XML with `viewBox="0 0 1200 800"`, contained no scripts, raster images, external hrefs or private-path references, and were opened in Chromium at native 1200 × 800. The final screenshots were inspected with vision. Vision routing was explicitly pinned to Gemini in all three benchmark profiles; the fresh image checks succeeded, with no earlier 403 failure.

Observed render-level findings:

- **Bramblevale:** required landmarks and exits are present; vision noted an ambiguous northwest quest path, an awkward inn-path connection and healer-garden clipping.
- **Bramblewatch:** required landmarks and exits are present; vision noted inn/healer label crowding, a title box close to the border and road termination under the entrance bridge.
- **Mossgate:** required landmarks and exits are present; vision noted stream/bridge layering, a forest-trail label near the inn roof, market text over water and awkward quest-platform grounding.

The CTT session's SVG verification itself was useful, but its workflow execution exposed a serious issue: its Gate decision failed twice with `No host inference route is available in this process`, yet the event-driven runtime accepted `done` with zero successful decision calls and no routed tier. That is a workflow QA failure, not evidence of successful CTT orchestration. The later 3.1.1 source change adds a regression guard so an event-driven task without Gate/Verify/Close decision coverage cannot close `done`; that fix was not installed during the image run.

No blind human preference study, collision map, tile-grid integration, player movement or game-engine playthrough was performed. These are concept-art map artifacts, not verified playable levels or evidence that one workflow is generally better.

The source-only plugin remains on `main`; the six fresh SVG/notes artifacts and this gallery are on the `visuals` branch at commit `64aab67e78bb67e044a49f002708367f81c11477`.

SHA-256 of the published SVG artifacts:

- Hermes only: `763975406610f0f50b5323988697c42edbed1ae937f773019fd4cd9ab938d31f`
- Superpowers: `646be5acb5d081f1b034732938645620cb47c30d2f3de57ad0623f24d9a3762c`
- CTT: `2be7a0983bb9e980d3777f460809c141b6b7019560f611353383af8f3b8799d6`
