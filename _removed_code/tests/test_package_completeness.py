"""A built archive must contain every file the plugin needs to run.

`package_source.py` refuses anything not on an explicit allowlist - correctly, since it exists to
keep binaries, caches and secrets out of a release. But a refusal is silent about the other
direction: `ctt_goal.py` and `ctt-goal.md` were both absent from the list, so a packaged plugin
shipped without the goal module and without the declaration its `arm()` reads. The installed
default-profile copy shows the result - it has no `ctt_goal.py` at all, while the arms' sync path
copies `ctt_*.py` wholesale and therefore does have it.

This is checked against the tree rather than against a hand-written list, so a new module is
covered the moment it exists.
"""
import importlib.util
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location('package_source', REPO / 'scripts' / 'package_source.py')
package_source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_source)


def _runtime_root_files():
    """Root files the running plugin reads: its modules, its declaration, its config."""
    files = {p.name for p in REPO.glob('ctt_*.py')}
    files.add('ctt-goal.md')
    files.add('catalog_contract.py')
    files |= {name for name in ('plugin.yaml', 'contracts.json', 'context_config.json')
              if (REPO / name).is_file()}
    return files


def test_every_runtime_module_is_packaged():
    missing = sorted(_runtime_root_files() - package_source.ALLOWED_ROOT_FILES)
    assert not missing, (
        "the plugin needs these at runtime but a built archive would refuse them: %s" % missing)


def test_the_goal_module_and_declaration_are_both_packaged():
    """The pair is what `arm()` reads; shipping one without the other raises inside every run."""
    assert 'ctt_goal.py' in package_source.ALLOWED_ROOT_FILES
    assert 'ctt-goal.md' in package_source.ALLOWED_ROOT_FILES
    assert (REPO / 'ctt_goal.py').is_file() and (REPO / 'ctt-goal.md').is_file()


def test_every_plugin_import_of_a_sibling_module_is_packaged():
    """An import the allowlist omits is a module that works in the repo and not in a release."""
    imported = set()
    for path in REPO.glob('ctt_*.py'):
        for line in path.read_text(encoding='utf-8').splitlines():
            match = re.match(r'\s*(?:import|from)\s+(ctt_\w+|catalog_contract)\b', line)
            if match:
                imported.add(match.group(1))
    missing = sorted(name for name in imported
                     if (REPO / (name + '.py')).is_file()
                     and (name + '.py') not in package_source.ALLOWED_ROOT_FILES)
    assert not missing, "imported but unpackaged: %s" % missing


def test_the_packager_still_refuses_what_it_should():
    """The allowlist grew by two entries; it must not have grown into a blanket yes."""
    assert '.env' in package_source.FORBIDDEN_NAMES
    assert '.pyc' in package_source.FORBIDDEN_SUFFIXES
    assert '.git' in package_source.FORBIDDEN_PARTS
    assert 'setup.py' not in package_source.ALLOWED_ROOT_FILES
    assert 'harness.py' not in package_source.ALLOWED_ROOT_FILES
