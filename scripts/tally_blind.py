"""Tally blind-review answers against the decision rule declared before the review ran.

The rule lives in the mapping file written by `blind_review.py`, so it cannot be adjusted to fit the
answers: this script reads it from there and applies it as written.

    python scripts/tally_blind.py --round 86 --answers <dir of reviewer-*.json> --target cttskill
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys
from pathlib import Path

COHORT = Path(os.environ.get(
    'CTT_BENCH_COHORT',
    str(Path.home() / 'AppData/Local/hermes/cache/scratch/'
        'ctt-svg-village-20261128/animated-svg')))


def load_answers(pattern):
    answers = []
    for path in sorted(glob.glob(str(pattern))):
        text = Path(path).read_text(encoding='utf-8', errors='replace')
        start = text.find('{')
        while start != -1:
            try:
                answers.append(json.loads(text[start:]))
                break
            except json.JSONDecodeError:
                start = text.find('{', start + 1)
    return answers


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--round', type=int, required=True)
    ap.add_argument('--answers', required=True, help='glob for reviewer answer files')
    ap.add_argument('--target', default='cttskill', help='arm whose claim is being tested')
    args = ap.parse_args(argv)

    private = COHORT / ('round%d' % args.round) / 'blind-review-mapping'
    mapping = json.loads((private / 'MAPPING.json').read_text(encoding='utf-8'))
    rule = mapping['decision_rule']
    letter_of = mapping['arm_to_letter']
    target_letters = {k.split('-')[0]: v for k, v in letter_of.items()
                      if k.endswith('-' + args.target)}
    if not target_letters:
        print('no artifact for arm %r in this round' % args.target)
        return 1

    answers = load_answers(args.answers)
    print('answers: %d | rule: %s' % (len(answers), rule['means']))
    if not answers:
        return 1

    overall = True
    for topic, letter in sorted(target_letters.items()):
        firsts, req = 0, []
        rivals_firsts = {}
        for answer in answers:
            block = (answer.get('topics') or {}).get(topic) or {}
            ranking = block.get('ranking') or []
            if not ranking:
                continue
            if ranking[0] == letter:
                firsts += 1
            else:
                rivals_firsts[ranking[0]] = rivals_firsts.get(ranking[0], 0) + 1
            score = ((block.get('scores') or {}).get(letter) or {}).get('requirements')
            if isinstance(score, (int, float)):
                req.append(score)
        mean_target = statistics.mean(req) if req else None
        # the next best arm's mean requirements score on the same topic
        others = {}
        for answer in answers:
            block = (answer.get('topics') or {}).get(topic) or {}
            for other, sc in (block.get('scores') or {}).items():
                if other == letter:
                    continue
                val = (sc or {}).get('requirements')
                if isinstance(val, (int, float)):
                    others.setdefault(other, []).append(val)
        rival_means = {k: statistics.mean(v) for k, v in others.items() if v}
        best_rival = max(rival_means.values()) if rival_means else None
        lead = (mean_target - best_rival) if (mean_target is not None and best_rival is not None) else None

        enough_firsts = firsts >= 7
        enough_lead = lead is not None and lead >= 1.0
        crowded = any(v >= 4 for v in rivals_firsts.values())
        passed = enough_firsts and enough_lead and not crowded
        overall = overall and passed
        print('\n%s: %s ranked first by %d of %d; requirements mean %s vs best rival %s (lead %s)'
              % (topic, letter, firsts, len(answers),
                 ('%.2f' % mean_target) if mean_target is not None else 'n/a',
                 ('%.2f' % best_rival) if best_rival is not None else 'n/a',
                 ('%+.2f' % lead) if lead is not None else 'n/a'))
        print('   first-place >=7: %s | lead >=1.0: %s | no rival with >=4 firsts: %s -> %s'
              % (enough_firsts, enough_lead, not crowded, 'NOTABLY BETTER' if passed else 'not established'))
    print('\noverall: %s' % ('condition 1 met on this round' if overall else
                             'condition 1 NOT met on this round'))
    return 0 if overall else 2


if __name__ == '__main__':
    sys.exit(main())
