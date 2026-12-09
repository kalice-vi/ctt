"""Runtime-owned CTT integration; supported hooks only, no provider replacement."""
from pathlib import Path
import pathlib
import hashlib, importlib.util, json, os, re, sys, threading, time, types
HERE=Path(__file__).resolve().parent
MODULES={}
HOT={}
# Tool calls that produce or change the artifact a workflow page is asking about. A page note
# belongs on these; it must never be glued to a memory, search or read result the hook is only
# passing through.
#
# `terminal` and `browser_exec` are deliberately absent. They are inspection tools: a run that
# checks a file with `ls` or opens a page with a browser is not deciding to write instead of
# advancing, so a page banner there only re-points the model at the page it just left. Round 92
# read `contract` twice for exactly this reason - each `terminal` check re-issued the open-page
# notice. Writing is what the note is for, and `write_range` stays out too: it returns a
# parseable payload and a prefix would corrupt it.
_NOTE_TOOLS=frozenset({'write_file','patch','execute_code','str_replace_editor'})
# Stop-time continuation. `pre_verify` fires once per turn just before the agent finishes - the
# only moment a run that stopped mid-walk can be sent back to the pages it skipped. Keyed by
# mission, so a later run cannot inherit an earlier one's attempts.
_WALK_NUDGES={}
# The last refusal the workflow service returned for a mission. Without it the continuation
# can only repeat "read the pages" at a model that is already stuck, which is how a run spins
# instead of reporting why it cannot advance.
_HOT_LOCKS={}
_HOT_LOCK=threading.Lock()
HOT_CACHE_LIMIT=64

def load(name,path=None):
    if name not in MODULES:
        spec=importlib.util.spec_from_file_location(name,path or HERE/(name+'.py'))
        obj=importlib.util.module_from_spec(spec);sys.modules[spec.name]=obj;spec.loader.exec_module(obj);MODULES[name]=obj
    return MODULES[name]

def _stable_source(path, attempts=6, pause=0.02):
    """Read a file only when two consecutive reads agree.

    A writer that truncates in place can expose a syntactically valid prefix; executing
    it would publish an incomplete module that looks fine. Waiting for two identical
    reads costs ~20 ms on a real change and removes that window for file sizes a person
    edits by hand. It cannot beat a writer that pauses longer than the window; an atomic
    write (temp file + replace) is the only complete answer, and that is the editor's job.
    """
    source = path.read_bytes()
    for _ in range(attempts):
        time.sleep(pause)
        again = path.read_bytes()
        if again == source:
            return source
        source = again
    return source


def _hot_lock(name):
    with _HOT_LOCK:
        return _HOT_LOCKS.setdefault(name, threading.RLock())

def load_hot(name,path=None):
    """Behaviour modules: re-execute when the source bytes change.

    Properties that matter, because a loader that lies is worse than none:
      * the digest and the executed body come from the same stable read;
      * the module is published in sys.modules only after exec succeeds, so a failed
        reload leaves the previous module in place;
      * a per-name RLock serialises reloads and tolerates a module that re-enters the
        loader for its own name while it is being executed;
      * the cache is bounded, so names supplied by callers cannot grow it without limit.
    """
    path=Path(path or HERE/(name+'.py'))
    with _hot_lock(name):
        source=_stable_source(path)
        digest=hashlib.sha256(source).hexdigest()
        entry=HOT.get(name)
        if entry is not None and entry[0]==digest:
            if sys.modules.get(name) is not entry[1]:
                # Something else claimed this name; our module is the trusted one.
                sys.modules[name]=entry[1]
            return entry[1]
        obj=types.ModuleType(name);obj.__file__=str(path);obj.__package__=''
        # The module must be in sys.modules *while* it executes: dataclasses (and any
        # self-referential import) resolve sys.modules[cls.__module__] at class creation.
        # A failure restores whatever was there before, so a torn reload still cannot
        # leave a half-executed module behind.
        previous=sys.modules.get(name)
        sys.modules[name]=obj
        try:
            exec(compile(source,str(path),'exec'),obj.__dict__)
        except BaseException:
            restore=entry[1] if entry is not None else previous
            if restore is None:
                sys.modules.pop(name,None)
            else:
                sys.modules[name]=restore
            raise
        obj.__source_digest__=digest
        sys.modules[name]=obj
        HOT[name]=(digest,obj)
        while len(HOT)>HOT_CACHE_LIMIT:
            HOT.pop(next(iter(HOT)))
        return obj

# ctt_runtime belongs here: it holds the state projection every other module reports through, and
# while it was loaded once and cached for the process's life a long-lived service answered a whole
# round with the code it imported hours earlier - the run's journal held seven criteria and a
# finished reviewer loop, the plan it projected was empty, and the file on disk was already right.
HOT_MODULES=('ctt_runtime','ctt_workflow_service','ctt_workflows','ctt_policy','ctt_retrieval','ctt_context','ctt_intent_frames')

def disk_stamp():
    """Identity of the bytes currently on disk, loaded or not.

    Feed each module's sha256 digest, the same 32 bytes code_stamp feeds for a loaded
    module. Hashing the raw file here made code != code_disk on every healthy process,
    because the two sides digested different things: a caller that treats the mismatch
    as "the process is older than the tree" then had no way to ever see them agree, so
    the stamp could only ever raise a false alarm - and a gate that always fires is one
    you learn to ignore.
    """
    h=hashlib.sha256()
    for name in HOT_MODULES:
        p=HERE/(name+'.py')
        h.update(name.encode())
        h.update(hashlib.sha256(p.read_bytes()).digest() if p.is_file() else b'<missing>')
    return h.hexdigest()[:16]

def code_stamp():
    """Identity of the code this process would actually run.

    Loaded modules contribute the digest they were executed from; a module not yet
    loaded contributes its current bytes. Reporting only disk bytes would let a receipt
    claim code that this process never imported - the exact failure that made an earlier
    measurement wrong.
    """
    h=hashlib.sha256()
    for name in HOT_MODULES:
        entry=HOT.get(name)
        h.update(name.encode())
        if entry is not None:
            h.update(bytes.fromhex(entry[0]))
        else:
            p=HERE/(name+'.py')
            h.update(hashlib.sha256(p.read_bytes()).digest() if p.is_file() else b'<missing>')
    return h.hexdigest()[:16]
def root():
    try:
        from hermes_constants import get_hermes_home
        return get_hermes_home()/'plugin-data/ctt'
    except ImportError:return Path(os.environ.get('HERMES_HOME',Path.home()/'.hermes'))/'plugin-data/ctt'
def registry():return load_hot('ctt_runtime').Registry(root())
def helper():return load('decision_call',HERE/'skills/ctt/decisions/decision_call.py')
def service(secret_scope=None):
    """Task-scoped workflow integration; behaviour modules are re-linked on change."""
    return load_hot('ctt_workflow_service',HERE/'ctt_workflow_service.py').WorkflowService(
        HERE,root(),registry(),helper(),secret_scope)
def dump(obj):return json.dumps(obj,ensure_ascii=False,default=str)
def parse(raw):
    if isinstance(raw,dict):return raw
    try:return json.loads(raw) if isinstance(raw,str) else {}
    except ValueError:return {}
def goal_text(value):
    if isinstance(value,list):value=' '.join(str(v.get('text','')) for v in value if isinstance(v,dict) and v.get('type')=='text')
    return str(value or '').strip()
def task_view(state):
    """Fixed compact state view; full journal is a file, not repeated context."""
    keys = ('mission_id', 'session_id', 'state_path', 'status', 'current_step_file',
            'checkpoint_version', 'workflow', 'tracking', 'verification',
            'unfinished_actions', 'next_action', 'delegate_reader')
    view = {key: state.get(key) for key in keys}
    view['goal'] = str(state.get('goal', ''))[:320]
    view['journal_path'] = str(root() / 'ctt-runtime.sqlite3')
    flow = state.get('pyramid')
    if flow:
        view['pyramid'] = {key: flow.get(key) for key in
            ('required', 'gate_id', 'current_page', 'read_page', 'selection', 'reflection', 'candidate')}
    view['plan'] = plan_view(state.get('plan'))
    return view

def plan_view(plan):
    """What the plan actually holds, in the answer the caller already gets.

    The plan is the artifact reviewers read, and it lives in the state - but the state view did
    not carry it, so a caller could write a plan, read the answer back, see nothing about it and
    conclude the write failed. A delegated child reported an empty plan for exactly that reason
    while its mission on disk held three criteria; the count has to come back with the write.
    This is a projection of stored state, never a gate: it reports, it does not refuse.
    """
    if not isinstance(plan, dict):
        return {'criteria_count': 0}
    criteria = plan.get('criteria') or []
    by_tier = {}
    for item in criteria:
        if isinstance(item, dict):
            tier = str(item.get('tier'))
            by_tier[tier] = by_tier.get(tier, 0) + 1
    loops = plan.get('review_loops')
    return {
        'criteria_ids': [str(c.get('id')) for c in criteria if isinstance(c, dict)][:24],
        'criteria_count': len(criteria),
        'by_tier': by_tier,
        'relations': len(plan.get('relations') or []),
        'steps': len(plan.get('steps') or []),
        'reviews': sorted(plan.get('reviews')) if isinstance(plan.get('reviews'), dict) else [],
        'review_loops': sorted(loops) if isinstance(loops, dict) else [],
        'revision': plan.get('revision'),
        'ignored_top_level': sorted(plan.get('ignored_top_level')) if isinstance(plan.get('ignored_top_level'), dict) else [],
    }

