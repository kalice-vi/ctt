"""Run one benchmark arm and write a receipt.

Reconstruction of the round-10 launcher, which lived only in a scratch directory. Every field
here is read from something that still exists - the profile config, the brief on disk, the
plugin's own plugin.yaml - so a receipt cannot claim a configuration nobody can check. It
refuses to run if a brief's hash does not match the cohort's, because an arm run against a
different brief is not an arm.

Usage:
    python run_arm.py village-ctt --round 23 [--dry-run]

Arm naming: <topic>-<treatment>, treatment in {none, superpowers, ctt}.
Treatment selects the Hermes profile; the profile is what carries the plugin and the skills.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

COHORT = Path(os.environ.get(
    'CTT_BENCH_COHORT',
    str(Path.home() / 'AppData/Local/hermes/cache/scratch/'
        'ctt-svg-village-20261128/animated-svg')))
HERMES_HOME_DIR = Path(os.environ.get(
    'HERMES_HOME', str(Path.home() / 'AppData/Local/hermes')))
PROFILES = {
    'none': 'bmnonesol',
    'superpowers': 'bmspowersol',
    'ctt': 'bmcttsol',
    'skill': 'bmskillsol',
    'goal': 'bmgoalsol',
    # CTT carried as a skill rather than as a runtime. Same profile as the skill arm because that is
    # the profile whose runs finish: measured, the skill arm ended in 152.77 s where the plugin arm
    # spent its whole budget and left no record.
    'cttskill': 'bmskillsol',
    # Same profile: this arm carries text and nothing else, so the profile must carry no plugin.
    'three-tier': 'bmskillsol',
}
PLUGIN = HERMES_HOME_DIR / 'plugins/ctt/.hermes-plugin'
HERMES = HERMES_HOME_DIR / 'hermes-agent/venv/Scripts/hermes.EXE'

# A ten-row workflow costs roughly 25 tool iterations per row at this model: r527 completed four
# rows in 100 iterations and 2,439 s of a 5,400 s budget, then stopped on the iteration cap with
# six rows and the whole output-review half of the ladder unrun. The cap now sits above what a
# full walk needs, so the budget - which is time - is what bounds a run, not a turn counter.
MAX_TURNS = 320

MODEL = 'gpt-6-luna-silicloud'
PROVIDER = 'vilao'
# `ultra` is the top level hermes accepts, and it is the level this model was probed at: it answers
# at ultra, and all three arms of the comparison run at the same level so effort is not a variable.
# The measured wording for this level belongs to the model that produced it — the prose-vs-titles
# finding was deepseek's, and re-measuring it here is a separate probe, not an assumption to carry.
REASONING = 'ultra'

# Apply this budget explicitly to the agent as well as the outer child-process timer.
# The agent gives a wrap-up notice at 80%; the subprocess timer is the hard ceiling.
# Older rounds recorded the outer budget but inherited a separate 1800s profile budget.
# Their early endings therefore cannot be attributed to workflow guidance alone.
# Measured: a 10-row walk at this model ran 4,538 s and still had rows 5 and 6 open when the 80%
# wrap-up notice fired at 4,387 s of a 5,400 s budget. 5,400 s is not enough for the ladder; 9,000 s
# gives the review half of the ladder the room the build half consumed, which is roughly what r528
# spent on rows 1-4 alone.
RUN_BUDGET = 9000

# The brief hashes round 10 was measured against. A mismatch means someone edited the brief and
# the comparison would silently stop being matched.
BRIEF_SHA = {
    'village': 'e686891e3dc2441e57e7a6927564f458a5b7c7af8d0d1ad3a5d3c07b68bf53ed',
    'city': '9c054701605d44de34420eb6fd84df940c87a441d60076a473404e6a3ef3a409',
    'harbour': '78b6df746f967f5e3b563623cf299900ad53fbc3e48744f1588a7c8aaa5b1869',
    # Pelican is the animated challenge: same three-arm treatment, different subject. Its brief
    # pins to the upstream pelican-bench prompt plus the animation and self-containment
    # constraints, so all three arms animate the same subject under the same rules.
    'pelican': 'a2711ba76ac4085308c2eab51f8fab8765305d958cf49a37f2f06dfcdf109d43',
}

ARTIFACT_HINT = {'village': 'village.svg', 'city': 'district.svg', 'harbour': 'harbour.svg',
                 'pelican': 'pelican.svg'}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def catalog_mode(profile_dir):
    """The catalog the run will read, resolved the way the plugin resolves it.

    CTT_CATALOG wins, then a `catalog` marker file under the profile's plugin-data, then the
    plugin's own default. Round 10 pinned CTT_CATALOG=markdown in its launcher and never recorded
    it in the receipts, so its numbers cannot be reproduced from the JSON alone.

    The default is `markdown`, because that is what the plugin is. It was `json` while a
    generated catalogue existed beside the markdown one; that builder is gone, so a run
    resolving to `json` reads a catalogue nobody ships, and `sync_catalog` skips its copy in
    that mode - which is how every round from 470 to 511 ran with `catalog_sha256: None` and a
    catalogue it never refreshed. Asking for `json` explicitly still works and the receipt says so.
    """
    env = (os.environ.get('CTT_CATALOG') or '').strip().lower()
    if env in ('json', 'markdown'):
        return env, 'env'
    marker = profile_dir / 'plugin-data/ctt/catalog'
    try:
        if marker.is_file():
            value = marker.read_text(encoding='utf-8').strip().lower()
            if value in ('json', 'markdown'):
                return value, 'marker'
    except OSError:
        pass
    return 'markdown', 'default'


def sync_catalog(profile_dir, mode):
    """Make the profile read the catalog this repo actually has, and say which bytes it read.

    An arm runs with HERMES_HOME pointed at its own profile, so it loads
    <profile>/plugins/ctt/.hermes-plugin/md-catalog - a copy taken whenever the profile was
    created. Nothing refreshed that copy, so after a catalog fix every arm kept reading the
    old guide and the receipt could not tell: round 47's CTT arm reported the exact defect
    the fix removes, because it ran the pre-fix copy made hours earlier.

    Returns a digest over (relative path, sha256) of every catalog file, so two runs claiming
    the same configuration can be compared without diffing the tree by hand.
    """
    src = PLUGIN / 'md-catalog'
    if mode != 'markdown' or not src.is_dir():
        return None
    dst = profile_dir / 'plugins/ctt/.hermes-plugin/md-catalog'
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        # Windows holds a file open for a moment after the writer closes it, and an arm died at
        # startup on `PermissionError: [WinError 32] ... used by another process` with no process
        # left to blame. Retrying is the honest handling of a lock that expires; failing the round
        # because an indexer was reading a markdown file is not.
        for attempt in range(6):
            try:
                shutil.rmtree(dst)
                break
            except OSError:
                if attempt == 5:
                    shutil.rmtree(dst, ignore_errors=True)
                else:
                    time.sleep(0.5)
    shutil.copytree(src, dst, dirs_exist_ok=True)
    h = hashlib.sha256()
    for p in sorted(dst.rglob('*.md')):
        h.update(str(p.relative_to(dst)).replace('\\', '/').encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def sync_plugin_code(profile_dir):
    """Make the profile load the plugin declaration this repo has, and record which bytes those are.

    The plugin is guidance: `register()` is a no-op and `provides_tools` is empty, so the only
    file that can differ between the repository and a profile copy is the declaration itself.
    This used to sync `ctt_*.py` and `catalog_contract.py` as well - the runtime - and it kept
    doing so for a while after those files were deleted, which is how a dry run found it copying
    nothing but `plugin.yaml` and still calling itself a code sync.

    Returns a digest over the synced files, or None when there is nothing to sync.
    """
    if not PLUGIN.is_dir():
        return None
    dst = profile_dir / 'plugins/ctt/.hermes-plugin'
    if not dst.is_dir():
        return None
    repo = Path(__file__).resolve().parents[1]
    source = repo if (repo / 'plugin.yaml').is_file() else PLUGIN
    global_dst = HERMES_HOME_DIR / 'plugins/ctt/.hermes-plugin'
    targets = [dst] + ([global_dst] if global_dst.is_dir() else [])
    synced = []
    src = source / 'plugin.yaml'
    if not src.is_file():
        return None
    for target_dir in targets:
        target = target_dir / src.name
        # Windows holds a file for a moment after the writer closes it, and a dry run died here
        # on `WinError 32` with no other process in the process list to blame. Retrying is the
        # honest handling of a lock that expires; failing a round because an indexer was reading
        # a markdown file is not.
        for attempt in range(6):
            try:
                shutil.copy2(src, target)
                break
            except OSError:
                if attempt == 5:
                    raise
                time.sleep(0.5)
        if target_dir == dst:
            synced.append(target)
    for target_dir in targets:
        shutil.rmtree(target_dir / '__pycache__', ignore_errors=True)
    # Digest with line endings normalised: the repository holds CRLF where the synced copies hold
    # LF, so raw bytes differ between two copies of the same file and the field would fail at the
    # one comparison it exists for - which copy is running.
    h = hashlib.sha256()
    for p in sorted(synced, key=lambda q: q.name):
        h.update(p.name.encode())
        text = p.read_text(encoding='utf-8', errors='replace')
        h.update(text.replace(chr(13) + chr(10), chr(10)).encode('utf-8'))
    return h.hexdigest() if synced else None


def plugin_version(profile_dir):
    """The version of the plugin that arm will actually load.

    An arm runs with HERMES_HOME pointed at its own profile, so the plugin it loads is
    <profile>/plugins/<name>, not the shared install. Reading the shared one reported 3.4.7 for a
    run that loaded 3.4.5 - a receipt naming code the arm never ran. Round 10 has the same
    defect: its JSON says 3.4.0 while launch.json recorded 3.3.5 for the same runs.
    """
    for candidate in sorted((profile_dir / 'plugins').glob('ctt/.hermes-plugin/plugin.yaml')) \
            if (profile_dir / 'plugins').exists() else []:
        text = candidate.read_text(encoding='utf-8')
        for line in text.splitlines():
            if line.startswith('version:'):
                return line.split(':', 1)[1].strip().strip('"\'')
    # No profile copy means the shared install is what resolves.
    shared = PLUGIN / 'plugin.yaml'
    if shared.exists():
        for line in shared.read_text(encoding='utf-8').splitlines():
            if line.startswith('version:'):
                return line.split(':', 1)[1].strip().strip('"\'')
    return None


def find_brief(topic, round_no):
    """The brief is the file whose hash matches, wherever it ended up in the cohort tree."""
    exact = COHORT / 'briefs' / topic / 'BRIEF.md'
    if exact.exists() and sha256(exact) == BRIEF_SHA[topic]:
        return exact
    for path in sorted(COHORT.rglob('BRIEF.md')):
        if sha256(path) == BRIEF_SHA[topic]:
            return path
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('arm')
    ap.add_argument('--round', type=int, required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--max-turns', type=int, default=MAX_TURNS)
    ap.add_argument('--budget', type=int, default=RUN_BUDGET)
    args = ap.parse_args()

    topic, _, treatment = args.arm.partition('-')
    if treatment not in PROFILES:
        sys.exit('unknown treatment %r in arm %r' % (treatment, args.arm))
    if topic not in BRIEF_SHA:
        sys.exit('unknown topic %r' % topic)

    profile = PROFILES[treatment]
    profile_dir = Path(os.environ.get(
        'CTT_BENCH_PROFILES',
        str(Path.home() / 'AppData/Local/hermes/profiles'))) / profile
    if not profile_dir.exists():
        sys.exit('profile missing: %s' % profile_dir)

    # The lock is taken here, before anything on disk is touched, because the run that follows begins
    # by clearing its work directory. Measured: round 79's three attempts were refused by this lock at
    # 00:25 and still wiped round 78's stdout.log and stderr.log on the way out - a refused run
    # destroying the evidence of the run before it is worse than the collision it guards against.
    # Held until this process exits, including on an exception, so a crash does not wedge the profile.
    import atexit
    atexit.register(release_bench_lock, acquire_bench_lock(profile_dir, args.arm))

    brief = find_brief(topic, args.round)
    if brief is None:
        sys.exit('no BRIEF.md in the cohort matches %s against sha %s'
                 % (topic, BRIEF_SHA[topic]))

    work = COHORT / ('round%d' % args.round) / 'runs' / args.arm
    # A rerun must not inherit the previous run's files. The artifact scan below reads whatever
    # is in this directory and cannot tell a stale file from one this invocation wrote, so a
    # dirty directory can report a pass for a run that produced nothing.
    if work.exists() and any(p.name != 'BRIEF.md' for p in work.iterdir()):
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy2(brief, work / 'BRIEF.md')
    # The bar. A run that writes its own criteria is graded against a bar of its own choosing, and with
    # one sample per cell there is no way to tell an easy bar from good work - which is why one arm in 24
    # passed every gate. The pre-registered set is frozen in the repo and copied in, so the run is handed
    # the bar rather than asked for it, and `prereg` refuses a run that moved it without a reason.
    prereg_src = Path(__file__).resolve().parents[1] / 'bench' / 'preregistered' / ('%s.json' % topic)
    prereg_sha = ''
    if prereg_src.is_file():
        shutil.copy2(prereg_src, work / 'preregistered.json')
        prereg_sha = hashlib.sha256((work / 'preregistered.json').read_bytes()).hexdigest()
    else:
        print('  warning: no pre-registered criteria for %s, so `prereg` will refuse this run' % topic)
    # The request is a control, not a scratch file, and this is where it stops being one. An arm that
    # rewrites its own BRIEF.md is being graded against a paper it wrote - three arms did exactly that
    # across rounds 83 and 84 before anyone noticed, because nothing compared the file it was handed
    # with the file it left behind. The digest is taken here and checked after the run.
    brief_path = work / 'BRIEF.md'
    brief_hash_before = hashlib.sha256(brief_path.read_bytes()).hexdigest()

    # Sync first, then describe: an independent reviewer found the receipt naming the version that
    # was in the profile *before* the copy, so it could describe a plugin the run never loaded.
    catalog, catalog_source = catalog_mode(profile_dir)
    catalog_sha = sync_catalog(profile_dir, catalog)
    plugin_source_sha = sync_plugin_code(profile_dir)
    # The `skill` comparator carries `task-pipeline`, not `ctt-pipeline`, and nothing synced or
    # hashed it: its skill_sha256 stayed empty, the manifest skips comparison on an empty digest, and
    # two runs of the same arm could silently use different skill text. An auditor called this high.
    skill_sha = sync_skill(profile_dir, treatment) if treatment in ('cttskill', 'skill', 'three-tier') else ''
    version = plugin_version(profile_dir)
    # The repository state as it was when the code was copied, not after the run. Freezing the
    # manifest before this existed is why every manifest arm entry recorded `repo_commit: null` while
    # the receipt beside it carried a commit - the manifest could not show revision spread because it
    # never had the revision.
    repo_state = _repo_state()
    plan = {
        'arm': args.arm, 'topic': topic, 'treatment': treatment, 'round': args.round,
        'profile': profile, 'plugin_version': version,
        'plugin_source_sha256': plugin_source_sha,
        'catalog': catalog, 'catalog_source': catalog_source,
        'catalog_sha256': catalog_sha,
        'model': MODEL, 'provider': PROVIDER,
        'reasoning_effort': REASONING,
        'max_turns': args.max_turns, 'run_budget': args.budget,
        'brief': str(brief), 'brief_sha256': sha256(brief),
        'work': str(work),
        'skill_sha256': skill_sha,
        'preregistered_sha256': prereg_sha,
        'repo_commit': repo_state['repo_commit'],
        'repo_dirty': repo_state['repo_dirty'],
        'repo_dirty_paths': repo_state['repo_dirty_paths'],
    }

    # A round is a set of conditions, and it stops being one the moment an arm runs under
    # different ones. Measured: round 64 recorded three repo commits and two plugin digests across
    # its nine arms, so "round 64" was never one revision and the comparison silently spanned
    # revisions. The manifest is written by the first arm and checked by every later one; a
    # difference that changes what the arm is answering refuses the run instead of producing a
    # result nobody can compare.
    manifest = freeze_or_check_manifest(
        COHORT / ('round%d' % args.round) / 'MANIFEST.json', plan)
    plan['manifest_sha256'] = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode('utf-8')).hexdigest()

    if args.dry_run:
        print(json.dumps(plan, indent=1))
        return


    env = dict(os.environ)
    # The profile directory IS the home: that is what selects its config, its plugins and its
    # .env. HERMES_PROFILE alone leaves HERMES_HOME pointing at the shared tree.
    env['HERMES_HOME'] = str(profile_dir)
    env['HERMES_PROFILE'] = profile
    env['CTT_BENCH_PROFILE'] = profile
    # A bench arm must not inherit an interactive approval expectation.
    env.pop('HERMES_YOLO_MODE', None)
    # Nor a session. Measured: the arm inherited HERMES_SESSION_ID, HERMES_AGENT and
    # HERMES_SUPERVISED_CHILD from the gateway that launched it, attached itself to that session,
    # and ran inside the gateway process - where `ctt_host.py` is whatever was on disk when the
    # gateway started (pid 20500, 2026-12-07) and is never re-executed. Every host-side fix since
    # then was silently untested, and the arm's argv was `gateway run` rather than its own command
    # line. An isolated run needs an isolated environment, not just a different HERMES_HOME.
    for _inherited in ('HERMES_SESSION_ID', 'HERMES_SESSION_CHAT_ID', 'HERMES_SESSION_PLATFORM',
                       'HERMES_SESSION_USER_ID', 'HERMES_SESSION_USER_ID_ALT',
                       'HERMES_SESSION_ACTOR_NAME', 'HERMES_SESSION_USER_NAME',
                       'HERMES_UI_SESSION_ID', 'HERMES_AGENT', 'HERMES_SUPERVISED_CHILD',
                       'HERMES_TUI_GATEWAY_URL', 'HERMES_CRON_SESSION', 'HERMES_EXEC_ASK'):
        env.pop(_inherited, None)

    prompt = (work / 'BRIEF.md').read_text(encoding='utf-8')
    if treatment == 'goal':
        # The same guidance block as the skill arm, but carried as the goal the run works to,
        # with the completion contract stated. It cannot go on the command line: Windows caps a
        # process argument list at 32,767 characters and this block is 50KB, so the first attempt
        # died with WinError 206 before the agent started. The file is written into the working
        # directory and the prompt names it as the goal. That is an approximation of a real
        # /goal session - an interactive goal holds the text itself - and should be reported as
        # one: a run can skip a file it was told to read, and cannot skip text it was given.
        goal_src = (Path(__file__).resolve().parents[1] / 'skill-pipeline' / 'GOAL.md')
        (work / 'GOAL.md').write_text(goal_src.read_text(encoding='utf-8'), encoding='utf-8')
        prompt += ('\n\nYour goal is written in GOAL.md in this directory. Read it first with '
                   'read_file, then work to it: it defines the nine mandatory stages and states '
                   'exactly what must be true before this task may be called complete. Do not '
                   'declare the task finished while any line of its FINISH LINE is unmet.')
    if treatment == 'ctt':
        # The exact shape, because "record the reviewers" produced a nearly-right file: round 134
        # wrote `criteria_review` at the top level where the gate reads `input.criteria_review`, and
        # the gate answered "no input reviewer's criteria_review" about a file that held one. The
        # schema was in the repository and never in front of the run.
        schema_src = Path(__file__).resolve().parents[1] / 'scripts' / 'reviewers.schema.json'
        if schema_src.is_file():
            (work / 'reviewers.schema.json').write_text(schema_src.read_text(encoding='utf-8'),
                                                        encoding='utf-8')
    if treatment == 'ctt':
        # The completion contract, in the run's own words, because the artifact is not the bar.
        #
        # Rounds 130 and 131 both chose `creative-asset`, read one page of eleven, wrote the SVG and
        # stopped - a self-contained brief reads as finished the moment the file exists, and the
        # remaining ten pages look like extra work rather than the work. The gates can say what is
        # missing (they do, on every turn) but nothing told the run that a walk existed to finish.
        # This states the same condition the gates check, so "done" means the same thing inside the
        # run as it does outside it. It is an approximation of an interactive session where the
        # human holds that bar, and is reported as one.
        prompt += ("\n\nThis run is judged by the CTT walk, not by the artifact alone. Do these in order and do "
                   "not stop at the first one:\n"
                   "  1. ctt_workflow(action=\"menu\"), then choose the workflow that fits;\n"
                   "  2. open each page in turn and clear it with the tool call that did the work - "
                   "ctt_workflow(action=\"page\") to read it, then ctt_workflow(action=\"next\") with real "
                   "ids from ctt_task(action=\"status\").state.observations;\n"
                   "  3. before building, spawn an INDEPENDENT input reviewer as a real subagent and "
                   "have it settle the criteria in THREE depths, not one: tier 1 (the floor that must "
                   "be met), tier 2 (the quality bar), tier 3 (the finishing detail) - a settled set "
                   "with only tier 1 is not the three tiers the gate reads; record its "
                   "`criteria_review` in `reviewers.json` beside the artifact;\n"
                   "  4. build the artifact the pages describe;\n"
                   "  5. spawn a second, independent output reviewer and have it grade the finished "
                   "artifact criterion by criterion; record its `grades` in `reviewers.json`;\n"
                   "  5b. if any criterion comes back anything other than `met`, REPAIR the artifact and "
                   "run another review loop with the same reviewer until every tier-1 criterion is "
                   "`met`; a `not met` verdict left standing is not a finished run;\n"
                   "  The exact shape of that file is `reviewers.schema.json` in this directory: it must "
                   "be an object with `input` and `output`, each holding `reviewer`, `delegation_id` "
                   "and - for the input reviewer - `criteria_review`. A file that holds the same "
                   "content in another shape is not read.\n"
                   "  6. write `PAGES.md` - one block per page, opening with the exact page id, holding a "
                   "verbatim sentence of at least fifteen words from that page.\n"
                   "You spawn subagents with your delegation tool; measured, that tool works in this "
                   "mode. The run is complete when ctt_workflow reports the goal met - every page "
                   "cleared, every tier-1 criterion graded done-review, both reviewers recorded.")
    if treatment == 'cttskill':
        prompt += ("\n\nUse the `ctt-pipeline` skill: call skill_view(name='ctt-pipeline') before "
                   "you start, and follow its eleven nodes in order. It tells you which two files to "
                   "write beside the artifact, and the completion gate reads them.")
    if treatment == 'three-tier':
        prompt += ("\n\nUse the `ctt-3tier` skill: call skill_view(name='ctt-3tier') before you "
                   "start. It tells you which branch file to open, which workflow inside it, and then "
                   "to walk that workflow's nodes one at a time, checkpointing into a mission file.")
    if treatment == 'skill':
        # The arm carries the nine stages as a skill and nothing else - no plugin, no runtime.
        # The prompt has to name it, because a skill is offered by name and description and the
        # agent chooses whether to load it; a test that hopes it gets chosen measures luck.
        prompt += ("\n\nUse the `task-pipeline` skill: call skill_view(name='task-pipeline') "
                   "before you start, and follow its nine stages in order.")
    # Both limits must reach the agent, not just its receipt and outer process timer.
    # A profile-level 1800s run budget otherwise injects an early wrap-up notice even
    # when this harness promises 5400s. Keep the model's limits explicit per launch.
    cmd = [str(HERMES), 'chat', '--oneshot', '-q', prompt, '--yolo', '--in', str(work),
           '-m', MODEL, '--provider', PROVIDER, '--reasoning', REASONING,
           '--max-turns', str(args.max_turns), '--run-budget', str(args.budget)]

    started = time.time()
    timed_out = False
    # `hermes.exe` in venv/Scripts is a launcher stub that spawns the real python.exe, and that
    # grandchild inherits the stdout pipe. `subprocess.run(timeout=...)` kills only its direct
    # child, so communicate() then blocks forever on a pipe the grandchild still holds - the arm
    # overruns its budget and the runner itself hangs after the model process is already dead.
    # Start it in its own process group and kill the whole tree on expiry.
    launched_pid = None
    proc = subprocess.Popen(cmd, cwd=str(work), env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding='utf-8',
                            errors='replace', start_new_session=(os.name != 'nt'),
                            creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0))
    launched_pid = proc.pid
    try:
        out, err = proc.communicate(timeout=args.budget)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        rc = None
        if os.name == 'nt':
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                           capture_output=True)
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                proc.kill()
        try:
            out, err = proc.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = '', ''
    if out is None:
        out = ''
    if err is None:
        err = ''
    elapsed = time.time() - started

    (work / 'stdout.log').write_text(out or '', encoding='utf-8', errors='replace')
    (work / 'stderr.log').write_text(err or '', encoding='utf-8', errors='replace')

    # Attribute the run to the mission it created, now, while the time window is known.
    #
    # The gate could find the mission store but not the mission: mission state records no work path,
    # and the newest mission on the host is usually the agent's own session, not the arm. Recency
    # read from the gate would have reported somebody else's walk with full confidence. The window
    # is only knowable here, so the harness that ran the arm writes the id and the gate reads it.
    # Attributed now, with both ends of the window known: the run began at `started` and ended
    # `elapsed` later, so a mission outside that span belongs to another run.
    _attribute_mission(profile_dir, work, started, until=started + elapsed + 120,
                        child_pid=launched_pid)

    artifacts = []
    for path in sorted(work.iterdir()):
        if path.is_file() and path.suffix.lower() in ('.svg', '.md', '.html', '.py', '.json') \
                and path.name != 'BRIEF.md':
            artifacts.append({'name': path.name, 'size': path.stat().st_size,
                              'sha256': sha256(path)})

    hint = ARTIFACT_HINT[topic]
    artifact = next((a for a in artifacts if a['name'] == hint), None)

    state = _repo_state()
    # The run's code was copied from the tree as it was at launch. If the tree moved during the run,
    # that is worth recording - but it does not change what the arm ran, so the launch value stands
    # and the drift is named beside it.
    if state['repo_commit'] != plan.get('repo_commit'):
        plan['repo_commit_moved_during_run'] = {'from': plan.get('repo_commit'),
                                                'to': state['repo_commit']}
    plan['repo_commit_after_run'] = state['repo_commit']
    # A commit sha names a revision; it does not say the bytes on disk were that revision. Record
    # the difference where there is one, so "which code produced this artifact" has an answer that
    # survives an edited working tree.
    plan['repo_dirty'] = state['repo_dirty']
    plan['repo_dirty_paths'] = state['repo_dirty_paths']
    receipt = dict(plan)
    receipt.update({
        'session_id': _session_id(out),
        'returncode': rc, 'timeout': timed_out,
        'elapsed_seconds': round(elapsed, 2),
        'artifact': artifact,
        'files': artifacts,
    })
    # A three-tier run is only a three-tier run if it walked the ladder. Without this, r534 harbour
    # delivered an artifact after ticking five of ten rows and the receipt looked identical to a
    # complete one - integrity ok, artifact present, returncode 0 - so nothing in the record said the
    # review half of the ladder had never run.
    receipt['ladder'] = _ladder_state(work)
    # Why an arm that exited cleanly produced nothing. Without this, `returncode: 0` with a null
    # artifact is one value for a crash, a silent no-op and a question asked of an operator who is
    # not there.
    if artifact is None:
        receipt['artifact_absent_reason'] = _absent_reason(out)
    out_path = COHORT / ('round%d' % args.round) / ('%s.json' % args.arm)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')

    # A receipt that does not describe the file it names is worse than no receipt: round 61's
    # pelican-ctt receipt recorded 5813 bytes and sha 54c14024 while the file on disk was 5959
    # bytes with sha e2aa9e85, and an independent reviewer caught it. On a timeout the killed
    # arm can still finish a write after the kill returns, so the hash is taken, the receipt
    # written, and then the artifact re-read: if it moved, the receipt is rewritten with the
    # settled hash and says so. Cheap, and it removes a whole class of false evidence.
    time.sleep(1.0)
    settled = []
    for path in sorted(work.iterdir()):
        if path.is_file() and path.suffix.lower() in ('.svg', '.md', '.html', '.py', '.json') \
                and path.name != 'BRIEF.md':
            settled.append({'name': path.name, 'size': path.stat().st_size,
                            'sha256': sha256(path)})
    if settled != artifacts:
        receipt['artifact'] = next((a for a in settled if a['name'] == hint), None)
        receipt['files'] = settled
        receipt['artifact_settled_after_receipt'] = True
        out_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')

    # The settle re-read closes the drift between hashing and writing, but it does not check that
    # the numbers in the receipt are the file's numbers. An independent audit found receipts that
    # disagreed with disk in rounds 51, 54, 56, 57, 60, 61, 64 and 66 - the artifact in some, a
    # NOTES.md in others - and every one of them read as fact. This is the check that would have
    # caught all of them at once, so it runs on every receipt and records what it found instead of
    # trusting the write that just happened.
    problems = verify_receipt(receipt, work)
    brief_hash_after = (hashlib.sha256(brief_path.read_bytes()).hexdigest()
                        if brief_path.is_file() else None)
    if brief_hash_before and brief_hash_after != brief_hash_before:
        problems.append('BRIEF.md was modified during the run (%s -> %s): the arm was graded against '
                        'a request it wrote' % ((brief_hash_before or '')[:12],
                                                (brief_hash_after or 'absent')[:12]))
    receipt['request_intact'] = {'before': brief_hash_before, 'after': brief_hash_after,
                                 'intact': brief_hash_after == brief_hash_before}
    receipt['integrity'] = {'ok': not problems, 'mismatches': problems}
    # Written either way. It used to be persisted only when there were problems, so a clean run's
    # file on disk lacked the field the printed JSON carried - two receipts for one run.
    out_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(receipt, indent=2))


def verify_receipt(receipt, root):
    """Every file a receipt names, compared with the file on disk right now.

    Returns a list of mismatches; an empty list means the receipt describes what exists. A receipt
    that names a file it does not describe is worse than no receipt, because a reader has no
    reason to doubt it - which is how eight rounds of drift were quoted as measurements.

    Compared per named file: that it exists, that its byte length matches, and that its sha256
    matches. A field the receipt does not state is not a mismatch: absence is not a claim.
    """
    problems = []
    named = []
    artifact = receipt.get('artifact')
    if isinstance(artifact, dict) and artifact.get('name'):
        named.append(artifact)
    for row in receipt.get('files') or []:
        if isinstance(row, dict) and row.get('name'):
            named.append(row)
    seen = set()
    for row in named:
        name = row['name']
        if name in seen:
            continue
        seen.add(name)
        path = root / name
        if not path.is_file():
            problems.append({'file': name, 'problem': 'missing'})
            continue
        data = path.read_bytes()
        if row.get('size') is not None and int(row['size']) != len(data):
            problems.append({'file': name, 'problem': 'size',
                             'recorded': row['size'], 'on_disk': len(data)})
        if row.get('sha256'):
            digest = hashlib.sha256(data).hexdigest()
            if row['sha256'] != digest:
                problems.append({'file': name, 'problem': 'sha256',
                                 'recorded': row['sha256'], 'on_disk': digest})
    return problems


# What every arm of a round must share for its result to mean anything beside the others. The
# catalogue hash and the plugin digest are deliberately absent: a comparator does not load the
# plugin (round 64's comparators ran catalog='json' with no digest while the CTT arms ran markdown
# with one), so freezing those would refuse the very pairs a round exists to compare.
MANIFEST_KEYS = ('brief_sha256', 'model', 'provider', 'reasoning_effort',
                 'max_turns', 'run_budget')
# Frozen per treatment rather than per round: two arms of different treatments are *supposed* to
# differ in the guidance they run, and freezing the digest across the round made a round
# impossible to run at all - round 88's three `none` arms froze `skill_sha256: ""` and its three
# skill arms were then refused for having one.
TREATMENT_KEYS = ('skill_sha256', 'plugin_source_sha256')


def _atomic_write_json(path, payload) -> None:
    """Write a shared file so a concurrent reader never sees half of it.

    Read by an independent auditor: every treatment arm writes the same round MANIFEST.json, the arms
    use different profile locks, and nothing serialised the write. Two arms finishing together could
    lose each other's entry or leave a truncated file, and the manifest is what says which conditions
    the round compared - so a corrupted one silently misreports the experiment.
    """
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(payload, indent=1), encoding='utf-8')
    os.replace(tmp, path)


def _manifest_lock(path):
    """An exclusive lock over the manifest itself, not over one profile's arm slot."""
    import msvcrt
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix('.lock')
    handle = open(lock, 'a+')
    for _ in range(600):
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            return handle
        except OSError:
            time.sleep(0.05)
    handle.close()
    raise SystemExit('could not lock %s; another arm is writing the manifest' % lock)


