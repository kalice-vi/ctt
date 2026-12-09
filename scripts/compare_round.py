"""Compare arms on the same ruler, per topic.

Reading receipts by hand is how a wrong number becomes a fact: the rounds before this one were quoted
from memory, from receipts with stale hashes, and once from a `returncode: 0` that meant the arm had
asked a question and stopped. This reads the receipts, applies the three gates to each arm's own work
directory, and prints one table per topic.

Usage:
    python scripts/compare_round.py 81              # every round-81 arm
    python scripts/compare_round.py 80 81 73        # several rounds, side by side
    python scripts/compare_round.py 81 --topic village
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

COHORT = Path(os.environ.get(
    'CTT_BENCH_COHORT',
    str(Path.home() / 'AppData/Local/hermes/cache/scratch/'
        'ctt-svg-village-20261128/animated-svg')))
GATES = Path(__file__).resolve().parent / 'goal_gates.py'
RUN_ARM = Path(__file__).resolve().parent / 'run_arm.py'
PROFILES = {'none': 'bmnonesol', 'superpowers': 'bmspowersol', 'ctt': 'bmcttsol',
            'skill': 'bmskillsol', 'goal': 'bmgoalsol', 'cttskill': 'bmskillsol'}


def _load(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _gate(name, work):
    """(passed, one-line reason). A gate that cannot run is not a pass."""
    try:
        r = subprocess.run([sys.executable, str(GATES), name, str(work)],
                           capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, 'gate did not run: %r' % (exc,)
    line = (r.stdout or r.stderr).strip().splitlines()
    return r.returncode == 0, (line[0] if line else '')


def _attribute(work, arm, elapsed=None):
    """Give the work directory its mission marker, so the gates can read the plugin arm too."""
    treatment = arm.partition('-')[2]
    profile = PROFILES.get(treatment)
    if not profile or not (work / 'BRIEF.md').exists():
        return
    try:
        spec = importlib.util.spec_from_file_location('run_arm_for_compare', str(RUN_ARM))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        profile_dir = RUN_ARM.parents[1] / 'profiles' / profile
        if not profile_dir.is_dir():
            profile_dir = Path.home() / 'AppData/Local/hermes/profiles' / profile
        started = (work / 'BRIEF.md').stat().st_mtime - 3
        # No elapsed time means no upper bound, and an unbounded window can admit a later round's
        # mission into an older round's attribution - the defect an independent reviewer named. With
        # no end, the marker is left alone rather than guessed at.
        if not elapsed:
            return
        module._attribute_mission(profile_dir, work, started, until=started + elapsed + 120)
    except Exception:
        return


def collect(round_no, topic=None):
    rows = []
    for receipt in sorted((COHORT / ('round%d' % round_no)).glob('*.json')):
        if receipt.name.endswith('MANIFEST.json') or 'MANIFEST' in receipt.name:
            continue
        arm = receipt.stem
        if topic and not arm.startswith(topic):
            continue
        data = _load(receipt)
        work = Path(data.get('work') or (COHORT / ('round%d' % round_no) / 'runs' / arm))
        if work.is_dir():
            _attribute(work, arm, data.get('elapsed_seconds'))
        gates = {name: _gate(name, work) for name in ('pages', 'tier1', 'reviewers')}
        rows.append({
            'arm': arm, 'topic': arm.partition('-')[0], 'round': round_no,
            'elapsed': data.get('elapsed_seconds'), 'rc': data.get('returncode'),
            'timeout': data.get('timeout'),
            'artifact': (data.get('artifact') or {}).get('size'),
            'gates': gates,
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('rounds', nargs='+', type=int)
    ap.add_argument('--topic', default=None)
    args = ap.parse_args(argv)

    rows = []
    for rnd in args.rounds:
        rows.extend(collect(rnd, args.topic))
    if not rows:
        print('no receipts found')
        return 1

    by_topic = {}
    for row in rows:
        by_topic.setdefault(row['topic'], []).append(row)

    for topic in sorted(by_topic):
        print('\n== %s ==' % topic)
        print('%-22s %8s %7s %9s  %-6s %-6s %-6s' %
              ('arm', 'secs', 'rc', 'artifact', 'pages', 'tier1', 'review'))
        for row in sorted(by_topic[topic], key=lambda r: (r['round'], r['arm'])):
            marks = []
            for name in ('pages', 'tier1', 'reviewers'):
                ok, _ = row['gates'][name]
                marks.append({True: 'PASS', False: 'fail', None: '?'}[ok])
            print('%-22s %8s %7s %9s  %-6s %-6s %-6s' %
                  ('r%d/%s' % (row['round'], row['arm']),
                   row['elapsed'], row['rc'] if row['rc'] is not None else 'killed',
                   row['artifact'] if row['artifact'] is not None else '-',
                   marks[0], marks[1], marks[2]))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())