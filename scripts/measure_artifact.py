#!/usr/bin/env python
"""Measure whether an SVG artifact really animates, under a stated motion preference.

Why this exists. An independent reviewer graded `animated-really-moves` failed for the CTT
pelican by opening it in a browser, reading `document.getAnimations()` and getting 0. The
artifact does animate. The browser reported `prefers-reduced-motion: reduce` by default, and
the artifact's own stylesheet ends with

    @media(prefers-reduced-motion:reduce){.spin,.crank,.rider,.legs{animation:none}}

so the measurement was answering a different question than the one asked. Measured with the
preference set to `no-preference`: 5 animations running - roll on two spoke groups, roll on the
crank, bob on the rider, pedal on the legs. The comparator counts had been taken the same way,
so every "3 vs 4 vs 0" number in the round was produced by the harness default rather than by
the artifacts.

Two rules follow, and both are enforced here:
  1. State the motion preference. Measure `no-preference` to ask "does it animate at all", and
     `reduce` to ask "does it respect the user". Neither number means anything unlabelled.
  2. Report which element each animation is on. A count cannot tell "the wheels turn" from
     "the wheel turns and the rider bobs", and that is the difference between meeting the
     containment relation and breaking it.

Usage: python scripts/measure_motion.py <artifact.svg> [<artifact.svg> ...]
"""

import argparse
import json
import re
import sys

# Motion measurement needs a browser. This script carries the classification rules, which are the
# part worth testing; the collection half is documented so a reader can reproduce it with CDP.
COLLECT_JS = """
(() => {
  const a = document.getAnimations();
  return {
    media: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'reduce' : 'no-preference',
    total: a.length,
    running: a.filter(x => x.playState === 'running').length,
    items: a.map(x => {
      const t = x.effect && x.effect.target;
      return {anim: x.animationName,
              tag: t ? t.tagName.toLowerCase() : null,
              id: t ? t.getAttribute('id') : null,
              cls: t ? t.getAttribute('class') : null};
    })
  };
})()
"""

# Parts that a wheel-and-crank containment relation allows to move, and parts it does not.
ALLOWED = re.compile(r"(spin|spoke|wheel|crank|pedal|leg|chain|gear)", re.I)
FORBIDDEN = re.compile(r"(rider|body|torso|frame|head|arm|person|seat|saddle)", re.I)


def classify(media, running):
    """static or animated, from a labelled measurement.

    An unlabelled zero is the defect this guards: 0 under `reduce` is compliance, 0 under
    `no-preference` is a static file. Only one of those is a failure.
    """
    if media not in ("reduce", "no-preference"):
        raise ValueError("measurement must state the motion preference it was taken under")
    if media == "reduce":
        return "static-by-preference"
    return "animated" if running > 0 else "static"


def containment(measurement):
    """Which animated parts fall outside the stated relation.

    Returns (violations, allowed) - a list of the moving parts the relation forbids, and the ones
    it permits. An empty violation list is not a pass on its own: an artifact that animates
    nothing also violates nothing, and `classify` is what answers that question.
    """
    violations, allowed = [], []
    for item in measurement.get("items") or []:
        label = " ".join(str(item.get(k) or "") for k in ("id", "cls", "anim"))
        if FORBIDDEN.search(label):
            violations.append(label.strip() or item.get("anim"))
        elif ALLOWED.search(label):
            allowed.append(label.strip() or item.get("anim"))
    return violations, allowed


def framing(measurement):
    """Whether a viewer sees the whole artifact, or only its top-left corner.

    A drawing that carries fixed pixel dimensions does not scale to its container, so in any
    viewport smaller than those pixels the viewer is shown the corner. Measured on round 64,
    where one arm of nine did this:

        city-ctt          width="1200" height="800"  -> rendered 1200x800 in a 654x535 viewport
        city-none         no width/height            -> rendered 654x535, whole map visible
        city-superpowers  no width/height            -> rendered 654x535, whole map visible

    The reviewer who spotted it said the map was "cropped to a small upper-left portion", which is
    what a viewer sees; the geometry inside the viewBox was correct, so measuring content against
    the viewBox found nothing (city-ctt filled it to 102%). The two measurements answer different
    questions and only this one asks whether a reader can see the artifact at all.

    The defect is scale-dependent, which is why verifying each artifact on its own missed it: the
    same topic drew at viewBox 400x400, which fits every ordinary viewport, so an identical
    mistake would have looked fine there. It shows up when one artifact is large and the others
    are not - that is, when they are compared.
    """
    viewport = measurement.get('viewport') or {}
    rendered = measurement.get('rendered') or {}
    numbers = [viewport.get('w'), viewport.get('h'), rendered.get('w'), rendered.get('h')]
    if not all(isinstance(n, (int, float)) and n > 0 for n in numbers):
        raise ValueError('a framing measurement needs positive rendered and viewport sizes')
    rw, rh, vw, vh = numbers[2], numbers[3], numbers[0], numbers[1]
    return 'fits' if rw <= vw and rh <= vh else 'cropped'


def framing_cause(measurement):
    """The attribute that explains a crop: a fixed width or height on the root element."""
    if framing(measurement) == 'fits':
        return ''
    for attr in ('width_attr', 'height_attr'):
        if measurement.get(attr):
            return '%s=%r' % (attr.replace('_attr', ''), measurement[attr])
    return 'unknown'


def summarize(path, measurement):
    media = measurement.get("media")
    running = measurement.get("running", 0)
    verdict = classify(media, running)
    violations, allowed = containment(measurement)
    summary = {
        "artifact": path,
        "media": media,
        "animations_total": measurement.get("total", 0),
        "animations_running": running,
        "class": verdict,
        "animated_parts": allowed,
        "containment_violations": violations,
    }
    # Framing is only answerable when the measurement carries the two sizes it compares. A
    # motion-only measurement says nothing about whether a viewer sees the artifact, so it must
    # not be given a framing verdict - and must not be refused for lacking one.
    if measurement.get("viewport") and measurement.get("rendered"):
        summary["framing"] = framing(measurement)
        summary["framing_cause"] = framing_cause(measurement)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("artifacts", nargs="+")
    args = ap.parse_args(argv)

    print("Collect each artifact with a browser, with the preference set explicitly:")
    print("    Emulation.setEmulatedMedia features=[{name:prefers-reduced-motion, value:no-preference}]")
    print("    evaluate the COLLECT_JS expression, then pass its result to summarize().")
    print()
    print(json.dumps({"collect_js": COLLECT_JS.strip(), "artifacts": args.artifacts}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
