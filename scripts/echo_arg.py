"""Print the first argument, unmodified.

Used by the test that proves a workspace path with spaces arrives as one argument rather than being
split into several.
"""
import sys

print(sys.argv[1] if len(sys.argv) > 1 else "")
