"""A gate probe whose diagnosis is longer than the truncation limit, and at the end.

Shipped rather than written by a test, because the runner refuses a gate script outside the plugin -
a rule added for a good reason - so a probe that a test needs has to be part of the plugin.
"""
import sys

print("filler " * 900)
print("THE DIAGNOSIS IS HERE")
sys.exit(1)
