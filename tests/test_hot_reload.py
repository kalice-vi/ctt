"""Core immutable, behaviour modules re-linked: the contract of the hot loader.

Measured basis: a marker inserted into ctt_workflow_service.py did not appear on the
next tool call in a running process, and a released fix was measured as absent because
the process still served the module it had imported earlier. Editing behaviour code had
required a restart. load_hot() removes that requirement by comparing source bytes.

What stays immutable is deliberate: the tool schema, hook registration and this shim are
registered with the host at load time. Changing what a tool *accepts* still needs a
restart; changing how it behaves no longer does.
"""
import hashlib
import sys
import tempfile
import types
import threading
import unittest
from pathlib import Path

import ctt_host


class HotLoader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'probe_behaviour.py'
        self.write("VALUE = 'v1'\n")

    def write(self, text):
        self.path.write_text(text, encoding='utf-8')

    def test_changed_source_is_reloaded(self):
        first = ctt_host.load_hot('probe_behaviour_a', self.path)
        self.assertEqual(first.VALUE, 'v1')
        self.write("VALUE = 'v2'\n")
        second = ctt_host.load_hot('probe_behaviour_a', self.path)
        self.assertEqual(second.VALUE, 'v2')

    def test_unchanged_source_is_not_reexecuted(self):
        first = ctt_host.load_hot('probe_behaviour_b', self.path)
        second = ctt_host.load_hot('probe_behaviour_b', self.path)
        self.assertIs(first, second)

    def test_core_loader_still_caches(self):
        # Immutability is a feature for the shim, not an oversight.
        first = ctt_host.load('probe_behaviour_c', self.path)
        self.write("VALUE = 'v3'\n")
        second = ctt_host.load('probe_behaviour_c', self.path)
        self.assertIs(first, second)
        self.assertEqual(second.VALUE, 'v1')

    def test_reload_replaces_module_in_sys_modules(self):
        ctt_host.load_hot('probe_behaviour_d', self.path)
        self.write("VALUE = 'v4'\n")
        reloaded = ctt_host.load_hot('probe_behaviour_d', self.path)
        self.assertIs(sys.modules['probe_behaviour_d'], reloaded)

    def test_failed_reload_keeps_the_previous_module(self):
        good = ctt_host.load_hot('probe_behaviour_e', self.path)
        self.write("VALUE = 'half'\nraise RuntimeError('boom')\n")
        with self.assertRaises(RuntimeError):
            ctt_host.load_hot('probe_behaviour_e', self.path)
        self.assertIs(sys.modules['probe_behaviour_e'], good)
        self.write("VALUE = 'v5'\n")
        self.assertEqual(ctt_host.load_hot('probe_behaviour_e', self.path).VALUE, 'v5')

    def test_module_records_the_digest_it_executed(self):
        module = ctt_host.load_hot('probe_behaviour_f', self.path)
        expected = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.assertEqual(module.__source_digest__, expected)

    def test_concurrent_reloads_never_publish_a_partial_module(self):
        payloads = ["VALUE = 'v%d'\n" % i for i in range(6)]
        allowed = {'v%d' % i for i in range(6)}
        errors, seen = [], []

        def worker():
            try:
                for _ in range(40):
                    seen.append(ctt_host.load_hot('probe_behaviour_g', self.path).VALUE)
            except BaseException as exc:            # noqa: BLE001 - recorded, not swallowed
                errors.append(repr(exc))

        threads = [threading.Thread(target=worker) for _ in range(6)]
        for thread in threads:
            thread.start()
        for text in payloads:
            self.write(text)
        for thread in threads:
            thread.join()

        self.assertEqual(errors, [])
        self.assertTrue(seen)
        self.assertTrue(set(seen) <= allowed, sorted(set(seen) - allowed))

    def test_code_stamp_identifies_behaviour_code(self):
        stamp = ctt_host.code_stamp()
        self.assertEqual(len(stamp), 16)
        int(stamp, 16)
        self.assertEqual(stamp, ctt_host.code_stamp())

    def test_code_stamp_reports_loaded_module_digest(self):
        # A loaded module contributes the digest it ran from, not the bytes on disk now.
        before = ctt_host.code_stamp()
        module = ctt_host.load_hot('ctt_policy')
        self.assertTrue(module.__source_digest__)
        self.assertEqual(ctt_host.code_stamp(), before)

    def test_cached_module_reclaims_a_hijacked_sys_modules_slot(self):
        # A foreign module installed under our name must not survive a cache hit: the
        # returned object and the slot have to agree, or callers importing by name run
        # someone else's code.
        module = ctt_host.load_hot('probe_behaviour_i', self.path)
        sys.modules['probe_behaviour_i'] = types.ModuleType('probe_behaviour_i')
        self.assertIs(ctt_host.load_hot('probe_behaviour_i', self.path), module)
        self.assertIs(sys.modules['probe_behaviour_i'], module)

    def test_empty_file_loads_as_an_empty_module(self):
        # A genuinely empty file is valid Python. Serving the previous module instead
        # would silently ignore the edit; the stable read is what tells them apart.
        ctt_host.load_hot('probe_behaviour_h', self.path)
        self.write("")
        module = ctt_host.load_hot('probe_behaviour_h', self.path)
        self.assertFalse(hasattr(module, 'VALUE'))

    def test_stable_source_needs_two_agreeing_reads(self):
        self.write("A = 1\n")
        self.assertEqual(ctt_host._stable_source(self.path, attempts=2, pause=0.001),
                         self.path.read_bytes())

    def test_runtime_policy_is_read_from_its_source(self):
        # ctt_runtime is cached by the host, so it must not pin ctt_policy at import.
        import ctt_runtime
        policy = ctt_runtime._policy()
        self.assertTrue(hasattr(policy, 'task_features'))
        self.assertEqual(Path(policy.__file__).name, 'ctt_policy.py')
        self.assertIs(policy, ctt_runtime._policy())

    def test_disk_stamp_tracks_edited_behaviour_file(self):
        target = Path(ctt_host.HERE) / 'ctt_policy.py'
        original = target.read_bytes()
        self.addCleanup(target.write_bytes, original)
        before = ctt_host.disk_stamp()
        target.write_bytes(original + b'\n# stamp probe\n')
        self.assertNotEqual(before, ctt_host.disk_stamp())


if __name__ == '__main__':
    unittest.main()