# Three isolated starter-village SVG maps

These are the actual unmodified vector artifacts from three isolated Hermes sessions using the same `qwen3.8-flash` model, the same brief and separate profiles:

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Mosswick Hollow](starter-village-hermes.svg)](starter-village-hermes.svg) | [![Bramblewick](starter-village-superpowers.svg)](starter-village-superpowers.svg) | [![Embervale](starter-village-ctt.svg)](starter-village-ctt.svg) |
| [SVG](starter-village-hermes.svg) · [notes](starter-village-hermes-NOTES.md) | [SVG](starter-village-superpowers.svg) · [notes](starter-village-superpowers-NOTES.md) | [SVG](starter-village-ctt.svg) · [notes](starter-village-ctt-NOTES.md) |

## What is being compared

Each session received the same request to design a top-down 2D fantasy RPG starter village as a self-contained SVG. The maps include a gathering point, roads/paths, inn, smithy, healer/herbalist, merchant, quest landmark, exits and natural terrain. They are creative one-run outputs for visual inspection, not a statistically meaningful benchmark and not evidence that one workflow is generally better.

- [Hermes-only notes](starter-village-hermes-NOTES.md)
- [Superpowers notes](starter-village-superpowers-NOTES.md)
- [CTT notes](starter-village-ctt-NOTES.md)

All three SVGs were parsed as XML, opened from disk in Chromium at 1200 × 800, and checked for external images, scripts, network references and private paths. No game-engine collision map, player movement or real playthrough was tested. The visual inspection found ordinary concept-art issues: some labels/paths are crowded or clipped; inspect the maps directly rather than treating the result as a quality ranking. The shared prompt, run conditions, token/time observations, failure history and limitations are recorded in the [main-repository comparison page](https://github.com/kalice-vi/ctt/blob/main/docs/starter-village-comparison.md).

SHA-256 of the SVG artifacts:

- Hermes only: `e98fde335a58e32d11a4bcc625786e928a391beb6ec41992799f356dcb47372a`
- Superpowers: `ec8c9b35214df224f3d7a8a81094dd3cd997ad9d1dd946d49717682795dc8508`
- CTT: `2748317834e9a45c143cbfae3db00f005c440883181cd86df4b81880530d51b0`
