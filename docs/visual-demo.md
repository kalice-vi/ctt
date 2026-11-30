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
- [Detailed offline decision-tree animation](https://raw.githubusercontent.com/kalice-vi/ctt/0721b14d81f42698a28ad8363046b6438ac08145/ctt-decision-tree.html)
- [45-second decision-tree GIF](https://raw.githubusercontent.com/kalice-vi/ctt/0721b14d81f42698a28ad8363046b6438ac08145/ctt-decision-tree.gif)
- [Decision-tree model, geometry and tests](https://github.com/kalice-vi/ctt/tree/0721b14d81f42698a28ad8363046b6438ac08145)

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

## Detailed decision-tree animation

The new `ctt-decision-tree.html` is an offline, self-contained branching view,
in the same navy/gold/mint visual style as the first animation. It displays the
real CTT source catalog of ten families and their available workflow names for
orientation. The **synthetic routing choices are not real agent traces**: real
CTT loads a current eligible menu, not the complete visible tree all at once.

Exactly 100 unique task IDs arrive sequentially. A native Decision-style Gate
sends them to NEW, CONTINUE, or an uncertain evidence wait. A code-owned router
sends known tasks to Lite, Standard or Controlled; Lite takes a deterministic
workflow shortcut and does not claim a separate workflow-model call. Other
branches illustrate workflow choice, progressive page loading, optional
material decisions, actual-artifact checks, bounded fix → recheck, Verify and
Close decisions for Standard/Controlled, and main-owned improvement review.
The optional improvement path requires candidate checks and substantive
independent review before local activation; no automatic semantic reuse is
claimed. Five uncertain and five permission-wait tasks remain waiting. Final
illustrative state is 90 checked done + 10 waiting, never 100 successes.

Follow the moving gold task dots, choose an ID from the 100-cell ledger, click
a node or drag to pan. Overview, Auto-follow, zoom, speed, Replay and timeline
scrubbing are provided. The event log and visit counters are computed from the
same synthetic timeline, **not** measured model calls, cost or concurrency.

The accompanying GIF is 45 seconds, 360 browser canvas frames at 8 fps with
an end hold. It is an orientation clip; open the HTML and zoom to read the
individual workflow choices. The map compacts each family into one selection
slot and routes all slots through a common join. Each displayed connector
stays muted; the gold dot remains bright in motion. A node glows only while
the dot touches it, then goes dark as the dot departs. Brief contact intervals
also show arrival at waiting and completed destinations. Arrivals are spread
through the later half rather than leaving a long idle ending. The actual
design was visually checked at browser width and the real downloaded HTML was
exercised.

To validate the catalog paths, checkpoints and conservative waiting logic:

```bash
node --test tree-model.test.cjs tree-motion.test.cjs
```

Those checks deliberately fail if the model falsely changes uncertain-waiting
tasks to done. They certify this illustrative model only; they do not execute
100 CTT tasks or benchmark the plugin.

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

The current source declares version `3.2.6` (not a tagged release at the time
of editing); this historical animation is illustrative, not a live measurement.
Catalog inclusion still requires upstream maintainer approval and merge.
