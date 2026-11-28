# Three isolated starter-village SVG maps

These are the actual unmodified vector artifacts from three fresh isolated Hermes sessions using the same `qwen3.8-flash` model, identical brief and separate profiles. The CTT arm used plugin 3.1.0 / bundled skill 5.1.0, commit `cb8151e0ae1ba6588b39a9adf76d01762dc5420d`. This one-run illustration cannot establish a general quality ranking:

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Bramblevale](starter-village-hermes.svg)](starter-village-hermes.svg) | [![Bramblewatch](starter-village-superpowers.svg)](starter-village-superpowers.svg) | [![Mossgate](starter-village-ctt.svg)](starter-village-ctt.svg) |
| [SVG](starter-village-hermes.svg) · [notes](starter-village-hermes-NOTES.md) | [SVG](starter-village-superpowers.svg) · [notes](starter-village-superpowers-NOTES.md) | [SVG](starter-village-ctt.svg) · [notes](starter-village-ctt-NOTES.md) |

## What is being compared

Each session received the same request to design a top-down 2D fantasy RPG starter village as a self-contained SVG. The maps include a gathering point, roads/paths, inn, smithy, healer/herbalist, merchant, quest landmark, exits and natural terrain. They are creative one-run outputs for visual inspection, not a statistically meaningful benchmark and not evidence that one workflow is generally better.

- [Hermes-only notes](starter-village-hermes-NOTES.md)
- [Superpowers notes](starter-village-superpowers-NOTES.md)
- [CTT notes](starter-village-ctt-NOTES.md)

All three SVGs were parsed as XML, opened from disk in Chromium at 1200 × 800, and checked for external images, scripts, network references and private paths. Gemini vision worked in all three profiles after explicitly pinning each profile's auxiliary vision provider/model; no 403 occurred in these fresh runs. Independent render review found navigable concepts with minor path/label crowding, not a proven playable level. The CTT image session **failed its Gate** twice (no host decision route in the one-shot process), yet the runtime accepted a `done` close with zero successful decisions and no tier. That is a workflow QA failure, not a successful CTT execution; the subsequent source fix prevents an un-gated task from closing `done`. No game-engine collision map, player movement or real playthrough was tested. The shared prompt, run conditions, token/time observations, failure history and limitations are recorded in the [main-repository comparison page](https://github.com/kalice-vi/ctt/blob/main/docs/starter-village-comparison.md).

SHA-256 of the SVG artifacts:

- Hermes only: `763975406610f0f50b5323988697c42edbed1ae937f773019fd4cd9ab938d31f`
- Superpowers: `646be5acb5d081f1b034732938645620cb47c30d2f3de57ad0623f24d9a3762c`
- CTT: `2be7a0983bb9e980d3777f460809c141b6b7019560f611353383af8f3b8799d6`
