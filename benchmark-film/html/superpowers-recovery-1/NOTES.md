# The Tea Ride — 43.8–60.0s improvement

## Intent and source changes

Changed `src/88_film.js:10,33–41`, and rebuilt `index.html`.

The baseline pier reveal at 48s placed the pelican's body reference near the bottom of the frame (normalized device y -0.856). The revised camera reveals the pier while aiming at the leads, rather than drifting toward a distant landscape target. The post-catch shot now eases back to include more of the pelican/rider instead of holding a very tight crop.

The run-up is a low side-tracking shot. Between 52.2 and 54.6 the lens moves from ahead to behind the bird and rises with its existing climb. The first flight shot continues that same side, camera distance and subject target instead of cutting to a nearly head-on rear silhouette. The 57.6 cut stays on the same side, showing the bill, rider and feather silhouette against the lake and moving lanterns. Reduced camera bank and modest depth of field keep the bird legible.

`own()` now has an opt-in `ground` option to follow the bird before takeoff; existing calls retain their original default. No flight rail, launch cue, score, synthesis, player, shaders, meshes or external assets were changed. Shot boundaries and duration remain 81.6s. These are live time-varying camera changes, not overlays or replacement frames.

## Build checks

Run from this checkout in Git Bash:

    mkdir -p qa/tmp
    TMPDIR="$PWD/qa/tmp" TEMP="$PWD/qa/tmp" TMP="$PWD/qa/tmp" python tools/build.py
    cp dist/pelican-market-3d.html index.html
    cmp dist/pelican-market-3d.html index.html
    git diff --check
    sha256sum index.html dist/pelican-market-3d.html

Build returned `built dist\pelican-market-3d.html 1845 KB (26 modules)`, exit 0, without skipped-module warnings. The builder checks each JS module and joined source with `node --check`. `cmp` and diff whitespace checks passed. Both HTML files have SHA256 `c993a72e3d0f8db6d851942c4c8576345c7067da7955b416bb71c9083081d34d`.

Temporary build files were redirected inside the checkout because the builder uses tempfile. Node v22.22.3 and Python 3.14.9 were used.

## Actual browser verification

Local Windows Chrome, driven through DevTools Protocol with Node's built-in WebSocket; no Playwright install or network assets. Launch used:

    "C:/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --remote-debugging-port=9333 --user-data-dir="<checkout>/qa/chrome-profile" --no-first-run --no-default-browser-check --allow-file-access-from-files --autoplay-policy=no-user-gesture-required --window-size=960,540 about:blank

    node qa/browser-check.mjs baseline
    node qa/browser-check.mjs contract
    node qa/browser-check.mjs final
    node qa/player-check.mjs

The harness opens actual `index.html` from disk. Capture mode uses the existing warmed `Main.frameAt()` API, not fabricated scene state. Resolution was 960x540, WebGL `WebGL 2.0 (OpenGL ES 3.0 Chromium)`.

Evidence stays inside ignored `qa/`:
- `qa/baseline/` and `qa/final/`: matching PNG frames at 44.7, 48.0, 51.6, 52.8, 54.0, 55.8, 58.8, 59.9s, plus JSON results.
- `qa/contract-red.log`: the framing assertion fails on baseline; `qa/contract-green.log`: passes after the camera change.
- `qa/final-check.log`: final capture and regression checks, exit 0.
- `qa/player-pass.log`, `qa/player-results.json`: final normal-player checks, exit 0.

Final checks rendered 81 target samples at 0.2s intervals; all camera/subject coordinates were finite and the body reference stayed within normalized x/y magnitude 0.226. All 13 asset groups built and updated without errors; capture logged no runtime/console errors. The lens positions at the 52.2 and 54.6 joins differed by only 0.000058m and 0.000119m across a 0.00001s time step. Reverse seeking produced exactly the same camera at 55.8s.

Original and final camera callback outputs were compared at 0, 7.2, 24, 42, 43.799, 60, 62.4, 69.6, 74.4, 81.599s: exact equality of position, target, FOV, aperture, light box and roll. This proves those directed cameras are retained, not that all pixels outside the segment are identical.

Normal `?auto` playback prepared synthesized sound successfully, ran a live AudioContext and followed its clock. A seek to 43.8 was observed at 43.988s, then uninterrupted playback reached 60.9773s. Space pause/resume, right/left 4.8s seeks, mute/unmute, ride toggle, print toggle, score display toggle and mouse-wheel zoom were exercised through input events and asserted. Final playback/control run had no runtime errors or unhealthy assets. Audio output was not recorded or listened to; clock/synthesis readiness is the evidence, not a subjective audio QA claim.

## Limitations, failures and review

- Fullscreen X was attempted: headless Chrome rejected it with `TypeError: not granted`. The initial player run therefore failed its no-errors assertion. The unchanged fullscreen implementation was not patched; the final run excludes that unsupported test. Original failure is retained in `qa/player-check.log`.
- A repeat initially received historical DevTools exception events from the old page. The harness now clears these after new-page readiness; final results refer to the current playback run.
- The revised 48s reveal still has foreground tree foliage overlapping some lower-body detail. Rider and pelican remain recognizable. The projected-point test cannot prove lack of occlusion; matching frames were visually inspected, including launch and lantern flight.
- Lantern generation in `src/66_air.js` uses the directed camera table for lens-clearance rejection with a shared seeded RNG. Consequently target camera edits can change procedural lantern arrangements in later shots even though their cameras, timings and narrative are unchanged. No pixel-identical outside-segment claim is made. Retaining the camera-aware clearance is preferable to forcing lanterns into the new lens path. This collateral effect was identified by a fresh read-only reviewer; later-shot visual equivalence remains unverified.
- No subjective 60fps performance claim, exhaustive touch/pointer-object interaction test, or full-film video review is made.
- Early relative-path image inspection failed; absolute checkout paths worked. A tool blocked an inline `node -e`/`python -c` discovery command; verification instead used checkout-local scripts.
- Fresh reviewer found no critical source defects; required notes and coverage wording were addressed here. Planned extra launch crouch was deliberately dropped: the existing score-locked animation already supplies it, and camera continuity was sufficient without a second pose effect.

## Independent MP4 QA boundary

No MP4 was encoded, rendered, inspected or tested in this session. `tools/render.mjs` and `tools/capd.mjs` were not modified or run. The independent Windows QA harness will produce the comparable 43.8–60.0s MP4 after this session, exactly as BRIEF.md specifies. Browser PNG captures are evidence only and are not imported into the live film.

No commits or pushes were made. All intentional project writes are in this checkout.
