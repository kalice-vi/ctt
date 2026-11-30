#!/usr/bin/env python3
"""Drive the decision-tree page with headless Chrome and capture stills.

The player exposes window.CTTTreeDemo.seek(t). This script seeks to a few fixed
times and writes PNGs so a reviewer can check the map by eye without opening a
browser. Local QA helper, not part of the plugin.
"""
from __future__ import annotations

import http.server
import json
import socketserver
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "render-out"
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
PAGE = "ctt-decision-tree.html"
SHOTS = (0.0, 12.0, 24.0, 36.0, 43.9)
W, H = 1480, 1180


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main() -> None:
    OUT.mkdir(exist_ok=True)
    handler = lambda *a, **k: Quiet(*a, directory=str(ROOT), **k)  # noqa: E731
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as server:
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        profile = OUT / ".profile-tree"
        proc = subprocess.Popen(
            [
                str(CHROME),
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--remote-debugging-port=0",
                f"--user-data-dir={profile}",
                f"--window-size={W},{H}",
                f"http://127.0.0.1:{port}/{PAGE}?capture&v={int(time.time())}",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            devtools = None
            for _ in range(200):
                candidate = profile / "DevToolsActivePort"
                if candidate.exists():
                    devtools = candidate.read_text(encoding="utf-8").split("\n")[0].strip()
                    if devtools:
                        break
                time.sleep(0.15)
            if not devtools:
                raise SystemExit("no DevTools port")
            import urllib.request

            targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{devtools}/json/list"))
            page = next(t for t in targets if t.get("type") == "page")
            from websocket import create_connection  # type: ignore

            ws = create_connection(page["webSocketDebuggerUrl"], timeout=60)
            seq = 0

            def call(method: str, **params):
                nonlocal seq
                seq += 1
                ws.send(json.dumps({"id": seq, "method": method, "params": params}))
                while True:
                    msg = json.loads(ws.recv())
                    if msg.get("id") == seq:
                        if "error" in msg:
                            raise SystemExit(f"{method} failed: {msg['error']}")
                        return msg.get("result", {})

            # A screenshot taken before the player boots is the blank first paint,
            # which is why five "different" shots used to be byte-identical.
            call("Page.enable")
            call("Runtime.enable")
            ready = False
            for _ in range(200):
                probe = call(
                    "Runtime.evaluate",
                    expression="typeof window.CTTTreeDemo==='object'",
                    returnByValue=True,
                )
                if probe.get("result", {}).get("value") is True:
                    ready = True
                    break
                time.sleep(0.15)
            if not ready:
                raise SystemExit("CTTTTreeDemo never appeared")

            for t in SHOTS:
                seek = call(
                    "Runtime.evaluate",
                    expression=(
                        "JSON.stringify((()=>{const s=window.CTTTreeDemo.seek(%s);"
                        "return {time:s.time,done:s.done,waiting:s.waiting,active:s.active};})())" % t
                    ),
                    returnByValue=True,
                )
                print(f"seek({t}) -> {seek.get('result', {}).get('value')}")
                time.sleep(0.5)
                shot = call("Page.captureScreenshot", format="png", captureBeyondViewport=True)
                import base64
                target = OUT / f"tree-t{str(t).replace('.', '_')}.png"
                target.write_bytes(base64.b64decode(shot["data"]))
                print(f"{target.name} {target.stat().st_size} bytes")

            # Auto-follow frames one branch, so the only honest check that the
            # whole map fits is the Overview camera.
            call(
                "Runtime.evaluate",
                expression="window.CTTTreeDemo.overview()",
                returnByValue=True,
            )
            time.sleep(0.5)
            shot = call("Page.captureScreenshot", format="png", captureBeyondViewport=True)
            target = OUT / "tree-overview.png"
            target.write_bytes(base64.b64decode(shot["data"]))
            print(f"{target.name} {target.stat().st_size} bytes")
            ws.close()
        finally:
            import shutil

            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            shutil.rmtree(profile, ignore_errors=True)
            server.shutdown()


if __name__ == "__main__":
    main()
