#!/usr/bin/env python3
"""Fail an SVG that mixes projections.

The measurement (docs/measurement-2026-12.md) shows the failure mode that reads as broken art
while being technically valid SVG: a top-down ground plane carrying front-facing objects. It
scores 1-3/10 for perspective consistency every time, and no amount of prose in a guide page
prevented it - round 45 delivered the rule to the model and the model emitted twelve
axis-aligned rects anyway.

So the check belongs in code, not in a guide. This is what a build-verify step can run.

  python scripts/check_projection.py <file.svg | dir> [--json]

Rules, deliberately shallow so they cannot produce false confidence:

  mixed            >6 axis-aligned rects alongside >=1 projective transform. Two conventions in
                   one scene.
  flat             >=1 projective transform, few rects: one convention held.
  undetermined     No projective transform at all. This is NOT a pass. Measured: the artifact
                   graded 8/10 for perspective (village-superpowers) and the one graded 1/10
                   (village-ctt) both had ZERO transforms, because both author geometry directly
                   in path coordinates. Transform presence does not track projection quality, so
                   this tool cannot grade an artifact - only flag the mixed case.

That limitation is the finding, not a bug to paper over. See docs/round45-projection-rule.md:
prose in a guide page did not change the output, and this cheap static check cannot replace the
judgement either. A real gate would have to parse the geometry and test whether all building
edges share one vanishing direction.

Exit codes: 0 no mixed projection found, 1 mixed projection, 2 unreadable input.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

PROJECTIVE = re.compile(r"skewX|skewY|matrix\(|perspective|rotateX|rotateY|rotate3d", re.I)
ROTATE_Z = re.compile(r"rotate\(\s*-?[1-9]", re.I)
RECT = re.compile(r"<rect\b", re.I)
POLY = re.compile(r"<polygon\b|<polyline\b", re.I)

FLAT_RECT_THRESHOLD = 6


def inspect(path: pathlib.Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return {"file": str(path), "error": str(exc), "verdict": "unreadable"}

    projective = len(PROJECTIVE.findall(text))
    rot = len(ROTATE_Z.findall(text))
    rects = len(RECT.findall(text))
    polys = len(POLY.findall(text))

    # A rotate(45) on a single decorative element is not a projection. Require either a real
    # skew/matrix/perspective, or enough z-rotations that the author was clearly building an
    # isometric scene out of rotated parts.
    has_projection = projective > 0 or rot >= 3
    flat_rects = rects

    if has_projection and flat_rects > FLAT_RECT_THRESHOLD:
        verdict = "mixed"
        note = (f"{flat_rects} axis-aligned rects alongside "
                f"{projective} projective transform(s) and {rot} z-rotation(s): "
                "two conventions in one scene scores 1-3/10 for perspective consistency")
    elif has_projection:
        verdict = "flat"
        note = (f"{projective} projective transform(s), {rot} z-rotation(s), "
                f"{flat_rects} rects - one convention, check it is held")
    else:
        verdict = "undetermined"
        note = (f"no projective transform at all ({flat_rects} rects, {polys} polygons). "
                "Transform presence does not track projection quality - an 8/10 artifact and a "
                "1/10 artifact both scored zero here. Grade by eye, not by this tool.")

    return {"file": str(path), "verdict": verdict, "note": note,
            "projective": projective, "z_rotations": rot,
            "rects": flat_rects, "polygons": polys, "bytes": len(text)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    t = pathlib.Path(args.target)
    files = sorted(t.rglob("*.svg")) if t.is_dir() else [t]
    if not files:
        print(f"no svg under {t}")
        return 2

    results = [inspect(f) for f in files]
    bad = [r for r in results if r["verdict"] in ("mixed", "unreadable")]

    if args.json:
        print(json.dumps({"results": results, "failures": len(bad)}, indent=2))
    else:
        for r in results:
            mark = "FAIL" if r["verdict"] in ("mixed", "unreadable") else " ok "
            print(f"[{mark}] {r['file'].split('/')[-2] if '/' in r['file'] else r['file']}")
            print(f"        {r['verdict']}: {r.get('note', r.get('error', ''))}")
        print(f"\n{len(results)} file(s), {len(bad)} failure(s)")

    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