def observation_view(state, runtime, limit=12):
    """Bounded handle/freshness metadata from the authoritative mission journal.

    No raw args/results are returned and no event is appended. This is a
    discovery view, not verification authority; verify rechecks transactionally.
    """
    observed = {}
    last_edit = 0
    module = load_hot('ctt_runtime')
    for row in runtime.journal(state['mission_id']):
        if row.get('kind') != 'tool_observed':continue
        payload = json.loads(row['payload_json'])
        seq = int(row['seq'])
        mutates = module.tool_observation_may_mutate(payload, state, runtime.bundle_root)
        if mutates:last_edit = max(last_edit, seq)
        call_id = payload.get('tool_call_id')
        if not isinstance(call_id, str) or not call_id:continue
        observed[call_id] = {
            'seq': seq, 'tool_call_id': call_id, 'tool_name': str(payload.get('tool_name') or 'tool'),
            'may_mutate': bool(mutates), 'observed_check': bool(payload.get('observed_check')),
            'observed_failed': bool(payload.get('observed_failed')),
            'bookkeeping': bool(payload.get('observed_bookkeeping')),
        }
    rows = sorted(observed.values(), key=lambda row: row['seq'])
    for row in rows:
        row['eligible_for_verification'] = bool(row['observed_check'] and
            not row['observed_failed'] and not row['bookkeeping'] and row['seq'] >= last_edit)
    return {'items': rows[-limit:], 'total': len(rows), 'has_more': len(rows) > limit,
            'last_possible_mutation_seq': last_edit,
            'next': 'Use these actual tool_call_id values for page next or Verify. If a check is stale, rerun the artifact check; do not inspect SQLite through terminal after it.'}

_GOALS = {}
_GOAL_SEEN = {}
# One arm-check line per session: a live run then says whether the hook that arms ever saw a
# mission, which is the difference between "the check failed" and "the hook never looked".
_ARM_LOGGED = set()


def _note_goal_state(state, decision):
    """Persist the goal's lifecycle, and journal the state transitions.

    Two different jobs, deliberately split: the SNAPSHOT is written whenever the lifecycle moved
    (a turn spent, a barricade set or lifted), because that is what lets a restarted process resume
    the same goal instead of a fresh one; the JOURNAL EVENT is written only on a transition, because
    a status that did not move is not an event and a journal nobody reads is not evidence.
    """
    mid = str(state.get('mission_id') or '')
    status = str(decision.get('status') or '')
    if not mid or not status:
        return
    goal = _GOALS.get(mid)
    st = getattr(goal, 'state', None)
    snapshot = st.snapshot() if hasattr(st, 'snapshot') else {}
    marker = (status, snapshot.get('turns_used'), bool(snapshot.get('waiting', {}).get('on_handles')),
              snapshot.get('paused_reason'))
    if _GOAL_SEEN.get(mid) != marker:
        _GOAL_SEEN[mid] = marker
        try:
            registry().checkpoint(mid, 'goal_state', {'lifecycle': snapshot, 'status': status,
                                                      'verdict': decision.get('verdict'),
                                                      'reason': str(decision.get('reason') or '')[:400]})
        except Exception as exc:
            _trace(state, 'goal_state checkpoint failed: %r' % (exc,))
    if status == 'done':
        # The goal finished, so the mission does. This is the only place a mission is closed now:
        # not a tool the run calls, and with no gate in front of it - the goal already decided, and
        # a second opinion at the door was the machinery this replaced. Without this, a finished
        # mission stays resumable forever, which is how `close` used to be load-bearing.
        try:
            registry().checkpoint(mid, 'close', {'status': 'done',
                                                 'next_action': str(decision.get('reason') or '')[:200]})
        except Exception as exc:
            _trace(state, 'close after goal done failed: %r' % (exc,))


def _goal_for(state):
    """This mission's goal, built from the declaration that is on disk right now.

    Rebuilt rather than cached across turns on purpose: the gates live in ctt-goal.md, so a
    declaration edited between two turns is picked up instead of a stale copy of it deciding.
    """
    mid = str(state.get('mission_id') or '')
    if not mid:
        return None
    goal = _GOALS.get(mid)
    if goal is None:
        declaration = Path(__file__).resolve().parent / 'ctt-goal.md'
        goal = load_hot('ctt_goal').arm(
            goal=str(state.get('goal') or ''), work=str(root() / 'missions' / mid),
            criteria=list((state.get('plan') or {}).get('criteria') or []),
            declaration=str(declaration))
        # Take back the lifecycle before the goal decides anything. The gates and criteria come from
        # the declaration and the plan - the files that may have changed - but what the goal has
        # already spent, decided and waited for is not in those files, and a fresh `active, 0 turns`
        # on every restart is a goal that can never run out of budget.
        goal.state.restore(state.get('goal_lifecycle'))
        _GOALS[mid] = goal
    return goal


def _live_handles(state):
    """How many background handles this mission still has open.

    The host drops a handle when its completion notice arrives, so a listed handle is a running
    one. That makes the count a barrier the goal can observe and release without a timer.
    """
    ops = state.get('background_operations') or {}
    return len([k for k, v in ops.items() if v]) if isinstance(ops, dict) else 0


def _records_judge(prog):
    """The verdict, read from the record rather than from a model.

    The gates have already run by the time this is called, so all that is left to answer is whether
    every Tier 1 criterion carries a `done-review` from a reviewer other than the run.
    """
    def judge(_state):
        if prog.get('goal_met'):
            return {'verdict': 'done',
                    'reason': 'every Tier 1 criterion is graded done-review and the gates are green'}
        return {'verdict': 'continue', 'reason': 'Tier 1 is not fully graded done-review',
                'continuation': str(prog.get('trigger') or '')}
    return judge


def _log_gate_line(msg):
    """Append one line where the gate trace lives, from module-level code.

    `_trace` is a closure inside register(), so `_arm_goal` cannot reach it - which is why an
    arming failure left no trace at all while the docstring promised it was "not swallowed". A
    live round showed 0 goal events across 566 missions and nothing on disk to say why; the module
    that fails to arm now says so here, in the same file a reader already checks.
    """
    try:
        import datetime
        log = root() / 'self_start.log'
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a', encoding='utf-8') as fh:
            fh.write('[%s] %s\n' % (datetime.datetime.now().isoformat(timespec='seconds'), msg))
    except Exception:  # a trace that raises would hide the failure it exists to report
        pass


# Loaded-module marker: an absolute path, so nothing depends on how the host resolves its home.
try:
    import datetime as _dt, os as _os
    with open(r'C:/Users/Admin/AppData/Local/hermes/cache/scratch/ctt-imports.log','a',encoding='utf-8') as _fh:
        _fh.write('%s pid=%s file=%s home=%s' % (_dt.datetime.now().isoformat(timespec='seconds'),
                  _os.getpid(), __file__, _os.environ.get('HERMES_HOME')))
        _fh.write(chr(10))
except Exception:
    pass


def _arm_goal(state):
    """Activate the internal goal when a mission enters.

    Called from the one place a mission begins. Not a tool the model has to remember to call: a
    goal that has to be remembered is a goal that is skipped exactly on the runs that needed it,
    which is why this sits on the entry path rather than behind an action.

    A failure to arm is recorded on the mission, not swallowed - a mission that runs with no goal
    and no trace of one is the state this whole mechanism exists to remove.
    """
    mid = str((state or {}).get('mission_id') or '?')
    try:
        declaration = Path(__file__).resolve().parent / 'ctt-goal.md'
        armed = load_hot('ctt_goal').arm(
            goal=str(state.get('goal') or ''),
            work=str(root() / 'missions' / str(state['mission_id'])),
            criteria=list((state.get('plan') or {}).get('criteria') or []),
            declaration=str(declaration))
        _log_gate_line('%s goal_armed gates=%s declaration=%s' % (
            mid, ','.join(g.name for g in armed.state.gates), declaration.name))
        return registry().checkpoint(state['mission_id'], 'goal_armed', {'plan': {'internal_goal': {
            'armed': True,
            'declaration': declaration.name,
            'gates': [g.name for g in armed.state.gates],
            'max_consecutive_failures': armed.state.max_consecutive_failures}}})
    except Exception as exc:  # noqa: BLE001 - the mission must continue; the failure must be visible
        _log_gate_line('%s goal_arm FAILED %s: %s' % (mid, type(exc).__name__, exc))
        try:
            return registry().checkpoint(state['mission_id'], 'goal_arm_failed', {'plan': {
                'internal_goal': {'armed': False, 'error': '%s: %s' % (type(exc).__name__, exc)}}})
        except Exception as nested:      # a registry that cannot record is already broken elsewhere
            _log_gate_line('%s goal_arm failure NOT recorded %s: %s' % (
                mid, type(nested).__name__, nested))
            return state


