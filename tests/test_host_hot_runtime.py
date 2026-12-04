"""The state projection has to be hot like the modules that report through it.

`ctt_runtime` was the one behaviour module the host loaded once and cached for the life of the
process: every other behaviour module already re-executes when its source bytes change. A
long-lived service therefore answered a whole round with the code it had imported hours earlier -
the journal held seven criteria and a finished reviewer loop, the plan it projected was empty, and
nothing on disk could show the difference, because the disk was already correct.

Two things are asserted here: that the wiring is hot for this module by name, and that the hot
loader really does re-execute on a source change, driven on a scratch copy so the test cannot be
satisfied by the module's own import-time state.
"""
import importlib.util
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent
HOST_SOURCE = (HERE / "ctt_host.py").read_text(encoding="utf-8")


def load_host():
    spec = importlib.util.spec_from_file_location("ctt_host_probe", HERE / "ctt_host.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["ctt_host_probe"] = module
    spec.loader.exec_module(module)
    return module


class RuntimeIsHotLoaded(unittest.TestCase):

    def test_the_host_declares_the_runtime_hot(self):
        host = load_host()
        self.assertIn("ctt_runtime", host.HOT_MODULES)
        self.assertNotIn("load('ctt_runtime')", HOST_SOURCE)

    def test_no_call_site_still_caches_the_runtime(self):
        self.assertEqual(0, HOST_SOURCE.count("load('ctt_runtime')"))
        self.assertIn("load_hot('ctt_runtime')", HOST_SOURCE)

    def test_the_hot_loader_re_executes_a_changed_source(self):
        host = load_host()
        tmp = tempfile.TemporaryDirectory()
        try:
            path = pathlib.Path(tmp.name) / "probe_module.py"
            path.write_text("VALUE = 1\n", encoding="utf-8")
            self.assertEqual(1, host.load_hot("probe_hot_module", path).VALUE)
            path.write_text("VALUE = 2\n", encoding="utf-8")
            self.assertEqual(2, host.load_hot("probe_hot_module", path).VALUE)
        finally:
            tmp.cleanup()
            sys.modules.pop("probe_hot_module", None)

    def test_the_disk_and_code_stamps_agree_for_code_this_process_loaded(self):
        """A receipt may not claim code this process never imported - and must not drift either.

        The stamps digest the same bytes once a module is loaded from the current tree, which is
        the invariant an earlier measurement broke by hashing a file rather than a digest.
        """
        host = load_host()
        self.assertEqual(host.disk_stamp(), host.code_stamp())
        host.load_hot("ctt_intent_frames")
        self.assertEqual(host.disk_stamp(), host.code_stamp())


if __name__ == "__main__":
    unittest.main()
