# Visual guide and 100-task illustration

The README visuals explain CTT to people who do not need to read the engine's
internal contracts first. The hero and five-step board were built with Kanvas
Studio 0.5.0 and exported as PNG/SVG. The original two-artboard Kanvas file is
editable; text and shapes remain native elements, not one flattened screenshot.

## Watch or edit

Public visual files are kept on a separate `visuals` branch so the runtime
plugin distribution remains source-only. The README pins every image to the
same immutable visual commit, rather than silently changing with that branch.

- [Download the offline interactive animation](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/index.html)
- [Download the editable Kanvas artwork](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-readme.kanvas.json)
- [Hero SVG](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-hero.svg)
- [Flow SVG](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-flow.svg)
- [Animation source and deterministic tests](https://github.com/kalice-vi/ctt/tree/3894f21cdea51c15591519eb79739d2042ab9f57)

Save `index.html` locally and open it in a browser. It contains its own model
and rendering code, makes no model calls and needs no server, CDN, login or key.
Play/Pause, Replay, 1×/2×/4× speed and timeline scrubbing work locally. Space
plays/pauses and R replays when focus is not in a control. Reduced-motion
preferences start the animation paused. The accessible text counters remain
available when the canvas is small.

## What the motion demonstrates

**Illustrative simulation — not a benchmark.**

- Exactly 100 synthetic task IDs, `001` through `100`, arrive one after another.
- The story goes through request, path choice, step work, result checks and review.
- Fourteen tasks illustrate a failed check followed by fix and recheck.
- Every tenth task remains waiting for review: the final state is 90 checked
  done and 10 waiting, with all 100 accounted for. Waiting is not silently
  treated as approved or complete.
- Every displayed time is part of the illustrative timeline. The 28-second
  playback is not actual elapsed task execution time.
- Overlapping dots keep the story legible; they are not a statement about the
  runtime's concurrency or throughput.

Timings and outcomes were chosen for explanation. This animation does not
execute 100 real CTT tasks, call an LLM, measure success rate, cost or token
savings, or demonstrate automatic learned-workflow selection. It contains no
private task data or captured runtime receipts.

## Editing and reproducing

Open `ctt-readme.kanvas.json` in Kanvas Studio to edit the two boards. SVG/PNG
exports are provided beside it. No Kanvas installation is needed to play the
HTML animation or GIF.

The visual branch includes `model.js`, `model.test.cjs` and `template.html`.
The model is the single source of truth for all 100 task IDs and their stages.
Run its dependency-free checks with:

```bash
node --test model.test.cjs
```

`index.html` embeds `model.js` at the `/*__MODEL__*/` marker in the template.
Its `CTTDemo.renderAt(seconds)` capture interface seeks to a deterministic
state and pauses. This is a rendering interface, not a runtime completion
certificate. The animated GIF was encoded from actual browser canvas frames.

## Design and safety

The visuals use a local system font and native editable shapes. Kanvas render
QA and visual inspection checked the exported PNGs; separate browser checks
verified the animation's controls, counters and task conservation. Those
checks validate this illustration, not general CTT agent quality.

Runtime source, release `v3.0.0` and the source SHA pinned in the catalog PR
are not changed by adding these documentation assets. Catalog inclusion still
requires upstream maintainer approval and merge.
