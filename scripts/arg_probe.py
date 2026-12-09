"""A gate probe that prints the argument it was handed, so a test can compare it exactly.

Shipped because the runner refuses a gate script from outside the plugin. It exists so a quoting test
can assert what the gate *received* rather than that it did not obviously explode - which is what the
previous version did, and it passed for the wrong reason: its declaration used `python -c`, which the
runner refuses outright, so the test was measuring the refusal and calling it quoting.
"""
import sys

print(sys.argv[1] if len(sys.argv) > 1 else "<no argument>")