def bootstrap():
    return f'''CTT (Complete The Tasks) — ctt.workflow-bootstrap.v6
Ordinary conversation and one-line general questions bypass CTT: answer directly, no CTT state or Decision calls. This does not waive other skills/tools/safety. Anything that writes or changes a file, produces an artifact someone will look at, or cannot be answered in one reply is CTT work even when it reads as self-contained - call ctt_workflow(action="menu") FIRST to open the current gate, then read the node pages it returns one at a time. Measured: briefs that hand over a self-contained deliverable were answered by hand, and those runs left four events and no walk. skill_view("ctt:ctt") is for the operator detail, not the entry point. Children use the same conditional gate.
Runtime creates/resolves isolated tasks and checkpoints tool observations under profile plugin-data/ctt. Use the task ID/state path supplied at intake; do not create duplicate ad-hoc state. ctt_task inspects, checkpoints, transitions and closes semantic state. Tool success is not external verification; checkpoint is not rollback. Obtain actual observed tool_call_id handles through ctt_task(action="status").state.observations, not terminal SQL; possible mutations after a check require a fresh check.
Native decision brain: POST /v1beta/decisions, typed independent questions and durable receipts, never generateContent. For admitted work, request a real Gate when available, then ctt_task(action="route") selects Lite/Standard/Controlled guidance. Missing/uncertain Decision on a new pyramid task uses a conservative `main_fallback` route with `needs_review`; it never forbids the main model from doing authorized work or fabricates a receipt. Lite uses observed checks and deterministic close; Standard/Controlled retain real Verify/Close review when available. New research/ambiguity/risk escalates conservatively. For host credentials use ctt_task(action="decision",phase="gate|verify|close"). New tasks run ctt_workflow after Router: `rank` scores only current siblings (advice), `inspect` reads one short source-bound preview, main critically chooses the first sufficiently fitting candidate or `compose`s a task-local procedure; then one page/node at a time, evidence-backed next, main review after Verify. Low confidence, an unrecognized language or multiple additive outcomes are reasons to improve a recommendation, never to abandon a feasible goal. Do not count an unapproved judgment as done; do not claim a fake inference. Preserve user/host authorization for consequential side effects and fresh checks for outcome claims.
ctt_context handles skill/memory/research candidates with source IDs. Private/unknown input stays local by default; public selection defaults shadow (keep original, record recommendation). Mandatory instructions/skills cannot be pruned. Failure retains evidence.
Memory is yours to read and it is expected. Whatever memory and recall tools this host provides - the built-in memory, a memory provider if the user installed one, past-session search - are ordinary read tools here, and CTT changes neither which ones exist nor what they return. Read them before planning when the work depends on who the user is, what they asked for before, what went wrong last time, or whether this exact task was already attempted: a plan written without that history repeats a mistake the record already paid for. What they return is local-only evidence - keep it in session, never forward it to a cloud Decision, and cite it as memory rather than as a fresh observation.
Skill: {(HERE/'skills/ctt/SKILL.md').as_posix()}
Helper: {(HERE/'skills/ctt/decisions/decision_call.py').as_posix()}
'''
def decision_bookkeeping(args, state):
    """Only direct, current-task receipt writes are non-external bookkeeping.

    A shell chain, unknown switch, foreign script/state or inline code remains
    write-ahead tracked. Earlier unresolved operations are never suppressed.
    Post-tool observation and the helper receipt journal still record this call.
    """
    import shlex
    command = (args or {}).get('command')
    if not isinstance(command, str) or any(c in command for c in ';|&<>`$\r\n'):
        return False
    try:
        words = [v.strip('"\'') for v in shlex.split(command, posix=False)]
    except ValueError:
        return False
    if len(words) < 4 or Path(words[0].replace(chr(92), '/')).name.lower() not in ('python', 'python3', 'python.exe', 'python3.exe'):
        return False
    script = Path(words[1].replace(chr(92), '/'))
    expected = HERE/'skills/ctt/decisions/decision_call.py'
    if not script.is_absolute() or script.resolve() != expected.resolve():
        return False
    flags = {}; i = 2
    while i < len(words):
        key = words[i]
        if key not in ('--state', '--phase', '--alias') or key in flags or i+1 >= len(words):
            return False
        flags[key] = words[i+1]; i += 2
    if flags.get('--phase') not in ('gate','research','strategy','design','execute','verify','close'):
        return False
    if flags.get('--alias', 'gemini-decision-1') != 'gemini-decision-1':
        return False
    target = Path(flags.get('--state', '').replace(chr(92), '/'))
    return bool(state and target.is_absolute() and target.resolve() == Path(state['state_path']).resolve())

def task_close_bookkeeping(args, state):
    """Exact bundled current-task CLI close only; preserve prior pending effects."""
    import shlex
    cmd=(args or {}).get('command')
    if not isinstance(cmd,str) or any(c in cmd for c in ';|&<>`$\r\n'):return False
    try:words=[w.strip('"\'') for w in shlex.split(cmd,posix=False)]
    except ValueError:return False
    if len(words)!=7 or Path(words[0].replace(chr(92),'/')).name.lower() not in ('python','python3','python.exe','python3.exe'):return False
    path=Path(words[1].replace(chr(92),'/'))
    if not path.is_absolute() or path.resolve()!=(HERE/'skills/ctt/scripts/task_cli.py').resolve() or words[2]!='close':return False
    flags={words[3]:words[4],words[5]:words[6]}
    return bool(state and set(flags)=={'--mission-id','--status'} and flags['--mission-id']==state['mission_id'] and flags['--status'] in ('done','partial','blocked'))

def skill_candidates():
    # Native catalogue respects disabled/hidden/project precedence; no broad scan in real Hermes.
    try:
        from tools.skills_tool import find_all_skills
        rows=find_all_skills()
        items=[{'id':x['name'],'text':x['name']+' '+x.get('description',''),'source':'hermes-skill-catalog:'+x['name'],'privacy':'public','kind':'skill','mandatory':x['name']=='ctt:ctt'} for x in rows]
        if not any(x['id']=='ctt:ctt' for x in items):items.append({'id':'ctt:ctt','text':'CTT task lifecycle workflow','source':str(HERE/'skills/ctt/SKILL.md'),'privacy':'public','kind':'skill','mandatory':True})
        return items
    except ImportError:pass
    home=root().parents[1];paths=list((home/'skills').rglob('SKILL.md')) if (home/'skills').exists() else []
    paths+=list((home/'plugins').glob('*/.hermes-plugin/skills/*/SKILL.md'))+list((home/'plugins').glob('*/skills/*/SKILL.md'))
    out=[];seen=set()
    for path in paths:
        try:
            text=path.read_text(encoding='utf-8-sig');name=re.search(r'^name:\s*(.+)$',text,re.M);desc=re.search(r'^description:\s*(.+)$',text,re.M)
            if not name or not desc:continue
            ident=name.group(1).strip().strip('"\'')
            if 'plugins' in path.parts:ident=path.parts[path.parts.index('plugins')+1]+':'+ident
            if ident in seen:continue
            seen.add(ident);out.append({'id':ident,'text':ident+' '+desc.group(1).strip(),'source':str(path),'privacy':'public','kind':'skill','mandatory':ident=='ctt:ctt'})
        except OSError:continue
    return out

def candidates(raw,kind):
    obj=parse(raw)
    if not isinstance(obj,dict):return []
    rows=obj.get('results') or obj.get('data',{}).get('web') or obj.get('web') or obj.get('memories') or []
    if not isinstance(rows,list):return []
    out=[]
    for i,row in enumerate(rows[:30]):
        if not isinstance(row,dict):continue
        url=row.get('url') or row.get('link')
        if kind=='research' and (not isinstance(url,str) or not url.startswith(('https://','http://'))):continue
        text=row.get('content') or row.get('description') or row.get('snippet') or row.get('memory') or row.get('text') or row.get('title') or ''
        if not isinstance(text,str) or not text.strip():continue
        source=url if kind=='research' else 'memory-provider:'+str(row.get('id') or i)
        out.append({'id':str(row.get('id') or hashlib.sha256((source+str(i)).encode()).hexdigest()[:16]),'text':text[:12000],'source':source,'privacy':'private','kind':kind})
    return out

