#!/usr/bin/env python3
"""Render arm artifacts to PNG at a fixed size, so scoring is comparable across rounds.

Usage:  python scripts/render_arms.py --round 45
        python scripts/render_arms.py --dir <path-with-runs/>

Reads <round>/runs/<topic>-<treatment>/*.svg, writes PNGs of identical dimensions into
<round>/renders/, one per artifact. Rendering through a real browser keeps the result faithful to
what a person sees (CSS, filters, animation first frame) rather than what an SVG parser guesses.

Why fixed size matters: the graders compare perspective consistency and density. If one artifact
is rendered at 1200x800 and another at 600x400, the density axis is measuring zoom, not art.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

W, H = 1200, 800


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, help="round number under the animated-svg scratch dir")
    ap.add_argument("--dir", help="explicit directory containing runs/")
    ap.add_argument("--out", help="override output dir")
    args = ap.parse_args()

    if args.dir:
        base = pathlib.Path(args.dir)
    elif args.round:
        base = pathlib.Path(
            "C:/Users/Admin/AppData/Local/hermes/cache/scratch/"
            f"ctt-svg-village-20261128/animated-svg/round{args.round}"
        )
    else:
        ap.error("need --round or --dir")

    runs = base / "runs"
    if not runs.is_dir():
        print(f"no runs/ under {base}")
        return 1

    out = pathlib.Path(args.out) if args.out else base / "renders"
    out.mkdir(parents=True, exist_ok=True)

    svgs = sorted(runs.glob("*/*.svg"))
    if not svgs:
        print(f"no svg files under {runs}")
        return 1

    # Hand the list to the browser in one go; the caller (agent) drives it.
    manifest = out / "manifest.json"
    import json

    entries = [
        {"arm": s.parent.name, "name": s.stem, "svg": str(s), "png": str(out / f"{s.parent.name}--{s.stem}.png")}
        for s in svgs
    ]
    manifest.write_text(json.dumps({"width": W, "height": H, "entries": entries}, indent=2), encoding="utf-8")
    print(f"{len(entries)} artifacts -> {out}")
    for e in entries:
        print(f"  {e['arm']:24} {e['name']}")
    print(f"\nmanifest: {manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
