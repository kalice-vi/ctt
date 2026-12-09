"""A gate that exits with the code it is handed, for the goal tests.

It exists because the gate runner only accepts a script file inside the plugin, run through the
interpreter - no shell, no `-c`. A test that proved gate ordering with `echo`/`exit` shell builtins
would have proved nothing: the runner refuses those, so the "red gate" would have been red for the
wrong reason.
"""
import sys

sys.exit(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