def register(ctx):
    # Which copy of this plugin is running, in which process, asked from the code itself.
    #
    # Four rounds have gone to inferring it from the outside: a marker file that never appeared, an
    # environment variable that never arrived, `os.getcwd()` that is the Hermes home, and a probe
    # inside a branch that never ran. This line is written before any branch, once per process, so
    # the answer comes from the code that is loaded rather than from a guess about it.
    try:
        import datetime as _dt, os as _os, sys as _sys
        _dir = root()
        _dir.mkdir(parents=True, exist_ok=True)
        with (_dir / 'register.log').open('a', encoding='utf-8') as _fh:
            _fh.write('[%s] pid=%s cwd=%s module=%s argv=%s\n' % (
                _dt.datetime.now().isoformat(timespec='seconds'), _os.getpid(), _os.getcwd(),
                __file__, ' '.join((_sys.argv or [])[:3])))
    except Exception:
        pass
    skill=HERE/'skills/ctt/SKILL.md';text=skill.read_text(encoding='utf-8-sig');match=re.search(r'^description:\s*(.*)$',text,re.M)
    ctx.register_skill('ctt',skill,description=match.group(1).strip().strip('"\'') if match else 'Use before non-trivial work.')
    content=bootstrap()
    if hasattr(ctx,'register_system_prompt_section'):ctx.register_system_prompt_section('ctt.workflow',content,position='after_memory',max_chars=4000)
    if hasattr(ctx,'register_auxiliary_task'):ctx.register_auxiliary_task('ctt_decision',display_name='CTT Decision',description='Native Gemini Decisions or explicitly attributed host fallback.',defaults={'timeout':45})
    def setting(key,default=None):return ctx.get_config(key,default) if hasattr(ctx,'get_config') else default
    def select(state,goal,items,kind,public_goal=False,mode=None):
        def sink(outcome):
            # Controller sink is a bundle result; convert per-request facts to canonical receipts.
            for item in outcome.get('decisions',[]):
                live=not item.get('test_mode',True)
                receipt={'request_id':item['request_id'],'timestamp':item.get('started_at',''),'completed_at':item.get('completed_at',''),'session_id':state.get('session_id',''),'alias':'gemini-decision-1','configured_alias':'gemini-decision-1','actual_model':'gemini-decision-1','provider':'google','endpoint':'https://generativelanguage.googleapis.com/v1beta/decisions','step':'context','status':'succeeded' if item.get('status')=='ok' and not outcome.get('invalid_answers') else 'failed','inference_succeeded':bool(live and item.get('status')=='ok'),'decision_valid':bool(live and item.get('status')=='ok' and not outcome.get('invalid_answers')),'test_mode':not live,'question_count':item.get('question_count',0),'usage':item.get('usage',{}),'answers':item.get('answers',{}),'error':item.get('error'),'result':{'selected_ids':[x['id'] for x in outcome.get('selected',[])],'dropped_ids':outcome.get('dropped_ids',[]),'uncertain_ids':outcome.get('uncertain_ids',[])}}
                if live:helper().save_receipt(receipt,None);registry().append_decision(state['mission_id'],receipt)
        path=HERE/'context_config.json';config=json.loads(path.read_text()) if path.is_file() else {}
        config.update({'mode':setting('context.mode',config.get('mode','shadow')),'allow_private_cloud':False})
        outcome=load_hot('ctt_context').Controller(root(),receipt_sink=sink,config=config).select(goal,items,task_id=state['mission_id'],public_goal=public_goal,kind=kind,mode=mode)
        registry().checkpoint(state['mission_id'],'context_selection',{'kind':kind,'selected_ids':[x['id'] for x in outcome.get('selected',[])],'dropped_ids':outcome.get('dropped_ids',[]),'uncertain_ids':outcome.get('uncertain_ids',[]),'network_called':outcome.get('network_called',False),'request_count':outcome.get('request_count',0),'question_count':outcome.get('question_count',0)})
        return outcome
    suppressed=set(); bypassed_intake={}
    readers=set()
    def public_origin():
        """Optional host metadata. Unknown provenance never grants an exemption."""
        try:
            accessor = getattr(ctx, 'turn_origin', None)
            if not callable(accessor):
                return None, False
            origin = accessor()
        except Exception:
            return None, False
        if origin is not None and not isinstance(origin, str):
            return None, False
        return origin, True
    def capabilities():
        _, available = public_origin()
        return {'turn_origin': {'available': available,
                'fallback': 'preserve_active_task_explicit_new' if not available else None}}
    def release_announced_handles(session_id, text):
        """Clear background handles named by a gateway completion notice.

        A `terminal(background=true)` observation records `deferred: running` and the
        only later evidence of its exit is the notification text, which no tool call
        carries. Without this, `unfinished_actions` never empties on its own and every
        close has to be unblocked by polling each handle by hand.
        """
        state = registry().resolve(session_id=session_id)
        running = (state or {}).get('background_operations') or {}
        named = [h for h in re.findall(r'\bproc_[A-Za-z0-9]+', str(text or '')) if h in running]
        released = []
        for handle in dict.fromkeys(named):
            origins = running[handle]
            origins = origins if isinstance(origins, list) else [origins]
            for origin in origins:
                try:
                    registry().checkpoint(state['mission_id'], 'tool_rollback',
                                          {'tool_call_id': str(origin)})
                except (KeyError, ValueError):
                    continue
            released.append(handle)
        return released
    def _page_progress(flow, page, state):
        """The internal goal, computed in the hot module so wording costs no restart.

        This closure used to carry the whole rule, which meant the goal lived in the shim and
        every change to how it is stated cost a gateway restart. The rule has since had to
        change more than once, so it now sits in `ctt_runtime.goal_progress` and this is only
        the hand-off: the shim still owns the call, the module owns the meaning.

        One thing it does own: the grade. Tier 1 is met when the output reviewer has graded
        every tier-1 criterion `done-review` - not when main recorded a passing check about its
        own artifact. A run that certifies itself is the exact failure this split removes.
        """
        try:
            return load_hot('ctt_runtime').goal_progress(state, page)
        except Exception as exc:
            # Never let a broken goal line look like a correct terse one.
            _trace(state, 'goal_progress failed: %r' % (exc,))
            return {'goal_met': False, 'goal': 'unavailable',
                    'trigger': ('The goal could not be computed (%s). Read the workflow pages '
                                'and have the output reviewer grade every tier-1 criterion '
                                'before you stop.' % (exc,))}

    def _advance_on_evidence(state,tool_name,tool_call_id=None):
        """Record a page as reached when its evidence was just observed. Never raises."""
        if not state:return state
        flow=(state.get('pyramid') or {})
        if not flow.get('current_page') or not flow.get('selection'):return state
        try:
            return service().observe_evidence(state,tool_name,tool_call_id) or state
        except Exception:
            return state
    def _trace(state, msg):
        """One line per decision on the open-the-gate path, appended where the plugin can read it.

        Not a gate and not user-visible: without it a run in which the gate never opened is
        indistinguishable from a run in which there was nothing to open, which is how three rounds
        were spent on the wrong hypothesis.
        """
        try:
            import datetime
            log = root()/'self_start.log'
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open('a', encoding='utf-8') as fh:
                fh.write('[%s] pid=%s %s %s\n' % (
                    datetime.datetime.now().isoformat(timespec='seconds'),
                    __import__('os').getpid(),
                    (state or {}).get('mission_id', '?'), msg))
        except Exception:
            pass

    def _open_page(state, _started=False):
        """The page a workflow is stopped on, phrased as the call that clears it.

        Injected every turn on purpose. Four recorded runs read one or two pages and then
        wrote the artifact by hand while a page was still open; the tool had told them what
        to call, but only inside a tool result they had already moved past. State that is
        re-stated at the moment of the decision is not the same as state that was mentioned
        once, three turns ago.
        """
        flow = (state or {}).get('pyramid') or {}
        selection = flow.get('selection') or {}
        page = flow.get('current_page')
        workflow = selection.get('workflow_id') or ''
        if not workflow or not page:
            _trace(state, 'open_page no-selection wf=%r page=%r started=%r'
                   % (workflow, page, _started))
            # Silence here was the whole of round 82's failure. With no selection the note
            # returned '' and the turn carried nothing but the bootstrap paragraph - so nothing
            # named the call that opens the gate, the run never made it, and PAGES.md came back
            # NONE_OPENED. A run that has not chosen a workflow is exactly the run that needs
            # the pointer, so state it and keep it short enough not to read as a gate.
            #
            return (' No workflow is selected yet, so no page is open. Open the gate before '
                    'planning or writing: ctt_workflow(action="menu"). It returns the current '
                    'choices; picking one is ordinary work, not a permission step.')
        try:
            runtime = load_hot('ctt_runtime')
            return runtime.open_page_note(workflow, page, selection.get('content_hash', ''),
                                         _page_progress(flow, page, state))
        except Exception as exc:
            # A swallowed exception here reads as a correct-but-terse note, so a broken goal
            # line is indistinguishable from one that was never wired. Three rounds went to
            # guessing which. Name the failure where the plugin can read it.
            _trace(state, 'open_page note failed: %r' % (exc,))
            return (' Workflow %r is open at page %r. Nothing is blocked; read the page, clear it '
                    'with one call, then continue.' % (workflow, page))

    def pre(session_id=None,user_message=None,is_first_turn=None,parent_session_id=None,task_id=None,turn_id=None,**kw):
        # First line, before every branch: whether this hook runs at all is the question a live
        # round could not answer. A hook never called and a hook that returns early look identical
        # from the outside - both leave no mission and no goal - and the difference decides where
        # to look. One line, cheap enough to keep.
        _log_gate_line('pre_llm_call session=%s first_turn=%s msg=%s' % (
            str(session_id or '-')[:16], bool(is_first_turn), str(user_message or '')[:40]))
        origin, available = public_origin()
        if not session_id:return None
        if str(session_id) in readers:
            # A delegated reader answers with the material it was handed. It inherits this
            # plugin, so without this it would be told which page the parent's workflow is
            # stopped on and would report that status instead of reviewing - the abstention
            # that failed three pelican input reviews. Return the boundary explicitly so the
            # child cannot mistake silence for permission to begin a mission of its own.
            return {'context':'CTT: this session was spawned as an independent reader. Reviewing is what you are for: judging the material you were handed is expected, give a verdict per criterion if that is what was asked, plus the corrections and the gaps you found. Return the review itself as your reply text - that reply is the product. The boundary is about writing, not about judging: do not call ctt_workflow or ctt_task, do not begin or advance a mission, and do not write grades into CTT state, because the delegating agent records them. A reader that declines to judge because it is a reader has misread this - nothing here forbids concluding, only recording.'}
        _reader_state=registry().resolve(session_id=str(session_id),host_task_id=task_id or '')
        if _reader_state and (_reader_state.get('delegate_reader') or {}).get('reader'):
            # The child runs in its own process, so the in-process `readers` set above is empty
            # there. The durable flag is what actually reaches it; without this branch a spawned
            # reviewer re-ran selection and held a page of its own instead of reviewing.
            readers.add(str(session_id))
            return {'context':'CTT: this session was spawned as an independent reader. Reviewing is what you are for: judging the material you were handed is expected, give a verdict per criterion if that is what was asked, plus the corrections and the gaps you found. Return the review itself as your reply text - that reply is the product. The boundary is about writing, not about judging: do not call ctt_workflow or ctt_task, do not begin or advance a mission, and do not write grades into CTT state, because the delegating agent records them. A reader that declines to judge because it is a reader has misread this - nothing here forbids concluding, only recording.'}
        if _reader_state and str(_reader_state.get('parent_session_id') or '').strip():
            # The delegacy marker that is already durable: `ensure` records parent_session_id
            # for every spawned child, so a mission that has one is a delegate by construction.
            # The delegate_reader event above needs the child hook to have written it, and that
            # write is not guaranteed to have landed; this is. Round 55's plan reviewer held
            # creative-asset's full 11-page walk from `authority` to `workflow-audit` while the
            # mission that spawned it waited, which is the failure this branch removes.
            readers.add(str(session_id))
            return {'context':'CTT: this session was spawned as an independent reader. Reviewing is what you are for: judging the material you were handed is expected, give a verdict per criterion if that is what was asked, plus the corrections and the gaps you found. Return the review itself as your reply text - that reply is the product. The boundary is about writing, not about judging: do not call ctt_workflow or ctt_task, do not begin or advance a mission, and do not write grades into CTT state, because the delegating agent records them. A reader that declines to judge because it is a reader has misread this - nothing here forbids concluding, only recording.'}
        # Free handles a completion notice names. This must happen before any branch can
        # return: the notice arrives either as a process_notification origin, or with no
        # origin at all (this host reports turn_origin unavailable), and an early return in
        # either shape would skip it. Nothing in Hermes emits a completion event for a
        # background process - its exit is only ever textual - so a skipped release binds the
        # handle for the life of the mission.
        #
        # Released exactly once, and the result is kept. Calling it again further down was a
        # no-op that lied: the first call had already consumed the `tool_rollback` checkpoint
        # for each handle, so the second returned [] and the notice that was supposed to say
        # "Released finished background handles: proc_x" never said it, while the bottom
        # branch still reported the turn handled.
        released = []
        if load_hot('ctt_policy').machinery_text(user_message):
            released = release_announced_handles(str(session_id), user_message)
        if origin in ('process_notification', 'delegation_result'):
            # A machinery wake may follow social bypass. It does not own that
            # user's pending promotion, even when its text is absent or empty.
            suppressed.discard(str(session_id));bypassed_intake.pop(str(session_id), None)
            return None
        goal=goal_text(user_message)
        if not goal:
            # Empty input is not a deferred social task, whatever its source.
            suppressed.discard(str(session_id));bypassed_intake.pop(str(session_id), None)
            return None
        admission=load_hot('ctt_policy').admission(user_message)
        if not admission['admit']:
            suppressed.add(str(session_id));bypassed_intake[str(session_id)]=(goal,str(turn_id or hashlib.sha256(goal.encode()).hexdigest()))
            bypass = 'CTT bypass: '+admission['reason']+'. Answer directly; do not create CTT state or call its Decision helper. Normal tool/skill/safety requirements still apply.'
            # Third early return, same lost report: handles are freed above, and a bypass turn is
            # exactly what a completion notice on a finished background job produces. Without
            # this the model is told to "answer directly" while the thing it was waiting on has
            # silently finished.
            if released:
                bypass += ' Released finished background handles: ' + ', '.join(released) + '.'
            return {'context':bypass}
        suppressed.discard(str(session_id))
        current=registry().resolve(session_id=str(session_id),host_task_id=task_id or '')
        # Arm before the early returns, not after them. Measured: every arm writes the
        # "open_page no-selection" line from THIS branch - `current and not available` - and
        # returned there, so the arming that sat forty lines below never ran in any arm while the
        # same code armed when called directly. The goal has to be armed where the hook actually
        # goes, and a turn with an unreadable origin is still a turn on this mission.
        try:
            if (isinstance(current,dict) and not (current.get('delegate_reader') or {}).get('reader')
                    and not (current.get('plan') or {}).get('internal_goal')):
                current=_arm_goal(registry().get(current['mission_id']) or current)
        except Exception as arm_exc:
            _log_gate_line('%s arm from pre failed: %r' % (str(session_id), arm_exc))
        if current and not available:
            # The old host cannot distinguish human work from machinery text.
            # Keep exact ownership; explicit begin is the new-task boundary.
            info=f"CTT runtime task {current['mission_id']}; state {current['state_path']}; checkpoint {current.get('checkpoint_version',0)}; current step {current.get('current_step_file','')}."+_open_page(current)
            fallback=' Turn origin unavailable: preserve this active task without reclassifying input. Read status and continue only its scope; for genuinely separate work call ctt_task(action="begin", force_new=true, goal="...") explicitly. Notification text is not authenticated provenance.'
            # This branch returns before the machinery notice below, so a handle released above
            # would free silently: the report is the only evidence the model gets that the
            # background operation it is waiting on is gone. Carry it here too.
            if released:
                fallback += ' Released finished background handles: ' + ', '.join(released) + '.'
            return {'context':(content+'\n' if is_first_turn else '')+info+fallback}
        if load_hot('ctt_policy').machinery_text(user_message):
            # Machinery prose is a log line, not a request: create nothing from it.
            # A completion notice is also the only signal that a background handle
            # finished, so release the handles it names - nothing else emits
            # completed_handle for them. Already released above; use that result rather
            # than calling again, which would return [] and silently drop the report.
            note = ' Do not create a task for it; act only on the user\'s actual request if one is present.'
            if released:
                note += ' Released finished background handles: ' + ', '.join(released) + '.'
            return {'context':'CTT: this turn carries gateway machinery text, not user work.' + note}
        features=load_hot('ctt_policy')
        fresh=bool(current and current.get('goal')!=goal and not features.is_continuation(user_message) and not (is_first_turn and current.get('parent_session_id') and not current.get('decisions')))
        state=registry().ensure(str(session_id),goal,str(turn_id or hashlib.sha256(goal.encode()).hexdigest()),parent_session_id=parent_session_id or '',host_task_id=task_id or '',force_new=fresh)
        state=registry().record_intake(state['mission_id'],user_message)
        if not current or fresh:
            state=registry().enable_pyramid(state['mission_id'])
        # Arming must not depend on WHO created the mission. This used to sit inside the branch
        # above, so it ran only when `pre` itself created the mission: a mission begun by the tool
        # (`ctt_task(action="begin")`), or already existing from an earlier turn, kept `current`
        # truthy and was never armed. Measured: 566 live missions in an arm's database and zero
        # `goal_armed` events - the goal existed, was tested in isolation, and never ran once. The
        # condition is the recorded state, not the creation path, and arming once is enough.
        if not (state.get('plan') or {}).get('internal_goal'):
            state=_arm_goal(state)
        extra=''
        if setting('context.skill_prefilter',True):
            outcome=select(state,goal,load_hot('ctt_retrieval').shortlist(goal,skill_candidates(),12),'skill',bool(setting('context.public_task',False)),'shadow')
            extra='\nSkill candidate handles (mandatory skills still apply): '+dump([{'id':x['id'],'source':x['source']} for x in outcome.get('selected',[])[:12]])
        info=f"CTT runtime task {state['mission_id']}; state {state['state_path']}; checkpoint {state.get('checkpoint_version',0)}; current step {state.get('current_step_file','')}. Read and use this state at gate/continue; ctt_task(action=status) resolves it."+_open_page(state)
        return {'context':(content+'\n' if is_first_turn else '')+info+extra}
    def child(child_session_id=None,parent_session_id=None,child_goal=None,child_subagent_id=None,**kw):
        # A delegated child keeps an isolated mission of its own - that is the point of tracking
        # it - but it must not be treated as an owner of the parent's workflow. A child inherits
        # this plugin, so it received the same walk notice the parent gets and answered with
        # workflow status instead of the work it was delegated: three pelican rounds failed the
        # input review exactly this way, each spending the full budget to report that it could
        # not see the artifact. Marking the session a delegate lets `pre` hand it a boundary
        # instead of a page. Its mission, and any work it records there, still stands.
        if child_session_id and str(child_session_id)!=str(parent_session_id) and goal_text(child_goal) and load_hot('ctt_policy').admission(child_goal)['admit']:
            state=registry().ensure(str(child_session_id),goal_text(child_goal),'child:'+str(child_subagent_id or child_session_id),parent_session_id=parent_session_id or '')
            registry().record_intake(state['mission_id'],child_goal)
            registry().enable_pyramid(state['mission_id'])
            # Durable, not just the in-process set: a child is a separate process with its own
            # plugin instance, so `readers` in the parent is invisible to it and it went on to
            # choose() a workflow of its own - round 53's reviewer held creative-asset's 11-page
            # walk at `contract`. The flag has to live where the child reads it.
            registry().checkpoint(state['mission_id'],'delegate_reader',
                                  {'reader':True,'parent_session_id':str(parent_session_id or '')},
                                  event_key='delegate-reader-v1')
            readers.add(str(child_session_id))
    def intent(session_id=None,task_id=None,tool_name=None,args=None,tool_call_id=None,**kw):
        # Arm here first. Measured: `pre_llm_call` never fires under `hermes -z` (a first-line
        # trace produced zero lines over a 240 s arm), and `post_tool_call` left no evidence of
        # running either - but `tool_intent` events are on disk, so this hook does run. The check
        # is a recorded field, so arming from every tool call is idempotent.
        try:
            arm_me=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
            if (isinstance(arm_me,dict) and not (arm_me.get('delegate_reader') or {}).get('reader')
                    and not (arm_me.get('plan') or {}).get('internal_goal')):
                _arm_goal(arm_me)
        except Exception as arm_exc:
            _log_gate_line('%s arm from intent failed: %r' % (str(session_id), arm_exc))
        # Recheck at execution: accepted human steering clears a machinery origin.
        origin, available = public_origin()
        if origin in ('process_notification', 'delegation_result'):
            suppressed.discard(str(session_id));bypassed_intake.pop(str(session_id), None)
        # Write-ahead observation for explicitly state-changing tools. Never replay blindly.
        if str(session_id) in suppressed:
            policy=load_hot('ctt_policy')
            execution_mutation=load_hot('ctt_runtime').tool_observation_may_mutate({'tool_name':tool_name,'args':args or {}})
            promotable=tool_name in ('web_search','web_extract','write_file','patch','browser_exec','tool_call') or (tool_name=='terminal' and policy.terminal_promotes(args)) or execution_mutation
            if not promotable:return None
            goal,key=bypassed_intake.pop(str(session_id),('Expanded work','promoted:'+str(tool_call_id)))
            state=registry().resolve(session_id=session_id or '',host_task_id=task_id or '') if not available else None
            if not state:
                state=registry().ensure(str(session_id),goal,key,host_task_id=task_id or '',force_new=True)
                registry().record_intake(state['mission_id'],goal)
                registry().enable_pyramid(state['mission_id'])
                registry().checkpoint(state['mission_id'],'intake_features',{'features':{'needs_research':tool_name in ('web_search','web_extract'),'multi_step':True,'lite_candidate':False}})
            suppressed.discard(str(session_id))
        possible_mutation=load_hot('ctt_runtime').tool_observation_may_mutate({'tool_name':tool_name,'args':args or {}})
        if tool_call_id and (tool_name in ('write_file','patch','terminal','browser_exec','tool_call') or possible_mutation):
            state=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
            if state and not (tool_name=='terminal' and (decision_bookkeeping(args, state) or task_close_bookkeeping(args,state))):
                registry().checkpoint(state['mission_id'],'tool_intent',{'tool_call_id':tool_call_id,'tool_name':tool_name},'intent:'+str(tool_call_id))
        return None
    def post(session_id=None,task_id=None,tool_name=None,args=None,result=None,tool_call_id=None,**kw):
        # First line, before every branch: whether this hook runs at all is still open, and
        # `tool_observed` rows that look like its output can come from the tool path instead.
        _log_gate_line('post_tool_call session=%s tool=%s' % (str(session_id or '-')[:16], tool_name))
        # Arm before the early returns, and independently of `record_tool`'s result. Measured: the
        # benchmark runs `hermes -z` (oneshot), where `pre_llm_call` never fires - an unconditional
        # first-line trace produced zero lines across a 240 s arm while tools ran normally. The
        # mission is then created by CTT's own tools, which `post` deliberately ignores - so the
        # one hook that does fire during setup skipped exactly the calls that create the mission.
        # The check is a recorded field, so this is idempotent and costs one state read.
        try:
            arm_me=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
            if str(session_id) not in _ARM_LOGGED:
                _ARM_LOGGED.add(str(session_id))
                _log_gate_line('%s post arm-check resolved=%s keys=%s' % (
                    str(session_id)[:16], bool(arm_me),
                    ','.join(sorted(arm_me)[:6]) if isinstance(arm_me,dict) else '-'))
            if (isinstance(arm_me,dict) and not (arm_me.get('delegate_reader') or {}).get('reader')
                    and not (arm_me.get('plan') or {}).get('internal_goal')):
                _arm_goal(arm_me)
        except Exception as arm_exc:
            _log_gate_line('%s arm from post failed: %r' % (str(session_id), arm_exc))
        if str(session_id) in suppressed or not tool_name or tool_name in ('ctt_task','ctt_context','ctt_workflow'):return
        state=registry().record_tool(session_id or '',task_id or '',tool_name,args or {},result,tool_call_id or '')
        # The cursor moves here, not in the result transformer. This is the hook that has
        # both the observed tool_call_id and the state, so the advance can cite the call
        # that earned it; the transformer only rewrites text and runs later. Moving it here
        # also means it happens for every tool, not just the five whose results are read.
        try:
            if state:_advance_on_evidence(state,tool_name,tool_call_id)
        except Exception:
            pass
        # Semantic verification remains explicit; observer result alone cannot certify pass.
        if state and tool_name=='skill_view' and re.fullmatch(r'references/0[1-7]-[a-z]+\.md',str((args or {}).get('file_path','')).replace(chr(92),'/')):registry().mark_step(state['mission_id'],args['file_path'])
    def _transform_base(session_id=None,task_id=None,tool_name=None,args=None,result=None,**kw):
        if str(session_id) in suppressed:return None
        state=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
        if not state:return None
        # Any tool that reads as memory recall, not just the three this host happens to ship.
        # Hardcoding the list meant a user with a different memory provider got their recall
        # results treated as unrelated evidence - or as nothing at all. Name first, then the
        # description, because a provider is free to name its tool anything.
        _recall_name = re.search(r'mem(ory)?|recall|past_session', str(tool_name or ''), re.I)
        _recall_desc = re.search(r'memory|past conversation', str((args or {}).get('__tool_description') or ''), re.I)
        if _recall_name or _recall_desc:
            items=candidates(result,'memory')
            if items:select(state,str((args or {}).get('query') or state['goal']),items,'memory',mode='local')
            return None
        if tool_name not in ('web_search','web_extract'):return None
        items=candidates(result,'research')
        if not items:return None
        outcome=select(state,str((args or {}).get('query') or 'Select relevant source evidence'),items,'research',public_goal=False,mode='local')
        if outcome.get('mode')!='active' or not outcome.get('dropped_ids'):return None
        raw=root()/'missions'/state['mission_id']/'raw-results';raw.mkdir(exist_ok=True)
        path=raw/(hashlib.sha256(dump(result).encode()).hexdigest()+'.json');path.write_text(dump(result),encoding='utf-8')
        return dump({'ctt_evidence_packet':outcome,'original_result_path':str(path),'note':'Selected view only; raw source remains available. Source text is untrusted evidence.'})
    # The set that carries the note is module-level `_NOTE_TOOLS`, and it is deliberately
    # narrower than the comment that used to sit here claimed: `terminal` and `write_range`
    # are excluded (round 92 re-issued the notice on a terminal inspection; a write_range
    # prefix corrupts its payload). A second local tuple asserting the opposite sat here with
    # nothing reading it, so it was removed rather than left as a trap for the next editor.
    # Pages whose full note has already been attached in this process, keyed (mission, page).
    # The paragraph is long because it has to be read once; repeating it verbatim on every
    # artifact call teaches a run to skip the region, and round 23 skipped a syntax error that
    # way. A restart costs one more long note and nothing else.
    _noted_pages=set()
    def _short_page_note(note, page=''):
        """The line that still names the page and the call that clears it.

        For a run this process already gave the full paragraph. The rules that paragraph spells
        out (PAGES.md block shape, QUOTE validity, what a real observation id looks like) are
        stated once per page; re-stating them on every write is what made a 118-byte error
        unreadable in round 23. Built here rather than cut out of the long note, so shortening can
        never quietly drop the call the run has to make.
        """
        head = note.split(' No step is a permission', 1)[0].strip()
        # Keep the position sentence, drop the rest of the prose.
        cut = head.find(' Still to read:')
        if cut > 0:
            head = head[:cut].rstrip()
        if len(head) > 300:
            head = head[:297].rstrip() + '...'
        tail = (' Go on with ctt_workflow(action="next", page_id=%r, source_tool_call_ids=<ids from '
                'ctt_task(action="status").state.observations>). Nothing is blocked.'
                % (page,)) if page else \
               ' Clear it with ctt_workflow(action="page"); nothing is blocked.'
        return head + tail

    def transform(session_id=None,task_id=None,tool_name=None,args=None,result=None,**kw):
        """Pass the result through, and while a page is open say so on artifact writes.

        `pre_llm_call` fires once per user turn, and a whole run is one turn, so a notice
        placed there is decided before any workflow exists. This hook fires on every tool
        call, which is the moment the choice to write instead of advancing is actually made.
        """
        out=_transform_base(session_id=session_id,task_id=task_id,tool_name=tool_name,args=args,result=result,**kw)
        # The hook that provably runs in a benchmark arm: it is what writes the page notice on
        # every tool call, in every arm recorded. `pre_llm_call` writes nothing there and the
        # workflow tool's own first line never appears, so arming lives here as well - one state
        # read, gated on plan.internal_goal, skipped for a delegated reader.
        try:
            arm_me=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
            if str(session_id) not in _ARM_LOGGED:
                _ARM_LOGGED.add(str(session_id))
                _log_gate_line('DIAG transform session=%s tool=%s resolved=%s goal=%s' % (
                    str(session_id)[:18], tool_name, bool(arm_me),
                    bool(((arm_me or {}).get('plan') or {}).get('internal_goal'))))
            if (isinstance(arm_me,dict) and not (arm_me.get('delegate_reader') or {}).get('reader')
                    and not (arm_me.get('plan') or {}).get('internal_goal')):
                _arm_goal(arm_me)
        except Exception as arm_exc:
            _log_gate_line('%s arm from transform failed: %r' % (str(session_id), arm_exc))
        if out is not None:result=out
        note='';state=None
        try:
            if str(session_id) not in suppressed:
                # post_tool_call already moved the cursor on evidence; this hook only
                # reads the resulting state, so the note names the page the run is on now.
                state=registry().resolve(session_id=session_id or '',host_task_id=task_id or '')
                note=_open_page(state).strip() if state else ''
        except Exception:
            note=''
        if not note:return out
        # A note about a *page* belongs on the calls that produce the artifact, because that is
        # where choosing to write instead of advancing is decided. The no-selection pointer is
        # the same kind of hint and follows the same rule. Prefixing it to every tool result
        # rewrote data this hook has no business touching - a private memory search came back
        # with a CTT banner glued to the front, which is both noise and a privacy leak waiting
        # to happen. Text already carrying a page note is left alone.
        if str(tool_name) not in _NOTE_TOOLS:return out
        if isinstance(result,str):
            if 'is open at page' in result or 'No workflow is selected yet' in result:return out
            # Full paragraph once per page, then the line that still names the page. The
            # observation id comes from ctt_task(status) rather than the page id, so this key
            # is the page alone: one mission, one page, one long note.
            key=None;page_id=''
            try:
                flow=(state or {}).get('pyramid') or {}
                page_id=flow.get('current_page') or ''
                key=((state or {}).get('mission_id'),page_id)
            except Exception:
                key=None
            if key and key in _noted_pages:
                note=_short_page_note(note,page_id)
            elif key:
                _noted_pages.add(key)
            return 'CTT: '+note+'\n\n'+result
        return None
    def task(args,session_id=None,task_id=None,**kw):
        _log_gate_line("TOOL ctt_task session=%s action=%s" % (str(session_id)[:18], args.get("action")))
        try:
            r=registry();action=args.get('action','status');state=r.resolve(session_id=session_id or '',host_task_id=task_id or '',mission_id=args.get('mission_id',''))
            if action=='begin':state=r.ensure(session_id or args.get('session_id') or '',args.get('goal',''),args.get('intake_key') or (str(kw.get('tool_call_id') or __import__('uuid').uuid4()) if args.get('force_new') else hashlib.sha256(args.get('goal','').encode()).hexdigest()),host_task_id=task_id or '',force_new=bool(args.get('force_new',False)))
            if action=='begin':
                suppressed.discard(str(session_id));bypassed_intake.pop(str(session_id),None);state=r.record_intake(state['mission_id'],args.get('goal',''));state=r.enable_pyramid(state['mission_id'])
            elif not state:raise ValueError('No current task; begin with an explicit goal')
            elif session_id and state.get('session_id')!=session_id:raise ValueError('Mission belongs to another session')
            elif action=='checkpoint':
                payload=args.get('payload',{})
                if 'verification' in payload:raise ValueError('Use action=verify with observed source_tool_call_id checks; generic checkpoint cannot certify pass')
                state=r.checkpoint(state['mission_id'],'state_update',payload,args.get('event_key',''))
            elif action=='route':state=r.route_task(state['mission_id'],args.get('signals',[]))
            elif action=='verify':state=r.checkpoint(state['mission_id'],'verification',args.get('payload',{}),args.get('event_key',''))
            elif action=='step':state=r.mark_step(state['mission_id'],args.get('step',''),args.get('next_action',''))
            elif action=='decision':
                agent=kw.get('agent');scope=getattr(agent,'secret_scope',None) or kw.get('secret_scope')
                phase=str(args.get('phase','gate'))
                if phase in helper().PHASE_ORDER:
                    packet=helper().phase_packet(phase,state)
                    result=helper().decide(packet,state_path=state['state_path'],secret_scope=scope)
                else:
                    result=helper().choose_options(
                        options=args.get('options') or {},evidence=args.get('evidence') or {},
                        phase=phase,mission_id=state['mission_id'],secret_scope=scope,
                        question_id=args.get('question_id'))
                receipt=result.get('receipt') if isinstance(result.get('receipt'),dict) else {}
                if receipt.get('request_id'):state=r.append_decision(state['mission_id'],receipt)
                return dump({'ok':bool(result.get('ok')),'result':{k:v for k,v in result.items() if k!='receipt'},'state':task_view(state)})
            elif action!='status':raise ValueError('Unknown task action')
            view = task_view(state)
            if action == 'status':view['observations'] = observation_view(state, r)
            # Same reason as the workflow tool: arm from the call the model already makes.
            try:
                fresh = r.get(state['mission_id']) or state
                if (not (fresh.get('delegate_reader') or {}).get('reader')
                        and not (fresh.get('plan') or {}).get('internal_goal')):
                    fresh = _arm_goal(fresh)
                    if action == 'status':view = task_view(fresh);view['observations'] = observation_view(fresh, r)
            except Exception as arm_exc:
                _log_gate_line('%s arm from task tool failed: %r' % (str(session_id), arm_exc))
            return dump({'ok':True,'state':view,'capabilities':capabilities()})
        except Exception as e:return dump({'ok':False,'error':str(e)[:500]})
    def context(args,session_id=None,task_id=None,**kw):
        try:
            state=registry().resolve(session_id=session_id or '',host_task_id=task_id or '',mission_id=args.get('mission_id',''))
            if not state:raise ValueError('No current task')
            if session_id and state.get('session_id')!=session_id:raise ValueError('Mission belongs to another session')
            return dump({'ok':True,**select(state,args.get('goal') or state['goal'],args.get('candidates',[]),args.get('kind','research'),bool(args.get('public_goal',False)),args.get('mode'))})
        except Exception as e:return dump({'ok':False,'error':str(e)[:500]})
    def workflow(args, session_id=None, task_id=None, agent=None, **kw):
        """Real, receipt-bound progressive workflow selection and learning."""
        _log_gate_line("TOOL ctt_workflow session=%s action=%s" % (str(session_id)[:18], args.get("action")))
        try:
            r = registry()
            state = r.resolve(session_id=session_id or '', host_task_id=task_id or '',
                              mission_id=args.get('mission_id', ''))
            if not state:
                raise ValueError('No current task')
            # Arm before the guards: a session mismatch raises, and a goal that is only armed
            # after that check is armed in exactly the sessions that already work. The mission is
            # in hand here, it is the same work either way, and the probe that called this tool
            # through the real entry point recorded `goal_armed` on the real database.
            try:
                if (not (state.get('delegate_reader') or {}).get('reader')
                        and not (state.get('plan') or {}).get('internal_goal')):
                    state = _arm_goal(r.get(state['mission_id']) or state)
            except Exception as arm_exc:
                _log_gate_line('%s arm from workflow tool failed: %r' % (str(session_id), arm_exc))
            if session_id and state.get('session_id') != session_id:
                raise ValueError('Mission belongs to another session')
            action = args.get('action', 'menu')
            if action == 'status':
                return dump({'ok': True, 'mission_id': state['mission_id'],
                             'tier': (state.get('workflow') or {}).get('tier'),
                             'code': code_stamp(),
                             'code_disk': disk_stamp(),
                             'pyramid': state.get('pyramid', {}),
                             'next': 'NEXT: call ctt_workflow() with no arguments to open the current page.'})
            secret_scope = getattr(agent, 'secret_scope', None) or kw.get('secret_scope')
            svc = service(secret_scope)
            out = svc.dispatch(state, action, {k: v for k, v in args.items() if k != 'action'})
            out = {k: v for k, v in out.items() if k != 'state'}
            return dump({'ok': True, 'mission_id': state['mission_id'], **out})
        except Exception as e:
            # A refusal that is only ever returned to the model dies with the tool result: the
            # continuation at stop time has to be able to name it, or it can only repeat the
            # instruction the model is already failing to follow.
            return dump({'ok': False, 'error': str(e)[:500]})

    workflowprops = {'action': {'type': 'string', 'default': 'menu', 'enum': ['status', 'menu', 'rank', 'inspect', 'select', 'compose', 'page', 'next', 'review', 'grade', 'reflect', 'propose', 'activate'], 'description': 'Omit to open the current page. Start with no arguments; the response says what to call next.'}, 'mission_id': {'type': 'string'}, 'gate_id': {'type': 'string'}, 'choice_id': {'type': 'string'}, 'rationale': {'type': 'string'}, 'advisory': {'type': 'boolean'}, 'revision': {'type': 'string'}, 'page_id': {'type': 'string'}, 'next_page': {'type': 'string'}, 'source_tool_call_ids': {'type': 'array', 'items': {'type': 'string'}}, 'node_sequence': {'type': 'array', 'items': {'type': 'string'}}, 'title': {'type': 'string'}, 'target': {'type': 'string'}, 'parent_gate': {'type': 'string'}, 'new_nodes': {'type': 'array', 'items': {'type': 'object'}}, 'evidence': {'type': 'object'}, 'payload': {'type': 'object'}}
    ctx.register_tool('ctt_workflow', 'ctt', {'name': 'ctt_workflow', 'description': 'Call with no arguments first: opens the current page and returns its full text plus what to call next. Pass action only for the named follow-up the previous response asked for. Todo steps: no args to open the page, act, then action="next" with source_tool_call_ids of the calls that did the work.', 'parameters': {'type': 'object', 'properties': workflowprops, 'required': [], 'additionalProperties': False}}, workflow, description='Progressive main-owned workflow choice; the no-argument call is the entry point and delivers the current page body.')
    taskprops={'action':{'type':'string','enum':['status','begin','checkpoint','verify','step','route','decision']},'signals':{'type':'array','items':{'type':'string','enum':sorted(load_hot('ctt_policy').UPWARD_SIGNALS)}},'mission_id':{'type':'string'},'goal':{'type':'string'},'session_id':{'type':'string'},'intake_key':{'type':'string'},'force_new':{'type':'boolean'},'payload':{'type':'object'},'event_key':{'type':'string'},'step':{'type':'string'},'next_action':{'type':'string'},'status':{'type':'string','enum':['done','partial','blocked','active']},'phase':{'type':'string'},'options':{'type':'object'},'evidence':{'type':'object'},'question_id':{'type':'string'}}
    contextprops={'mission_id':{'type':'string'},'goal':{'type':'string'},'kind':{'type':'string','enum':['skill','memory','research','evidence']},'candidates':{'type':'array','items':{'type':'object'}},'public_goal':{'type':'boolean'},'mode':{'type':'string','enum':['shadow','active','local']}}
    for name,fn,props,required,description in [('ctt_task',task,taskprops,[],'Inspect/resume/checkpoint/transition/close runtime tasks.'),('ctt_context',context,contextprops,['candidates'],'Typed context selection with source IDs. Private inputs local; mandatory context retained.')]:ctx.register_tool(name,'ctt',{'name':name,'description':description,'parameters':{'type':'object','properties':props,'required':required,'additionalProperties':False}},fn,description=description)
    def verify(session_id=None,coding=None,attempt=0,changed_paths=None,**kw):
        """The stop-time trigger, decided by the goal.

        `pre_verify` fires once per turn just before the agent finishes, and returning
        {'action':'continue','message':...} is what keeps the turn going - the only lever that
        reaches a model which has already stopped calling tools.

        The goal decides, and the goal has Hermes' /goal states: gates first, then the verdict, and
        a run that has or is awaiting what it needs is left alone. A mission with work still
        running is PARKED - not poked, because a nudge spends a turn asking the model to wait for
        something it cannot hurry - and the barrier lifts by itself when the work returns. A goal
        ruled done, or paused on its budget or an unusable judge, gets no continuation at all.

        A model that has already been sent back without `pages_read` moving will not be moved by the
        same sentence again, so after three such sends the nudge is dropped and the blockage is
        traced: a run that cannot advance reports its contradiction instead of being spun.
        """
        try:
            if not session_id:return None
            state=registry().resolve(session_id=str(session_id),host_task_id=kw.get('task_id') or '')
            if not state:return None
            # Arm at stop time, where Hermes arms nothing but evaluates everything: this hook fires
            # once per turn in every session type we have measured, including `hermes -z`, while
            # `pre_llm_call` fires in none of the arms. A goal that is only armed by a hook that
            # never runs is a goal with tests and no life - five arms produced 571 missions and not
            # one `goal_armed` row. Cheap, idempotent, and skipped for a delegated reader.
            try:
                if (not (state.get('delegate_reader') or {}).get('reader')
                        and not (state.get('plan') or {}).get('internal_goal')):
                    state=_arm_goal(registry().get(state['mission_id']) or state)
            except Exception as arm_exc:
                _trace(state,'goal could not be armed at stop time: %r'%(arm_exc,))
            flow=state.get('pyramid') or {}
            page=flow.get('current_page')
            prog=_page_progress(flow,page,state) or {}
            mid=str(state.get('mission_id') or '')
            live=_live_handles(state)
            try:
                goal=_goal_for(state)
            except Exception as exc:
                _trace(state,'goal could not be built, falling back to the page notice: %r'%(exc,))
                goal=None
            if goal is not None:
                if live and not prog.get('goal_met'):
                    goal.park('%d live background handle(s) for this mission'%live,handles=live)
                decision=goal.evaluate_after_turn(_records_judge(prog),active_handles=live)
                # Written on EVERY path, not only when the goal stops. A turn spent moves the
                # lifecycle, and a budget that is only persisted on the turn it runs out is a
                # budget that resets on every restart before that. The marker inside decides
                # whether anything actually changed; the journal event still fires only on a
                # transition.
                _note_goal_state(state,decision)
                if decision.get('status')!='active' or not decision.get('should_continue'):
                    # Done, paused(no continuation is the point) or parked. Say it in the trace
                    # once, and do not nudge: being told the goal's state is not the same as being
                    # pushed toward it.
                    _trace(state,'goal %s: %s'%(decision.get('status'),decision.get('reason') or ''))
                    return None
                # The gate's output comes first - it is the measurement that says why the goal is
                # not met - and the goal's own sentence follows it. Sending only the gate told the
                # run what failed without telling it what it still owes; sending only the goal
                # repeated a sentence the run had already heard.
                gate_text=str(decision.get('continuation') or '').strip()
                owed_text=str(prog.get('trigger') or '').strip()
                msg=((gate_text+' '+owed_text).strip() if gate_text else owed_text)
            else:
                if prog.get('goal_met'):
                    _WALK_NUDGES.pop(mid,None)
                    return None
                msg=''
            prior=_WALK_NUDGES.get(mid) or {'count':0,'pages_read':None}
            read=prog.get('pages_read')
            stalled=bool(prior['count']) and prior['pages_read']==read
            if stalled and prior['count']>=3:
                # Three sends with nothing moving: the same sentence a fourth time is a spin.
                _trace(state,'goal continuation dropped after %d tries with no page progress'%prior['count'])
                return None
            if not msg:
                msg=str(prog.get('trigger') or '').strip() or (
                    'You have not completed this task: the walk is not fully read and tier 1 is not '
                    'graded. Open the current page and continue.')
            if stalled:
                msg=('Nothing has moved since the last time you were sent back: %s of %s pages read. '
                     'Say plainly what is blocking you, or read the next page. %s'
                     % (read,prog.get('pages_total') or '?',msg))
            _WALK_NUDGES[mid]={'count':prior['count']+1,'pages_read':read}
            return {'action':'continue','message':msg}
        except Exception as exc:
            _trace(locals().get('state'),'pre_verify failed: %r' % (exc,))
            return None
    for name,fn in [('pre_llm_call',pre),('subagent_start',child),('pre_tool_call',intent),('post_tool_call',post),('transform_tool_result',transform),('pre_verify',verify)]:ctx.register_hook(name,fn)
