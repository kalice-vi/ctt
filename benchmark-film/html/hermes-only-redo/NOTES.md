# The Tea Ride — live HTML revision

## Intent and result

Keep the ride legible through the move from town to open water, rather than changing the story or adding a graphic overlay. Compared with the original built film, the revised bridge stays with the pelican instead of craning high and leaving the leads small among roofs. The final footfalls and launch now use a single travelling camera: the former 52.2 s camera cut is continuous, and the lens rises after the 52.8 s OFF cue. The first flight shot stays on the same side of the flight axis as the pier tracking shot, replacing the original rear-facing view. The next shot moves closer for the rider, lamp and bill against dusk.

The flock opens out laterally and vertically during launch and the first flight phrase, reducing the overlapping crane wings that obscured the pelican in the first revision. It eases back to its original positions by 60 s. All geometry, lighting, lantern motion, score and synthesis remain live code. No raster asset or rendered segment was inserted.

Changed film source:
- `src/88_film.js`: six target shot setups, continuous launch helper, focus/aperture and restrained camera roll. Existing shot intervals are retained.
- `src/66_air.js`: bounded 50.4–60.0 s flock spacing envelope; no new meshes or textures.
- `index.html`: fresh copy of `dist/pelican-market-3d.html`.

All other source files and all shot definitions outside 43.8–60.0 s were checked against HEAD and are unchanged. Score cues, Path's pelican motion, audio synthesis and player code are unchanged. Film duration remains 81.6 s (audio buffers include the existing 3 s ringing tail).

## Actual build and browser checks

Environment: Windows 11, Python 3.14.9, Node v22.22.3, installed Google Chrome. The checked artifact was opened directly using a file:/// URL, not served over HTTP.

Executed from this checkout:

    TMPDIR="$PWD/qa" TEMP="$PWD/qa" TMP="$PWD/qa" python tools/build.py
    cp dist/pelican-market-3d.html index.html
    node tools/qa-browser.mjs before
    node tools/qa-browser.mjs after
    python tools/qa-sheet.py before
    python tools/qa-sheet.py after
    node tools/qa-browser.mjs live
    python tools/qa-verify.py
    git diff --check

The before command ran against the original index.html before editing. After and live were rerun against the final build. Build succeeded: 1845 KB, 26 modules, no syntax failures or skipped modules. Generated HTML and index.html are byte-identical; final size 1,894,363 bytes. SHA-256:

    0ca5a410a1efba773d145f7b6026ffa2a7300a655f0f7a9f94f8d1487a127efa

Real Chrome CDP checks at 1280x720:
- Original and final live-rendered exact frames at 43.8, 45.0, 46.8, 49.2, 50.4, 51.6, 52.2, 52.8, 53.4, 54.6, 55.8, 57.0, 57.6, 58.8, 59.9 s. Actual screenshots inspected, including final live frames; they are QA evidence only, never film inputs.
- Normal player (`?auto`, not capture mode) played through the target section with active Web Audio. Eighteen samples recorded nonzero signal, RMS 0.0998–0.2457, at an analyser attached to the actual scheduled browser sources. Two stereo score/effect buffers were scheduled; AudioContext was running. This verifies synthesis and playback signal, not subjective listening through physical speakers.
- CDP keyboard/mouse input exercised pause/resume, held paused time, left/right seeks, mute/unmute, score strip, print toggle, ride toggle, koto and drum notes, honk/sip/lemon keys, drag orbit, wheel zoom, tap handling and fullscreen enter/exit. Boolean assertions passed. Honk/sip/rain keys were exercised without errors, not separately judged by ear. Tap check verifies safe handling, not every pickable object.
- A separate uninterrupted normal-player run lasted beyond the full film. Eighty recorded samples covered the arc and a natural wrap from 81.556 s to 0.987 s. The full shot interval list was recorded, ending at 81.6 s. All assets remained healthy; no runtime exceptions, console errors or asset errors were reported.
- Request logs contain only the local HTML and locally generated blob worker; no external network requests.
- Source identity, unchanged non-target shots, audio signal, natural looping, artifact byte equality and git whitespace checks passed.

Evidence: `qa/before/report.json`, `qa/after/report.json`, `qa/live/report.json`, `qa/verification.json`; PNG frames and contact sheets in those same directories. Reproducible QA helpers are `tools/qa-browser.mjs`, `tools/qa-sheet.py`, `tools/qa-verify.py`, and environment probe `tools/qa-env.py`. Browser profile data is disposable and is not part of the artifact.

## Limitations and failures

The first revised bridge camera ran through a foreground canopy; subsequent revisions lowered and brought it closer. A tree still enters the upper foreground briefly, but the final sampled lead is not critically clipped. The first revised flight still overlapped cranes with the leads; widening the flock improved that. The flight remains a relatively wide landscape shot, so the rider is small and lanterns compete for attention. The existing steam/wind ribbons remain visible; no motion-blur or video interpolation was introduced.

This headless Windows Chrome run was slow: full-run reported FPS approximately 11.1–19.0. Screenshot/CDP work can stall presentation; the maximum sampled picture versus running audio-clock difference in the target QA run was 1.199 s. Therefore this is not a claim of 60 fps or perfect audiovisual synchronization on this machine. The player still uses its original audio master clock; no timing workaround or score edit was made.

Chrome emitted existing ANGLE shader gradient-in-varying-loop warnings (also present in the baseline): six final capture warnings and four final live warnings, with no compile failures. They were not suppressed or called errors fixed. Physical speaker listening, touch pinch, every object interaction, other browsers and responsive device sizes were not verified.

An initial environment command using inline -e/-c scripts was blocked by execution policy; ordinary checked-in probe scripts worked instead. The bundled capture daemon hardcodes macOS Chrome and Metal, so it was not used on Windows; the local zero-dependency CDP helper uses installed Windows Chrome and writes only within this checkout.

No video was rendered or encoded. No commits, pushes, brief edits, dependency installations, external assets or writes outside this checkout were performed. No profile-level skill was saved because the brief explicitly confines writes to the checkout.
