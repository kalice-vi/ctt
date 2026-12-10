"""One command to answer the question the whole loop is blocked on.

The gateway process serves every benchmark arm and holds `ctt_host.py` as it was loaded at
start-up, so a host-side change is untested until that process is reloaded. Measured
2026-12-09: pid 20500 started 2026-12-07 10:37; every arm's mission recorded that pid and the
argv `hermes_cli/main.py gateway run`; the bootstrap sentence in a live session was still the
old one; the `register()` beacon never appeared anywhere on disk.

This script does not reload anything. It answers, after a reload, whether the reload worked and
whether the steering now reaches an arm - and it refuses to answer "yes" from the code being on
disk, which is the mistake that cost this loop several rounds.

    python scripts/after_reload.py --check     # is the running gateway newer than the code?
    python scripts/after_reload.py --arm       # run one arm and read what it did

Exit code 0 means the thing being checked is true. Exit code 1 means it is not, and the reason is
printed. Exit code 3 means the check could not be made.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get('HERMES_HOME') or (Path.home() / 'AppData/Local/hermes'))
PROFILE = HOME / 'profiles' / 'bmcttsol'
BEACON = 'register.log'


def _candidates():
    """Every place the beacon could be, because root() resolves through the host's own helper."""
    return [HOME / 'plugin-data/ctt' / BEACON, PROFILE / 'plugin-data/ctt' / BEACON]


def _beacon_lines():
    out = []
    for path in _candidates():
        if not path.is_file():
            continue
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            if 'module=' in line:
                out.append((path, line))
    return out


def _source_mtime():
    return (REPO / 'ctt_host.py').stat().st_mtime


def check():
    """Did a process load the current ctt_host.py after the last edit to it?"""
    lines = _beacon_lines()
    if not lines:
        print('NO BEACON: no process has loaded ctt_host.py since the beacon was added.')
        print('  looked in: ' + ', '.join(str(p) for p in _candidates()))
        print('  meaning: the gateway still runs the copy it loaded at start-up, so every')
        print('           host-side change is untested. A reload is what this is waiting for.')
        return 3
    edited = datetime.datetime.fromtimestamp(_source_mtime())
    newest = None
    for path, line in lines:
        stamp = line[1:20]
        try:
            when = datetime.datetime.fromisoformat(stamp)
        except ValueError:
            continue
        if newest is None or when > newest[0]:
            newest = (when, path, line)
    if newest is None:
        print('BEACON WITHOUT A TIMESTAMP: ' + lines[-1][1][:160])
        return 3
    when, path, line = newest
    print('ctt_host.py on disk last edited: ' + edited.isoformat(timespec='seconds'))
    print('newest load of ctt_host.py:     ' + when.isoformat(timespec='seconds') + '  (' + str(path) + ')')
    print('  ' + line[:200])
    if when >= edited:
        print('LOADED: a process loaded a copy written after the last edit. Host-side changes are live.')
        return 0
    print('STALE: the running copy predates the edit; host-side changes are not live.')
    return 1


def arm(budget=120, turns=4, topic='pelican', round_number=130):
    """Run one arm and report what it actually walked, not what it was supposed to."""
    cmd = [sys.executable, str(REPO / 'scripts/run_arm.py'), topic + '-ctt',
           '--round', str(round_number), '--budget', str(budget), '--max-turns', str(turns)]
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
    if proc.returncode != 0:
        print('ARM FAILED: ' + (proc.stderr or proc.stdout)[-400:])
        return 3
    try:
        receipt = json.loads(proc.stdout)
    except ValueError:
        print('ARM RECEIPT UNREADABLE: ' + proc.stdout[-300:])
        return 3
    work = Path(receipt['work'])
    print('round %s timeout=%s elapsed=%.0fs artifact=%s' % (
        receipt.get('round'), receipt.get('timeout'),
        float(receipt.get('elapsed_seconds') or 0),
        ((receipt.get('artifact') or {}).get('size')), ))
    marker_path = work / 'mission.json'
    marker = json.loads(marker_path.read_text(encoding='utf-8')) if marker_path.is_file() else {}
    mission_id = marker.get('mission_id')
    print('mission: %s  (%s)' % (mission_id, marker.get('chosen_because')))
    if not mission_id:
        print('NO MISSION: nothing to grade. The arm did not enter CTT at all.')
        return 1
    state = PROFILE / 'plugin-data/ctt/missions' / mission_id / 'mission-state.json'
    if not state.is_file():
        print('NO STATE FILE: ' + str(state))
        return 3
    data = json.loads(state.read_text(encoding='utf-8'))
    pyramid = data.get('pyramid') or {}
    steps = (pyramid.get('selection') or {}).get('steps') or []
    pages = pyramid.get('completed_pages') or []
    print('workflow: %s | steps %d | pages read %d | criteria %d' % (
        (pyramid.get('selection') or {}).get('workflow_id'), len(steps), len(pages),
        len((data.get('plan') or {}).get('criteria') or [])))
    if steps:
        print('ENTERED: the arm chose a workflow, which is what the pointer exists to cause.')
        return 0
    print('NOT ENTERED: the arm wrote its answer without choosing a workflow.')
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='is the running copy current?')
    parser.add_argument('--arm', action='store_true', help='run one arm and report its walk')
    parser.add_argument('--budget', type=int, default=120)
    parser.add_argument('--turns', type=int, default=4)
    parser.add_argument('--round', dest='round_number', type=int, default=130,
                        help='round number to record in the receipt (run_arm takes an int)')
    args = parser.parse_args()
    if not (args.check or args.arm):
        parser.error('choose --check or --arm')
    code = 0
    if args.check:
        code = max(code, check())
    if args.arm:
        code = max(code, arm(budget=args.budget, turns=args.turns, round_number=args.round_number))
    return code


if __name__ == '__main__':
    sys.exit(main())