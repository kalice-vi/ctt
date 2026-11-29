# The Tea Ride — live offline film revision

## Intent and changes

The 43.8–60.0 s passage should read as one departure, not a scenic detour followed by a launch. I retained the live procedural Three.js film, score, 81.6 s duration, story cues and original shot boundaries.

Changed film source: `src/88_film.js:33–44` (six camera definitions).

- 43.8–45.6: ease the catch reaction into a wider view instead of tightening the crop.
- 45.6–50.4: replace the high, world-anchored landscape crane with a pelican-relative pullback. At 48 s the original largely loses the leads in the town/lake panorama; the revision keeps the bird and rider prominent and reveals the lantern-bearing pier ahead.
- 50.4–52.2: lower parallel tracking shot with more lateral room for wings and feet; the unchanged drum roll and gait still supply the acceleration.
- 52.2–54.6: retreat the launch camera from the waterline and widen modestly. Keep the departure shore in view while tracking the airborne subject. Depth-of-field focus now includes the changing body height and actual camera position, rather than a horizontal-only distance.
- 54.6–57.6: replace the rear chase with a side/front three-quarter escort. The pouch and beak remain recognizable and the lake/lantern field opens beneath the wings.
- 57.6–60.0: a less cramped front three-quarter shot, reduced camera bank, and smoother motion. Existing dusk, moon handoff and koto-driven lantern responses remain untouched.

No meshes, score notes, audio synthesis, flight rail, player code, imported assets or static overlays were added. Outside-target camera definitions are identical to HEAD. Note: Air generates lantern placements using the camera clearance table, so changing these shots can change accepted procedural lantern positions elsewhere; this is an existing scene-generation coupling, not a claim of pixel-identical surrounding shots.

## Deliverables

- `src/88_film.js`: revised film camera source.
- `index.html`: freshly built, standalone offline player.
- `dist/pelican-market-3d.html`: identical generated build (ignored by existing git rules).
- `tools/verify-film.mjs`: Windows Chrome DevTools verification harness; screenshots only, no video or audio encoding.
- `tools/check-film.py`: source and artifact invariant checks.
- `qa/before/`: original built HTML screenshots and results.
- `qa/verified/`: final build screenshots and browser results; `qa/verified-console.json` is the saved console report. QA is ignored by existing git rules.

## Exact checks performed

All file writes stayed in this checkout. Temporary build files and Chrome's QA profile were directed inside `qa/`.

Build:

    mkdir -p qa/tmp
    export TMPDIR="$PWD/qa/tmp" TEMP="$PWD/qa/tmp" TMP="$PWD/qa/tmp"
    python tools/build.py
    cp dist/pelican-market-3d.html index.html

Result: `built dist\pelican-market-3d.html 1845 KB (26 modules)`. Build runs Node syntax checks on each source and the concatenated application; no module was skipped.

Browser baseline:

    node tools/verify-film.mjs before

Final browser verification:

    node tools/verify-film.mjs verified > qa/verified-console.json

Exit 0. Actual Chrome/157.0.8103.79 on Windows, 1280×720 landscape plus a 720×960 portrait launch check, loading `file:///.../index.html`, not a server or a substitute image. Requests were only the HTML and its generated blob Worker: no HTTP/HTTPS assets.

- Rendered 137 timeline samples at 0.6 s spacing, then explicitly rendered 81.6 s. All 13 asset modules built, updated and prepassed without recorded asset errors. Camera coordinates remained finite.
- Captured target images at 43.8, 45.6, 48, 50.4, 52.2, 52.8, 53.4, 54.6, 56.4, 57.6, 59.4 and 60 s, plus surrounding story frames. The portrait check replaces the 53.4 s screenshot with the portrait version.
- Inspected actual baseline and revised screenshots. Final reveal keeps the leads legible; final flight shows the pelican bill/pouch, rider and lantern lake. Portrait launch shows both leads and water, without losing the central subject.
- Played continuously from 43.8 through 60.124 s using the running browser/audio clock. Six successive live samples show changing subject and camera positions; audio stayed on throughout. This is not a full real-time 81.6 s watch-through: the whole timeline was checked by rendered samples, and the loop boundary separately by live playback.
- Web Audio context was running. Browser-created music and effects buffers are 44,100 Hz and 84.6 s (the unchanged 81.6 s film plus 3 s reverb tail). Target-section RMS: music 0.182669, effects 0.048646. A real analyser attached to the destination-bound output graph also measured nonzero live signal. No claim of human listening or speaker fidelity.
- Real input events checked pause (zero time drift), arrow seek, resume, mute/unmute, print toggle, ride toggle, score-strip display, koto and drum live events, mouse drag and wheel zoom. Honk and sip keys were exercised, but their individual visual response was not separately asserted.
- Live loop check crossed 81.6 s to 0.417 s with audio still on.
- Fullscreen was attempted twice and denied by headless Chrome (`TypeError: not granted`); `fullscreen: false`. These are the two console exceptions in the final results, not concealed passes. Fullscreen code was not changed. Desktop fullscreen still needs an ordinary interactive browser check.
- All 13 explicitly asserted browser checks in `results.json` passed; fullscreen is reported separately as unavailable.

Source/artifact checks:

    python tools/check-film.py
    git diff --check
    sha256sum index.html dist/pelican-market-3d.html

Exit 0. Exactly six target camera definitions changed; every other shot definition, score, path, synth and player source is preserved. The built HTML contains all 26 modules, no template tokens and no externally sourced script/image/audio/video tags. Index and dist are byte-identical.

SHA-256 of both HTML files:

    046ef58d9f388e513302a7f7e150e27dc64145a562015a619430416047486d69

## Limitations and failures

- Existing `tools/capd.mjs` hardcodes macOS Chrome and ANGLE/Metal. I did not claim that rig works on Windows; the added dependency-free Node/CDP harness uses installed Windows Chrome.
- An initial shell probe using inline `python -c`/`node -e` was denied by the command approval policy. The actual build and verification were performed using file-based scripts instead. No dependencies were installed.
- Initial relative screenshot paths failed in the image inspection tool; absolute checkout paths worked. An initial portrait screenshot was blank because the harness resized the viewport without explicitly resizing/presenting the renderer. The harness was corrected (`Main.size()` and a short compositor wait), rerun, and the final portrait was visually inspected.
- The existing score-linked wing motion can still obscure part of the rider during an upstroke. The final three-quarter view improves pelican identity but does not guarantee a clean rider silhouette at every instant. Existing strong highlights/bloom and detailed town backgrounds remain.
- Final startup live FPS estimate was about 41 in headless Chrome, with the unchanged adaptive-resolution governor active. This is not a 60 FPS performance guarantee or a controlled benchmark.
- Fullscreen, speaker listening, every individual poke target and a complete uninterrupted real-time watch-through remain unverified.
- No video was rendered or encoded. No MP4 was created. No commits were made. BRIEF.md was not edited.
