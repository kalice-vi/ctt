"""Runtime-owned workflow integration: catalogue binding, neutral evidence, learning.

The engine (``ctt_workflows.Catalog``) is deterministic and owns content. This
service owns authority: real receipts, runtime journal provenance, privacy-safe
feature contracts, candidate persistence and activation evidence. No network
call, credential read or raw private goal text happens here.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import sys
import threading
import time
import types
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _intent_module():
    """Load this bundle's parser from its current bytes, never a stale preload."""
    return _behaviour_module('ctt_intent_frames', HERE / 'ctt_intent_frames.py')

def classify_intent(raw):
    """Expose compatibility labels; they do not authorize selection."""
    return _intent_module().classify(raw)

_CATALOG_MODULES = {}
FIT_IDS = ('keep', 'improve', 'create_child', 'core_proposal', 'insufficient_evidence')
FIT_DESCRIPTIONS = {
    'keep': 'Reuse the shipped nodes and pages unchanged.',
    'improve': 'Revise a node or page in a new version, never in place.',
    'create_child': 'Author a small local reusable candidate from existing nodes.',
    'core_proposal': 'Produce an upstream patch for independent review; never self-apply.',
    'insufficient_evidence': 'Do not claim a fit without source-linked evidence.',
}
ENGINE_ACTIONS = {'core_proposal': 'core-proposal', 'create_child': 'create-child',
                  'insufficient_evidence': 'insufficient-evidence'}
LOCAL_ENUMS = {
    'domain': frozenset({'app-development', 'marketing', 'research', 'data-processing',
        'accounting', 'documents', 'operations', 'education', 'creative', 'general'}),
    'task_type': frozenset({'build_app', 'fix_app', 'design_game', 'integrate_api',
        'create_json', 'transform_data', 'reconcile', 'research', 'marketing',
        'create_document', 'automate', 'teach', 'creative', 'general'}),
    'artifact_type': frozenset({'json', 'csv', 'text', 'html', 'python-script',
        'spreadsheet', 'document', 'report', 'app', 'api', 'none', 'other'}),
}
NEXT_GATE = 'NEXT: call ctt_workflow(action="select", gate_id="%s") with a real typed choice receipt.'
NEXT_GATE_WITH_OPTIONS = ('NEXT: gate %s is now the current gate and its options are: %s. '
                          'Call ctt_workflow(action="select", gate_id="%s", choice_id=<one of those>, '
                          'rationale=<why it fits the goal>). The parent id is no longer eligible here.')
NEXT_LEAF = 'NEXT: call ctt_workflow(action="page"), perform the page work with real tools, then advance with observed source_tool_call_ids.'
def page_advance_hint(page_id, following, step=None, total=None):
    """The obligation carried by every page read.

    The call that moves the workflow is named before everything optional, because an arm
    recorded a run answering this hint by asking for a rank at a gate it had already passed and
    then writing the artifact. The sentences it needs are all here, in the order it needs them.
    """
    ids = [p for p in following if isinstance(p, str) and p] \
        if isinstance(following, (list, tuple)) else []
    where = (' This is step %d of %d.' % (step, total)) if isinstance(step, int) and total else ''
    if not ids:
        return ('NEXT: this is the final page%s. Verify the artifact, then call '
                'ctt_workflow(action="next", page_id=%r) to close the workflow.'
                % (where.lower().replace(' this is step', ' - step') if where else '', page_id))
    return ('NEXT: do this page with real tools, then call '
            'ctt_workflow(action="next", page_id=%r, source_tool_call_ids=[observed ids]).%s '
            'source_tool_call_ids is optional to the tool and required to count: an advance '
            'without them is recorded as a page passed through, not a page done, and the '
            'completion gate counts it unread - measured, six of eight pages on one run. '
            'Observed ids live in '
            'ctt_task(action="status").state.observations.items (not terminal SQL). The ids '
            'must come from tool calls you make AFTER reading this page: an id from before '
            'this read is refused as stale, and an id already used by an earlier page is '
            'refused as replayed. This page is not the last: the workflow continues to %s, '
            'and a close before every page is complete is refused.'
            % (page_id, where, ', '.join(ids)))


NEXT_PAGE = ('NEXT: perform this page with real tools, obtain observed IDs via ctt_task(action="status").state.observations.items (not terminal SQL), then call ctt_workflow(action="next", source_tool_call_ids=[observed ids]). Ids observed before the page read, or already used by an earlier page, are refused.')
NEXT_ADVANCE = 'NEXT: call ctt_workflow(action="page") to read the next page; no page skipping.'
NEXT_DONE = 'NEXT: verify the artifact, then call ctt_workflow(action="review") with bounded current observations; explicit reflect stays optional native.'
NEXT_FIT_KEEP = 'NEXT: complete verification and close with ctt_task(action="close", status="done").'
NEXT_FIT_CANDIDATE = 'NEXT: collect observed review/test evidence, then call ctt_workflow(action="propose") and ctt_workflow(action="activate").'


_BEHAVIOUR_MODULES = {}
_BEHAVIOUR_LOCKS = {}
_BEHAVIOUR_LOCK = threading.Lock()


def _stable_source(path, attempts=6, pause=0.02):
    """Read only when two consecutive reads agree, so a torn write is not executed."""
    source = Path(path).read_bytes()
    for _ in range(attempts):
        time.sleep(pause)
        again = Path(path).read_bytes()
        if again == source:
            return source
        source = again
    return source


def _behaviour_lock(key):
    with _BEHAVIOUR_LOCK:
        return _BEHAVIOUR_LOCKS.setdefault(key, threading.RLock())


def _behaviour_module(name, path, module_name=None):
    """Execute a behaviour module from source, re-running it when its bytes change.

    The bytes that are hashed are the bytes that are executed, the module is published
    in sys.modules only after exec succeeds, and reloads are serialised per path. Those
    three properties keep a reload from publishing half a module or a digest that does
    not describe the body it is attached to.
    """
    path = Path(path)
    key = str(path.resolve())
    with _behaviour_lock(key):
        source = _stable_source(path)
        digest = hashlib.sha256(source).hexdigest()
        entry = _BEHAVIOUR_MODULES.get(key)
        if entry is not None and entry[0] == digest:
            if sys.modules.get(module_name or name) is not entry[1]:
                sys.modules[module_name or name] = entry[1]
            return entry[1]
        module_name = module_name or name
        module = types.ModuleType(module_name)
        module.__file__ = str(path)
        module.__package__ = ''
        # Present during exec (dataclasses look the module up), absent again if exec fails.
        previous = sys.modules.get(module_name)
        sys.modules[module_name] = module
        try:
            exec(compile(source, str(path), 'exec'), module.__dict__)
        except BaseException:
            restore = entry[1] if entry is not None else previous
            if restore is None:
                sys.modules.pop(module_name, None)
            else:
                sys.modules[module_name] = restore
            raise
        module.__source_digest__ = digest
        sys.modules[module_name] = module
        _BEHAVIOUR_MODULES[key] = (digest, module)
        return module


def _load_catalog(bundle_root, filename='ctt_workflows.py', attr='ctt_workflows'):
    """The catalogue engine is behaviour code: re-linked when its bytes change.

    Loaded from its path, never by a bare import. The module is not on sys.path in every
    caller - a benchmark arm loading the plugin into a host that does not put the bundle on
    sys.path raised "No module named 'ctt_workflows_md'" and the whole menu came back empty,
    which reads exactly like a model that refused to choose a workflow.
    """
    path = Path(bundle_root) / filename
    key = str(path.resolve())
    module_name = 'workflow_service_catalog_' + hashlib.sha256(key.encode()).hexdigest()[:12]
    module = _behaviour_module(attr, path, module_name)
    _CATALOG_MODULES[key] = (getattr(module, '__source_digest__', ''), module)
    return module

def _contract(bundle_root=None):
    """The contract module, loaded by path like the backends themselves."""
    path = Path(bundle_root or HERE) / 'catalog_contract.py'
    if not path.is_file():
        path = HERE / 'catalog_contract.py'
    return _load_catalog(path.parent, 'catalog_contract.py', 'catalog_contract')


