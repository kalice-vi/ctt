"""Test-session settings.

`CTT_GATE_CONTAINMENT=audit` here, and only here.

The gate path in production is the Windows AppContainer: `ctt_goal.run_gate` defaults to it, and
`scripts/check_containment.py` proves it refuses a private read and a socket while the workspace stays
readable. The mission's own three gates run through it in about 0.4 s.

The unit tests deliberately run the weaker in-process hook instead. The reason is not convenience: the
container needs an ACL grant on every workspace it touches, and pytest's temporary directories do not
grant cleanly inside it - the same test that passes from a hand-made directory fails under `tmp_path`,
and a suite that depends on host ACL behaviour is a suite that goes red for reasons nobody can act on.

So the split is explicit: these tests exercise the fallback and the refusal logic; the container is
covered by `scripts/check_containment.py` and by one marked test that can be switched on with
`CTT_TEST_CONTAINER=1`. Nothing here is evidence that the container works, and nothing here is meant
to be.
"""
import os

os.environ.setdefault("CTT_GATE_CONTAINMENT", "audit")