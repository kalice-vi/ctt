# CTT — visual companion

Editable artwork and a clearly labelled **illustrative simulation** for the
[CTT plugin](https://github.com/kalice-vi/ctt).

- `ctt-hero.png` / `.svg`: the user-facing introduction.
- `ctt-flow.png` / `.svg`: five clear steps, failed-check handling and reviewed lessons.
- `ctt-readme.kanvas.json`: both artboards, built and rendered with Kanvas Studio 0.5.0.
- `ctt-100-tasks.gif`: 30-second loop, 360 actual browser-rendered frames.
- `ctt-decision-tree.gif`: 45-second fast-forward through the detailed decision tree (360 real browser canvas frames).
- `ctt-decision-tree.html`: offline interactive decision map; trace one task, pan/zoom and inspect branches.
- `tree-model.js`, `tree-geometry.js`, `tree-model.test.cjs`, `tree-motion.test.cjs`, `tree-player.js`, `tree-template.html`: deterministic branching demo, shared route geometry and checks.
- `index.html`: offline interactive animation; download and open locally.
- `model.js`, `model.test.cjs`, `template.html`: deterministic timeline and editable animation source.
- `starter-village-comparison.md`: three isolated `qwen3.8-flash` starter-village SVG artifacts for direct visual comparison.
- `starter-village-hermes.svg`, `starter-village-superpowers.svg`, `starter-village-ctt.svg`: original self-contained vector maps; companion `*-NOTES.md` files record intent and checks.
- [`benchmark-311/`](benchmark-311/README.md): two simultaneous three-profile SVG comparisons (village and city); original six SVGs are published byte-for-byte, with both CTT workflow sessions explicitly partial.

## This is a story, not a measurement

The two `pelican-with*.svg` files are separate real one-run agent artifacts
for a [CTT versus no-CTT comparison](https://github.com/kalice-vi/ctt/blob/main/docs/pelican-comparison.md).
They are **not** part of the synthetic 100-task animation or a pelican-bench
leaderboard score. The baseline SVG was saved to a file but absent from the
visible final answer, so it does not pass the upstream first-SVG extraction
rule. Do not infer a winner from these two pictures.

Exactly 100 synthetic task IDs arrive one after another. Fourteen illustrate
fix → recheck; ten stay waiting for review. The final state is 90 checked done
and 10 waiting, all 100 accounted for. No real tasks, model calls, private data,
throughput measurement, cost savings or automatic learning claim are involved.

The GIF's 30-second loop consists of a 28-second illustrative timeline and a
2-second final hold. Overlapping dots are explanatory, not execution-concurrency
telemetry. The HTML has Play/Pause, Replay, 1×/2×/4× speed and a timeline scrubber,
and starts paused when the browser requests reduced motion.

`ctt-decision-tree.html` is a second, more detailed offline view. Select any
of the 100 task IDs to inspect its path, or click a node, pan/zoom, use Overview
and Auto-follow. It shows the actual catalog families and possible workflow
choices, but the moving decisions, timings and outcomes are invented. Lite
checks and closes deterministically; Standard/Controlled use Verify/Close
Decisions. The tier router is code-owned, not a model call. Uncertain intake
or missing approval stays waiting. Its 45-second GIF is an explanatory
fast-forward with 360 actual browser-rendered frames at 8 fps. Paths and dots
share the same connector geometry; lines remain muted. A node glows only
while a bright dot touches it, then fades as the dot leaves. The ten workflow
families use compact selection slots, then rejoin before progressive pages to
keep the overview readable.

Run its separate tests with `node --test tree-model.test.cjs tree-motion.test.cjs`. The full catalog
is shown for orientation; real progressive routing loads only the relevant
current menu, not every branch simultaneously.

## Verify or reproduce

No Node dependencies are needed for the timeline tests:

```bash
node --test model.test.cjs
```

The HTML embeds `model.js` at the `/*__MODEL__*/` marker in `template.html`.
`window.CTTDemo.renderAt(seconds)` seeks and pauses for deterministic capture.
The GIF uses canvas PNG frames at 12 fps, followed by FFmpeg palette generation
and GIF encoding. These checks verify the illustration, not agent performance.

Open the Kanvas JSON in Kanvas Studio to edit all text and shapes. The design
uses Arial and contains no external font or image dependencies.

This branch is separate from the plugin's source-only distribution. It does
not change CTT runtime source, release `v3.0.0`, or the catalog source pin.
MIT License; see `LICENSE`.