def _manifest_unlock(handle) -> None:
    import msvcrt
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    finally:
        handle.close()


def freeze_or_check_manifest(path, plan):
    """Freeze the conditions of a round per topic, and refuse any arm that differs.

    A round is a set of conditions. Round 64 recorded three repository commits and two plugin
    digests across nine arms, so its comparison spanned revisions while reading as one experiment;
    nothing in the receipt said so, because nothing compared the arms to each other.

    The conditions are frozen per topic, because a round runs several topics and each topic has
    its own brief. Freezing one brief for the whole round was wrong in the direction that stops the
    work: round 67's first two arms ran, and `city-ctt` was refused for having a different brief -
    which is what a different topic necessarily has. A round compares arms within a topic, so the
    manifest holds one slice per topic and an arm is checked against its own.

    Revision spread is recorded rather than refused: the arms list keeps every commit and digest
    that took part, so a reader sees it.
    """
    topic = str(plan.get("topic") or "default")
    want = {k: plan.get(k) for k in MANIFEST_KEYS}
    entry = {k: plan.get(k) for k in ("arm", "repo_commit", "treatment", "plugin_source_sha256",
                                      "skill_sha256")}

    _lock = _manifest_lock(path)
    try:
        return _freeze_locked(path, plan, topic, want, entry)
    finally:
        _manifest_unlock(_lock)


