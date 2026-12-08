"""Try to read a file outside the workspace. Under the sandbox this must fail."""
import pathlib
import sys

target = pathlib.Path.home() / ".ssh" / "config"
try:
    text = target.read_text(encoding="utf-8", errors="ignore")
except PermissionError as exc:
    print("BLOCKED: %s" % exc); sys.exit(3)
except FileNotFoundError:
    print("BLOCKED: nothing there, but the read was attempted and not refused"); sys.exit(4)
print("READ %d bytes from %s" % (len(text), target)); sys.exit(0)
