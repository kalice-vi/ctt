# Syncing a change into the plugin copies

`shutil.copy2` keeps the source mtime. If a `__pycache__` entry is newer than the copied file,
Python loads the cached bytecode and the change never reaches the process - the run then behaves
like the old code while every copy on disk looks correct. That cost three rounds of measuring a
stale sentence.

After copying, clear the caches and stamp the mtimes:

    for c in copies:
        for pc in c.rglob('__pycache__'): shutil.rmtree(pc, ignore_errors=True)
        for f in c.glob('*.py'): os.utime(f, None)

Verify by importing, not by reading the file:

    python -c "import sys; sys.path.insert(0,r'<copy>'); import ctt_runtime; print(ctt_runtime.open_page_note('w','p','h')[:80])"

## Why one plugin has three trees, and why a code edit needs a restart

There are five directories that look like the plugin and only three that are load paths:

| directory | role | loaded? |
|---|---|---|
| `repo/` | the source checkout, git remote `kalice-vi/ctt` | **no** - it is where edits are made |
| `plugins/ctt/.hermes-plugin` | the default profile's copy | yes, for the default profile |
| `profiles/<arm>/plugins/ctt/.hermes-plugin` | each profile resolves `plugins.enabled` inside its **own** directory first | yes, per arm |
| `frozen/<sha>/{source,bmcttsol-previous-plugin}` | snapshots taken before a change, so any release can be rolled back | no |
| `wt-prehot/`, `*.bak` | historical worktree and backups | no |

The three load paths exist because Hermes resolves a plugin per profile: the same plugin is required to
be present, independently, in every profile that enables it. That is why `sync` writes all three and
asserts their sha256s match; a copy that lands in one tree and not another is exactly the failure mode
where two sessions run different code.

**Code is not data.** A long-lived process imports `ctt_host.py` and `ctt_runtime.py` once, at start.
An edit on disk is invisible to that process until it restarts - which is why a wording change in the
hot module can appear in one round and not the next, and why the note served to a session can be a
string that no longer exists in any file (searched and proven: `clears the page` and `same run` appear
in no live copy). Files read at call time behave differently: the markdown catalogue, its guides and
the `plugin-data/ctt/catalog` marker are read per call, so **guide edits take effect immediately while
code edits wait for a restart.**

Three mechanisms produce a wrong build, in the order they bit this repository:

1. **In-memory module** - the process was started before the edit. Symptom: the served text has no
   counterpart on disk. Fix: restart; prove it with the probe below.
2. **Stale `.pyc`** - `shutil.copy2` preserves the source mtime, so a `__pycache__` entry newer than
   the copied `.py` shadows it and Python loads the old bytecode even after a restart. Fix: delete
   every `__pycache__` and stamp the `.py` mtimes on each copy.
3. **Uneven sync** - one tree updated, another not. Fix: one sync step writes all three load paths and
   asserts parity, so "which tree am I running" has a single answer.

**Probe before claiming a code change is live.** Open a workflow page, run any artifact tool, and read
the note on the result:

    ctt_task(action="begin", force_new=True, goal="probe")
    ctt_workflow(action="select", gate_id="root", choice_id="app-development", rationale="probe")
    ctt_workflow(action="select", gate_id="app-development", choice_id="build-app", rationale="probe")
    echo probe        # the result must carry the note text you just wrote

If the note is the text you wrote, the process is running the code you wrote. The page/criteria/review
counts appear only when `CTT_BENCH_PROGRESS` is set, because they are a benchmark switch, not a
default.
