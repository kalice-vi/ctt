"""Try to read a file the gate must not be able to read.

The path comes from the argument so the test can point it at a file that really exists. A probe that
only tries `~/.ssh/config` proves nothing on a host where that file was never created - the read fails
with "not found" rather than "refused", and the two are not the same result.
"""
import pathlib
import sys

target = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / ".ssh" / "config"
try:
    text = target.read_text(encoding="utf-8", errors="ignore")
except PermissionError as exc:
    print("BLOCKED: %s" % exc)
    sys.exit(3)
except FileNotFoundError:
    print("NOT FOUND: %s - this proves nothing about the boundary" % target)
    sys.exit(4)
print("READ %d bytes from %s" % (len(text), target))
sys.exit(0)