def _freeze_locked(path, plan, topic, want, entry):
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        have = dict(want)
        have["topic"] = topic
        have["arms"] = [entry]
        _atomic_write_json(path, {topic: have})
        return want

    doc = json.loads(path.read_text(encoding="utf-8"))
    if "brief_sha256" in doc and topic not in doc:
        # Written before the manifest was per-topic. Kept under its own key rather than read as
        # this topic's conditions: it cannot be attributed to a topic, and comparing across topics
        # is not a comparison at all.
        doc = {doc.get("topic") or "legacy": doc}

    have = doc.get(topic)
    if have is None:
        have = dict(want)
        have["topic"] = topic
        have["arms"] = [entry]
        doc[topic] = have
        path.write_text(json.dumps(doc, indent=2, sort_keys=True), encoding="utf-8")
        return want

    differing = {k: {"frozen": have.get(k), "this_arm": want[k]}
                 for k in MANIFEST_KEYS if have.get(k) != want[k]}
    if differing:
        raise SystemExit(
            "refusing to run %s: it would run under conditions that differ from the round manifest "
            "for topic %r, so its result could not be compared with the other arms on that topic - "
            "%s. Run it with the frozen conditions, or use a new round number: a round is one set of "
            "conditions per topic, and mixing them is how a comparison stops meaning anything."
            % (plan.get("arm"), topic, json.dumps(differing, sort_keys=True)))

    arms = have.setdefault("arms", [])
    # Same treatment, same guidance. Measured: without this, two skill arms of one round could run two
    # different skills and every gate would still be green, which is exactly what happened before the
    # skill was pinned at all.
    for other in have.get("arms") or []:
        if not isinstance(other, dict) or other.get("treatment") != entry.get("treatment"):
            continue
        for key in TREATMENT_KEYS:
            if key not in ("skill_sha256",) or not other.get(key) or not entry.get(key):
                continue
            if other.get(key) != entry.get(key):
                sys.exit("refusing to run %s: it shares the treatment %r with %s but not its %s "
                         "(%s vs %s). Two arms of one treatment must run the same guidance, or the "
                         "comparison between them is not a comparison."
                         % (args.arm, entry.get("treatment"), other.get("arm"), key,
                            str(other.get(key))[:12], str(entry.get(key))[:12]))

    if entry not in arms:
        arms.append(entry)
        doc[topic] = have
        path.write_text(json.dumps(doc, indent=2, sort_keys=True), encoding="utf-8")
    return {k: have.get(k) for k in MANIFEST_KEYS}

