"""Gateway status prose must not become a mission.

The policy's machinery check only knew the string "Background process", which was an older
gateway wording. The running gateway emits "Background task", and every notice arrives through
a named channel prefix. Those turns passed the check, were admitted as real work, and created a
mission whose goal was a status line - 511 mission directories on this host, one per notice.

Two separate reasons were enough to let each one through, so both are pinned here:

* the marker list did not match the gateway's actual wording, and
* the body strip did not remove that wording before the directive check, so the notice's own
  verbs ("complete", "send", "failed before finishing") read as instructions.

These cases go through the real `pre_llm_call` hook, not the regex, because a policy that is
correct in isolation and unwired in the hook is the failure this file exists to catch.

`root()` resolves through `get_hermes_home()`, which ignores HERMES_HOME once the host package
is importable - so each case patches `root` directly. Without that every case wrote into the
real profile and the assertion read a leftover mission from another run.
"""

import os
import pathlib
import tempfile
import unittest

from test_adaptive_gate_router import module
from test_host_integration import HostContext

# Every shape the gateway actually produced on this host, plus the older one it still documents.
MACHINERY = [
    "[Kianii.tr] ⏳ Background task still running",
    "[Kianii.tr] ⏳ Background task still running — `pytest -q`",
    "[Kianii.tr] ✅ Background task complete\nPrompt: \"audit payroll\"\n\n(final answer)",
    "[Kianii.tr] ❌ Background task failed",
    "[Kianii.tr] ❌ Your background task \"audit payroll\" failed before finishing. "
    "Send /bg again to retry, or /agents to see what is still running.",
    "[IMPORTANT: Background process proc_abc matched 'ERROR']",
    "⏳ Tác vụ nền vẫn đang chạy",
    # A stored goal is a truncated slice, so the notice's command is cut mid-bracket and the
    # closing `]` never arrives. These residue shapes are what actually produced missions.
    "[Kianii.tr] [IMPORTANT: Background process proc_942891640b05 completed normally "
    "(exit code 0).\nCommand: python - <<'PY'\nimport subprocess, json\nfrom pathlib import Path\n"
    "tests=sorted((root/'tests",
    "[Kianii.tr] [Background process proc_f0a5c5f8bf48 heartbeat #4 — still running after 8m1s "
    "(next in 120s when there is new output).\nCommand: python - <<'PY'\nfrom pathlib import Path\n"
    "import subprocess\ntotal_cases=0\nfor i,test in enumerate(tests,1): assert hashlib",
    "[Kianii.tr] [ASYNC DELEGATION BATCH COMPLETE — deleg_a9982dca]\nA background fan-out unit "
    "you dispatched earlier has finished; its consolidated results are below. You may have moved "
    "on since dispatching — act on these or re-dispatch if things have changed.",
    "[ASYNC DELEGATION TASK FAILED — deleg_7c611865, task 2/2]\nOne subagent in a background "
    "fan-out you dispatched has failed while its siblings are still running. This is an early "
    "warning so you can re-dispatch or investigate.",
]

# Prose a person writes about the same subject. Refusing these is the worse failure: it
# suppresses real work, so the directive check must still find the request.
USER_WORK = [
    "Kiểm tra background process đã hoàn thành chưa",
    "Sửa lỗi mission rác rồi chạy bench arm",
    "[Kianii.tr] create a report on Q4 revenue",
    "[Kianii.tr] Làm đến đâu rồi",
    "Bạn hãy hoàn thành benchmark rồi báo cáo",
]


class GatewayStatusIsNotWork(unittest.TestCase):
    def _isolated(self, tmp):
        plugin = module('ctt_host')
        home = pathlib.Path(tmp) / 'plugin-data' / 'ctt'
        home.mkdir(parents=True, exist_ok=True)
        plugin.root = lambda: home
        ctx = HostContext()
        plugin.register(ctx)
        return plugin, ctx

    def test_status_prose_creates_no_mission(self):
        for message in MACHINERY:
            with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
                plugin, ctx = self._isolated(t)
                ctx.hooks['pre_llm_call'](
                    session_id='s', user_message=message, turn_id='notify')
                self.assertIsNone(
                    plugin.registry().resolve(session_id='s'),
                    'gateway status line created a mission: %r' % message[:70])

    def test_status_prose_does_not_advance_an_existing_mission(self):
        for message in MACHINERY:
            with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
                plugin, ctx = self._isolated(t)
                pre = ctx.hooks['pre_llm_call']
                pre(session_id='s', user_message='Chạy bench arm CTT', turn_id='first')
                registry = plugin.registry()
                before = registry.resolve(session_id='s')
                self.assertIsNotNone(before)
                version = before['checkpoint_version']
                pre(session_id='s', user_message=message, turn_id='notify')
                after = registry.resolve(session_id='s')
                self.assertEqual(after['mission_id'], before['mission_id'])
                self.assertEqual(after['checkpoint_version'], version,
                                 'a status line changed the mission: %r' % message[:70])

    def test_user_prose_about_background_process_is_still_work(self):
        for message in USER_WORK:
            with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
                plugin, ctx = self._isolated(t)
                context = ctx.hooks['pre_llm_call'](
                    session_id='s', user_message=message, turn_id='human')
                self.assertIsNotNone(context, 'real request was dropped: %r' % message[:70])
                self.assertIn('CTT runtime task', context.get('context', ''),
                              'real request was treated as machinery: %r' % message[:70])


if __name__ == '__main__':
    unittest.main(verbosity=2)
