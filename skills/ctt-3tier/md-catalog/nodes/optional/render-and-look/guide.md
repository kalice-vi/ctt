# Rendering a vector artifact so you can look at it

The rules say the artifact must render offline. They do not say how to produce that render on this
machine, and the wrong command does not fail loudly — it hangs, exits with no file, and leaves a run
to conclude that rendering is unavailable. It is available. The command is the problem.

Measured: a run wrote `Chrome headless screenshot attempt with --virtual-time-budget=0/400/800`,
recorded `Headless command timed out after 90 seconds and emitted no PNG`, and left nine criteria
`unverified` with `residual: visual review and frame-to-frame animation sampling remain incomplete`.
The same file, the same machine, the same headless Chrome, renders in 0.83 s with the command below.

## 1. Render with one fixed command, and copy it exactly

```bash
"C:/Program Files/Google/Chrome/Application/chrome.exe" \
  --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=3 --window-size=400,400 \
  --screenshot="<absolute path>/f0.png" \
  "file:///<absolute path>/<file>.svg"
```

Paths are absolute and forward-slash. `--window-size` is the artifact's own display size, not a
convenience: a 400×400 drawing rendered into a 1200×800 window is mostly empty margin and hides
overflow at the edge. `--force-device-scale-factor=3` gives 1200×1200 pixels, which is what makes a
2 px defect visible when you look.

**Check:** the command returns in under two seconds and prints
`N bytes written to file <path>`. If it prints nothing and takes longer than a few seconds, it is
hang-blocked; kill it and read step 2.

## 2. The flags that hang, and what to use instead

- `--virtual-time-budget` slows to a stop on files with SMIL or `requestAnimationFrame`. It exists to
  advance virtual time before capture and it deadlocks on an animation that never becomes idle. Omit
  it; the default capture already renders the first frame.
- `--headless` without `=new` is the old headless and drops SVG filters silently.
- `--no-sandbox`, `--single-process`, `--disable-dev-shm-usage` are Linux-container workarounds. On
  this machine they cost startup time and change nothing.
- A `--user-data-dir` pointed at a profile that is already open makes the new process wait on a lock
  it can never take. Use no `--user-data-dir` at all, or one in a fresh temp directory.

**Check:** if the previous attempt timed out, the new one must differ by removing a flag, not by
adding a longer timeout. A 90 s timeout on a hang is 90 s spent to learn the same thing.

## 3. Frames, not one picture, when the deliverable moves

An animation that parses is not an animation that runs. Sample the motion by freezing time in the
document rather than by waiting:

```bash
# render at t=0, then at a chosen phase, by pinning the document timeline
"C:/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu \
  --hide-scrollbars --force-device-scale-factor=3 --window-size=400,400 \
  --screenshot="<absolute>/f1.png" \
  "file:///<absolute>/<file>.svg"
```

For SMIL, each `<animate>`'s `begin` offset pins a phase: a second copy of the file with
`begin="0.4s"` on the elements you are checking renders that instant. Keep the copies under a scratch
name, never overwrite the deliverable.

**Check:** two frames of a moving part differ in the pixels the motion claims to affect. Compare them
with an actual pixel diff — count changed pixels in the region the part occupies. Two frames that are
byte-identical mean the animation never started; two that differ everywhere mean you captured a
transition rather than a pose.

## 4. What the render is for, and what it cannot tell you

The render answers: does it read as the thing, is anything clipped or off-canvas, do parts that must
meet actually touch, does the eye follow the intended path. It does not answer whether the geometry is
correct — coordinates decide that, and source decides coordinates.

**Check:** for every defect you name from the image, say which region you looked at and what you saw
there. `the legs read as tubes` is an opinion until it is `the leg outline at x 168–207 is a straight
line from root to tip with no change in width across 46 px`.

## 5. When the render genuinely fails

Then it is a `gap:` with the exact command that failed and its exact output — not a conclusion that
rendering is unavailable. Try a different renderer before writing that gap: a browser through a
browser-automation tool, an SVG rasteriser, or opening the file in the desktop browser and capturing
the window. One command failing is news about the command.

**Check:** a `residual:` saying visual review did not happen is acceptable only if it names two
renderers that were tried and how each failed.