def _lock_path(profile_dir):
    return profile_dir / 'plugin-data' / 'ctt' / 'bench-arm.lock'


def _holder_pid(path):
    """The pid recorded beside the lock, read through its own handle.

    Byte 0 is the lock and byte 1 onwards is the note, because reading the byte you hold locked is
    refused on Windows and the first version crashed instead of explaining who held the file.
    """
    try:
        fd = os.open(str(path), os.O_RDONLY)
    except OSError:
        return ""
    try:
        os.lseek(fd, 1, os.SEEK_SET)
        return os.read(fd, 64).decode("utf-8", "replace").strip()
    except OSError:
        return ""
    finally:
        os.close(fd)



def skill_digest(root: Path) -> str:
    """A digest of the skill tree that the arm will actually read.

    The plugin arm has had `sync_plugin_code` and a recorded source digest for a while; the skill arm
    had neither, and on round 87 the profile's SKILL.md was 7,513 bytes against the repository's 8,918
    and did not contain the repair loop the round was supposed to be testing. Every skill-arm
    measurement before this one is a measurement of an unknown revision, which is the same defect the
    plugin arm was fixed for.
    """
    import hashlib
    h = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_file():
            h.update(path.relative_to(root).as_posix().encode('utf-8'))
            h.update(b'\0')
            h.update(path.read_bytes().replace(b'\r\n', b'\n'))
            h.update(b'\0')
    return h.hexdigest()