def _load_local_policy(bundle_root):
    path = Path(bundle_root) / 'ctt_policy.py'
    if not path.is_file():
        path = HERE / 'ctt_policy.py'
    spec = importlib.util.spec_from_file_location('workflow_intent_policy', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _text(value):
    if isinstance(value, list):
        return ' '.join(str(v.get('text', '')) for v in value
                        if isinstance(v, dict) and v.get('type') == 'text')
    return value if isinstance(value, str) else ''


def _norm(value):
    text = unicodedata.normalize('NFKD', _text(value)).lower()
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


def _has(text, pattern):
    return re.search(pattern, str(text).lower()) is not None


def _active_intent(text):
    """Return normalized text for scale only; frame scope stays parser-owned."""
    return _norm(text)


def neutral_domain(text):
    """Fixed-label domain from the same local projection as the decision packet."""
    return classify_intent(text)[0]


def neutral_task_type(text):
    """Fixed-label task from the same local projection as the decision packet."""
    return classify_intent(text)[1]


def neutral_scale(text):
    return 'extensive' if _has(text, r'\b(comprehensive|extensive|multi-source|full report|systematic review)\b') else 'focused'


def neutral_artifact(text):
    """Fixed-label output artifact from the same projection as the packet."""
    return classify_intent(text)[2]



def resolve_catalog(data_root=None):
    """Which catalogue to read for THIS root: env switch, then that root's marker, then JSON.

    CTT_CATALOG is the documented switch, but a plugin only sees it when it inherits the
    launcher's environment, and a `hermes -p <profile> chat` child does not. The marker file
    gives the same switch a path a child process cannot lose. The env stays authoritative so
    rolling back remains a variable for anyone who can set one.

    The marker is read from the given root ONLY. An earlier version fell back to
    $HERMES_HOME/plugin-data/ctt when the given root had no marker, which let one root's
    configuration decide another's behaviour: a temporary test bundle loaded a catalogue from
    the real install, and the failure surfaced as a missing *_md.py file inside an unrelated
    test rather than as "this root has no catalogue chosen".

    Returns 'json' or 'markdown', or None when this root states no preference - the caller
    decides what its own default is, and None is distinguishable from a chosen value.
    """
    env = (os.environ.get('CTT_CATALOG') or '').strip().lower()
    if env in ('json', 'markdown'):
        return env
    if data_root is None:
        return None
    try:
        marker = Path(data_root) / 'catalog'
        if marker.is_file():
            value = marker.read_text(encoding='utf-8').strip().lower()
            if value in ('json', 'markdown'):
                return value
    except OSError:
        return None
    return None


class WorkflowService:
    """One task-scoped integration; all decisions arrive through real receipts."""

    def __init__(self, bundle_root=None, data_root=None, registry=None,
                 helper=None, secret_scope=None):
        self.bundle_root = Path(bundle_root or HERE).resolve()
        if data_root is None:
            raise ValueError('data_root (profile plugin-data/ctt) is required')
        self.data_root = Path(data_root).resolve()
        self.r = registry
        if self.r is not None:
            self.r.bind_catalog_root(self.bundle_root)
        self.helper = helper
        self.secret_scope = secret_scope
        # Two catalogs, one interface. CTT_CATALOG=markdown reads the plan from
        # workflows/*.md and the node tree (nodes/required/<id>/, nodes/optional/<id>/);
        # anything else keeps the JSON catalog. The
        # env switch exists so a benchmark arm can be run on either without editing code,
        # and so rolling back is a variable rather than a revert.
        # None means this root stated no preference; JSON is the documented default.
        source = resolve_catalog(self.data_root) or 'json'
        if self.r is not None:
            # One decision, shared: the runtime builds its own menus from the same source.
            self.r.catalog_source_name = source
        if source == 'markdown':
            module = _load_catalog(self.bundle_root, 'ctt_workflows_md.py', 'ctt_workflows_md')
            self.catalog = module.MarkdownCatalog(self.bundle_root / 'md-catalog')
            self.digest = module.digest
            self.catalog_source = 'markdown'
        else:
            module = _load_catalog(self.bundle_root)
            self.catalog = module.Catalog(self.bundle_root,
                                          lock_dir=self.data_root / "workflow-locks")
            self.digest = module.digest
            self.catalog_source = 'json'
        # A backend that implements part of the contract cannot be swapped for one that
        # implements all of it: the callers keep invoking the rest. Fail here, naming what is
        # missing, instead of far away inside a gate.
        _contract(self.bundle_root).check(self.catalog, self.catalog_source + ' catalogue')
        self.enums = dict(LOCAL_ENUMS)
        if helper is not None:
            supplied = getattr(helper, 'FEATURE_ENUMS', None)
            if isinstance(supplied, dict):
                self.enums.update(supplied)

    def _gate_descent(self, gate_id, tier, chosen, engine):
        """Advice for a gate choice: name the child options, never just "select again".

        Three separate sites returned `NEXT_GATE` - a bare instruction to call `select`
        again - after committing a gate. In each the caller had no way to learn that the
        parent id stops being eligible inside the child gate, so a recorded arm re-sent
        the parent id, took "not eligible", and abandoned the workflow. One helper keeps
        the advice honest everywhere.
        """
        if engine['kind'] == 'workflow':
            return NEXT_LEAF, None
        try:
            options = self.catalog.choice_options(self.catalog.menu(chosen, tier))
        except Exception:
            return NEXT_GATE % chosen, None
        if not options:
            return NEXT_GATE % chosen, None
        return (NEXT_GATE_WITH_OPTIONS % (chosen, ', '.join(sorted(options)), chosen)), options

    # --------------------------------------------------------------- internals
    def _pyramid(self, state):
        flow = state.get('pyramid') or {}
        if not flow.get('required'):
            raise ValueError('Legacy task keeps prior policy; begin new work for pyramid workflow')
        return flow

    def _tier(self, state):
        """The routed tier, derived conservatively when routing has not run yet.

        Selection used to refuse outright until `route` had recorded a tier, which
        turned an unrun routing step into a hard stop on authorized work: a recorded
        arm called `rank` first thing and got 'Usable routed tier required', then
        spent its remaining budget guessing. Derive the same value the router would
        have produced from the mission's own features, and keep `route` authoritative
        for anything stricter: a real route still cannot lower this.
        """
        tier = (state.get('workflow') or {}).get('tier')
        if tier in ('lite', 'standard', 'controlled'):
            return tier
        features = (state.get('workflow') or {}).get('intake_features') or {}
        policy = _load_local_policy(self.bundle_root)
        if not features:
            features = policy.task_features(state.get('goal', ''))
        return policy.tier_for(state)

    def _revision(self):
        return self.catalog._revision()

    def _candidate_dir(self, mission_id):
        return self.data_root / 'missions' / mission_id

    @staticmethod
    def _is_hash(value):
        return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None

    def _candidate_path(self, mission_id, proposal_hash):
        if not self._is_hash(proposal_hash):
            raise ValueError('Candidate needs a canonical proposal hash')
        return self._candidate_dir(mission_id) / (
            'workflow-candidate-' + proposal_hash + '.json')

    def _proposal_hash(self, record):
        value = record.get('proposal_hash')
        if not self._is_hash(value):
            value = self.catalog.propose(record['candidate'])['proposal_hash']
            record['proposal_hash'] = value
        return value

    def _load_candidate(self, mission_id, state=None):
        """Resolve candidate bytes from the authoritative frozen state."""
        if state is None and self.r is not None:
            state = self.r.get(mission_id)
        frozen = (state or {}).get('pyramid', {}).get('candidate') or {}
        proposal_hash = frozen.get('proposal_hash')
        path = (self._candidate_path(mission_id, proposal_hash)
                if self._is_hash(proposal_hash) else None)
        if path is None or not path.is_file():
            # Legacy states may predate content-addressed persistence. The
            # fixed alias is only accepted when it still hashes to the frozen
            # candidate; it is never authoritative on its own.
            path = self._candidate_dir(mission_id) / 'workflow-candidate.json'
        if not path.is_file():
            raise ValueError('No persisted workflow candidate for this task')
        record = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(record, dict) or not isinstance(record.get('candidate'), dict):
            raise ValueError('Persisted candidate is not canonical')
        candidate_hash = self.catalog.propose(record['candidate'])['candidate_hash']
        if record.get('candidate_hash') != candidate_hash:
            raise ValueError('Persisted candidate does not match its content')
        if self._is_hash(proposal_hash) and self._proposal_hash(record) != proposal_hash:
            raise ValueError('Persisted candidate does not match the frozen proposal')
        if frozen.get('id') and frozen['id'] != candidate_hash:
            raise ValueError('Persisted candidate does not match the frozen candidate')
        return record

    @staticmethod
    def _write_candidate_file(path, record):
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True)
        tmp = path.with_name(path.name + '.' + hashlib.sha256(text.encode()).hexdigest()[:8] + '.tmp')
        tmp.write_text(text, encoding='utf-8')
        tmp.replace(path)
        return path

    def _check_source_privacy(self, candidate):
        """Complete scoped secret discovery before candidate persistence/source."""
        known = set()
        if hasattr(self.secret_scope, 'items'):
            known.update(value for key, value in self.secret_scope.items()
                         if isinstance(value, str) and len(value) >= 4 and
                         re.search(r'secret|token|key|password|credential', str(key), re.I))
        # Reuse the authoritative runtime's complete, fail-closed discovery.
        if self.r is None:
            raise ValueError('source privacy requires scoped runtime authority')
        self.r.discover_secrets(candidate, known)
        reasons = self.catalog.source_privacy_reasons(candidate, known)
        if reasons:
            raise ValueError('source privacy refused: ' + '; '.join(reasons))

    def _save_candidate(self, mission_id, record):
        """Write only the immutable, content-addressed candidate copy."""
        self._check_source_privacy(record['candidate'])
        return self._write_candidate_file(
            self._candidate_path(mission_id, self._proposal_hash(record)), record)

    def _publish_candidate(self, mission_id, record, keep_hash):
        """Alias the accepted record for compatibility; prune unaccepted files."""
        self._write_candidate_file(
            self._candidate_dir(mission_id) / 'workflow-candidate.json', record)
        directory = self._candidate_dir(mission_id)
        for path in directory.glob('workflow-candidate-*.json'):
            match = re.fullmatch(r'workflow-candidate-([0-9a-f]{64})\.json', path.name)
            if match and match.group(1) != keep_hash:
                try:
                    path.unlink()
                except OSError:
                    pass

    def _features(self, state, *, gate_id=None, menu=None, workflow_id=None,
                  page=None, fit=False, metrics=None, revision=None):
        """Fixed-label feature contract; sanitize_evidence allowlists it locally."""
        policy_spec = _load_local_policy(self.bundle_root)
        text = _norm(policy_spec.intent_text(state.get('goal', '')))
        domain_label, task_label, artifact_label = classify_intent(state.get('goal', ''))
        active_text = _active_intent(text)
        workflow = state.get('workflow') or {}
        flags = dict(workflow.get('intake_features') or {})
        # Routed upward signals are authoritative changed evidence too. Retain
        # original intake flags monotonically; a later route cannot erase them.
        routed = workflow.get('features') or {}
        for name in ('needs_research', 'multi_step', 'external_effect', 'high_risk',
                     'ambiguous', 'verification_failed'):
            flags[name] = bool(flags.get(name) or routed.get(name))
        # Routing metadata must not erase separately requested actions merely
        # because the fixed-label projection has room for one artifact type.
        parsed = _intent_module().parse(state.get('goal', ''))
        requested = [frame for frame in parsed.frames
                     if frame.polarity == 'affirmative' and frame.mode == 'directive']
        if len(requested) > 1:
            flags['multi_step'] = True
        bound_revision = revision if revision is not None else self._revision()
        contract = {
            'phase': 'workflow_fit' if fit else 'workflow_gate',
            'gate_id': gate_id or (state.get('pyramid') or {}).get('gate_id') or 'root',
            'tier': self._tier(state),
            'domain': domain_label,
            'task_type': task_label,
            'artifact_type': artifact_label,
            'task_scale': neutral_scale(active_text),
            'revision': bound_revision,
            'workflow_revision': bound_revision,
            'intake_revision': int((state.get('workflow') or {}).get('intake_revision') or 0),
            'needs_research': bool(flags.get('needs_research')),
            'multi_step': bool(flags.get('multi_step')),
            'external_effect': bool(flags.get('external_effect')),
            'high_risk': bool(flags.get('high_risk')),
            'ambiguous': bool(flags.get('ambiguous')),
            'verification_failed': bool(flags.get('verification_failed')),
        }
        for name in ('domain', 'task_type', 'artifact_type'):
            if contract[name] not in self.enums.get(name, {contract[name]}):
                contract[name] = 'general' if name != 'artifact_type' else 'none'
        if menu:
            contract['menu_revision'] = menu['fingerprint']
            contract['source_count'] = len(menu['choices'])
        if workflow_id:
            contract['workflow_id'] = workflow_id
        if page:
            contract['page_id'] = page['page_id']
            contract['node_id'] = page['node_id']
        if fit:
            contract.pop('gate_id', None)
            contract['workflow_completion_fingerprint'] = self.r.workflow_completion_fingerprint(state)
            contract.pop('task_scale', None)
            contract['verification_fingerprint'] = self.r.verification_fingerprint(state)
            contract.pop('workflow_revision', None)
            contract.pop('ambiguous', None)
            contract.pop('verification_failed', None)
            verification = state.get('verification') or {}
            checks = verification.get('checks') or []
            gaps = verification.get('gaps') or []
            values = metrics or {}
            contract.update({
                'pass_count': sum(isinstance(c, dict) and c.get('verdict') == 'pass' for c in checks),
                'failure_count': sum(isinstance(c, dict) and c.get('verdict') == 'fail' for c in checks),
                'instruction_bytes_before': int(values.get('instruction_bytes_before', 0)),
                'instruction_bytes_after': int(values.get('instruction_bytes_after', 0)),
                'steps_before': int(values.get('steps_before', 0)),
                'steps_after': int(values.get('steps_after', 0)),
                'rework_count': int(values.get('rework_count', 0)),
                'quality_not_degraded': not any(isinstance(g, dict) and g.get('blocking', True) for g in gaps),
            })
        # The transport allowlist reads only the first 24 keys; never exceed it.
        return dict(list(contract.items())[:24])

    def _check_choice(self, result, phase, choice, *, menu=None, state=None):
        receipt = result.get('receipt') if isinstance(result.get('receipt'), dict) else {}
        if not result.get('ok') or result.get('decision') != choice:
            raise ValueError('No usable typed decision for this choice')
        if receipt.get('step') != phase or receipt.get('phase') != phase:
            raise ValueError('Receipt phase does not match the required decision')
        if receipt.get('inference_succeeded') is not True or receipt.get('decision_valid') is not True:
            raise ValueError('Receipt is not a valid real inference')
        if receipt.get('test_mode') is not False or result.get('test_mode') is not False:
            raise ValueError('Fixture/test-mode receipts cannot bind a workflow decision')
        if result.get('needs_review') or receipt.get('result', {}).get('needs_review'):
            raise ValueError('Low-confidence decision needs review; no selection')
        if not result.get('native_decisions'):
            raise ValueError('Native typed Decisions receipt required')
        if (receipt.get('native_decisions') is not True or receipt.get('network_called') is not True
                or receipt.get('http_status') != 200 or not str(receipt.get('actual_model') or '').strip()):
            raise ValueError('Receipt lacks native transport provenance')
        fingerprint = result.get('input_fingerprint')
        if not fingerprint or receipt.get('input_fingerprint') != fingerprint:
            raise ValueError('Receipt is not bound to the exact input fingerprint')
        return receipt, fingerprint

    def _refuse_rejected_retry(self, state, options, evidence, question_id, menu):
        """Do not spend another inference on an unchanged rejected packet.

        The mission journal is authoritative. This is a sequential retry guard,
        not a single-flight lock for calls already running concurrently.
        """
        fingerprint_fn = getattr(self.helper, 'choice_fingerprint', None)
        if not callable(fingerprint_fn):
            # Integration adapters may supply only a transport. Packet identity
            # still comes from this bundle's pure helper, never caller state.
            path = self.bundle_root / 'skills/ctt/decisions/decision_call.py'
            if not path.is_file():
                path = HERE / 'skills/ctt/decisions/decision_call.py'
            spec = importlib.util.spec_from_file_location('workflow_choice_identity', path)
            helper = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(helper)
            fingerprint_fn = helper.choice_fingerprint
        fingerprint = fingerprint_fn(options, evidence, 'workflow_gate', question_id)
        for row in self.r.journal(state['mission_id']):
            if row.get('kind') != 'decision':
                continue
            payload = json.loads(row['payload_json'])
            receipt = payload.get('receipt') or {}
            if (receipt.get('step') != 'workflow_gate' or receipt.get('phase') != 'workflow_gate'
                    or receipt.get('question_id') != question_id
                    or receipt.get('input_fingerprint') != fingerprint
                    or receipt.get('option_ids') != sorted(options)
                    or receipt.get('option_criteria') != options):
                continue
            try:
                self._check_binding(state, receipt, phase='workflow_gate', menu=menu)
            except ValueError:
                continue
            result = receipt.get('result') or {}
            choice = receipt.get('decision') or result.get('decision')
            normalized = {
                'ok': receipt.get('inference_succeeded') is True and receipt.get('decision_valid') is True,
                'decision': choice, 'needs_review': bool(receipt.get('needs_review') or result.get('needs_review')),
                'native_decisions': receipt.get('native_decisions'), 'test_mode': receipt.get('test_mode'),
                'input_fingerprint': fingerprint, 'receipt': receipt,
            }
            try:
                self._check_choice(normalized, 'workflow_gate', choice, menu=menu)
                if choice not in options:
                    raise ValueError('Typed decision is not an eligible menu choice')
            except ValueError:
                raise ValueError('Unchanged workflow packet was previously rejected; request_id=' +
                                 str(receipt.get('request_id', '')) + '; input_fingerprint=' + fingerprint +
                                 '. Gather changed evidence or report blocked; do not retry with a preferred label.')

    def _ensure_receipt(self, state, receipt):
        decisions = state.setdefault('decisions', [])
        request_id = receipt.get('request_id')
        if not request_id:
            raise ValueError('Receipt lacks a request_id')
        if not any(isinstance(d, dict) and d.get('request_id') == request_id for d in decisions):
            if self.r is None:
                raise ValueError('Runtime registry required to journal a receipt')
            state = self.r.append_decision(state['mission_id'], receipt)
        return state

    def _check_binding(self, state, receipt, *, phase, menu=None, selection=None):
        contract = receipt.get('feature_contract') or {}
        if contract.get('intake_revision') != int((state.get('workflow') or {}).get('intake_revision') or 0):
            raise ValueError('Receipt is bound to a stale intake revision')
        if phase == 'workflow_gate':
            if not menu:
                raise ValueError('Menu required to verify gate binding')
            if contract.get('revision') != menu['revision'] or contract.get('menu_revision') != menu['fingerprint']:
                raise ValueError('Receipt is bound to a stale menu or catalogue revision')
            if contract.get('gate_id') != menu['gate_id'] or contract.get('tier') != menu['tier']:
                raise ValueError('Receipt is bound to a stale gate or tier')
        else:
            if not selection:
                raise ValueError('Frozen selection required to verify fit binding')
            if contract.get('revision') != selection.get('revision') or contract.get('workflow_id') != selection.get('workflow_id'):
                raise ValueError('Receipt is bound to a stale workflow selection')

    # Pages whose product is a recorded review loop, and which loop key holds it. Listing them
    # here rather than special-casing one page id keeps the next review page from repeating the
    # defect: `review-output` cleared on its own delegation one page after `review-input` did,
    # and `review-process` did it again a page later. '*' means any loop key counts, because the
    # process review is the one whose example shape the guide leaves open.
    LOOP_PAGES = {'review-input': 'input', 'review-output': 'output', 'review-process': '*'}

    def _live_page_ids(self, workflow_id):
        """Every page id of a workflow, in walk order, read from the catalogue as it is now."""
        ids, page_id = [], None
        for _ in range(128):
            page = self.catalog.page(workflow_id, page_id)
            ids.append(page['page_id'])
            if page.get('terminal') or not page.get('next'):
                break
            page_id = page['next'][0]
        return ids

    def _adopt_or_refuse(self, state, selection, page, current):
        """Adopt a catalogue revision that moved under this mission, or leave it refused.

        The selection hash covers the workflow's page ids, so any catalogue change to that list
        strands every mission already walking it: the advance is refused on every page, forever,
        and the runtime keeps telling the agent to advance. That is a deadlock, not a guard - the
        guard exists so page *requirements* cannot shift mid-flight, and it was being used to
        freeze a mission that could never move again after `workflow-audit` was added to
        `fix-app`.

        Adoption is allowed only when the mission is still standing on a page that exists and
        its first page still exists, so the mission's position stays meaningful. Everything is
        recorded with both hashes and the added/removed page ids, so expanding the scope is
        auditable rather than silent. When the current page is gone there is nothing to stand
        on, and the refusal stays - now naming what changed and what to do.
        """
        workflow_id = selection.get('workflow_id')
        if not workflow_id:
            return state, selection, page
        try:
            live = self._live_page_ids(workflow_id)
            refreshed = self.catalog.page(workflow_id, current)
        except (ValueError, KeyError) as error:
            raise ValueError(
                'Selected workflow %r no longer offers page %r, so this mission cannot continue '
                'on it: %s. Compose a task-local procedure with ctt_workflow(action="compose"), '
                'or start a new mission whose selection matches the current catalogue.'
                % (workflow_id, current, error))
        before = list(selection.get('steps') or [])
        # Adoption exists for one situation: the catalogue's page list moved under the mission, so
        # the selection hash no longer matches even though nothing the mission read has changed.
        # When the list did NOT move there is no revision to adopt - the page body itself differs
        # from the one this mission selected, and that is the drift the frozen selection exists to
        # refuse. Adopting it silently let an advance proceed on material the run had already read:
        # a security test that edits a page title after reading it started passing the advance
        # instead of being refused, which is the self-certifying-read hole reopened from the side.
        if list(live) == before:
            raise ValueError(
                'Selected workflow content changed; selection is frozen. The workflow still lists '
                'the same %d pages, so this is not a catalogue revision - a page body differs from '
                'the one this mission selected. Restore the page, or select the workflow again so '
                'the run reads what it will be judged against.' % len(before))
        state = self.r.checkpoint(state['mission_id'], 'workflow_revision_adopt', {
            'workflow_id': workflow_id,
            'from_content_hash': selection.get('content_hash'),
            'content_hash': refreshed['content_hash'],
            'steps': live,
            'revision': refreshed.get('revision') or selection.get('revision'),
            'added_pages': [p for p in live if p not in before],
            'removed_pages': [p for p in before if p not in live],
            'adopted_at_page': current,
        }, event_key='catalog-adopt:%s' % refreshed['content_hash'])
        selection = dict(state['pyramid']['selection'])
        page = self._selected_page(state, current)
        return state, selection, page

    def _selection_steps(self, engine):
        """The page ids the goal counts, live from the catalogue when it can answer.

        The goal in the shim counts opened pages against
        `selection['steps']`; without it `total_pages` stays None and "enough
        pages" can never be met. `choose()` hands back the page list it saw at
        the time, but that list was frozen into mission state: a mission begun
        before a catalogue fix kept counting the old pages, so round 48 walked
        15 pages while `fix-app` had 16 and `workflow-audit` was never opened or
        reported missing. The catalogue is the authority for a workflow, so walk
        it now and fall back to the frozen list only when the walk fails - a
        composed plan has no catalogue entries at all, so its steps must stand.
        """
        if engine.get('kind') == 'workflow' and engine.get('workflow_id'):
            try:
                walked = [p.get('page_id')
                          for p in self._workflow_pages(engine['workflow_id'])]
            except ValueError:
                walked = []
            if walked:
                return walked
        steps = engine.get('steps')
        if isinstance(steps, list) and steps:
            return [s.get('page_id') if isinstance(s, dict) else s for s in steps]
        return []

    def _workflow_pages(self, workflow_id, start=None):
        pages, page_id = [], start
        while True:
            page = self.catalog.page(workflow_id, page_id)
            pages.append(page)
            if page['terminal'] or not page['next']:
                break
            page_id = page['next'][0]
            if len(pages) > 32:
                raise ValueError('Workflow page walk did not terminate')
        return pages

    def _guide_bytes(self, node_ids):
        total = 0
        for node_id in node_ids:
            node = self.catalog.node(node_id)
            total += len(node['guide'].encode('utf-8'))
            for source in node['sources']:
                total += len(source['content'].encode('utf-8'))
        return total

    def _metrics(self, state, selection=None):
        selection = selection or (state.get('pyramid') or {}).get('selection') or {}
        workflow_id = selection.get('workflow_id')
        if not workflow_id or not selection.get('first_page'):
            return {'instruction_bytes_before': 0, 'instruction_bytes_after': 0,
                    'steps_before': 0, 'steps_after': 0, 'rework_count': 0}
        try:
            pages = self._workflow_pages(workflow_id, selection['first_page'])
        except ValueError:
            pages = []
        all_nodes = [p['node_id'] for p in pages if p.get('node_id')]
        completed = (state.get('pyramid') or {}).get('completed_pages') or []
        read_nodes = [p.get('node_id') for p in completed if p.get('node_id')]
        progress = state.get('progress') or []
        rework = sum(1 for p in progress if isinstance(p, dict) and
                     str(p.get('result', '')).lower() in ('fail', 'replan', 'retry'))
        return {
            'instruction_bytes_before': self._guide_bytes(all_nodes),
            'instruction_bytes_after': self._guide_bytes(read_nodes),
            'steps_before': len(pages),
            'steps_after': len(completed),
            'rework_count': rework,
            'metric_kind': 'workflow_completion',
        }

    def _candidate_metrics(self, state, candidate):
        """Actual selected-versus-candidate material, not reported savings."""
        completion = self._metrics(state)
        sequence = list(candidate.get('node_sequence') or [])
        new_specs = [x for x in candidate.get('new_nodes') or []
                     if isinstance(x, dict) and x.get('node_id') not in sequence]
        return {'instruction_bytes_before': completion['instruction_bytes_before'],
                'instruction_bytes_after': self._guide_bytes(sequence) + sum(
                    len(str(x.get('guide', '')).encode('utf-8')) +
                    len(str(x.get('content', '')).encode('utf-8')) for x in new_specs),
                'steps_before': completion['steps_before'],
                'steps_after': len(sequence) + len(new_specs),
                'rework_count': completion['rework_count'],
                'metric_kind': 'candidate_material_comparison'}

    # ------------------------------------------------------------------ public
    def menu(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        tier = self._tier(state)
        gate_id = args.get('gate_id') or flow.get('gate_id') or 'root'
        if gate_id != (flow.get('gate_id') or 'root'):
            raise ValueError('Workflow gate is not the current gate')
        # A selected workflow has nothing left to choose, so the no-argument call must
        # deliver the current page body instead of a menu. Measured reason: the entry call
        # was a menu of 17 workflows on the first call and the page still cost a second
        # call, which is how a model that can already write the artifact stops calling at
        # all. Offering a choice that cannot be made is an interface defect, not guidance.
        selection = flow.get('selection')
        if selection:
            # current_page is the cursor. When it is absent the walk is not stranded - it has
            # either not started or finished - so fall back to the first page instead of
            # returning a menu with nothing in it. Measured: a selection with no cursor used
            # to return an empty option list, which is the same dead end the entry call was
            # meant to remove.
            current = flow.get('current_page') or selection.get('first_page')
            if current:
                page = self._selected_page(state, current)
                view = self._page_view(state, current, selection, flow, page)
                view['resumed_from'] = 'menu'
                return view
        menu = self.catalog.menu(gate_id, tier)
        options = self.catalog.choice_options(menu)
        return {'menu': menu, 'frozen': bool(flow.get('selection')),
                'options': options,
                'next': NEXT_GATE_WITH_OPTIONS % (gate_id, ', '.join(sorted(options)), gate_id)
                        if options else NEXT_GATE % gate_id}

    SELECTION_GUIDANCE = (
        'Main model: be meticulous, objective and critically skeptical of every ranking. '
        'Compare the preview against the original whole goal, outcomes, constraints and prerequisites. '
        'Read highest score first; when sufficiently suitable, choose and stop reading lower siblings. '
        'Rank is not proof of fit; if none fits, compose a task workflow from plan/nodes. '
        'For a chosen parent, rank only its own children and repeat. Advice failure never stops authorized work.'
    )

    def rank(self, state, args=None):
        """Score only the current sibling summaries without committing a choice."""
        args = args or {}
        state = self.r.get(state['mission_id'])
        flow, tier = self._pyramid(state), self._tier(state)
        if flow.get('selection'):
            raise ValueError(
                "A workflow is already selected - do not rank or select again. "
                'Call ctt_workflow(action="page") to read the current page, then '
                'ctt_workflow(action="next", page_id=<that page>) to advance.')
        gate = flow.get('gate_id') or 'root'
        if args.get('gate_id') and args['gate_id'] != gate:
            raise ValueError('Ranking is limited to the current sibling group')
        menu = self.catalog.menu(gate, tier)
        eligible = [c for c in menu['choices'] if c.get('eligible')]
        options, missing = {}, []
        for choice in eligible:
            try:
                options[choice['id']] = self.catalog.preview(gate, choice['id'], tier)['summary']
            except ValueError:
                missing.append(choice['id'])
        evidence = self._features(state, gate_id=gate, menu=menu)
        result = {}
        if not missing and callable(getattr(self.helper, 'rank_options', None)):
            try:
                result = self.helper.rank_options(options, evidence, mission_id=state['mission_id'], secret_scope=self.secret_scope)
            except (RuntimeError, OSError, ValueError):
                result = {}
        ranking = result.get('ranking') or []
        valid = (not missing and len(ranking) == len(eligible)
                 and {x.get('id') for x in ranking if isinstance(x, dict)} == {x['id'] for x in eligible})
        if not valid:
            ranking = [{'id': c['id'], 'score': None, 'confidence': None} for c in eligible]
            result = {}
        compact = [{'id': x['id'], 'score': x.get('score'), 'confidence': x.get('confidence'),
                    # The summary travels with the rank. A rank that returns only a hash left the
                    # main model nothing to read: rounds 66-73 ranked, found no preview text, and
                    # went straight to writing the artifact without ever opening a page.
                    'summary': options.get(x['id'], ''),
                    'pages': (self.catalog.preview(gate, x['id'], tier).get('steps')
                              if x['id'] in options else None)}
                   for x in ranking]
        receipt = result.get('receipt') or {}
        if receipt.get('request_id'):
            state = self._ensure_receipt(state, receipt)
        source = result.get('source') or 'unavailable'
        payload = {'gate_id': gate, 'ranking': compact, 'source': source,
                   'request_id': receipt.get('request_id', ''),
                   'input_fingerprint': result.get('input_fingerprint', ''),
                   'menu_fingerprint': menu['fingerprint'], 'revision': menu['revision'],
                   'intake_revision': state['workflow']['intake_revision']}
        state = self.r.checkpoint(state['mission_id'], 'workflow_ranking', payload)
        by_id = {x['id']: x for x in eligible}
        return {'ranking': [{**x, 'summary_source': by_id[x['id']].get('summary_source'),
                             'summary_hash': by_id[x['id']].get('summary_hash')} for x in compact],
                'selected': False, 'can_continue': True, 'source': source,
                'needs_review': bool(result.get('needs_review', True)),
                'missing_previews': missing, 'revision': menu['revision'],
                'menu_fingerprint': menu['fingerprint'], 'selection_guidance': self.SELECTION_GUIDANCE,
                'next': 'NEXT: read the summary on the first ranking entry. If it fits the whole goal, '
                        'select it by id with a one-line rationale; if it does not, read the next '
                        'summary, or compose. Do not write the artifact before a workflow is selected - '
                        'an unselected run has no plan and no reviews.',
                'state': state}

    def inspect(self, state, args=None):
        args = args or {}
        state = self.r.get(state['mission_id'])
        flow = self._pyramid(state)
        gate, tier = flow.get('gate_id') or 'root', self._tier(state)
        preview = self.catalog.preview(gate, args.get('choice_id'), tier)
        state = self.r.checkpoint(state['mission_id'], 'workflow_inspection', {
            'gate_id': gate, 'choice_id': preview['id'], 'summary_hash': preview['summary_hash'],
            'revision': preview['revision'], 'menu_fingerprint': preview['menu_fingerprint'],
            'intake_revision': state['workflow']['intake_revision']})
        return {**preview, 'selection_guidance': self.SELECTION_GUIDANCE, 'state': state}

    def select(self, state, args=None):
        args = args or {}
        current = self.r.get(state['mission_id'])
        if (current.get('delegate_reader') or {}).get('reader') or \
                str(current.get('parent_session_id') or '').strip():
            # A spawned child is a reader, not a mission owner. A child inherits the plugin and
            # runs in its own process, so it re-ran selection and walked a workflow of its own
            # (round 55's plan reviewer advanced creative-asset from `authority` all the way to
            # `workflow-audit` while the mission that spawned it waited for findings). The
            # notice alone does not stop that; this does. `parent_session_id` is the marker
            # that is already durable - `ensure` records it for every spawned child, and the
            # host leaves it empty for a top-level session.
            raise ValueError(
                'This session was spawned as an independent reader. Do not select or advance a '
                'workflow; answer the delegating request from the material you were given. '
                'If you need your own mission, the delegating agent must begin one explicitly.')
        if args.get('choice_id') is None:
            # Bare select is advisory: it can suggest, never freeze a winner.
            return self._legacy_select(current, {**args, 'advisory': True})
        menu = self.catalog.menu(current['pyramid']['gate_id'], self._tier(current))
        if args.get('revision') and args['revision'] != menu['revision']:
            raise ValueError('Inspected preview revision changed; inspect current source')
        if args.get('menu_fingerprint') and args['menu_fingerprint'] != menu['fingerprint']:
            raise ValueError('Inspected menu changed; inspect current source')
        if args.get('intake_revision') not in (None, current['workflow'].get('intake_revision')):
            raise ValueError('Intake revision changed during selection')
        return self._legacy_select(current, args)

    def _legacy_select(self, state, args=None):
        args = args or {}
        if self.r is None:
            raise ValueError('Workflow selection requires authoritative runtime state')
        state = self.r.get(state.get('mission_id'))
        if state is None:
            raise ValueError('Workflow task no longer exists')
        flow = self._pyramid(state)
        if flow.get('selection'):
            raise ValueError('Selected workflow revision is frozen')
        tier = self._tier(state)
        gate_id = args.get('gate_id') or flow.get('gate_id') or 'root'
        if gate_id != (flow.get('gate_id') or 'root'):
            raise ValueError('Workflow gate is not the current gate')
        menu = self.catalog.menu(gate_id, tier)
        options = self.catalog.choice_options(menu)
        if not options:
            raise ValueError('No usable workflow choices at this gate')
        if args.get('choice_id') is not None:
            # A main-owned choice is never a forged Decision receipt. The
            # registry rechecks the current menu, tier and exact source.
            choice = args['choice_id']
            reason = args.get('rationale')
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 1200:
                raise ValueError('Main choice needs a bounded non-empty rationale')
            if self.r.redact(reason) != reason:
                raise ValueError('Main choice rationale contains private material')
            if choice not in options:
                # Name the gate and the ids that would work: the two ways a caller
                # arrives here are a stale parent id and a typo, and both are recoverable
                # in one turn if the message says what is eligible.
                raise ValueError(
                    'Choice %r is not eligible at gate %r. Eligible choice ids there: %s. '
                    'A parent gate id is not eligible inside its own child gate - pick one '
                    'of the listed ids (or rank/inspect first).'
                    % (choice, gate_id, ', '.join(sorted(options)) or 'none'))
            engine = self.catalog.choose(gate_id, choice, tier)
            payload = {
                'request_id': '', 'choice_id': choice, 'kind': engine['kind'],
                'gate_id': gate_id, 'tier': tier, 'selection_source': 'main',
                'rationale': reason.strip(),
                'intake_revision': int(state.get('workflow', {}).get('intake_revision') or 0),
                'catalog_menu_fingerprint': menu['fingerprint'],
                'menu_fingerprint': menu['fingerprint'],
                'revision': engine['revision'],
                'content_hash': engine.get('content_hash', ''),
                'workflow_id': engine.get('workflow_id', ''),
                'first_page': engine.get('page_id', ''),
                'steps': self._selection_steps(engine),
            }
            state = self.r.checkpoint(state['mission_id'], 'workflow_choice', payload)
            # Descending into a gate replaces the question: the old choice_id is no
            # longer eligible there. A bare "call select again" made a recorded arm
            # repeat the parent id, take "not eligible", and abandon the workflow with
            # the artifact built - so name the options the new gate actually offers.
            descent = {}
            if engine['kind'] != 'workflow':
                # NEXT_GATE_WITH_OPTIONS takes three arguments: the gate, its options, and
                # the gate again for the example call. Passing two raised a TypeError that
                # the except below swallowed, so the hint silently fell back to the bare
                # "call select again" - the exact advice this branch exists to replace.
                try:
                    sub = self.catalog.menu(choice, tier)
                    opts = sorted(self.catalog.choice_options(sub))
                    descent = {'options': self.catalog.choice_options(sub),
                               'next': NEXT_GATE_WITH_OPTIONS % (
                                   choice, ', '.join(opts), choice)}
                except ValueError:
                    # a gate that has no readable menu is a real gap: say so rather than
                    # pretending the choice was fine
                    descent = {'options': {}, 'next': (
                        'NEXT: gate %s is now the current gate but its menu could not be '
                        'read; report that gap instead of repeating the parent choice.'
                        % choice)}
            return {'kind': engine['kind'], 'choice_id': choice, 'gate_id': gate_id,
                    'selection_source': 'main', 'inference_counted': False,
                    'revision': engine['revision'], 'content_hash': engine.get('content_hash', ''),
                    'workflow_id': engine.get('workflow_id', ''),
                    'first_page': engine.get('page_id', ''),
                    'next': (NEXT_LEAF if engine['kind'] == 'workflow'
                             else descent.get('next') or NEXT_GATE % choice),
                    'options': descent.get('options'),
                    'state': state}
        intent = _intent_module().parse(state.get('goal', ''))
        if intent.status != 'resolved':
            return {'needs_review': True, 'selected': False, 'suggested_choice': 'general' if 'general' in options else None,
                    'next': 'NEXT: main model chooses an eligible guide with rationale; retain the whole goal and all outcomes.',
                    'state': state}
        if len(options) == 1:
            # One eligible catalogue choice: code selects it. No invented
            # receipt and no fake inference; journal records the derivation.
            choice = next(iter(options))
            engine = self.catalog.choose(gate_id, choice, tier)
            if engine['revision'] != menu['revision'] or engine['menu_fingerprint'] != menu['fingerprint']:
                raise ValueError('Catalogue menu/revision changed during selection')
            fingerprint = menu['fingerprint']
            state = self.r.checkpoint(state['mission_id'], 'workflow_choice', {
                'request_id': '', 'choice_id': choice, 'kind': engine['kind'],
                'gate_id': gate_id, 'tier': tier, 'deterministic': True,
                'intake_revision': int(state.get('workflow', {}).get('intake_revision') or 0),
                'eligible_count': 1, 'no_inference': True,
                'menu_fingerprint': fingerprint,
                'catalog_menu_fingerprint': fingerprint,
                'revision': engine['revision'],
                'content_hash': engine.get('content_hash', ''),
                'workflow_id': engine.get('workflow_id', ''),
                'first_page': engine.get('page_id', ''),
                'steps': self._selection_steps(engine),
            })
            return {'kind': engine['kind'], 'choice_id': choice, 'gate_id': gate_id,
                    'menu_fingerprint': fingerprint,
                    'catalog_menu_fingerprint': fingerprint,
                    'revision': engine['revision'],
                    'workflow_id': engine.get('workflow_id', ''),
                    'first_page': engine.get('page_id', ''),
                    'content_hash': engine.get('content_hash', ''),
                    'deterministic': True, 'inference_counted': False,
                    'next': self._gate_descent(gate_id, tier, choice, engine)[0],
                    'options': self._gate_descent(gate_id, tier, choice, engine)[1],
                    'state': state}
        evidence = self._features(state, gate_id=gate_id, menu=menu)
        question_id = 'gate-' + re.sub(r'[^A-Za-z0-9_-]', '-', gate_id)[:24] + '-' + menu['fingerprint'][:12]
        if self.helper is None:
            return {'needs_review': True, 'selected': False,
                    'next': 'NEXT: Decision unavailable; main model chooses an eligible guide with rationale.',
                    'state': state}
        try:
            self._refuse_rejected_retry(state, options, evidence, question_id, menu)
        except ValueError as exc:
            if 'previously rejected' not in str(exc):
                raise
            return {'needs_review': True, 'selected': False,
                    'next': 'NEXT: main model chooses an eligible guide with rationale; do not repeat unchanged inference.',
                    'state': state}
        try:
            result = self.helper.choose_options(
                options=options, evidence=evidence, phase='workflow_gate',
                mission_id=state['mission_id'], secret_scope=self.secret_scope,
                question_id=question_id)
        except (RuntimeError, TimeoutError, OSError):
            return {'needs_review': True, 'selected': False,
                    'next': 'NEXT: Decision unavailable; main model chooses an eligible guide with rationale.',
                    'state': state}
        choice = result.get('decision')
        if not result.get('ok') or result.get('needs_review') or choice not in options:
            receipt = result.get('receipt') if isinstance(result.get('receipt'), dict) else {}
            if receipt.get('request_id'):
                state = self._ensure_receipt(state, receipt)
            return {'needs_review': True, 'selected': False,
                    'suggested_choice': choice if choice in options else None,
                    'next': 'NEXT: main model chooses an eligible guide with rationale; do not repeat unchanged inference.',
                    'state': state}
        receipt, fingerprint = self._check_choice(result, 'workflow_gate', choice, menu=menu)
        self._check_binding(state, receipt, phase='workflow_gate', menu=menu)
        state = self._ensure_receipt(state, receipt)
        if args.get('advisory') is True:
            return {'needs_review': False, 'selected': False,
                    'suggested_choice': choice, 'selection_source': 'decision',
                    'next': 'NEXT: main model selects an eligible guide with rationale; the recommendation is not a work veto.',
                    'state': state}
        engine = self.catalog.choose(gate_id, choice, tier)
        if engine['revision'] != menu['revision'] or engine['menu_fingerprint'] != menu['fingerprint']:
            raise ValueError('Catalogue menu/revision changed during selection')
        payload = {
            'request_id': receipt['request_id'], 'choice_id': choice,
            'kind': engine['kind'], 'gate_id': gate_id, 'tier': tier,
            'intake_revision': int(receipt.get('feature_contract', {}).get('intake_revision') or 0),
            'menu_fingerprint': fingerprint,
            'catalog_menu_fingerprint': menu['fingerprint'],
            'input_fingerprint': fingerprint,
            'revision': engine['revision'],
            'content_hash': engine.get('content_hash', ''),
            'workflow_id': engine.get('workflow_id', ''),
            'first_page': engine.get('page_id', ''),
            'steps': self._selection_steps(engine),
        }
        state = self.r.checkpoint(state['mission_id'], 'workflow_choice', payload)
        return {
            'kind': engine['kind'], 'choice_id': choice, 'gate_id': gate_id,
            'menu_fingerprint': fingerprint,
            'catalog_menu_fingerprint': menu['fingerprint'],
            'revision': engine['revision'],
            'workflow_id': engine.get('workflow_id', ''),
            'first_page': engine.get('page_id', ''),
            'content_hash': engine.get('content_hash', ''),
            'next': self._gate_descent(gate_id, tier, choice, engine)[0],
            'state': state,
        }

    @staticmethod
    def _rationale(args):
        """The bounded main-model reason, from whichever documented slot it is in.

        The schema exposes `payload` and `evidence` containers, so a caller holding a
        rationale puts it there. Reading only the top-level name rejected a recorded
        composition that did supply one under `payload`.
        """
        args = args if isinstance(args, dict) else {}
        for slot, key in ((args, 'rationale'), (args.get('payload'), 'rationale'),
                          (args.get('evidence'), 'rationale')):
            if not isinstance(slot, dict):
                continue
            value = slot.get(key)
            if isinstance(value, str) and value.strip() and len(value) <= 1200:
                return value
        raise ValueError('Composition requires a bounded main-model rationale '
                         '(put it in rationale, or in payload.rationale)')

    def compose(self, state, args=None):
        """Use a main-authored task procedure now; promotion is a separate act."""
        args = args or {}
        reason = self._rationale(args)
        state = self.r.get(state['mission_id'])
        plan = self.catalog.task_plan(args.get('title'), args.get('node_sequence'), args.get('new_nodes', []))
        if self.r.redact(plan) != plan or self.r.redact(reason) != reason:
            raise ValueError('Task guidance contains credential material or exceeds journal string bounds; keep permitted work in the main plan')
        first = self.catalog.task_page(plan)
        tier = self._tier(state)
        selected = {'workflow_id': first['workflow_id'], 'first_page': first['page_id'],
                    'content_hash': first['content_hash'], 'revision': first['revision'],
                    'scope': 'task_local', 'selection_source': 'main', 'request_id': '',
                    'tier': tier, 'intake_revision': state['workflow'].get('intake_revision', 0),
                    'steps': list(plan.get('sequence') or [])}
        state = self.r.checkpoint(state['mission_id'], 'workflow_composition', {
            'gate_id': state['pyramid']['gate_id'], 'tier': tier,
            'intake_revision': state['workflow'].get('intake_revision', 0),
            'rationale': reason.strip(), 'plan': plan, 'selection': selected})
        return {**selected, 'promoted': False, 'next': 'NEXT: read the first task-local node and work on all goal outcomes.', 'state': state}

    def _selected_page(self, state, page_id=None):
        flow = state['pyramid']
        selected = flow['selection']
        if selected.get('scope') == 'task_local':
            return self.catalog.task_page(flow['task_plan'], page_id)
        return self.catalog.page(selected['workflow_id'], page_id)

    def _selected_node(self, state, node_id):
        flow = state['pyramid']
        if flow['selection'].get('scope') == 'task_local':
            return self.catalog.task_node(flow['task_plan'], node_id)
        return self.catalog.node(node_id)

    def page(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        selection = flow.get('selection')
        current = flow.get('current_page')
        if not selection:
            # Nothing to read yet, and that is not an error the run has to pay for. A gate that
            # answers "refused" here stops authorized work to enforce a working style: measured
            # on round 83, the first refusal in a run cost it the whole task. Say what is true
            # and what to call, and leave the model free to keep going.
            return {'page': None, 'node': None,
                    'progress': {'step': None, 'total': None, 'remaining': None, 'done': False},
                    'note': ('No workflow is open yet, and nothing here is refused. Call '
                             'ctt_workflow(action="menu") for the families, select one, then '
                             'read its first page - or compose your own procedure with '
                             'action="compose" and follow that.'),
                    'next': 'NEXT: ctt_workflow(action="menu")', 'state': state}
        if not current:
            return {'page': None, 'node': None,
                    'progress': {'step': None, 'total': None, 'remaining': 0, 'done': True},
                    'note': ('Every page of this workflow has been read and the cursor is past '
                             'the end. Nothing is refused. What remains is the artifact itself.'),
                    'next': NEXT_DONE, 'state': state}
        requested = args.get('page_id')
        page = self._selected_page(state, current)
        if page['content_hash'] != selection.get('content_hash'):
            state, selection, page = self._adopt_or_refuse(state, selection, page, current)
            flow = state['pyramid']  # adoption rewrites the selection, so re-read it
            if page['content_hash'] != selection.get('content_hash'):
                raise ValueError('Selected workflow content changed; selection is frozen')
        node = self._selected_node(state, page['node_id'])
        state = self.r.checkpoint(state['mission_id'], 'workflow_page_read', {
            'page_id': current, 'node_id': node['node_id'],
            'content_hash': page['content_hash'],
            'source_ids': node['source_ids'],
        })
        redoubt = (self._redirect_note(requested, current)
                   if requested and requested != current else None)
        return self._page_view(state, current, selection, flow, page, node, note=redoubt)

    def _redirect_note(self, requested, current):
        """Words for a call that named the wrong page.

        Round 83 measured this exact path: the model read `references/01-gate.md` in a status
        dump, asked for it, and got `{"ok": false, "error": "Only the current workflow page may
        be read"}`. It had no way to see what "current" was, so it abandoned the workflow, tried
        to read the brief through a shell, hit an unrelated kernel fault, and ended the run at
        53s with no artifact. A refusal the model cannot see around is a gate, and no gate may
        halt authorized work. It is handed the open page instead, and told what it asked for.
        """
        return ("You asked for %r. That page is not the one that is open, so you were not "
                "refused - you were given the open one, %r, which is what the workflow "
                "reaches at this step. Read it, act on it with real tools, then advance: the "
                "next page arrives with the advance." % (requested, current))

    def _page_view(self, state, current, selection, flow, page, node=None, note=None):
        """Assemble the page payload WITHOUT recording a read.

        page() checkpoints `workflow_page_read` and then calls this; next() calls this
        directly for the following page so the body travels with the advance. Separating the
        two is the point: delivery and the record of delivery must not be the same act. A
        next() that also wrote `workflow_page_read` would rebuild the self-certifying signal
        this change exists to remove - the cursor would mark a page read in the same call
        that moved past the previous one, so the model could walk the whole workflow without
        any page body ever reaching it.
        """
        node = node or self._selected_node(state, page['node_id'])
        safe_page = {k: v for k, v in page.items() if k != 'guide'}
        # The guide carries its own position in its first line, the way a numbered file
        # does. A driver that reads only the beginning of a payload then still learns the
        # total and that it is not finished; a driver that reads the whole thing loses
        # nothing. Measured: the same driver walked thirteen plain files headed
        # "# Step N of 13" and stopped after one runtime page that did not say so inline.
        # page dicts from _selected_page do not carry index/total; the plan does. Fall back
        # to the plan so a page never reports "Step 0 of 0", which reads as "no obligation".
        # Walk the plan through the catalogue's public page() until it is terminal, rather
        # than reaching for _workflow: the JSON catalogue has no _workflow and the resulting
        # exception was swallowed into an empty step list, so every page on that catalogue
        # reported "Step 0 of 0" - a heading that says there is no obligation at all.
        total, index = page.get('total'), page.get('index')
        if not isinstance(total, int) or not isinstance(index, int):
            seq, seen = [], set()
            try:
                wid = selection.get('workflow_id')
                cursor = (flow.get('task_plan') or {}).get('steps', [{}])[0].get('page_id') \
                    if selection.get('scope') == 'task_local' else None
                if selection.get('scope') == 'task_local':
                    seq = [s.get('page_id') for s in
                           ((flow.get('task_plan') or {}).get('steps') or [])]
                else:
                    step = self.catalog.page(wid, None)
                    while step and step.get('page_id') not in seen:
                        seq.append(step['page_id'])
                        seen.add(step['page_id'])
                        nxt = (step.get('next') or [None])[0]
                        if not nxt:
                            break
                        step = self.catalog.page(wid, nxt)
            except Exception:
                seq = []
            total = page.get('total') if isinstance(page.get('total'), int) else len(seq)
            index = page.get('index') if isinstance(page.get('index'), int) else (
                seq.index(current) if current in seq else None)
        # A composed task-local plan is the session's own, and its guide travels verbatim:
        # prepending a catalogue step heading to it would rewrite guidance the session wrote.
        # A recorded test asserts the node guide arrives unmodified, and it is right to.
        heading = ''
        if selection.get('scope') != 'task_local' and isinstance(index, int) and total:
            heading = '# Step %d of %d: %s\n\n' % (index + 1, total, node['node_id'])
        # The banner goes at the top of the page body itself, not in the brief and not only in
        # the open-page note. The note fires once per turn and a whole run is one turn; the
        # body is what arrives when the model actually calls page(). Measured on round 82:
        # with no banner the run read zero pages and wrote NONE_OPENED, and the note it never
        # received could not have helped it. A rule stated where the page begins is read by any
        # driver that reads the page at all.
        # Catalogue pages only: a composed task-local guide travels verbatim, and a recorded
        # test asserts exactly that, so a heading or banner prepended there would rewrite
        # guidance the session wrote itself.
        if selection.get('scope') != 'task_local':
            heading = 'MUST READ ALL PAGE BEFORE READ NEXT PAGE\n\n' + heading
        for k in ('title', 'summary', 'version', 'kind', 'executable', 'guide', 'source_ids'):
            if k not in node:
                raise ValueError('selected node is missing %s' % k)
        safe_node = {
            'node_id': node['node_id'], 'title': node['title'],
            'summary': node['summary'], 'version': node['version'],
            'kind': node['kind'], 'executable': node['executable'],
            'guide': heading + node['guide'], 'source_ids': node['source_ids'],
            'sources': [{'path': s['path'], 'sha256': self.digest(s['content'])}
                        for s in node['sources']],
        }
        # The goal travels with the page body, not only in the once-per-turn note. A run
        # calls page() every time it reads a requirement, and the requirement it most needs
        # to see is what is still owed: pages, then tier 1, then depth. Reported by the module
        # that computes it so the grade reading has one implementation, not two.
        try:
            goal = self.r.goal_progress(state, current)
        except Exception as exc:  # never let a broken goal read as a correct terse one
            goal = {'goal_met': False, 'goal': 'unavailable',
                    'trigger': 'The goal could not be computed (%r); finish the pages and the '
                               'tier-1 grading before you stop.' % (exc,)}
        out = {'page': safe_page, 'node': safe_node,
               'progress': {'step': (index + 1) if isinstance(index, int) else None,
                            'total': total,
                            'remaining': max(0, total - ((index + 1) if isinstance(index, int) else 0)),
                            'done': bool(page.get('terminal')),
                            'pages_done': goal.get('pages_done'),
                            'tier1': goal.get('tier1'), 'tier1_met': goal.get('tier1_met'),
                            'tier1_open': goal.get('tier1_open'),
                            'tier2': goal.get('tier2'), 'tier2_met': goal.get('tier2_met'),
                            'tier3': goal.get('tier3'), 'tier3_met': goal.get('tier3_met'),
                            'goal_met': goal.get('goal_met'), 'goal': goal.get('goal')},
               'goal': goal,
               'next': page_advance_hint(current, page.get('next'),
                                        (index + 1) if isinstance(index, int) else None,
                                        total), 'state': state}
        if note:
            # Only present when the call named something other than the open page. Absent, not
            # null, so a driver that has never seen one is not taught that a note is normal.
            out['note'] = note
        if node['node_id'] in ('review-input', 'review-output'):
            # Guidance that says "state the remit clearly" is guidance the mission owner has to
            # compose from, and a composed brief is where the abstentions come from. Measured on
            # r79/village, both input loops, verbatim:
            #   "Reviewer said it lacked output evidence although its remit was input review only."
            #   "Reviewer conflated criteria review with artifact done-review."
            # The page has said for rounds that the reviewer judges the criteria and not the
            # artifact, in as many words. So the text is not what was missing - the composition was.
            # The plugin builds the brief now, from this mission's own criteria and brief, and the
            # model pastes a value instead of writing one.
            out['review_brief'] = self._review_brief(state, node['node_id'])
        return out

    def _review_brief(self, state, node_id):
        """The delegated reviewer's goal, ready to paste. Text, not a template to fill in.

        Two independent readers found this brief incomplete, and both were right. The input brief
        told the reviewer it was "not approving or rejecting anything" while the plan needs the set of
        criteria the build will be judged against - so a careful reviewer obeyed and produced no
        accepted set, and `tier1` then had nothing to cost verdicts against. And the output brief said
        to read "the artifact and the render named below" without naming either.
        """
        plan = state.get('plan') or {}
        criteria = plan.get('criteria') or []
        lines = []
        for c in criteria:
            if isinstance(c, dict):
                lines.append("- [%s] tier %s: %s" % (c.get('id'), c.get('tier', 1),
                                                     c.get('statement') or c.get('text') or ''))
        listed = '\n'.join(lines) or '- (no criteria are written yet)'
        artifact = (plan.get('artifact') or plan.get('artifact_path')
                    or '<the artifact path, or "none yet" for a criteria review>')
        brief = plan.get('brief') or plan.get('request') or '<the request as the user wrote it>'
        if node_id == 'review-input':
            return (
                "You are a reader, not the mission owner. You have no CTT tools and need none. There "
                "is no artifact yet and none is expected: do not ask for one and do not review one. "
                "Do not call any tool - everything you need is below.\n\n"
                "Your subject is the criteria and nothing else: are they complete, correct, free of "
                "duplication, and do they measure what the brief asks for? **You decide which of them "
                "are accepted** - that decision is what the build gets judged against, so returning an "
                "empty set is a refusal to do the review.\n\n"
                "Return only this JSON:\n"
                '{"criteria_review":{"accepted":[{"id":"<id>","tier":1,"statement":"<as accepted>"}],'
                '"dropped":["<ids you refuse, with the reason in fix>"],'
                '"added":[{"id":"<new id>","tier":1,"statement":"<criterion you require>"}],'
                '"fix":[{"id":"<id>","why":"<what is wrong>"}],'
                '"redundant":[{"id":"<id>","with":"<other id>"}],'
                '"missing":[{"what":"<missing requirement>","why":"<why>"}],'
                '"notes":"<anything else>"}}\n\n'
                "The request, as the user wrote it:\n" + brief + "\n\n"
                "Criteria as written (verbatim):\n" + listed)
        return (
            "You are a reader, not the mission owner. You have no CTT tools and need none: read the "
            "artifact at the path below and any render beside it, nothing else, and do not call any "
            "tool that changes anything.\n\n"
            "For each criterion return a verdict, and say where on the artifact you saw it. A verdict "
            "is text in your reply; it needs no interface. The word `met` means met and nothing else "
            "does: if you cannot show it, the verdict is `not met` or `unverified`, not a synonym.\n\n"
            "Return only this JSON:\n"
            '{"grades":[{"id":"<id>","verdict":"met|not met|unverified",'
            '"evidence":"<what you saw and where>"}],"notes":"<anything else>"}\n\n'
            "Artifact (path):\n" + artifact + "\n\n"
            "The request, as the user wrote it:\n" + brief + "\n\n"
            "Criteria to grade (verbatim):\n" + listed)

    def next(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        selection = flow.get('selection')
        if not selection:
            return {'page': None, 'node': None, 'page_id': None, 'current_page': None,
                    'allowed_next': [], 'source_tool_call_ids': [], 'acted': False,
                    'note': ('No workflow is open, so there is nothing to advance past. Nothing '
                             'is refused. Call ctt_workflow(action="menu") and select one, or '
                             'compose your own procedure with action="compose".'),
                    'next': 'NEXT: ctt_workflow(action="menu")', 'state': state}
        current = flow.get('current_page')
        if not current or flow.get('read_page') != current:
            # Advancing past a page that has not been read yet is a mistake, not a refusal:
            # hand back the page that is open and say so. Round 83 cost a whole run to a
            # refusal of exactly this class, and a gate that halts authorized work to enforce
            # a reading order is the thing this change removes.
            page = self._selected_page(state, current) if current else None
            if not page:
                return {'page': None, 'node': None, 'page_id': None, 'current_page': None,
                        'allowed_next': [], 'source_tool_call_ids': [], 'acted': False,
                        'note': ('The cursor is past the end of this workflow. Nothing is '
                                 'refused. What remains is the artifact itself.'),
                        'next': NEXT_DONE, 'state': state}
            node = self._selected_node(state, page['node_id'])
            return self._page_view(state, current, selection, flow, page, node,
                                   note=('You advanced before this page had been read, so the '
                                         'cursor has not moved and the open page is below. Read '
                                         'it, act, then advance again. Nothing was refused.'))
        page = self._selected_page(state, current)
        if page['content_hash'] != selection.get('content_hash'):
            state, selection, page = self._adopt_or_refuse(state, selection, page, current)
            flow = state['pyramid']  # adoption rewrites the selection, so re-read it
            if page['content_hash'] != selection.get('content_hash'):
                raise ValueError('Selected workflow content changed; selection is frozen')
        allowed = list(page['next'])
        note = None
        if args.get('next_page') and args['next_page'] not in allowed:
            # Same class of defect as the page() refusal, and the same measured cost: a model
            # that names a successor this page does not declare is handed an error it cannot
            # see around, and the run pays a turn for it. It is not skipping the workflow - the
            # cursor simply follows the successor the page actually declares, and it is told.
            note = ("You asked to advance to %r; this page declares %s. Nothing was refused - "
                    "the cursor followed the declared successor."
                    % (args['next_page'], ', '.join(allowed) or 'nothing'))
            following = allowed[0] if allowed else None
        elif args.get('next_page'):
            following = args['next_page']
        elif len(allowed) == 1:
            following = allowed[0]
        elif not allowed:
            following = None
        else:
            # A real branch needs the model's judgement, and judgement is not something a gate
            # can supply. Answer with the choice instead of an error: the cursor stays put, the
            # page stays open, and the artifact can still be written while it decides.
            return {'page_id': current, 'current_page': current,
                    'allowed_next': allowed, 'source_tool_call_ids': [], 'acted': False,
                    'note': ("Page %r declares more than one successor: %s. Name one with "
                             "next_page on your next call. Nothing is refused and the cursor "
                             "has not moved." % (current, ', '.join(allowed))),
                    'next': ('NEXT: ctt_workflow(action="next", page_id=%r, '
                             'next_page=<one of %s>, source_tool_call_ids=[...])'
                             % (current, ', '.join(allowed))),
                    'state': state}
        sources = args.get('source_tool_call_ids') or []
        # An advance with no observed source is a page the run passed through without acting
        # on it. That is not refused here: refusing would halt authorized work to enforce a
        # working style, and the guide already says in words that a page read and not acted on
        # is not a page done. It is recorded instead, so the completion predicate can see it.
        payload = {'page_id': current, 'node_id': page['node_id'], 'next_page': following,
                   'source_tool_call_ids': sources, 'acted': bool(sources),
                   'content_hash': page['content_hash']}
        state = self.r.checkpoint(state['mission_id'], 'workflow_advance', payload)
        out = {'page_id': current, 'current_page': following,
               'allowed_next': allowed, 'source_tool_call_ids': sources,
               'acted': bool(sources),
               'next': NEXT_ADVANCE if following else NEXT_DONE, 'state': state}
        if note:
            out['note'] = note
        # A review page advanced with no review recorded is the same failure as a page advanced with
        # no tool call: the walk moves and nothing behind it did the page's work. Measured on three
        # topics: the reviewer was spawned, abstained, and the arm advanced anyway - so the artifact
        # was delivered having never been graded by anyone but its builder.
        #
        # Not refused, for the reason the auto-advance path gives: refusing halts authorized work to
        # enforce a working style. Said instead, in the response the model reads, with the gate that
        # will fail named - because the gate is what withholds completion, and it says the same thing.
        loop_key = self.LOOP_PAGES.get(page['node_id'])
        if loop_key:
            loops = (state.get('plan') or {}).get('review_loops') or {}
            if loop_key == '*':
                recorded = [v for v in loops.values()
                            if isinstance(v, dict) and isinstance(v.get('loops'), list) and v['loops']]
            else:
                value = loops.get(loop_key)
                recorded = value.get('loops') if isinstance(value, dict) else None
            if not recorded:
                warning = ('This page records a %s review and none is recorded, so this advance '
                           'moves the walk without doing the page: the completion gate fails on '
                           'review_loops until an independent reviewer returns verdicts, and a '
                           'delivery with none is an artifact graded only by its builder.'
                           % ('input' if loop_key == 'input' else 'output' if loop_key == 'output'
                              else 'process'))
                out['note'] = (out.get('note') + ' ' + warning) if out.get('note') else warning
        # Deliver the following page's body in the same response. Measured reason: the model
        # read 1-2 pages of 7-15 and then acted or stopped, because every page cost a second
        # round-trip through page() after the advance. Collapsing advance+body into one
        # response removes that round-trip without adding a gate: nothing here refuses work,
        # and a model that ignores the body still advances exactly as before.
        #
        # Deliberately built by _page_view, not page(): page() checkpoints
        # `workflow_page_read`, and writing that here would mark the next page read in the
        # same call that moved the cursor, restoring the self-certifying signal.
        #
        # Amended: that reasoning only holds while the body can fail to arrive. Once the
        # view is assembled it IS delivered in this same response, so recording the read is
        # truthful - the page text reached the model. Measured on round33: authority was
        # read twice and policy twice (identical payloads, 12.4KB and 4.1KB), because the
        # model had to call page() to get a read on the record for a body it already held.
        # 53KB of the run's 97KB of tool output was that duplication. The checkpoint is
        # written only inside the try, after `following_page` is populated, so a page whose
        # body could not be assembled stays unread and still has to be fetched with page().
        if following:
            try:
                nxt = self._selected_page(state, following)
                if nxt['content_hash'] == selection.get('content_hash'):
                    out['following_page'] = self._page_view(
                        state, following, selection, self._pyramid(state), nxt)
                    nxt_node = self._selected_node(state, nxt['node_id'])
                    state = self.r.checkpoint(state['mission_id'], 'workflow_page_read', {
                        'page_id': following, 'node_id': nxt_node['node_id'],
                        'content_hash': nxt['content_hash'],
                        'source_ids': nxt_node['source_ids'],
                        'delivered_with': 'workflow_advance',
                    })
                    out['state'] = state
            except Exception:
                # A body that cannot be assembled must never fail the advance: the cursor has
                # already moved and the model can still call page() itself.
                pass
        return out

    # What each page's work looks like from the outside. A page is not cleared by a
    # sentence saying it was done; it is cleared by the tool call that did it. This is the
    # difference between guidance the model may read and guidance the runtime can verify.
    # Keys are node ids; values are the tool names whose observed call discharges that page.
    PAGE_EVIDENCE = {
        # Pages cleared by reading alone. No tool call discharges them, so they never
        # auto-advance: the model must record them, and inventing evidence for them would
        # be worse than leaving them open.
        'authority': (), 'contract': (), 'policy': (), 'design-visual': (),
        'design-projection': (), 'marketing': (), 'json-contract': (),

        # A page is cleared by the shape of call that does its work, never by `ctt_task`.
        # ctt_task is status/inspect/begin as well as checkpoint, so counting it would
        # advance a page on a bookkeeping call that produced nothing.
        'research': ('web_search', 'web_extract'),
        'research-unavailable': ('web_search', 'web_extract'),
        'source-work': ('read_file', 'search_files'),
        'design-plan': ('write_file', 'patch'),          # the plan IS a file
        'review-input': ('delegate_task',),               # an independent reader
        'build': ('write_file', 'patch', 'execute_code'),
        'build-write': ('write_file', 'patch', 'execute_code'),
        'data-work': ('execute_code', 'terminal'),
        'debugging': ('terminal', 'execute_code'),
        'review-output': ('delegate_task', 'vision_analyze'),
        'review-visual': ('terminal', 'execute_code'),    # the render, not a read of source
        'review-process': ('delegate_task',),
        'reflection': ('ctt_task',),
        'delivery': ('write_file', 'ctt_task'),
        'delivery-emit': ('ctt_task',),
        'workflow-audit': ('write_file', 'ctt_task'),
    }

    def observe_evidence(self, state, tool_name, tool_call_id=None):
        """Advance a page whose work the runtime just watched happen.

        The failure this closes: a run reads a page, does the work the page asked for inside
        a tool call, and then keeps working instead of recording the advance. The page stays
        open, the next page is never read, and the walk silently ends where the tool loop
        stopped - not where the guidance stopped. Four benchmark rounds ended that way.

        This does not gate anything and it does not judge quality: it records a page as
        reached when the evidence it asks for exists, so the cursor moves on its own and
        there is no longer a place to stand still. A page with no tool-shaped evidence
        (authority, contract, policy, the design pages) is left open - those are cleared by
        reading, and the model is told to clear them itself.

        Returns the new state, or None when nothing advanced.
        """
        flow = self._pyramid(state)
        selection = flow.get('selection') or {}
        current = flow.get('current_page')
        if not current or not selection:
            return None
        try:
            page = self._selected_page(state, current)
        except Exception:
            return None
        node_id = page.get('node_id')
        wanted = self.PAGE_EVIDENCE.get(node_id)
        if not wanted:
            return None
        if tool_name not in wanted:
            return None
        # A page whose product is a record must not clear on the call that merely starts the
        # work. `review-input` was discharged by `delegate_task` itself, so the independent
        # review the page exists to obtain was never written down and the walk moved on:
        # mission m-55ab63fa1e69 lists review-input in completed_pages with plan.review_loops
        # null. `review-output` then did the same thing in the same mission - it is in
        # completed_pages with plan.review_loops holding only `input` and no reviewer, so the
        # artifact was never graded by anyone but its builder. Spawning a reviewer is the
        # beginning of these pages' work, not its evidence. This withholds only the
        # auto-advance - an explicit `next` is still the model's call, which is what keeps
        # ordinary walks that never record loops working.
        loop_key = self.LOOP_PAGES.get(node_id)
        if loop_key:
            loops = (state.get('plan') or {}).get('review_loops') or {}
            if loop_key == '*':
                recorded = [value for value in loops.values()
                                            if isinstance(value, dict) and isinstance(value.get('loops'), list)
                                            and value['loops']]
            else:
                value = loops.get(loop_key)
                recorded = value.get('loops') if isinstance(value, dict) else None
            if not recorded:
                return None
        # already recorded? advancing twice would skip a page.
        for done in flow.get('completed_pages') or []:
            if done.get('page_id') == current:
                return None
        allowed = list(page.get('next') or [])
        if len(allowed) > 1:
            return None          # a branch needs the model's choice, not ours
        following = allowed[0] if len(allowed) == 1 else None
        terminal = bool(page.get('terminal')) or following is None
        sources = [str(tool_call_id)] if tool_call_id else []
        payload = {
            'page_id': current, 'node_id': node_id, 'next_page': following,
            'source_tool_call_ids': sources,
            'content_hash': page.get('content_hash'),
            'auto': 'evidence',
        }
        if terminal:
            # The last page finishing is the walk finishing. Say so in the record rather
            # than leaving a bare null that reads the same as "the cursor was lost".
            payload['walk_complete'] = True
        try:
            return self.r.checkpoint(state['mission_id'], 'workflow_advance', payload)
        except Exception:
            return None

    def _progress_review(self, state, payload, flow, selection, completed):
        """A review that is possible mid-walk, and that can never be mistaken for closing.

        Kept deliberately weaker than final review in exactly one way and no other: it does
        not require the walk to be finished or verification to have passed. Everything that
        makes a review mean something - real findings, provenance, bounded rationale, secret
        redaction, a content hash binding it to the state it saw - is enforced identically.
        That is the difference between "easier to run" and "weaker when it runs".
        """
        reviewed = [str(p.get('page_id') or '') for p in completed]
        reviewed = [p for p in reviewed if p]
        pending = flow.get('current_page')
        action = str(payload.get('action') or 'continue')
        if action not in ('continue', 'revise'):
            raise ValueError(
                'A progress review may only continue or revise; %r is a final-review action '
                'and requires a finished walk with passing verification' % (action,))
        rationale = str(payload.get('rationale') or '').strip()
        if not rationale:
            raise ValueError('A progress review needs a bounded rationale')
        raw_findings = payload.get('findings') or []
        if not isinstance(raw_findings, list):
            raise ValueError('Progress review findings must be a bounded list')
        findings = []
        for finding in raw_findings:
            if not isinstance(finding, dict):
                raise ValueError('Malformed progress review finding')
            sources = list(finding.get('source_tool_call_ids') or [])
            if not sources:
                raise ValueError(
                    'Every progress-review finding must cite the observed call that showed '
                    'it; a finding without provenance is an opinion')
            findings.append({'weakness': str(finding.get('weakness') or ''),
                             'change': str(finding.get('change') or ''),
                             'source_tool_call_ids': sources})
        sources = list(payload.get('source_tool_call_ids') or [])
        narrative = json.dumps({'rationale': rationale, 'findings': findings},
                               ensure_ascii=False, sort_keys=True)
        if self.r.redact(narrative) != narrative:
            raise ValueError('progress review narrative contains private secret credential material')
        binding = {'workflow_id': selection['workflow_id'],
                   'revision': selection['revision'],
                   'intake_revision': int(state.get('workflow', {}).get('intake_revision') or 0),
                   'level': 'progress',
                   'reviewed_page_ids': reviewed,
                   'pending_page': pending}
        content_hash = self.r.review_content_hash(state['mission_id'], {
            'action': action, 'rationale': rationale, 'findings': findings,
            'source_tool_call_ids': sources, 'level': 'progress', **binding})
        record = {'level': 'progress', 'action': action, 'rationale': rationale,
                  'findings': findings, 'source_tool_call_ids': sources,
                  'close_eligible': False, 'content_hash': content_hash,
                  'request_id': 'progress-review-' + content_hash[:32], **binding}
        state = self.r.checkpoint(state['mission_id'], 'workflow_progress_review', record)
        return {'action': action, 'authority': 'progress_review', 'level': 'progress',
                'close_eligible': False,
                'request_id': record['request_id'], 'content_hash': content_hash,
                'reviewed_page_ids': reviewed, 'pending_page': pending,
                'state': state}

    def review(self, state, args=None):
        """Main-owned bounded review: no model vote, no fit receipt, no fake pass."""
        args = args or {}
        payload = args.get('payload') if isinstance(args.get('payload'), dict) else args
        flow = self._pyramid(state)
        selection = flow.get('selection') or {}
        if not selection:
            raise ValueError('No workflow selected yet')
        # Two levels, and only the second one gates anything. Measured reason: the single
        # slot below required a finished walk AND a passing verification, and across 252
        # missions it fired once - because a truncated walk can satisfy neither. A review
        # that can only happen after everything is already over reviews nothing.
        #
        # A progress review needs only a selection and one completed page. It is recorded as
        # `workflow_progress_review`, never as `workflow_review`, so it cannot be mistaken
        # for the final one, cannot satisfy close, and cannot overwrite flow['review'].
        level = str(payload.get('level') or 'final').strip().lower()
        if level == 'progress':
            completed = list(flow.get('completed_pages') or [])
            if not completed:
                raise ValueError(
                    'A progress review needs at least one completed page; nothing has been '
                    'done yet, so there is nothing to review. Read and act on a page first.')
            return self._progress_review(state, payload, flow, selection, completed)
        if flow.get('current_page') is not None or not flow.get('completed_pages'):
            raise ValueError('Complete all workflow pages before main review')
        verification = state.get('verification') or {}
        if verification.get('result') != 'pass':
            raise ValueError(
                'All %d pages are complete, but there is no passing verification on record, so '
                'a review now would be an unverified claim. Record one first: '
                'ctt_task(action="verify", payload={"result": "pass", "checks": [{"criterion_id": '
                '<the criterion this check settles>, "verdict": "pass", "source_tool_call_id": '
                '<id of a tool call that ran a check>}]}), then call '
                'ctt_workflow(action="review"). A check that names no criterion is a verdict '
                'nothing can trace: the tier-1 goal reads criterion_id, so send it or that '
                'criterion stays unproven.'
                % len(flow.get('completed_pages') or []))
        if self._selected_page(state, selection['first_page'])['content_hash'] != selection.get('content_hash'):
            raise ValueError('Selected workflow content changed before main review')
        action = payload.get('action')
        rationale = str(payload.get('rationale') or '')
        raw_findings = payload.get('findings') or []
        if not isinstance(raw_findings, list):
            raise ValueError('Main review findings must be a bounded list')
        findings = []
        for finding in raw_findings:
            if not isinstance(finding, dict):
                raise ValueError('Malformed main review finding')
            findings.append({
                'weakness': str(finding.get('weakness') or ''),
                'change': str(finding.get('change') or ''),
                'source_tool_call_ids': list(finding.get('source_tool_call_ids') or []),
            })
        sources = list(payload.get('source_tool_call_ids') or [])
        narrative = json.dumps({'rationale': rationale, 'findings': findings},
                               ensure_ascii=False, sort_keys=True)
        if self.r.redact(narrative) != narrative:
            raise ValueError('main review narrative contains private secret credential material')
        fingerprint = self.r.verification_fingerprint(state)
        binding = {'workflow_id': selection['workflow_id'], 'revision': selection['revision'],
                   'intake_revision': int(state.get('workflow', {}).get('intake_revision') or 0),
                   'workflow_completion_fingerprint': self.r.workflow_completion_fingerprint(state)}
        content_hash = self.r.review_content_hash(state['mission_id'], {
            'action': action, 'rationale': rationale, 'findings': findings,
            'source_tool_call_ids': sources, 'verification_fingerprint': fingerprint, **binding})
        record = {
            'action': action, 'rationale': rationale, 'findings': findings,
            'source_tool_call_ids': sources, 'verification_fingerprint': fingerprint,
            'content_hash': content_hash,
            'request_id': 'main-review-' + content_hash[:32],
            **binding,
        }
        state = self.r.checkpoint(state['mission_id'], 'workflow_review', record)
        return {'action': action, 'authority': 'main_review',
                'request_id': record['request_id'], 'content_hash': content_hash,
                'metrics': self._metrics(state, selection),
                'next': ('NEXT: main review kept the shipped path; close with ctt_task(action="close", status="done").'
                         if action == 'keep' else
                         NEXT_FIT_CANDIDATE if action in ('improve', 'create_child')
                         else 'NEXT: deliver the patch to independent review; never self-apply.'),
                'state': state}

    def reflect(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        selection = flow.get('selection')
        if not selection:
            raise ValueError('No workflow selected yet')
        if flow.get('current_page') is not None:
            raise ValueError('Complete all workflow pages before final fit assessment')
        verification = state.get('verification') or {}
        if verification.get('result') != 'pass':
            raise ValueError('Current passing verification evidence required for reflection')
        selected_page = self.catalog.page(selection['workflow_id'], selection['first_page'])
        if selected_page['content_hash'] != selection.get('content_hash'):
            # Reflection is deliberately NOT a place that adopts a catalogue revision: it asks
            # whether the selected workflow still fits, and content that moved under the mission
            # is exactly the signal it exists to raise. tests/test_workflow_service_concurrency.py
            # pins that refusal.
            raise ValueError('Selected workflow content changed; selection is frozen')
        metrics = self._metrics(state, selection)
        fit_evidence = {
            'validated': bool(verification.get('checks')),
            'accepted': all(isinstance(c, dict) and c.get('verdict') == 'pass'
                            for c in verification.get('checks') or []),
            'quality_not_degraded': not any(isinstance(g, dict) and g.get('blocking', True)
                                            for g in verification.get('gaps') or []),
            'privacy_ok': True,
            'approval_ok': bool(flow.get('selection') and
                                not (state.get('unfinished_actions') or [])),
            'invariants_ok': selection.get('content_hash') == selected_page['content_hash'],
            'validation_source': 'parent-integration-observed',
            'checks': [{'id': str(c.get('id', '')), 'verdict': c.get('verdict'),
                        'criterion_id': str(c.get('criterion_id') or c.get('criterion') or ''),
                        'source_tool_call_id': c.get('source_tool_call_id')}
                       for c in verification.get('checks') or [] if isinstance(c, dict)],
            'metrics': metrics,
        }
        model_evidence = self._features(state, gate_id=selection.get('gate_id'),
                                        workflow_id=selection['workflow_id'],
                                        fit=True, metrics=metrics,
                                        revision=selection.get('revision'))
        question_id = 'fit-' + re.sub(r'[^A-Za-z0-9_-]', '-', state['mission_id'])[-24:]
        if self.helper is None:
            raise ValueError('Choice helper unavailable; workflow fit refused')
        result = self.helper.choose_options(
            options=self.catalog.fit_options(), evidence=model_evidence,
            phase='workflow_fit', mission_id=state['mission_id'],
            secret_scope=self.secret_scope, question_id=question_id)
        action = result.get('decision')
        if action not in FIT_IDS:
            raise ValueError('Typed fit decision is not an allowed action')
        receipt, fingerprint = self._check_choice(result, 'workflow_fit', action)
        self._check_binding(state, receipt, phase='workflow_fit', selection=selection)
        state = self._ensure_receipt(state, receipt)
        engine = self.catalog.reflect({'action': ENGINE_ACTIONS.get(action, action)}, fit_evidence)
        payload = {
            'request_id': receipt['request_id'], 'action': action,
            'input_fingerprint': fingerprint, 'metrics': metrics,
            'source_tool_call_ids': [c.get('source_tool_call_id')
                                     for c in fit_evidence['checks']],
            'engine_triage': engine.get('verdict', 'insufficient-evidence'),
            'workflow_id': selection['workflow_id'],
            'revision': selection.get('revision', ''),
        }
        state = self.r.checkpoint(state['mission_id'], 'workflow_reflection', payload)
        return {'action': action, 'engine_triage': engine, 'metrics': metrics,
                'input_fingerprint': fingerprint,
                'next': ('NEXT: gather source-linked fit evidence and reassess, or close partial; do not claim done.'
                         if action == 'insufficient_evidence' else
                         NEXT_FIT_KEEP if action == 'keep' else NEXT_FIT_CANDIDATE),
                'state': state}

    def propose(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        reflection = flow.get('reflection') or {}
        if not reflection.get('current') or reflection.get('action') not in ('improve', 'create_child', 'core_proposal'):
            raise ValueError('Candidate needs a current fit assessment authorizing this branch')
        if flow.get('candidate'):
            raise ValueError('Only one candidate per task is allowed')
        selection = flow.get('selection') or {}
        parent_gate = args.get('parent_gate') or selection.get('gate_id') or 'general'
        sequence = args.get('node_sequence')
        if not sequence:
            try:
                pages = self._workflow_pages(selection['workflow_id'], selection['first_page'])
                sequence = [p['node_id'] for p in pages if p.get('node_id')]
            except (KeyError, ValueError):
                raise ValueError('node_sequence is required to reuse existing nodes')
        title = re.sub(r'[^A-Za-z0-9 ._-]', '', str(args.get('title') or
                      'Reusable %s path' % parent_gate)).strip()[:80] or 'Reusable path'
        target = 'core' if (args.get('target') == 'core' or
                            reflection['action'] == 'core_proposal') else 'learned'
        new_nodes = args.get('new_nodes') or []
        candidate = self.catalog.materialize(sequence, title, parent_gate)
        candidate.pop('candidate_hash', None)
        candidate.update({'target': target, 'new_nodes': new_nodes})
        # Preserve eligible lightweight reuse only for passive, no-risk material.
        # The catalog revalidates all referenced source and node capabilities.
        if (self._tier(state) == 'lite' and target == 'learned'
                and not any(isinstance(n, dict) and n.get('executable') for n in new_nodes)
                and all(not self.catalog.node(n).get('executable') for n in sequence)):
            candidate['tiers'] = ['lite', 'standard', 'controlled']
        candidate['candidate_hash'] = self.digest(candidate)
        self._check_source_privacy(candidate)
        proposal = self.catalog.propose(candidate)
        record = {
            'mission_id': state['mission_id'], 'candidate': candidate,
            'proposal_hash': proposal['proposal_hash'],
            'candidate_hash': proposal['candidate_hash'],
            'class': proposal['class'], 'requirements': proposal['requirements'],
            'metrics': self._candidate_metrics(state, candidate),
            'created_at': dt.datetime.now(dt.timezone.utc).isoformat(),
            'status': 'proposed',
        }
        self._save_candidate(state['mission_id'], record)
        payload = {'id': proposal['candidate_hash'],
                   'candidate_hash': proposal['candidate_hash'],
                   'proposal_hash': proposal['proposal_hash'],
                   'class': proposal['class'],
                   'requirements': proposal['requirements'],
                   'source': 'parent-integration',
                   'node_count': len(candidate['node_sequence']),
                   'new_node_count': len(new_nodes)}
        state = self.r.checkpoint(state['mission_id'], 'workflow_candidate', payload)
        self._publish_candidate(state['mission_id'], record,
                                proposal['proposal_hash'])
        out = dict(proposal)
        out['metrics'] = dict(record['metrics'])
        out['next'] = ('NEXT: deliver the patch to independent review; never self-apply.'
                       if target == 'core' else
                       'NEXT: collect observed review/test evidence, then call ctt_workflow(action="activate").')
        out['state'] = state
        return out

    def activate(self, state, args=None):
        args = args or {}
        flow = self._pyramid(state)
        candidate_state = flow.get('candidate') or {}
        record = self._load_candidate(state['mission_id'], state)
        candidate = record['candidate']
        self._check_source_privacy(candidate)
        candidate_hash = record['candidate_hash']
        proposal = self.catalog.propose(candidate)
        if proposal['candidate_hash'] != candidate_hash:
            raise ValueError('Persisted candidate does not match its content')
        if candidate_state and (candidate_state.get('id') != candidate_hash or
                                candidate_state.get('proposal_hash') !=
                                proposal['proposal_hash']):
            raise ValueError('Persisted candidate does not match the frozen candidate')
        if proposal['class'] == 'core':
            return {'activated': False, 'candidate_hash': candidate_hash,
                    'reasons': ['core changes require independent review; never self-applied'],
                    'next': 'NEXT: hand the patch to independent review.'}
        executable = any(isinstance(n, dict) and n.get('executable')
                         for n in candidate.get('new_nodes', []))
        supplied = args.get('evidence') if isinstance(args.get('evidence'), dict) else {}
        reasons = []
        journal = self.r.journal(state['mission_id'])
        observed = {}
        for row in journal:
            if row['kind'] != 'tool_observed':
                continue
            try:
                payload = json.loads(row['payload_json'])
            except json.JSONDecodeError:
                continue
            if payload.get('tool_call_id'):
                observed[payload['tool_call_id']] = payload
        check_ids = []
        checks = []
        check_facts = []
        for check in supplied.get('checks') or []:
            if not isinstance(check, dict):
                reasons.append('malformed activation check')
                continue
            source_id = check.get('source_tool_call_id')
            payload = observed.get(source_id)
            if not payload:
                reasons.append('activation check source id is not an authoritative observation')
                continue
            if payload.get('observed_failed') or not payload.get('observed_check'):
                reasons.append('activation source is not a successful observed execution check')
                continue
            facts = payload.get('validation_facts') or {}
            check_facts.append(facts)
            if facts.get('candidate_hash') != candidate_hash or facts.get('verdict') != 'pass':
                reasons.append('activation check lacks an actual observed bound pass verdict')
                continue
            if check.get('verdict') != 'pass' or check.get('candidate_hash') != candidate_hash:
                reasons.append('activation check lacks a bound pass verdict')
                continue
            check_ids.append(source_id)
            checks.append({'id': str(check.get('id') or source_id), 'verdict': 'pass',
                           'source_tool_call_id': source_id,
                           'candidate_hash': candidate_hash})
        if len(checks) < 2 or len(set(check_ids)) < 2:
            reasons.append('activation requires two distinct observed checks')
        independent = supplied.get('independent_test') if isinstance(supplied.get('independent_test'), dict) else {}
        source_id = independent.get('source_tool_call_id')
        payload = observed.get(source_id)
        independent_facts = (payload or {}).get('validation_facts') or {}
        if not payload or source_id in check_ids:
            reasons.append('independent test source must be a distinct observed id')
        elif payload.get('observed_failed') or not payload.get('observed_check'):
            reasons.append('independent test is not a successful observed execution check')
        elif (payload.get('validation_facts') or {}).get('candidate_hash') != candidate_hash or (payload.get('validation_facts') or {}).get('verdict') != 'pass':
            reasons.append('independent test lacks an actual observed bound pass verdict')
        elif independent.get('verdict') != 'pass' or independent.get('candidate_hash') != candidate_hash:
            reasons.append('independent test lacks a bound pass verdict')
        elif not (payload.get('validation_facts') or {}).get('reviewer'):
            reasons.append('independent test requires an observed reviewer identity')
        verification = state.get('verification') or {}
        gaps = verification.get('gaps') or []
        # Recompute from actual frozen source; mutable JSON counters are not authority.
        before = self._candidate_metrics(state, candidate)
        sequence = list(candidate.get('node_sequence') or [])
        new_specs = [spec for spec in candidate.get('new_nodes') or [] if isinstance(spec, dict)]
        after_bytes = self._guide_bytes(sequence) + sum(
            len(str(spec.get('guide', '')).encode('utf-8')) + len(str(spec.get('content', '')).encode('utf-8'))
            for spec in new_specs)
        after_steps = len(sequence) + len(new_specs)
        before_bytes = int(before.get('instruction_bytes_before', 0))
        before_steps = int(before.get('steps_before', 0))
        quantity = ('coverage_before', 'coverage_after', 'regression_count')
        quality_facts = None
        # A reported behavioral regression is never offset by shorter text.
        # These facts came from complete observed results, not caller flags.
        if any(type(f.get('regression_count')) is int and f['regression_count'] > 0
               for f in check_facts + [independent_facts]):
            reasons.append('observed candidate regression prevents activation')
        if check_facts and independent_facts:
            candidates = check_facts + [independent_facts]
            if all(all(type(f.get(key)) is int and f.get(key) >= 0 for key in quantity)
                   and f.get('coverage_after') > f.get('coverage_before')
                   and f.get('regression_count') == 0 for f in candidates):
                base = {key: candidates[0][key] for key in quantity}
                if all(all(f.get(key) == base[key] for key in quantity) for f in candidates):
                    reviewers = [f.get('reviewer') for f in check_facts if f.get('reviewer')]
                    if independent_facts.get('reviewer') and independent_facts['reviewer'] not in reviewers:
                        quality_facts = base
                    else:
                        reasons.append('independent reviewer must be distinct and confirm observed quality facts')
        if after_bytes >= before_bytes and after_steps >= before_steps and not quality_facts:
            reasons.append('no measurable instruction-byte or step reduction or observed quality gain')
        evidence = {
            'validated': verification.get('result') == 'pass' and bool(checks),
            'accepted': bool(checks) and all(c['verdict'] == 'pass' for c in checks),
            'quality_not_degraded': not any(isinstance(g, dict) and g.get('blocking', True) for g in gaps),
            'privacy_ok': True,  # complete refusal gate above, not a caller/title assertion
            'approval_ok': bool((flow.get('reflection') or {}).get('current')),
            'invariants_ok': not (state.get('unfinished_actions') or []),
            'validation_source': 'parent-integration-observed',
            'candidate_hash': candidate_hash,
            'checks': checks,
            'quality_facts': quality_facts or {},
            'metrics': {
                'instruction_bytes_before': before_bytes,
                'instruction_bytes_after': after_bytes,
                'steps_before': before_steps,
                'steps_after': after_steps,
            },
            'independent_test': {
                'candidate_hash': candidate_hash,
                'verdict': 'pass' if independent.get('verdict') == 'pass' else 'fail',
                'source_tool_call_id': source_id or '',
                'reviewer': str(((payload or {}).get('validation_facts') or {}).get('reviewer') or ''),
            },
        }
        if reasons:
            raise ValueError('Activation evidence refused: ' + '; '.join(sorted(set(reasons))))
        # All source mutation is confined to this callback. The registry opens
        # a writer transaction, re-checks current authority and holds the lock
        # until the callback returns; no Registry call may happen in here.
        def activate_source():
            if executable:
                return self.catalog.prepare(proposal['proposal_hash'])
            return self.catalog.activate(proposal['proposal_hash'], evidence)

        expected = {
            'candidate_hash': candidate_hash,
            'reflection_request_id': (flow.get('reflection') or {}).get('request_id'),
            'verification_fingerprint': self.r.verification_fingerprint(state),
        }
        result, state = self.r.commit_workflow_activation(
            state['mission_id'], expected, activate_source)
        if not result.get('activated'):
            if executable:
                result.setdefault('candidate_hash', candidate_hash)
                result['next'] = 'NEXT: obtain host-approved review/test evidence before any promotion.'
                return result
            raise ValueError('Activation refused: ' + '; '.join(result.get('reasons') or []))
        # The authoritative transaction has committed both source and candidate
        # checkpoint. Only metadata is written afterwards, and only if the
        # persisted state still binds this exact activated candidate.
        authoritative = self.r.get(state['mission_id'])
        frozen = (authoritative or {}).get('pyramid', {}).get('candidate') or {}
        if frozen.get('id') != candidate_hash or not frozen.get('activated'):
            raise ValueError('Activated candidate is not authoritative')
        record['status'] = 'activated'
        record['activation'] = result
        self._save_candidate(state['mission_id'], record)
        self._publish_candidate(state['mission_id'], record,
                                proposal['proposal_hash'])
        if quality_facts:
            result['quality_gain'] = dict(quality_facts)
        result['next'] = 'NEXT: future tasks may route into the activated local workflow; this selection stays frozen.'
        result['state'] = state
        return result

    def grade(self, state, args=None):
        """Record the output reviewer's grade of each criterion. The only writer of done-review.

        Separate from `review` in the same way the two roles are separate: `review` is main's
        own bounded review of its plan, and this is an independent reviewer's grade of the
        finished artifact against the criteria that were agreed before it was built. Folding
        them together would let one authority answer both questions, and the goal reads this
        one - so a run that graded itself would be a run that certified its own work.

        The reviewer names itself. An unattributed grade is refused, because that is exactly
        what a self-assessment looks like once it is written down.
        """
        args = args or {}
        payload = args.get('payload') if isinstance(args.get('payload'), dict) else args
        flow = self._pyramid(state)
        selection = flow.get('selection') or {}
        if not selection:
            raise ValueError(
                'No workflow is selected, so there are no criteria to grade. Select one with '
                'ctt_workflow(action="menu") and plan its criteria first: a grade means "this '
                'criterion was met by this artifact", and without agreed criteria there is '
                'nothing for it to mean.')
        review = {
            'reviewer': payload.get('reviewer'),
            'summary': payload.get('summary'),
            'criteria': payload.get('criteria') or payload.get('grades') or [],
            'workflow_id': selection.get('workflow_id', ''),
            'revision': selection.get('revision', ''),
            'intake_revision': int((state.get('workflow') or {}).get('intake_revision') or 0),
        }
        # Refuse to grade a criterion the plan does not contain: a grade against an invented id
        # would count towards nothing and read as progress.
        #
        # When the input reviewer has ruled on the criteria, its set is the agreed one. Otherwise
        # the plan's own ids stand. The difference is not cosmetic: an arm that drops a demanding
        # criterion from its plan would otherwise be free to have it graded as well, so the set
        # that can be graded has to be the one someone other than the arm settled.
        approved = self.r.approved_criteria(state)
        if approved is not None:
            planned = set(approved)
        else:
            planned = {str(c.get('id')) for c in ((state.get('plan') or {}).get('criteria') or [])
                       if isinstance(c, dict) and c.get('id') is not None}
        if planned:
            unknown = []
            for row in review['criteria']:
                if not isinstance(row, dict):
                    continue
                cid = ''
                for key in ('criterion_id', 'criterion', 'criteria_id', 'id'):
                    val = row.get(key)
                    if isinstance(val, str) and val.strip():
                        cid = val.strip()
                        break
                if cid not in planned:
                    unknown.append(cid or '<unnamed>')
            if unknown:
                raise ValueError(
                    'These criteria are not in the plan and cannot be graded: %s. The plan holds '
                    '%s. Grade an agreed criterion, or add the criterion to the plan first - a '
                    'grade against an id nothing else knows counts as progress that did not '
                    'happen.' % (', '.join(unknown[:6]), ', '.join(sorted(planned)[:10])))
        state = self.r.stamp_output_review(state['mission_id'], review)
        goal = self.r.goal_progress(state, flow.get('current_page'))
        return {'authority': 'output_review', 'reviewer': review['reviewer'],
                'graded': len([r for r in review['criteria']
                               if isinstance(r, dict) and str(r.get('verdict') or '').lower()
                               .replace('_', '-') in ('done-review', 'pass', 'met', 'done')]),
                'goal': goal, 'progress': {
                    'tier1': goal.get('tier1'), 'tier1_met': goal.get('tier1_met'),
                    'tier1_open': goal.get('tier1_open'),
                    'tier2': goal.get('tier2'), 'tier2_met': goal.get('tier2_met'),
                    'tier3': goal.get('tier3'), 'tier3_met': goal.get('tier3_met'),
                    'pages_done': goal.get('pages_done'), 'goal_met': goal.get('goal_met'),
                    'goal': goal.get('goal')},
                'trigger': goal.get('trigger'),
                'next': ('NEXT: tier 1 is graded and complete. You may stop, and you are '
                         'encouraged to keep going through tiers 2 and 3 as far as the artifact '
                         'honestly carries them.' if goal.get('goal_met') else
                         'NEXT: read the pages still open and have the output reviewer grade '
                         'every tier-1 criterion done-review; tier 1 is the floor.'),
                'state': state}

    def dispatch(self, state, action, args=None):
        if action == 'rank':
            return self.rank(state, args)
        if action == 'inspect':
            return self.inspect(state, args)
        if action == 'compose':
            return self.compose(state, args)
        if action == 'menu':
            return self.menu(state, args)
        if action == 'select':
            return self.select(state, args)
        if action == 'page':
            return self.page(state, args)
        if action == 'next':
            return self.next(state, args)
        if action == 'grade':
            return self.grade(state, args)
        if action == 'review':
            return self.review(state, args)
        if action == 'reflect':
            return self.reflect(state, args)
        if action == 'propose':
            return self.propose(state, args)
        if action == 'activate':
            return self.activate(state, args)
        raise ValueError('Unknown workflow action')
