#!/usr/bin/env python3
"""Assemble the two self-contained illustration pages from their sources.

Each page is one HTML file with the logic inlined, so it works offline:

  index.html            = template.html     + model.js
  ctt-decision-tree.html = tree-template.html + tree-model.js + tree-geometry.js
                                               + tree-player.js

Skipping tree-geometry.js is what silently broke the decision tree once: the
player calls CTTGeometry.layout() and threw before defining CTTTreeDemo, so every
screenshot was the blank first paint. The geometry is therefore part of the
model slot, and this script refuses to write a page that would throw.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name: str) -> str:
    path = ROOT / name
    if not path.exists():
        sys.exit(f"missing source: {name}")
    return path.read_text(encoding="utf-8")


def build_simple() -> None:
    template = read("template.html")
    model = read("model.js")
    if template.count("/*__MODEL__*/") != 1:
        sys.exit("template.html must contain exactly one /*__MODEL__*/ marker")
    out = template.replace("/*__MODEL__*/", model)
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print(f"index.html {len(out)} bytes")


def build_tree() -> None:
    template = read("tree-template.html")
    model = read("tree-model.js")
    geometry = read("tree-geometry.js")
    player = read("tree-player.js")

    if template.count("/*__MODEL__*/") != 1 or template.count("/*__PLAYER__*/") != 1:
        sys.exit("tree-template.html must contain one /*__MODEL__*/ and one /*__PLAYER__*/ marker")

    # geometry defines window.CTTGeometry, which the player needs before it runs
    out = template.replace("/*__MODEL__*/", model + "\n" + geometry)
    out = out.replace("/*__PLAYER__*/", player)

    for required in ("CTTTree=api", "CTTGeometry=api", "CTTTreeDemo"):
        if required not in out:
            sys.exit(f"built page is missing {required}")
    (ROOT / "ctt-decision-tree.html").write_text(out, encoding="utf-8")
    print(f"ctt-decision-tree.html {len(out)} bytes")


def main() -> None:
    build_simple()
    build_tree()


if __name__ == "__main__":
    main()
