"""Read a file the gate is allowed to read, proving the sandbox is not simply broken."""
import pathlib
import sys

p = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("artifact.txt")
print("READ %d bytes from %s" % (len(p.read_text(encoding="utf-8")), p))
