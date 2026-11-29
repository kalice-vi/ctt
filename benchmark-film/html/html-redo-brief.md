# The Tea Ride — film improvement benchmark (diagnostic segment)

You are editing a clean copy of `ChetasLua/the-tea-ride` at commit `84912273179ebe54d8a4746a3e83845cfaf4e4d8`. This is an existing 81.6-second Three.js/WebGL browser film, not an SVG illustration challenge. The same brief and source revision are given to three isolated agents. Work only inside this checkout.

Improve the film's **43.8–60.0 second sequence** (16.2 seconds): the ride moves from the street/run-up, launches off the pier into dusk, then starts its lantern-lit flight. Make this section more visually coherent and cinematic through actual changes to the film's source code (storytelling, motion, camera, lighting, timing or other artistically justified details). Preserve a recognizable pelican and rider, the existing score/audio relationship and the narrative arc; avoid a superficial static overlay. Judge the result against the current film and explain what you changed.

Deliver:
- Modified source under `src/` and a fresh `index.html` built using `python tools/build.py` (copy the generated `dist/pelican-market-3d.html` to `index.html`). Keep the film length 81.6 seconds and retain the other shots and existing interactive player controls.
- `NOTES.md`: concrete intent, changed source paths, exact build/browser checks, limitations, and any failure. Be candid if a check cannot run on Windows.

Constraints: no external network assets, no raster imports, no hardcoded pre-rendered segment standing in for the live film, no editing the source brief, no changes outside this checkout. You may use the bundled stills as visual references, not as new frames in the live film. The deliverable is the live offline `index.html`, not a video file. The score drives both picture and synth in browser; every mesh, texture and note is code. Do not render or encode an MP4. Verify the actual built HTML in a real browser, including live image, audio, controls, and unchanged full 81.6-second timeline; do not claim checks you did not perform.

The work is judged for: correct code/build, live playback, visible changes over time in the target segment, audio and controls preserved, coherence with the rest of the film, honest evidence, and time/cost. Focus on a complete, testable improvement rather than a plan without a working artifact.
