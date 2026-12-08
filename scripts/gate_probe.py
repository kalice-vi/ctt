"""Exit with the code given on the command line.

The gate runner only permits a python interpreter running a script file inside this plugin, so a test
that wants a gate to pass or fail cannot use `python -c`. That restriction is the point: a declaration
configures a gate instead of authoring a process.
"""
import sys

sys.exit(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
