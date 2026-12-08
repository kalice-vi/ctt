"""Sleep for the number of seconds given, then exit 0.

A gate that hangs has to be testable, and a test cannot use `python -c` because the runner only
permits a shipped script.
"""
import sys
import time

time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 1)
