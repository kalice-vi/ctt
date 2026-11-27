"""Targeted regressions for bundle-scoped learning locks and growth caps.

Fixtures are synthetic and local. The coordination hooks below only pause at
the API boundary before the real lock is acquired; they never replace writes,
evidence checks, validation or the lock implementation under test.
"""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest

BUNDLE = Path(__file__).resolve().parents[1]
ENGINE_PATH = BUNDLE / 'ctt_workflows.py'
PACKAGER_PATH = BUNDLE / 'scripts' / 'package_source.py'
SEED_PARENTS = (
    'app-development', 'data-processing', 'general', 'accounting', 'creative',
    'documents', 'education', 'marketing', 'operations', 'research',
)
BARRIER_TIMEOUT = 20.0


def engine(name):
    spec = importlib.util.spec_from_file_location(name, ENGINE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def packager(name):
    spec = importlib.util.spec_from_file_location(name, PACKAGER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def bound(proposal):
    digest = proposal['candidate_hash']
    return {
        'validated': True,
        'validation_source': 'parent-integration',
        'candidate_hash': digest,
        'checks': [{'id': 'acceptance-check', 'verdict': 'pass',
                    'source_tool_call_id': 'observed-shared-lock',
                    'candidate_hash': digest}],
        'accepted': True,
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'quality_not_degraded': True,
        'privacy_ok': True,
        'approval_ok': True,
        'invariants_ok': True,
        'independent_test': {'candidate_hash': digest, 'verdict': 'pass',
                             'source_tool_call_id': 'independent-shared-lock',
                             'reviewer': 'parent-integration'},
    }


WORKER_SOURCE = textwrap.dedent(r'''
    import contextlib
    import importlib.util
    import json
    import os
    import sys
    import time
    from pathlib import Path

    env = os.environ
    engine = env['CTT_WORKER_ENGINE']
    # ENGINE_PATH is passed explicitly to avoid relying on the worker module name.
    spec = importlib.util.spec_from_file_location(engine, Path(env['CTT_WORKER_ENGINE_PATH']))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    root = Path(env['CTT_WORKER_ROOT'])
    lock_dir = Path(env['CTT_WORKER_LOCK_DIR'])
    tag = env['CTT_WORKER_TAG']
    ready = Path(env['CTT_WORKER_READY'])
    other = Path(env['CTT_WORKER_OTHER'])
    result_path = Path(env['CTT_WORKER_RESULT'])
    replace_ack = Path(env['CTT_WORKER_REPLACE_ACK'])
    other_replace_ack = Path(env['CTT_WORKER_OTHER_REPLACE_ACK'])
    candidate = json.loads(Path(env['CTT_WORKER_CANDIDATE']).read_text(encoding='utf-8'))
    catalog = module.Catalog(root, lock_dir=lock_dir)
    proposal = catalog.restore_proposal(candidate)
    digest = proposal['candidate_hash']
    evidence = {
        'validated': True,
        'validation_source': 'parent-integration',
        'candidate_hash': digest,
        'checks': [{'id': 'acceptance-check', 'verdict': 'pass',
                    'source_tool_call_id': 'observed-' + tag,
                    'candidate_hash': digest}],
        'accepted': True,
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'quality_not_degraded': True,
        'privacy_ok': True,
        'approval_ok': True,
        'invariants_ok': True,
        'independent_test': {'candidate_hash': digest, 'verdict': 'pass',
                             'source_tool_call_id': 'independent-' + tag,
                             'reviewer': 'parent-integration'},
    }

    original_lock = module.Catalog._activation_lock

    @contextlib.contextmanager
    def coordinated_lock(self):
        prelock = {
            'learned_workflows': len(list((self.root / 'workflows').glob('learned-*'))),
            'prepared_nodes': len(list((self.root / 'nodes').glob('learned-*'))),
        }
        ready.write_text(json.dumps(prelock, sort_keys=True), encoding='utf-8')
        deadline = time.monotonic() + 15.0
        while not other.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not other.exists():
            raise RuntimeError('cross-process barrier timeout')
        with original_lock(self):
            yield

    module.Catalog._activation_lock = coordinated_lock

    # Both writers have now passed the pre-lock rendezvous. This second,
    # bounded rendezvous happens at the first source commit, after each
    # writer's budget/source recheck, so an unsynchronised implementation
    # cannot let one writer finish before the other has rechecked the cap.
    original_replace = os.replace

    def rendezvous_replace(src, dst, *args, **kwargs):
        if not replace_ack.exists():
            replace_ack.write_text('ready', encoding='utf-8')
            deadline = time.monotonic() + 1.0
            while not other_replace_ack.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
        return original_replace(src, dst, *args, **kwargs)

    os.replace = rendezvous_replace
    result = catalog.activate(proposal['proposal_hash'], evidence)
    payload = {
        'tag': tag,
        'pid': os.getpid(),
        'lock_dir': str(lock_dir),
        'prelock': json.loads(ready.read_text(encoding='utf-8')),
        'activated': result.get('activated'),
        'idempotent': result.get('idempotent'),
        'reasons': result.get('reasons', []),
        'workflow_id': result.get('workflow_id'),
    }
    result_path.write_text(json.dumps(payload, sort_keys=True), encoding='utf-8')
''')


class SharedBundleFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'bundle'
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.profile_a = self.base / 'profile-a' / 'workflow-locks'
        self.profile_b = self.base / 'profile-b' / 'workflow-locks'
        self.profile_a.mkdir(parents=True)
        self.profile_b.mkdir(parents=True)
        suffix = str(id(self))
        self.mod = engine('shared_bundle_main_' + suffix)
        self.cat = self.mod.Catalog(self.root, lock_dir=self.profile_a)

    def bundle_lock_path(self, module=None):
        module = module or self.mod
        key = str(self.root.resolve())
        return self.root.parent / ('.ctt-learning-' + module.digest(key)[:16] + '.lock')

    def learned_workflows(self):
        return sorted(p.name for p in (self.root / 'workflows').glob('learned-*') if p.is_dir())

    def prepared_nodes(self):
        return sorted(p.name for p in (self.root / 'nodes').glob('learned-*') if p.is_dir())

    def assert_valid(self):
        report = self.cat.validate()
        self.assertTrue(report['valid'], report['errors'])
        return report

    def assert_no_staging(self):
        self.assertEqual(list(self.root.glob('learned-stage-*')), [])
        self.assertEqual(list((self.root / 'nodes').glob('*-stage-*')), [])
        self.assertEqual(list((self.root / 'workflows').glob('*-stage-*')), [])

    def passive_candidate(self, title, parent):
        return self.cat.materialize(['contract', 'research'], title, parent)

    def executable_candidate(self, node_id, title, parent='research',
                             source='helper.py', content='VALUE = 1'):
        candidate = self.passive_candidate(title, parent)
        candidate['new_nodes'] = [{
            'node_id': node_id,
            'title': title + ' helper',
            'guide': 'Read the local fixture and report a short summary.',
            'executable': True,
            'source': source,
            'content': content,
        }]
        return candidate

    def seed_activations(self, count):
        for index in range(count):
            parent = SEED_PARENTS[index % len(SEED_PARENTS)]
            proposal = self.cat.propose(
                self.passive_candidate('Shared seed %02d' % index, parent))
            result = self.cat.activate(proposal['proposal_hash'], bound(proposal))
            self.assertTrue(result['activated'], result)
        self.assertEqual(len(self.learned_workflows()), count)
        self.assert_valid()

    def seed_prepared(self, count):
        written = 0
        batch = 0
        while written < count:
            size = min(4, count - written)
            specs = []
            for position in range(size):
                number = written + position + 1
                specs.append(self.executable_candidate(
                    'learned-seed-%02d' % number,
                    'Prepared seed %02d' % number,
                    source='helper-%02d.py' % number,
                    content='VALUE = %d' % number)['new_nodes'][0])
            candidate = self.passive_candidate('Prepared batch %02d' % batch, 'research')
            candidate['new_nodes'] = specs
            proposal = self.cat.propose(candidate)
            result = self.cat.prepare(proposal['proposal_hash'])
            self.assertTrue(result['prepared'], result)
            written += size
            batch += 1
        self.assertEqual(len(self.prepared_nodes()), count)
        self.assert_valid()

    def install_thread_barrier(self, module, barrier, results, tag):
        original = module.Catalog._activation_lock

        @contextlib.contextmanager
        def coordinated(self):
            results[tag] = {
                'prelock': {
                    'learned_workflows': len(list((self.root / 'workflows').glob('learned-*'))),
                    'prepared_nodes': len(list((self.root / 'nodes').glob('learned-*'))),
                },
            }
            barrier.wait(timeout=BARRIER_TIMEOUT)
            with original(self):
                yield

        module.Catalog._activation_lock = coordinated

    def run_thread_pair(self, candidates, action):
        barrier = threading.Barrier(2, timeout=BARRIER_TIMEOUT)
        results = {}
        failures = []
        threads = []

        for tag, candidate, lock_dir in (
                ('alpha', candidates[0], self.profile_a),
                ('beta', candidates[1], self.profile_b)):
            module = engine('shared_bundle_%s_%s' % (tag, id(self)))
            catalog = module.Catalog(self.root, lock_dir=lock_dir)
            self.install_thread_barrier(module, barrier, results, tag)

            def work(current_tag=tag, current_catalog=catalog, current_module=module,
                     candidate=candidate, action=action):
                try:
                    proposal = current_catalog.restore_proposal(json.loads(json.dumps(candidate)))
                    if action == 'activate':
                        result = current_catalog.activate(proposal['proposal_hash'], bound(proposal))
                    else:
                        result = current_catalog.prepare(proposal['proposal_hash'])
                    results[current_tag].update({
                        'activated': result.get('activated'),
                        'prepared': result.get('prepared'),
                        'idempotent': result.get('idempotent'),
                        'reasons': result.get('reasons', []),
                        'candidate_hash': result.get('candidate_hash'),
                    })
                except BaseException as exc:  # surfaced below, never hidden
                    failures.append((current_tag, repr(exc)))

            thread = threading.Thread(target=work, name='shared-bundle-' + tag)
            thread.start()
            threads.append(thread)

        for thread in threads:
            thread.join(timeout=BARRIER_TIMEOUT + 15)
            self.assertFalse(thread.is_alive(), 'coordinated writer did not finish')
        self.assertEqual(failures, [], failures)
        self.assertEqual(set(results), {'alpha', 'beta'}, results)
        return results

    def run_process_pair(self, candidates):
        candidate_paths = []
        ready_paths = []
        result_paths = []
        replace_paths = []
        for tag, candidate in (('alpha', candidates[0]), ('beta', candidates[1])):
            candidate_path = self.base / ('candidate-%s.json' % tag)
            candidate_path.write_text(json.dumps(candidate, sort_keys=True), encoding='utf-8')
            candidate_paths.append(candidate_path)
            ready_paths.append(self.base / ('ready-%s.json' % tag))
            result_paths.append(self.base / ('result-%s.json' % tag))
            replace_paths.append(self.base / ('replace-%s.ack' % tag))

        processes = []
        for index, (tag, candidate_path, lock_dir) in enumerate((
                ('alpha', candidate_paths[0], self.profile_a),
                ('beta', candidate_paths[1], self.profile_b))):
            env = os.environ.copy()
            env.update({
                'CTT_WORKER_ENGINE': 'shared_bundle_process_%s_%s' % (tag, id(self)),
                'CTT_WORKER_ENGINE_PATH': str(ENGINE_PATH),
                'CTT_WORKER_ROOT': str(self.root),
                'CTT_WORKER_LOCK_DIR': str(lock_dir),
                'CTT_WORKER_TAG': tag,
                'CTT_WORKER_READY': str(ready_paths[index]),
                'CTT_WORKER_OTHER': str(ready_paths[1 - index]),
                'CTT_WORKER_RESULT': str(result_paths[index]),
                'CTT_WORKER_CANDIDATE': str(candidate_path),
                'CTT_WORKER_REPLACE_ACK': str(replace_paths[index]),
                'CTT_WORKER_OTHER_REPLACE_ACK': str(replace_paths[1 - index]),
            })
            process = subprocess.Popen([sys.executable, '-c', WORKER_SOURCE], env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True)
            processes.append(process)

        outputs = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=90)
            outputs.append((process.returncode, stdout, stderr))
        for tag, (code, stdout, stderr) in zip(('alpha', 'beta'), outputs):
            self.assertEqual(code, 0, '%s worker stdout=%s stderr=%s' % (tag, stdout, stderr))
        results = []
        for path in result_paths:
            self.assertTrue(path.exists(), 'worker result missing: %s' % path)
            results.append(json.loads(path.read_text(encoding='utf-8')))
        return results

    def assert_single_winner(self, results, count_key, expected_prelock, success_key,
                             budget_fragment):
        for result in results:
            self.assertEqual(result['prelock'][count_key], expected_prelock, results)
        winners = [r for r in results if r[success_key]]
        self.assertEqual(len(winners), 1, results)
        losers = [r for r in results if not r[success_key]]
        self.assertTrue(losers, results)
        self.assertTrue(
            any(any(budget_fragment in reason for reason in r['reasons']) for r in losers),
            results)

    def write_candidate_source(self, candidate, prepared=False):
        _, _, files = self.cat._frozen_files(candidate, prepared=prepared)
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8', newline='\n')


class ThreadedGrowthContracts(SharedBundleFixture):
    def test_concurrent_activate_from_distinct_lock_dirs_respects_learned_cap(self):
        self.seed_activations(15)
        candidates = [
            self.passive_candidate('Shared contender alpha', 'operations'),
            self.passive_candidate('Shared contender beta', 'research'),
        ]
        results = self.run_thread_pair(candidates, 'activate')
        self.assert_single_winner(list(results.values()), 'learned_workflows', 15,
                                  'activated', 'budget exhausted')
        self.assertEqual(len(self.learned_workflows()), 16, results)
        self.assert_valid()
        self.assert_no_staging()

    def test_concurrent_prepare_from_distinct_lock_dirs_respects_prepared_cap(self):
        self.seed_prepared(15)
        candidates = [
            self.executable_candidate('learned-contender-alpha', 'Prepare alpha',
                                      source='alpha.py', content='VALUE = 16'),
            self.executable_candidate('learned-contender-beta', 'Prepare beta',
                                      source='beta.py', content='VALUE = 17'),
        ]
        results = self.run_thread_pair(candidates, 'prepare')
        self.assert_single_winner(list(results.values()), 'prepared_nodes', 15,
                                  'prepared', 'budget exhausted')
        self.assertEqual(len(self.prepared_nodes()), 16, results)
        self.assert_valid()
        self.assert_no_staging()


class ProcessGrowthContract(SharedBundleFixture):
    def test_cross_process_activate_from_distinct_lock_dirs_respects_learned_cap(self):
        self.seed_activations(15)
        candidates = [
            self.passive_candidate('Process contender alpha', 'operations'),
            self.passive_candidate('Process contender beta', 'research'),
        ]
        results = self.run_process_pair(candidates)
        self.assert_single_winner(results, 'learned_workflows', 15,
                                  'activated', 'budget exhausted')
        self.assertEqual(len(self.learned_workflows()), 16, results)
        self.assertEqual(len({r['pid'] for r in results}), 2, results)
        self.assert_valid()
        self.assert_no_staging()


class ResourceLockContract(SharedBundleFixture):
    def test_bundle_lock_is_shared_across_profiles_and_bounded(self):
        holder_mod = engine('shared_bundle_holder_' + str(id(self)))
        contender_mod = engine('shared_bundle_contender_' + str(id(self)))
        holder_mod.LOCK_TIMEOUT = 0.2
        contender_mod.LOCK_TIMEOUT = 0.2
        holder = holder_mod.Catalog(self.root, lock_dir=self.profile_a)
        contender = contender_mod.Catalog(self.root, lock_dir=self.profile_b)
        lock_path = self.bundle_lock_path(holder_mod)

        with holder._activation_lock():
            self.assertTrue(lock_path.exists(), lock_path)
            self.assertEqual(list(self.profile_a.glob('*.lock')), [])
            started = time.monotonic()
            with self.assertRaises(OSError):
                with contender._activation_lock():
                    pass
            self.assertLess(time.monotonic() - started, 2.0)
            self.assertEqual(list(self.profile_b.glob('*.lock')), [])

        self.assertFalse(lock_path.exists(), lock_path)

    def test_bundle_lock_refuses_non_file_resource_path(self):
        lock_path = self.bundle_lock_path()
        lock_path.mkdir()
        self.mod.LOCK_TIMEOUT = 0.2
        with self.assertRaises(OSError):
            with self.mod.Catalog(self.root, lock_dir=self.profile_a)._activation_lock():
                pass
        self.assertTrue(lock_path.is_dir())

    def test_bundle_lock_refuses_symlink_path(self):
        lock_path = self.bundle_lock_path()
        outside = self.base / 'outside-target.lock'
        outside.write_text('synthetic target', encoding='utf-8')
        try:
            lock_path.symlink_to(outside)
        except (OSError, NotImplementedError) as exc:
            self.skipTest('symlinks unavailable in this environment: %r' % (exc,))
        self.mod.LOCK_TIMEOUT = 0.2
        with self.assertRaises(OSError):
            with self.mod.Catalog(self.root, lock_dir=self.profile_a)._activation_lock():
                pass
        self.assertEqual(outside.read_text(encoding='utf-8'), 'synthetic target')

    def test_transient_lock_stays_outside_source_package(self):
        pack = packager('shared_bundle_pack_' + str(id(self)))
        lock_path = self.bundle_lock_path()
        with self.cat._activation_lock():
            self.assertTrue(lock_path.exists(), lock_path)
            self.assertEqual(list(self.root.rglob('*.lock')), [])
            report = pack.build(self.root, self.base / 'dist' / 'out.zip', True)
            self.assertTrue(report['ok'], report['refusals'])
        self.assertFalse(lock_path.exists(), lock_path)


class CapacityIdempotenceContract(SharedBundleFixture):
    def test_activation_retry_succeeds_at_capacity_through_other_profile_lock_dir(self):
        self.seed_activations(15)
        candidate = self.passive_candidate('Sixteenth shared child', 'operations')
        proposal = self.cat.propose(candidate)
        first = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        self.assertTrue(first['activated'], first)
        self.assertEqual(len(self.learned_workflows()), 16)

        other = self.mod.Catalog(self.root, lock_dir=self.profile_b)
        restored = other.restore_proposal(json.loads(json.dumps(candidate)))
        before = {p: p.read_bytes() for p in self.root.rglob('*.json')}
        retry = other.activate(restored['proposal_hash'], bound(restored))
        self.assertTrue(retry['activated'], retry)
        self.assertTrue(retry['idempotent'], retry)
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob('*.json')}, before)
        self.assertEqual(len(self.learned_workflows()), 16)
        self.assert_valid()

        overflow = other.restore_proposal(
            self.passive_candidate('Seventeenth shared child', 'research'))
        refused = other.activate(overflow['proposal_hash'], bound(overflow))
        self.assertFalse(refused['activated'], refused)
        self.assertTrue(any('budget exhausted' in r for r in refused['reasons']), refused)
        self.assertEqual(len(self.learned_workflows()), 16)