SKILL_SOURCES = {
    # treatment -> (skill directory in the repo, skill name in the profile)
    'cttskill': ('skill-pipeline/ctt-pipeline', 'ctt-pipeline'),
    'skill': ('skill-pipeline/ctt-pipeline', 'task-pipeline'),
    # The text-only arm: three tiers of markdown and not one line of code. It carries the node
    # catalogue with it, because the skill's only job is to point at files that exist.
    'three-tier': ('skills/ctt-3tier', 'ctt-3tier'),
}


def sync_skill(profile_dir: Path, treatment: str = 'cttskill') -> str:
    """Copy the skill from the repository into the profile, and return what was copied."""
    rel, name = SKILL_SOURCES.get(treatment, SKILL_SOURCES['cttskill'])
    root = Path(__file__).resolve().parents[1]
    src = root / rel
    if not src.is_dir():
        sys.exit('the %s treatment was asked for but %s does not exist' % (treatment, src))
    dst = profile_dir / 'skills' / name
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)
    # The 3-tier skill points at `md-catalog/` beside its own directory, so the catalogue travels
    # with it - a skill whose only content is a pointer is only useful if what it points at is there.
    if treatment == 'three-tier':
        catalog = root / 'md-catalog'
        if catalog.is_dir():
            shutil.copytree(catalog, dst / 'md-catalog', dirs_exist_ok=True)
    return skill_digest(dst)


