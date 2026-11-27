"""Source-package boundary tests use synthetic, never real credential values."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
def module(name):
    spec = importlib.util.spec_from_file_location('packaging_test_' + name, ROOT / 'scripts' / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result

pack = module('package_source')
privacy = module('privacy_scan')
validator = module('validate_catalog')

class SourceBoundaries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
        return target
    def test_catalog_credentials_checker_does_not_misread_os_environ(self):
        manifest = (ROOT / 'plugin.yaml').read_text(encoding='utf-8')
        self.write('plugin.yaml', manifest)
        self.write('README.md', 'ctt_task ctt_context ctt_workflow')
        self.write('source.py', 'from pathlib import Path\nimport os\nhome = Path(os.environ.get("HERMES_HOME", ".hermes"))')
        result = validator.validate(self.root)
        self.assertFalse(any(w['name'] == 'credential-source' for w in result['warnings']))

    def test_catalog_credentials_checker_catches_actual_dotenv_open(self):
        self.write('plugin.yaml', (ROOT / 'plugin.yaml').read_text(encoding='utf-8'))
        self.write('README.md', 'ctt_task ctt_context ctt_workflow')
        self.write('source.py', 'secret = open(".env").read()')
        result = validator.validate(self.root)
        self.assertTrue(any(w['name'] == 'credential-source' for w in result['warnings']))

    def test_root_metadata_not_admitted_by_text_extension(self):
        p = self.write('metadata.json', '{"session":"synthetic"}')
        self.assertFalse(pack.classify(self.root, p)[0], 'Root text suffix bypassed explicit source allowlist')
    def test_unknown_source_module_requires_allowlist_change(self):
        p = self.write('private_notes.py', '# synthetic local content')
        self.assertFalse(pack.classify(self.root, p)[0])
    def test_new_engine_service_source_explicitly_allowed(self):
        for name in ('ctt_workflows.py', 'ctt_workflow_service.py'):
            self.assertTrue(pack.classify(self.root, self.write(name, '# source'))[0])
    def test_source_build_refuses_embedded_secret_not_only_filename(self):
        p = self.write('ctt_host.py', 'TOKEN = ' + repr('sk-' + 'X' * 32))
        report = pack.build(self.root, self.root / 'dist' / 'out.zip', False)
        self.assertFalse(report['ok'], 'Package builder did not run content privacy check')
        self.assertFalse((self.root / 'dist' / 'out.zip').exists())
    def test_windows_forward_slash_home_path_detected(self):
        self.write('README.md', 'C:' + '/Users/' + 'private-synthetic/Documents/internal.txt')
        report = privacy.scan(self.root, [])
        self.assertFalse(report['ok'])
    def test_learned_source_is_refused_and_cannot_enter_archive(self):
        self.write('nodes/learned-example/guide.md', 'Synthetic guide')
        report = pack.build(self.root, self.root / 'dist' / 'out.zip', False)
        self.assertFalse(report['ok'])
        self.assertFalse((self.root / 'dist' / 'out.zip').exists())

if __name__ == '__main__':
    unittest.main()