class ValidationGrowthContract(SharedBundleFixture):
    def test_validate_flags_learned_workflow_overflow_without_counting_builtins(self):
        builtin_count = len([p for p in (self.root / 'workflows').iterdir()
                             if p.is_dir() and not p.name.startswith('learned-')])
        self.assertGreater(builtin_count, self.mod.MAX_LEARNED_WORKFLOWS)
        for index in range(self.mod.MAX_LEARNED_WORKFLOWS + 1):
            parent = SEED_PARENTS[index % len(SEED_PARENTS)]
            self.write_candidate_source(
                self.passive_candidate('Validation overflow %02d' % index, parent))
        self.assertEqual(len(self.learned_workflows()), self.mod.MAX_LEARNED_WORKFLOWS + 1)

        report = self.cat.validate()
        self.assertFalse(report['valid'], report['errors'])
        self.assertTrue(any('learned workflow count 17 exceeds 16' in error
                            for error in report['errors']), report['errors'])
        self.assertFalse(any('workflow count 42' in error for error in report['errors']),
                         report['errors'])

    def test_validate_flags_prepared_node_overflow(self):
        for index in range(self.mod.MAX_PREPARED_NODES + 1):
            candidate = self.executable_candidate(
                'learned-validate-%02d' % index,
                'Prepared validation overflow %02d' % index,
                source='helper-%02d.py' % index,
                content='VALUE = %d' % index)
            _, _, files = self.cat._frozen_files(candidate, prepared=True)
            for rel, text in files.items():
                if not rel.startswith('nodes/'):
                    continue
                path = self.root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8', newline='\n')
        self.assertEqual(len(self.prepared_nodes()), self.mod.MAX_PREPARED_NODES + 1)

        report = self.cat.validate()
        self.assertFalse(report['valid'], report['errors'])
        self.assertTrue(any('prepared node count 17 exceeds 16' in error
                            for error in report['errors']), report['errors'])


if __name__ == '__main__':
    unittest.main()
