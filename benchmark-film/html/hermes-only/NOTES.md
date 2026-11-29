# The Tea Ride — diagnostic segment revision

## Intent and result

Changed only the directed camera source, `src/88_film.js:33–41`, for 43.8–60.0 seconds. The original cut from a cropped pelican close-up to a distant elevated view lost the rider, then the launch/flight setups reversed viewing sides. The revised sequence gives the two travellers a shared medium frame, opens the pier ahead of them, and carries a low tracking camera upward through the launch. This is live camera choreography, not an overlay or replacement animation.

- 43.8–45.6: include the rider, cup and pelican rather than filling the frame with the bill; ease backward slightly.
- 45.6–50.4: track the bird and widen toward the pier instead of abandoning the travellers for a fixed panoramic target. Match camera/target/lens at the 45.6 boundary.
- 50.4–54.6: merge the two former setups into one shot; remove the 52.2 cut. Follow the true three-dimensional Path.posAt reference. Start above the deck, then crane up around the score's unchanged 52.8 launch. Timber, feet, wing unfolding and open water remain readable together.
- 54.6–57.6: same-side wider flight tracking, restrained banking and more room around the wings. Air's existing lens-table collision filtering automatically uses the revised camera when placing its procedural lanterns.
- 57.6–60.0: same-side front-quarter view of the travellers and rising lanterns, rather than another direction reversal. Return to the untouched shot at 60.0.

Inspected actual before/after Chrome screenshots at 16 times from 43.8 through 60.0. Both characters remain visible, the pier now supplies a clear directional line, and the low launch view becomes an elevated flight view. The two remaining major cuts (50.4 and 57.6) are intentional changes of scale/viewpoint. This does not add new acting or change the flight route.

## Delivered files

- Modified film source: `src/88_film.js`.
- Rebuilt `index.html`, byte-identical to `dist/pelican-market-3d.html`.
- Reproducible local checks: `tools/qa_probe.py`, `tools/qa_browser.py`, `tools/qa_verify.py`.
- Evidence on disk (ignored by the existing .gitignore): `qa/before/sheet.jpg`, `qa/after/sheet.jpg`, individual timestamped PNGs, `qa/before/capture.json`, `qa/after/capture.json`, `qa/after/player.json`, `qa/verification.json`.

The score, synthesiser, player, path, geometry, shaders, shell and all 21 shots outside the target interval are unchanged. Duration remains 81.6 seconds. No new external assets, raster imports or network dependencies were added to the film. BRIEF.md and the macOS capture/encoding scripts are untouched. All task-created files and the Chrome test profile are inside this checkout.

## Exact build and checks performed

Windows 11, Python 3.14.9, Node v22.22.3, installed Google Chrome. Executed from this checkout in Git Bash:

    mkdir -p qa/build-tmp
    TMPDIR="$PWD/qa/build-tmp" TMP="$PWD/qa/build-tmp" TEMP="$PWD/qa/build-tmp" python tools/build.py
    cp dist/pelican-market-3d.html index.html
    python tools/qa_browser.py before
    python tools/qa_browser.py after
    python tools/qa_verify.py
    git diff --check

The `before` browser run was performed BEFORE source edits/build; the `after` run was performed after the build (and repeated after improving audio instrumentation). Environment overrides keep the build script's joined-JavaScript temporary file inside this checkout. Build output: `built dist\pelican-market-3d.html 1845 KB (26 modules)`. No skipped module or syntax warning. Verification confirms 26 embedded modules and exact dist/index equality. Built SHA-256: 30d43d4ff506384b380712202b27198be4a1326bc8601f65be88094bd73cd8e3.

The Windows browser checker uses Python's existing websockets/Pillow packages and Chrome DevTools Protocol, serving only this checkout on loopback. It does not modify the film to run QA.

- Actual WebGL2 film initialization, all asset builds/updates and postprocessing: no captured JS/console errors; G.errors empty.
- 973 sequential rendered browser frames, frame indices 2628–3600 inclusive, using the existing Main.frameAt API. Camera/path/focus finite throughout. Revised minimum camera height 0.7071 m; baseline -0.3071 m. This is frame sampling/rendering, not video encoding.
- 16 timestamped screenshots per version at 1280×720, assembled into contact sheets and visually inspected. Pixel differences confirm visible changes at every sampled target time, not merely changed text. The 60.0 composition returns to the unchanged shot; tiny differences remain from history-dependent springs/lighting.
- Ordinary `?auto` player with requestAnimationFrame and synthesized audio: playback advanced from 43.9587 to 60.3773. Final audio time 60.4280, close to the rendered clock. No runtime errors during that traversal.
- Real browser keyboard events: Space paused and held the exact time 47.2490; right arrow advanced it by 4.8 seconds to 52.0490; resume advanced again. M toggled mute true/false, R toggled ride 1/back, P toggled print 1/back. N and A were dispatched without errors, but the logged last koto event was a written event, so this is NOT evidence of successful live-koto insertion. Drag/zoom, pointer picking and fullscreen were not individually tested; their source is unchanged.
- Test-only analyser attached to the real compressor output measured nonzero audio: peak 0.68794, RMS 0.15992. AudioContext running, Sound.ready/on true. This proves synthesis/output-graph activity, not listening-room speaker playback or subjective mix quality.
- `tools/qa_verify.py`: all assertions passed, including unchanged non-target camera functions, unchanged score/audio/path/player/shell, clock/control checks and visible before/after differences. `git diff --check`: passed.

## Limitations and failures

Headless live playback was approximately 18.82 fps on this Windows environment. Do not interpret the successful sequential render or wall-clock traversal as a verified 60 fps interactive result. No performance gain is claimed; geometry and render passes were not increased by this change. No full-film MP4 or frame-exact audio/video synchronization analysis was performed. Original macOS render/capd scripts were neither run nor edited.

An initial inline `node -e` / `python -c` dependency probe was blocked by the runtime's unattended execution policy. Replaced it with `tools/qa_probe.py`; no installation was required. Browser logs include an incidental favicon.ico 404; film startup/playback did not require that resource. Initial keyboard smoke-test logging sampled the clock too soon after seek and did not actually measure output audio; the final repeated checker waits for the frame and measures the real compressor signal. The final evidence files contain that repeated run.

## Independent MP4 QA boundary

No MP4 was rendered, encoded, inspected or claimed here. The separate independent Windows QA harness is expected to produce the comparable 43.8–60.0-second MP4 AFTER this session. Local screenshots, CDP frame sampling, player traversal and audio measurements above are developer checks only and do not substitute for that independent video QA. Final cinematic motion quality at comparable output resolution remains for that review.
