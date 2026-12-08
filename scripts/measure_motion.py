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


def summarize(path, measurement):
    media = measurement.get("media")
    running = measurement.get("running", 0)
    verdict = classify(media, running)
    violations, allowed = containment(measurement)
    return {
        "artifact": path,
        "media": media,
        "animations_total": measurement.get("total", 0),
        "animations_running": running,
        "class": verdict,
        "animated_parts": allowed,
        "containment_violations": violations,
    }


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
