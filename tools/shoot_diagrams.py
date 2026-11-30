#!/usr/bin/env python3
"""Rasterize the two README diagrams with headless Chrome for visual review.

Not part of the plugin: a local QA helper. Writes PNGs beside the SVGs so a
reviewer can look at exactly what a browser draws.
"""
from __future__ import annotations

import http.server
import os
import socketserver
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "render-out"
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
TARGETS = (("ctt-hero.svg", "1200,650"), ("ctt-flow.svg", "1200,820"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D401 - silence the dev server
        pass


def main() -> None:
    OUT.mkdir(exist_ok=True)
    handler = lambda *a, **k: Quiet(*a, directory=str(ROOT), **k)  # noqa: E731
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as server:
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for name, size in TARGETS:
            target = OUT / name.replace(".svg", ".png")
            if target.exists():
                target.unlink()
            profile = OUT / f".profile-{name}"
            proc = subprocess.run(
                [
                    str(CHROME),
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    f"--user-data-dir={profile}",
                    f"--window-size={size}",
                    f"--screenshot={target}",
                    f"http://127.0.0.1:{port}/{name}?v={int(time.time())}",
                ],
                capture_output=True,
                text=True,
            )
            ok = target.exists()
            print(f"{name}: rc={proc.returncode} written={ok} bytes={target.stat().st_size if ok else 0}")
            if not ok:
                print(proc.stderr[-800:])
        server.shutdown()


if __name__ == "__main__":
    main()
