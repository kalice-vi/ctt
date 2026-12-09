"""Blind-review a set of artifacts on one ruler, with the mapping kept out of the prompts.

Condition 1 of the goal is that the CTT artifacts be *notably better* than the others. That is a
quality claim and only a reviewer can settle it - but only if the reviewer does not know which arm it
is looking at, and only if every reviewer answers the same questions.

This prepares the packages and prints the review briefs. It does not dispatch: `delegate_task` is the
agent's call, because a script cannot read the reviewer's reply.

    python scripts/blind_review.py --round 81 --topics village harbour pelican \
        --arms none cttskill goal ctt --seed 20261209

Output: a private mapping (arm -> letter), one package directory per artifact with the render, and one
copy-pasteable goal per reviewer. Letters are assigned from a seed, so the mapping is reproducible and
still not guessable from the order the arms were named.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
from pathlib import Path

COHORT = Path(os.environ.get(
    'CTT_BENCH_COHORT',
    str(Path.home() / 'AppData/Local/hermes/cache/scratch/'
        'ctt-svg-village-20261128/animated-svg')))
ARTIFACT = {'village': 'village.svg', 'city': 'district.svg', 'harbour': 'harbour.svg',
            'pelican': 'pelican.svg'}
LETTERS = 'ABCDEFGH'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--round', type=int, required=True)
    ap.add_argument('--topics', nargs='+', required=True)
    ap.add_argument('--arms', nargs='+', required=True)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--out', default=None)
    ap.add_argument('--reviewers', type=int, default=10)
    args = ap.parse_args(argv)

    out = Path(args.out or (COHORT / ('round%d' % args.round) / 'blind-review'))
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)

    packages, mapping = [], {}
    for topic in args.topics:
        for arm in args.arms:
            work = COHORT / ('round%d' % args.round) / 'runs' / ('%s-%s' % (topic, arm))
            svg = work / ARTIFACT[topic]
            if not svg.is_file():
                print('skip %s-%s: no %s' % (topic, arm, ARTIFACT[topic]))
                continue
            packages.append((topic, arm, work, svg))

    letters = list(LETTERS[:len(packages)])
    rng.shuffle(letters)
    for letter, (topic, arm, work, svg) in zip(letters, packages):
        key = '%s-%s' % (topic, arm)
        mapping[key] = letter
        dest = out / ('%s-%s' % (topic, letter))
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(svg, dest / ('artifact-%s.svg' % letter))
        for extra in ('NOTES.md',):
            if (work / extra).is_file():
                shutil.copy2(work / extra, dest / extra)
        for png in sorted(work.glob('*.png')):
            shutil.copy2(png, dest / png.name)
        # A package carries the artifact and whatever render the arm produced, and nothing that says
        # which arm it was. A NOTES.md is the arm's own words and is kept: the brief asked for it, and
        # a reviewer grading the artifact may read its author's claims and decide what they are worth.
        print('  %s -> %s  (%s, %d B)' % (key, letter, svg.name, svg.stat().st_size))

    (out / 'MAPPING.json').write_text(json.dumps(
        {'round': args.round, 'seed': args.seed, 'arm_to_letter': mapping,
         'note': 'private: keep out of every reviewer prompt'}, indent=2), encoding='utf-8')

    brief = COHORT / ('round%d' % args.round) / 'runs' / ('%s-%s' % (packages[0][0], packages[0][1])) \
        / 'BRIEF.md'
    criteria = {}
    for topic in args.topics:
        # the criteria the arms were asked to meet are the brief's, and every reviewer gets the same
        # text: a review that grades against its own invented criteria is not a comparison
        path = COHORT / 'briefs' / topic / 'BRIEF.md'
        criteria[topic] = path.read_text(encoding='utf-8') if path.is_file() else brief.read_text(
            encoding='utf-8')

    goals = []
    for topic in args.topics:
        letters_here = [mapping['%s-%s' % (topic, arm)] for arm in args.arms
                        if '%s-%s' % (topic, arm) in mapping]
        if len(letters_here) < 2:
            continue
        for n in range(1, args.reviewers + 1):
            body = (
                "You are an independent reviewer, not the mission owner. Read the artifact files "
                "named below and judge them against the brief. Do not call any tool that changes "
                "anything; do not look for other files.\n\n"
                "Rank them from best to worst on the brief's own requirements, and give each a score "
                "from 1 to 5 for: how well it meets the brief's requirements, how it reads as a "
                "piece of visual work, and whether it would survive a careful reader's inspection. "
                "You do not know which arm produced which, and you must not guess in the answer.\n\n"
                "Return only this JSON:\n"
                '{"ranking":["<best letter>","<next>",...],"scores":{"<letter>":'
                '{"requirements":1-5,"craft":1-5,"under-inspection":1-5}},'
                '"why":"<one paragraph per letter, on the artifact not the author>"}\n\n'
                "Artifacts to review:\n"
                + "\n".join("- %s: %s/artifact-%s.svg" % (l, out / ('%s-%s' % (topic, l)), l)
                            for l in letters_here)
                + "\n\nBrief (verbatim):\n" + criteria[topic])
            goals.append({'topic': topic, 'reviewer': n, 'goal': body})
    (out / 'REVIEWER-GOALS.json').write_text(json.dumps(goals, indent=2), encoding='utf-8')

    print('\nmapping (private): %s' % json.dumps(mapping, indent=2))
    print('%d reviewer goals written to %s' % (len(goals), out / 'REVIEWER-GOALS.json'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())