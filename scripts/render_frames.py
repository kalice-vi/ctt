#!/usr/bin/env python3
"""Render an artifact at chosen instants with the browser's motion settings neutralised.

Why this exists, and why it is one script instead of a shell line in the skill:

`chrome --headless --virtual-time-budget=N --screenshot=` looks like it answers "does this move", and it
does not. Headless Chrome reports `prefers-reduced-motion: reduce`, so an artifact that correctly honours
the user's motion preference - the thing we ask arms to write - renders as a still image. Measured on
round 91: harbour-cttskill showed one distinct frame at 150/1500/3000 ms by that method and three distinct
frames once the media feature was set to `no-preference` through CDP. The instrument hid exactly the
behavior we wanted, and the panel then penalised the artifact for a headless default.

So the question this answers is the one that matters: **does the artifact move for a reader who has not
asked for reduced motion**. Both the arm's own check and the blind panel call this, so they measure the
same thing with the same tool.

    python scripts/render_frames.py --svg path/art.svg --out dir/ [--instants 150,1500,3000]
    python scripts/render_frames.py --round 91 --motion          # hashes only, for every artifact

Prints one line per artifact: the distinct-frame count and the hashes.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

CHROME_CANDIDATES = [
    r"C:/Program Files/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
]
COHORT = pathlib.Path.home() / ("AppData/Local/hermes/cache/scratch/"
                                "ctt-svg-village-20261128/animated-svg")


def find_browser() -> str:
    for c in CHROME_CANDIDATES:
        if pathlib.Path(c).exists():
            return c
    for name in ("chrome", "chromium", "msedge", "google-chrome"):
        import shutil
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("no browser found; looked at %s and PATH" % ", ".join(CHROME_CANDIDATES))


def fit_viewport(svg_path, box_w=1200, box_h=800):
    """The layout viewport a document needs so that nothing is cut off.

    A document that declares `width="1200" height="800"` lays out at 1200x800 whatever the window is; if
    the viewport is smaller the render is cropped, and a legend at the bottom of the drawing disappears.
    A document that declares only `viewBox` scales to fill instead, so the two are not comparable: the
    first loses its edges and the second does not. Round 531 measured exactly that - the artifact with a
    fixed width rendered 1184x705 and lost its legend box, and the panel reported "no legend" for an
    artifact that has one, twenty pixels below the crop.

    So the viewport is derived from the document's own viewBox, fitted into the standard box and never
    larger than it. Same box for every artifact, same scale factor, and each document shown whole.
    """
    try:
        head = pathlib.Path(svg_path).read_text(encoding='utf-8', errors='replace')[:4000]
    except OSError:
        return box_w, box_h
    m = re.search(r'viewBox\s*=\s*["\']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', head)
    if not m:
        return box_w, box_h
    w, h = float(m.group(1)), float(m.group(2))
    if w <= 0 or h <= 0:
        return box_w, box_h
    scale = min(box_w / w, box_h / h)
    return max(1, round(w * scale)), max(1, round(h * scale))


class Devtools:
    """A minimal CDP client: enough to emulate media, advance virtual time, take screenshots."""

    def __init__(self, port: int):
        self.port = port
        self.ws = None
        self.session = None
        self._id = 0

    async def connect(self):
        import websockets
        for _ in range(60):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % self.port, timeout=1) as r:
                    url = json.load(r)["webSocketDebuggerUrl"]
                break
            except Exception:
                await asyncio.sleep(0.25)
        else:
            raise SystemExit("browser did not open a debugging port")
        self.ws = await websockets.connect(url, max_size=64 * 1024 * 1024)

    async def send(self, method, params=None, session=None):
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        await self.ws.send(json.dumps(msg))
        while True:
            raw = json.loads(await self.ws.recv())
            if raw.get("id") == self._id:
                if "error" in raw:
                    raise RuntimeError("%s: %s" % (method, raw["error"]))
                return raw.get("result") or {}

    async def wait_for(self, method, session):
        while True:
            raw = json.loads(await self.ws.recv())
            if raw.get("method") == method and raw.get("sessionId") == session:
                return raw.get("params") or {}

    async def shoot(self, svg_uri, png: pathlib.Path, ms: int, view=None):
        t = await self.send("Target.createTarget", {"url": "about:blank"})
        target = t["targetId"]
        a = await self.send("Target.attachToTarget", {"targetId": target, "flatten": True})
        session = a["sessionId"]
        try:
            await self.send("Page.enable", {}, session)
            if view:
                await self.send("Emulation.setDeviceMetricsOverride", {
                    "width": int(view[0]), "height": int(view[1]),
                    "deviceScaleFactor": 1, "mobile": False}, session)
            # the whole point of the script
            await self.send("Emulation.setEmulatedMedia", {
                "features": [{"name": "prefers-reduced-motion", "value": "no-preference"}]}, session)
            await self.send("Emulation.setVirtualTimePolicy", {"policy": "pause"}, session)
            await self.send("Page.navigate", {"url": svg_uri}, session)
            await self.send("Emulation.setVirtualTimePolicy", {
                "policy": "pauseIfNetworkFetchesPending", "budget": ms}, session)
            await self.wait_for("Emulation.virtualTimeBudgetExpired", session)
            shot = await self.send("Page.captureScreenshot", {"format": "png",
                                                              "captureBeyondViewport": False}, session)
            png.parent.mkdir(parents=True, exist_ok=True)
            png.write_bytes(base64.b64decode(shot["data"]))
        finally:
            await self.send("Target.closeTarget", {"targetId": target})


async def render(svg: pathlib.Path, out: pathlib.Path, instants, browser: str):
    port = 9000 + (abs(hash(str(svg))) % 900)
    proc = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                             "--window-size=1200,800", "--force-device-scale-factor=1",
                             "--remote-debugging-port=%d" % port, "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        dev = Devtools(port)
        await dev.connect()
        view = fit_viewport(svg)
        files, hashes = [], []
        for ms in instants:
            png = out / ("%s-%d.png" % (svg.stem, ms))
            await dev.shoot(svg.resolve().as_uri(), png, ms, view)
            files.append(png)
            hashes.append(hashlib.sha256(png.read_bytes()).hexdigest()[:12])
        return files, hashes
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--svg", help="one artifact")
    ap.add_argument("--out", help="where the PNGs go (default: beside the svg)")
    ap.add_argument("--round", type=int, help="render every artifact of a round, hashes only")
    ap.add_argument("--instants", default="150,1500,3000")
    ap.add_argument("--motion", action="store_true", help="print the distinct-frame verdict")
    args = ap.parse_args()
    instants = [int(x) for x in args.instants.split(",")]
    browser = find_browser()

    if args.round:
        base = COHORT / ("round%d" % args.round) / "runs"
        svgs = sorted(base.glob("*/*.svg"))
        if not svgs:
            print("no artifacts under %s" % base)
            return 1
        for svg in svgs:
            out = svg.parent / "frames"
            _files, hashes = asyncio.run(render(svg, out, instants, browser))
            distinct = len(set(hashes))
            print("%-42s %s  %d distinct  %s" % (svg.parent.name, hashes, distinct,
                                                 "MOVES" if distinct > 1 else "STATIC"))
        return 0

    if not args.svg:
        ap.error("need --svg or --round")
    svg = pathlib.Path(args.svg)
    out = pathlib.Path(args.out) if args.out else svg.parent
    files, hashes = asyncio.run(render(svg, out, instants, browser))
    distinct = len(set(hashes))
    print(json.dumps({"svg": str(svg), "instants_ms": instants, "sha256": hashes,
                      "distinct": distinct, "verdict": "moves" if distinct > 1 else "static",
                      "files": [str(f) for f in files]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