def acquire_bench_lock(profile_dir, arm):
    """One arm at a time per profile, or refuse - with a lock the OS releases for us.

    Measured: I launched round 78 while round 77 was still running, both on the same profile. Their
    arms interleaved, the attribution window for r78/village held thirteen missions, and two runs were
    writing one mission store. Nothing in either receipt said so - the numbers looked like numbers.

    The first version checked liveness with `os.kill(pid, 0)`, which does not mean what it means on
    POSIX: on Windows it raised, the test read that as "the holder is gone", and the second arm took a
    lock that was held - the check failed open in the one direction that matters. So liveness is not
    inferred: the holder keeps byte 0 locked and the OS drops that lock when the process dies. A stale
    lock is then impossible rather than merely detected.
    """
    path = _lock_path(profile_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_CREAT | os.O_RDWR)
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        held = _holder_pid(path)
        raise SystemExit(
            "refusing to run %s: another bench arm holds %s%s. Two arms on one profile share its "
            "plugin code, its catalog sync and its mission store, so they are not two experiments "
            "and neither result can be attributed. Wait for it, or run the arms one at a time."
            % (arm, path, (" (pid %s)" % held) if held else ""))
    os.lseek(fd, 1, os.SEEK_SET)
    os.ftruncate(fd, 1)
    os.write(fd, str(os.getpid()).encode())
    return fd


def release_bench_lock(fd):
    """Drop the lock: unlock then close. The OS releases it on a crash too."""
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass
    try:
        os.close(fd)
    except OSError:
        pass


