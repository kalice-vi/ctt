"""Tally blind-review answers against the decision rule declared before the review ran.

The rule is read from the mapping file `blind_review.py` wrote, including its numbers, so it cannot be
adjusted to fit the answers - and cannot silently diverge from them either. An independent reader found
three defects in the first version: it counted whatever answers it was given (seven files passed a rule
that says ten), it applied hard-coded thresholds while claiming to read the rule, and it accepted any
letters and any scores, so a single forged answer with a requirements score of 100 moved the result.

    python scripts/tally_blind.py --round 86 --answers <glob> --target cttskill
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
VALID_SCORE = range(1, 6)


def load_provenance(path):
    """Which delegation produced which answer file.

    Read by an independent auditor: the tally accepts any ten well-formed files, so ten copies of one
    favourable answer score exactly like ten independent reviews, and nothing in the record can tell them
    apart. Provenance is now an input, and it is checked for duplicates rather than trusted.
    """
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(doc, dict):
        raise SystemExit('provenance must be an object: {answer filename: {delegation_id, reviewer}}')
    return doc


def load_answers(pattern):
    answers = []
    for path in sorted(glob.glob(str(pattern))):
        text = Path(path).read_text(encoding='utf-8', errors='replace')
        start = text.find('{')
        while start != -1:
            try:
                answers.append((path, json.loads(text[start:])))
                break
            except json.JSONDecodeError:
                start = text.find('{', start + 1)
    return answers


def check_answer(path, answer, topic, letters):
    """Everything the answer must be before it may be counted, or a reason it may not."""
    block = (answer.get('topics') or {}).get(topic) or {}
    ranking = block.get('ranking') or []
    scores = block.get('scores') or {}
    if not ranking:
        return 'no ranking for %s' % topic
    if sorted(ranking) != sorted(letters):
        return 'ranking %s is not a permutation of the artifacts %s' % (ranking, sorted(letters))
    missing_scores = sorted(letters - set(scores))
    if missing_scores:
        return ('no scores for %s. A reviewer who scores only the artifact it liked is not comparing '
                'them.' % ', '.join(missing_scores))
    for letter, sc in scores.items():
        if letter not in letters:
            return 'score for %r, which is not an artifact of %s' % (letter, topic)
        for dim, value in (sc or {}).items():
            if not isinstance(value, (int, float)) or value not in VALID_SCORE:
                return 'score %r=%r is outside %d-5' % (dim, value, min(VALID_SCORE))
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--round', type=int, required=True)
    ap.add_argument('--answers', required=True, help='glob for reviewer answer files')
    ap.add_argument('--target', default='cttskill', help='arm whose claim is being tested')
    ap.add_argument('--provenance', required=True,
                    help='JSON: {answer filename: {delegation_id, reviewer}} - where each answer came '
                         'from, so ten answers cannot be one answer copied')
    args = ap.parse_args(argv)

    private = COHORT / ('round%d' % args.round) / 'blind-review-mapping'
    mapping = json.loads((private / 'MAPPING.json').read_text(encoding='utf-8'))
    rule = mapping['decision_rule']
    for key in ('reviewers_per_topic', 'first_place_min', 'lead_min', 'rival_first_place_max'):
        if key not in rule:
            sys.exit('the mapping rule has no %r, so this tally cannot know what it is applying. '
                     'Re-run blind_review.py, which writes the numbers with the prose.' % key)
    letter_of = mapping['arm_to_letter']
    by_topic = {}
    for key, letter in letter_of.items():
        by_topic.setdefault(key.split('-')[0], set()).add(letter)

    target = {topic: letter for topic, letter in
              ((k.split('-')[0], v) for k, v in letter_of.items() if k.endswith('-' + args.target))}
    if not target:
        print('no artifact for arm %r in this round' % args.target)
        return 1

    prov = load_provenance(args.provenance)
    raw = load_answers(args.answers)
    seen_delegations, seen_reviewers, unprovenanced = {}, {}, []
    for path, _answer in raw:
        name = Path(path).name
        entry = prov.get(name)
        if not isinstance(entry, dict) or not entry.get('delegation_id'):
            unprovenanced.append(name)
            continue
        did = str(entry['delegation_id'])
        rev = entry.get('reviewer')
        if did in seen_delegations:
            unprovenanced.append('%s reuses %s (also %s)' % (name, did, seen_delegations[did]))
            continue
        if rev is not None and rev in seen_reviewers:
            unprovenanced.append('%s claims reviewer %s, already used by %s'
                                 % (name, rev, seen_reviewers[rev]))
            continue
        seen_delegations[did] = name
        if rev is not None:
            seen_reviewers[rev] = name
    if unprovenanced:
        print('refusing to tally: %d answer(s) with no usable provenance:' % len(unprovenanced))
        for line in unprovenanced[:8]:
            print('   ' + line)
        return 2
    usable, rejected = [], []
    for path, answer in raw:
        for topic, letters in by_topic.items():
            reason = check_answer(path, answer, topic, letters)
            if reason:
                rejected.append('%s [%s]: %s' % (Path(path).name, topic, reason))
            else:
                usable.append((Path(path).name, topic, answer))
    if rejected:
        print('rejected %d answer(s) that could not be counted:' % len(rejected))
        for line in rejected[:8]:
            print('   ' + line)
    print('rule: %s (numbers from the mapping: %d reviewers, first-place >= %d, lead >= %s, no rival '
          'with >= %d firsts)'
          % (rule['means'], rule['reviewers_per_topic'], rule['first_place_min'],
             rule['lead_min'], rule['rival_first_place_max']))

    overall = True
    for topic, letter in sorted(target.items()):
        counted = [a for (_name, t, a) in usable if t == topic]
        expected = rule['reviewers_per_topic']
        if len(counted) != expected:
            overall = False
            print('\n%s: %d of %d reviewers answered. The rule is written for %d independent reviews, '
                  'and %d is not that many - no verdict from this topic.' %
                  (topic, len(counted), expected, expected, len(counted)))
            continue
        block_of = lambda a: (a.get('topics') or {}).get(topic) or {}
        firsts = sum(1 for a in counted if (block_of(a).get('ranking') or [None])[0] == letter)
        rivals = {}
        for a in counted:
            top = (block_of(a).get('ranking') or [None])[0]
            if top and top != letter:
                rivals[top] = rivals.get(top, 0) + 1
        req = [((block_of(a).get('scores') or {}).get(letter) or {}).get('requirements') for a in counted]
        req = [x for x in req if isinstance(x, (int, float))]
        others = {}
        for a in counted:
            for other, sc in (block_of(a).get('scores') or {}).items():
                if other == letter:
                    continue
                val = (sc or {}).get('requirements')
                if isinstance(val, (int, float)):
                    others.setdefault(other, []).append(val)
        mean_target = statistics.mean(req) if req else None
        best_rival = max(statistics.mean(v) for v in others.values()) if others else None
        lead = (mean_target - best_rival) if (mean_target is not None and best_rival is not None) else None
        enough_firsts = firsts >= rule['first_place_min']
        enough_lead = lead is not None and lead >= rule['lead_min']
        crowded = any(v >= rule['rival_first_place_max'] for v in rivals.values())
        passed = enough_firsts and enough_lead and not crowded
        overall = overall and passed
        print('\n%s: %s ranked first by %d of %d; requirements %s vs best rival %s (lead %s)'
              % (topic, letter, firsts, len(counted),
                 ('%.2f' % mean_target) if mean_target is not None else 'n/a',
                 ('%.2f' % best_rival) if best_rival is not None else 'n/a',
                 ('%+.2f' % lead) if lead is not None else 'n/a'))
        print('   first-place >=%d: %s | lead >=%s: %s | no rival with >=%d firsts: %s -> %s'
              % (rule['first_place_min'], enough_firsts, rule['lead_min'], enough_lead,
                 rule['rival_first_place_max'], not crowded,
                 'NOTABLY BETTER' if passed else 'not established'))
    print('\noverall: %s' % ('condition 1 met on this round' if overall else
                             'condition 1 NOT met on this round'))
    return 0 if overall else 2


if __name__ == '__main__':
    sys.exit(main())
