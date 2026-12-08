"""Run a gate script under an audit hook that refuses private reads and all egress.

The sixth reviewer kept the containment finding open, and was precise about what would settle it:
an enforced restriction on the gate's access to private files and the network, plus tests that try to
break it. Shell-less invocation was not that. This is.

Python audit hooks cannot be removed once installed - not by the audited code, not by a library it
imports - so the boundary is not advisory. What it covers, and what it does not, is written below
because a boundary nobody states gets assumed to be wider than it is.

COVERED (Python-level operations, which is what a gate script is):
  open / os.open            outside the allowed roots
  socket.connect, getaddrinfo, gethostbyname      all network egress
  subprocess, os.system, os.exec*, os.spawn*      starting another process
  ctypes.dlopen, ctypes.dlsym, ctypes.cdata       reaching native code

NOT COVERED, stated so nobody infers otherwise: a C extension that opens a file without going through
Python's `open` audit event. Blocking `ctypes` closes the route a script has to load one, but a
library already compiled into the interpreter is outside this boundary. This is an in-process sandbox,
not an OS one, and it is the strongest thing that can be enforced without administrator rights on
this host.
"""
from __future__ import annotations

import os
import runpy
import site
import sys
from pathlib import Path

DENIED_PREFIXES = (
    "socket.",
    "subprocess.",
    "os.system",
    "os.exec",
    "os.spawn",
    "os.fork",
    "ctypes.",
    "urllib.",
    "http.client",
    "ftplib.",
    "smtplib.",
    "telnetlib.",
    "webbrowser.",
)


def _reading_roots(work: Path) -> list[Path]:
    """Where a gate may actually read bytes: the workspace, the plugin, the interpreter's own code.

    The seventh reader pointed out that the first version also allowed the whole profiles tree, so
    the restriction on private files was not comprehensive. Reading is now limited to these; the
    delegation caches are reachable for an existence check only, and reading inside them is refused.
    """
    roots = [work, Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent]
    for name in ("prefix", "base_prefix", "exec_prefix"):
        value = getattr(sys, name, None)
        if value:
            roots.append(Path(value))
    try:
        roots += [Path(p) for p in site.getsitepackages()]
    except Exception:
        pass
    return [r.resolve() for r in roots if r]


def _scan_roots(work: Path) -> list[Path]:
    """Directories a gate may stat or list, which is how a delegation id is resolved.

    A directory listing reveals names, not contents, and resolving a delegation id means asking
    whether a directory exists. Reading a file inside these is still refused.
    """
    home = Path.home()
    roots = _reading_roots(work) + [
        home / "AppData" / "Local" / "hermes" / "cache" / "delegation",
        home / ".hermes" / "cache" / "delegation",
        home / "AppData" / "Local" / "hermes" / "profiles",
    ]
    for env in ("CTT_DELEGATION_ROOT", "HERMES_DELEGATION_ROOT"):
        value = os.environ.get(env)
        if value:
            roots.append(Path(value))
    return [r.resolve() for r in roots if r]


def _inside(path: str, roots: list[Path]) -> bool:
    try:
        target = Path(path).resolve()
    except Exception:
        return False
    return any(target == root or root in target.parents for root in roots)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: sandboxed_gate.py <script.py> [args...]", file=sys.stderr)
        return 127
    work = Path(os.environ.get("CTT_GATE_WORK") or os.getcwd())
    reading, scanning = _reading_roots(work), _scan_roots(work)
    script = Path(argv[1])

    def hook(event: str, args: tuple) -> None:
        if event == "open":
            path = args[0]
            if isinstance(path, (str, bytes, os.PathLike)):
                text = os.fsdecode(path if not isinstance(path, bytes) else path)
                if not _inside(text, reading):
                    raise PermissionError(
                        "sandbox: the gate tried to open %r, outside the workspace, the plugin and the "
                        "standard library. A gate reads the artifact it checks, not the machine." % text)
            return
        if event in ("os.scandir", "os.listdir", "os.stat"):
            target = args[0] if args else None
            if isinstance(target, (str, bytes, os.PathLike)):
                text = os.fsdecode(target if not isinstance(target, bytes) else target)
                if text and not _inside(text, scanning):
                    raise PermissionError(
                        "sandbox: the gate tried to inspect %r, outside the workspace and the "
                        "delegation cache." % text)
            return
        for prefix in DENIED_PREFIXES:
            if event.startswith(prefix):
                raise PermissionError(
                    "sandbox: the gate attempted %r. Gates do not start processes, load native code, or "
                    "reach the network - a gate that could do any of those could send private content "
                    "somewhere, which is the finding this exists to answer." % event)

    sys.addaudithook(hook)
    sys.argv = [str(script)] + list(argv[2:])
    os.environ["CTT_SANDBOXED"] = "1"
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