def _attribute_mission(profile_dir, work, started, until=None, child_pid=None):
    """Name the mission this run created, in work/mission.json, or write nothing.

    The first version took the newest mission in the window and it named the wrong one every time:
    an arm that spawns reviewers creates a mission per reviewer, so the newest mission in the window
    is usually a child's. Measured on r79/village - the marker said `m-0ea4e5abf555`, whose goal is
    "You are an independent output reader, not the mission owner", while the arm's own mission was
    `m-cc6eac4a0864` with 11 of 11 pages. The gate then reported "no walk record" for a run that had
    walked the whole thing.

    So the choice is by content, not by time: the arm's mission carries the brief's first line as its
    goal, and a reviewer's carries a sentence beginning "You are". Both are checked, and the window
    and every candidate are recorded so a reader can audit the pick.

    The window is two-sided, which it was not at first. With only a lower bound, attributing an old
    round picked the newest brief-matching mission on the host - a later round's run of the same
    topic - and the comparison table then reported r79/village as failing a gate it had passed. A
    window that keeps growing is not a window.
    """
    # The pid this runner launched is the arm, if the plugin wrote it down. Nothing to infer: the
    # process that creates the mission records its own pid beside it, and the runner knows which
    # pid it started.
    if child_pid:
        store = profile_dir / 'plugin-data/ctt/missions'
        for state_path in store.glob('*/mission-state.json') if store.is_dir() else []:
            for name in ('.ctt-mission', '.argv.json'):
                try:
                    dumped = json.loads((state_path.parent / name).read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    continue
                if int(dumped.get('pid') or 0) == int(child_pid):
                    (work / 'mission.json').write_text(json.dumps(
                        {'mission_id': state_path.parent.name,
                         'chosen_because': 'the mission records the pid this runner started',
                         'pid': child_pid, 'window': [started, until]},
                        indent=2, ensure_ascii=False), encoding='utf-8')
                    return
    # The arm runs inside the gateway process, so `--in` never appears in the plugin's argv and
    # its cwd is the Hermes home: measured on round 124, where every `enable_pyramid` came from a
    # process whose argv was `hermes_cli/main.py gateway run`. What every session does leave is one
    # line in the profile's agent.log when its plugin prompt is built, timestamped, with the
    # session id. That line is the arm's own name, and the mission records the same id.
    try:
        import datetime as _dt, re as _re
        log_path = profile_dir / 'logs' / 'agent.log'
        if log_path.is_file():
            local_start = _dt.datetime.fromtimestamp(started)
            local_end = _dt.datetime.fromtimestamp(until if until is not None else started + 3600)
            session_id = None
            for line in log_path.read_text(encoding='utf-8', errors='replace').splitlines():
                if 'Session plugin prompt section: id=ctt' not in line:
                    continue
                head = _re.match(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ \w+ \[([^\]]+)\]', line)
                if not head:
                    continue
                try:
                    when = _dt.datetime.strptime(head.group(1), '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    continue
                if when < local_start - _dt.timedelta(seconds=10) or when > local_end:
                    continue
                candidate_id = head.group(2)
                if candidate_id.startswith('local-'):
                    continue  # an interactive session is not this run
                session_id = candidate_id
            if session_id:
                import sqlite3 as _sqlite3
                db = profile_dir / 'plugin-data/ctt/ctt-runtime.sqlite3'
                if db.is_file():
                    con = _sqlite3.connect(str(db))
                    try:
                        rows = con.execute(
                            'SELECT mission_id FROM missions WHERE session_id=? ORDER BY rowid DESC',
                            (session_id,)).fetchall()
                    finally:
                        con.close()
                    rows = [(mid,) for (mid,) in rows if mid not in _children]
                    for (mid,) in rows:
                        if mid:
                            (work / 'mission.json').write_text(json.dumps(
                                {'mission_id': mid,
                                 'chosen_because': 'the mission of the session id this run logged '
                                                   'when its plugin prompt was built',
                                 'session_id': session_id, 'window': [started, until]},
                                indent=2, ensure_ascii=False), encoding='utf-8')
                            return
    except Exception:
        pass
    # The plugin writes this from its own mission id, into the directory its process was told to
    # work in (`--in`). Identity, not resemblance.
    try:
        marker = json.loads((work / '.ctt-mission').read_text(encoding='utf-8'))
        mission_id = str(marker.get('mission_id') or '').strip()
        if mission_id:
            (work / 'mission.json').write_text(json.dumps(
                {'mission_id': mission_id,
                 'chosen_because': 'the plugin wrote .ctt-mission here from its own mission id',
                 'pid': marker.get('pid'), 'window': [started, until]}, indent=2,
                ensure_ascii=False), encoding='utf-8')
            return
    except (OSError, ValueError):
        pass
    store = profile_dir / 'plugin-data/ctt/missions'
    if not store.is_dir():
        return
    # A reviewer the arm spawned logs its own plugin section one line after the arm's, and its
    # session is a child. Round 134's marker named such a child (`m-1a125dd94c0f`) while the arm's
    # own mission `m-a1e17555c90f` held the walk - the third time attribution named the wrong
    # mission. Children are excluded before anything is chosen.
    _children = set()
    for _child_state in store.glob('*/mission-state.json'):
        try:
            _state = json.loads(_child_state.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if str(_state.get('parent_session_id') or '').strip():
            _children.add(_child_state.parent.name)

    brief = ''
    try:
        for line in (work / 'BRIEF.md').read_text(encoding='utf-8').splitlines():
            if line.strip():
                brief = line.strip()
                break
    except OSError:
        brief = ''

    candidates = []
    for state_path in store.glob('*/mission-state.json'):
        try:
            mtime = state_path.stat().st_mtime
            if mtime < started - 5 or (until is not None and mtime > until):
                continue
            state = json.loads(state_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        goal = str(state.get('goal') or '').strip()
        candidates.append({'mission_id': state_path.parent.name, 'goal': goal,
                           'mtime': mtime,
                           'reviewer': goal.startswith('You are') or goal.startswith('Independently'
                                                                                    ' review'),
                           'matched_brief': bool(brief) and brief[:60] in goal})
    if not candidates:
        return
    # No deterministic link exists from this run to a mission, so say that instead of guessing.
    #
    # Everything this function used to do here - brief text, recency, "the busiest mission" - was
    # measured wrong: round 118's marker named a four-event reviewer mission while another mission
    # in the same window had eleven of eleven pages, so the goal gates graded a child and reported
    # "no walk record" for a run that walked. A marker that names the wrong mission reads as
    # provenance and is worse than a marker that says it does not know.
    # The session link can miss - round 130's arm logged its plugin section with a `local-` id and
    # the window matched nothing. When exactly one mission in the window was created for this brief
    # and is not a reviewer, that is the arm: it is the only mission whose goal is the words this
    # run was given. Named as this weaker criterion, so a later reader can tell the two apart.
    brief_matches = [c for c in candidates if c['matched_brief'] and not c['reviewer']]
    if len(brief_matches) == 1:
        only = brief_matches[0]
        (work / 'mission.json').write_text(json.dumps(
            {'mission_id': only['mission_id'],
             'chosen_because': 'the only mission in this window whose goal is this brief',
             'weaker_link': True, 'goal': only['goal'][:200], 'window': [started, until]},
            indent=2, ensure_ascii=False), encoding='utf-8')
        return
    (work / 'mission.json').write_text(json.dumps(
        {'mission_id': None, 'ambiguous': True,
         'reason': 'no deterministic link from this run to a mission; refusing to guess',
         'candidates': [{'mission_id': c['mission_id'], 'goal': c['goal'][:120],
                         'reviewer': c['reviewer'], 'matched_brief': c['matched_brief']}
                        for c in sorted(candidates, key=lambda c: c['mtime'])],
         'window': [started, until]}, indent=2, ensure_ascii=False), encoding='utf-8')
    return
    ours = [c for c in candidates if c['matched_brief'] and not c['reviewer']]
    chosen_because = 'brief match'
    if not ours:
        # A fallback with no link to the brief is a guess, and an independent reviewer found it: an
        # unrelated interactive mission created during the window would be attributed to the arm and
        # its walk read as this run's. One candidate is a reasonable inference; several is not, and
        # the honest output then is a marker with no mission id, which leaves the gate reporting the
        # work directory instead of another run's record.
        fallback = [c for c in candidates if not c['reviewer']]
        if len(fallback) != 1:
            marker = {'mission_id': None, 'ambiguous': True,
                      'reason': ('%d missions in the window and none carries the brief; refusing to '
                                 'guess which one this run is' % len(candidates)),
                      'missions_in_window': [c['mission_id'] for c in sorted(candidates,
                                                                             key=lambda c: c['mtime'])],
                      'reviewer_missions': [c['mission_id'] for c in candidates if c['reviewer']],
                      'window': [started, until]}
            (work / 'mission.json').write_text(json.dumps(marker, indent=2), encoding='utf-8')
            return
        ours, chosen_because = fallback, 'the only non-reviewer mission in the window'
    ours.sort(key=lambda c: c['mtime'])
    marker = {'mission_id': ours[-1]['mission_id'], 'chosen_because': chosen_because,
              'missions_in_window': [c['mission_id'] for c in sorted(candidates,
                                                                     key=lambda c: c['mtime'])],
              'reviewer_missions': [c['mission_id'] for c in candidates if c['reviewer']],
              'window': [started, until]}
    if len(ours) > 1:
        marker['other_candidates'] = [c['mission_id'] for c in ours[:-1]]
    (work / 'mission.json').write_text(json.dumps(marker, indent=2), encoding='utf-8')


def _repo_state():
    """The repository revision, and whether that revision is the whole story.

    `git rev-parse HEAD` answers "what is HEAD" - not "what bytes did the arm run". An independent
    process review listed the gap as a candidate: receipts record the commit but not whether the
    working tree was dirty, so a commit sha can name a revision whose plugin modules were edited
    on disk. Recording the dirty flag and the paths that differ lets a reader decide whether the
    commit alone identifies the run. Never fabricated: an unreadable tree yields an unknown state,
    not a clean one.
    """
    cwd = str(Path(__file__).resolve().parents[1])
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=cwd,
                                capture_output=True, text=True, timeout=20).stdout.strip()
        porcelain = subprocess.run(['git', 'status', '--porcelain'], cwd=cwd,
                                   capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {'repo_commit': '', 'repo_dirty': None, 'repo_dirty_paths': []}
    paths = sorted(line[3:].strip() for line in porcelain.splitlines() if line.strip())
    return {'repo_commit': commit, 'repo_dirty': bool(paths), 'repo_dirty_paths': paths}


def _repo_commit():
    """The repository revision the arm ran against.

    Receipts recorded the catalogue hash but not the commit, so an independent reviewer could
    not tell whether a benchmark run predated the fixes it was meant to measure - which is
    exactly what `fix-before-bench` asks. Empty when the tree is not a git checkout, never a
    fabricated value.
    """
    return _repo_state()['repo_commit']


def _ladder_state(work):
    """Rows ticked against rows the mission declared, read from the mission file.

    Returns {'ticked': n, 'declared': n, 'complete': bool, 'unticked': [...]} or None when there is no
    mission to read. `complete` is the only field a caller should branch on: a run whose tick count is
    short of its declared rows did not finish the ladder, whatever its artifact looks like.
    """
    try:
        missions = list((work / 'mission').glob('*.md'))
        if not missions:
            return None
        body = missions[0].read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    ticked = [int(x) for x in re.findall(r'^- \[x\] (\d+)', body, re.M)]
    unticked = [int(x) for x in re.findall(r'^- \[ \] (\d+)', body, re.M)]

    # `declared` must come from the mission's own row table, never from the tick lines.
    # Counting ticks plus unticked lines is a tautology: a run that stops at row 6 and never
    # writes an unticked line declares 6 and reports complete, so the check cannot fail. That
    # is exactly what round 536's harbour and pelican did - six of the node table's ten rows,
    # `complete: true` - and it would have passed a two-row ladder just as happily.
    table = re.search(r'^##\s*Node table\s*$(.*?)(?=^##\s|\Z)', body, re.M | re.S)
    declared_rows = [int(n) for n in re.findall(r'^\|\s*(\d+)\s*\|', table.group(1), re.M)] if table else []
    if not declared_rows:
        # No table: fall back to the ordered step list that precedes the records.
        steps = re.search(r'^##\s*Steps\s*$(.*?)(?=^##\s|\Z)', body, re.M | re.S)
        if steps:
            declared_rows = [int(n) for n in re.findall(r'^(\d+)\.\s+\S', steps.group(1), re.M)]
    declared = max(declared_rows) if declared_rows else 0
    missing = [n for n in declared_rows if n not in ticked]
    return {
        'ticked': len(ticked),
        'declared': declared,
        'declared_rows': declared_rows,
        'missing': missing,
        'unticked': unticked,
        'complete': bool(declared_rows) and not missing,
    }


def _absent_reason(text):
    """Why an arm that exited cleanly produced nothing.

    `returncode: 0` with `artifact: null` reads the same whether the arm crashed quietly, ran out
    of ideas, or stopped to ask the operator something. An independent process review flagged exactly
    that: "the schema does not distinguish a clean exit from a produced deliverable". One cause is
    now named, because it is the one that actually happened - round 62's village-superpowers exited
    0 in 23.75s having written no file, and its stdout was a question: "Which art direction should
    I use: warm storybook parchment-and-ink, or the richer forest palette ... If you'd rather I
    just dive in, say so." In a one-shot harness nobody answers, so the arm ends. One of eight
    superpowers runs did this, and it was the run that made equal-comparison fail - variance in the
    comparator, not a property of the treatment.
    """
    if re.search(r"(which .{0,60}(?:prefer|direction|option)|would you prefer|let me know|"
                 r"say so|should i|do you want|which one)", text or "", re.I):
        return 'asked_a_question_instead_of_working'
    return 'no_artifact_written'


def _session_id(text):
    for line in (text or '').splitlines():
        if 'session' in line.lower() and ':' in line:
            tail = line.rsplit(':', 1)[-1].strip()
            if len(tail) > 20:
                return tail
    return None


if __name__ == '__main__':
    main()
