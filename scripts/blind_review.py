"""Blind-review artifacts across arms and topics on one ruler, with the mapping kept away.

Condition 1 of the goal is that the CTT artifacts be *notably better* than the others. An independent
reader's review of the first version of this script found four ways it could not support that claim,
and each is answered here:

- it copied each arm's NOTES.md into the package, so a reviewer could read the author's account of the
  arm and of its method; packages hold the artifact and a uniform render now, and nothing else;
- it copied whatever PNG an arm happened to emit, so some artifacts arrived with a picture and some
  without; every artifact is now rendered here, by one renderer at one size, or none are;
- MAPPING.json sat in the directory the reviewer reads; it is a sibling directory now;
- it asked for a ranking while the goal asks whether one arm is *notably* better; the decision rule is
  declared before the review and written into the mapping file.

One goal per reviewer covering every topic - ten opinions per topic at a tenth of the cost - with
letters unique across the whole set, so a letter can never mean two artifacts.

    python scripts/blind_review.py --round 86 --topics village harbour pelican \
        --arms cttskill none --seed 20261209 --reviewers 10
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

COHORT = Path(os.environ.get(
    'CTT_BENCH_COHORT',
    str(Path.home() / 'AppData/Local/hermes/cache/scratch/'
        'ctt-svg-village-20261128/animated-svg')))
ARTIFACT = {'village': 'village.svg', 'city': 'district.svg', 'harbour': 'harbour.svg',
            'pelican': 'pelican.svg'}
LETTERS = 'ABCDEFGHIJKLMNOP'
CHROME = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
NL = chr(10)

DECISION_RULE = {
    'rule': 'notably better',
    'means': ('on a topic, the CTT arm is ranked first by at least 7 of the 10 reviewers and its mean '
              '"requirements" score leads the next best arm by at least 1.0'),
    'fails_if': ('ranked first by fewer than 7, or a mean lead under 1.0, or another arm ranked first '
                 'by 4 or more reviewers'),
    'why_both': ('a plurality can be luck with ten reviewers and a margin can be one generous '
                 'reviewer; requiring both makes the claim hard to reach by accident'),
    # The numbers the prose describes, so the tally reads them instead of keeping its own copy. An
    # independent reader pointed out that tally_blind applied hard-coded thresholds while claiming to
    # apply the mapping's rule: change the rule and the tally would still use the old numbers.
    'reviewers_per_topic': 10,
    'first_place_min': 7,
    'lead_min': 1.0,
    'rival_first_place_max': 4,
}


FRAME_MS = (100, 1500, 3000)


def render(svg, png, width=1200, height=800, virtual_ms=None):
    """One renderer, one size, every artifact - the only way a render is fair.

    `virtual_ms` advances the page's clock before the screenshot, which is how a still can show what a
    loop looks like at a moment. Measured on round 86: the panel judged stills only, two reviewers then
    claimed an artifact had no animation that does animate, and one of those claims decided a ranking.
    A still cannot answer a brief that asks for motion.

    Rounds later the same lesson arrived from the other side: this function used Chrome's plain
    `--screenshot`, and **headless Chrome reports `prefers-reduced-motion: reduce`**, so an artifact that
    correctly honours the user's motion preference rendered as a still image. Round 89's pelican artifact
    moves; the panel saw three identical frames and put it last 10 times out of 10, and the verdict was
    about this function, not the artifact. It now renders through `scripts/render_frames.py`, which sets
    the media feature to `no-preference` over the DevTools protocol, and which the arms are told to use as
    well - so what the arm measures and what the panel sees cannot disagree.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "render_frames", str(Path(__file__).resolve().parent / "render_frames.py"))
    rf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rf)
    ms = 150 if virtual_ms is None else int(virtual_ms)
    try:
        asyncio.run(rf.render(Path(svg), Path(png).parent, [ms], rf.find_browser()))
    except Exception:
        return False
    produced = Path(png).parent / ("%s-%d.png" % (Path(svg).stem, ms))
    if produced.is_file():
        produced.replace(png)
        return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--round', type=int, required=True)
    ap.add_argument('--topics', nargs='+', required=True)
    ap.add_argument('--arms', nargs='+', required=True)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--reviewers', type=int, default=10)
    ap.add_argument('--allow-missing', action='store_true',
                    help='review the artifacts that exist and record which arms are absent;'
                         ' without this a missing arm stops the review')
    ap.add_argument('--per-topic', action='store_true',
                    help='one goal per reviewer per topic, so each sees only that topic')
    args = ap.parse_args(argv)

    root = COHORT / ('round%d' % args.round)
    out = root / 'blind-review'
    private = root / 'blind-review-mapping'
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    private.mkdir(parents=True, exist_ok=True)

    found = []
    absent = []
    for topic in args.topics:
        for arm in args.arms:
            svg = root / 'runs' / ('%s-%s' % (topic, arm)) / ARTIFACT[topic]
            if svg.is_file() and svg.stat().st_size > 0:
                found.append((topic, arm, svg))
            else:
                absent.append('%s-%s' % (topic, arm))
                print('skip %s-%s: no usable %s' % (topic, arm, ARTIFACT[topic]))

    # A missing arm must stop the review, not quietly shrink it. The claim this script exists to test
    # is that one arm beat the others; presented with two of three artifacts it can still produce a
    # ranking, and that ranking is between the two that happened to run. Round 520 lost its
    # three-tier arm to a dead provider, and the first version of this check rebuilt it as a
    # two-arm comparison without ever saying so - the mapping simply held two names and every
    # downstream number looked normal. Silence there is the most expensive kind: the ruler reports a
    # winner and the arm that failed to produce anything is not in the table to be seen.
    if absent and not args.allow_missing:
        sys.exit('refusing to review an incomplete set: %d of %d artifacts missing (%s).\n'
                 'Fix the run, or pass --allow-missing to review a smaller set on purpose and have '
                 'the mapping record which arms are absent.'
                 % (len(absent), len(args.topics) * len(args.arms), ', '.join(absent)))

    rng = random.Random(args.seed)
    letters = list(LETTERS[:len(found)])
    rng.shuffle(letters)
    mapping = {}
    rendered = 0
    stills = []
    for letter, (topic, arm, svg) in zip(letters, found):
        key = '%s-%s' % (topic, arm)
        mapping[key] = letter
        dest = out / ('%s-%s' % (topic, letter))
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(svg, dest / ('artifact-%s.svg' % letter))
        # All the instants in ONE browser session. Rendering each instant in its own browser looked
        # equivalent and was not: a fresh browser starts the animation at its own t=0, so the three
        # frames landed on the same phase of the loop and a moving artifact was written down as three
        # identical stills. That cost round 89's pelican verdict - a panel of ten ranked a moving
        # artifact last, 10 out of 10, because every frame it was shown was the same frame.
        frames_ok = 0
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                'render_frames_session', str(Path(__file__).resolve().parent / 'render_frames.py'))
            rf = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rf)
            produced, _hashes = asyncio.run(rf.render(dest / ('artifact-%s.svg' % letter),
                                                      dest, list(FRAME_MS), rf.find_browser()))
            for i, src in enumerate(produced, start=1):
                target = dest / ('frame-%d-%s.png' % (i, letter))
                src.replace(target)
            frames_ok = len([p for p in produced])
        except Exception as exc:
            print('  renderer failed for %s: %s' % (letter, exc))
        if frames_ok == len(FRAME_MS):
            rendered += 1
            stills.append((letter, [dest / ('frame-%d-%s.png' % (i, letter))
                                    for i in range(1, len(FRAME_MS) + 1)]))
        else:
            print('  could not render %s fully (%d of %d frames)'
                  % (key, frames_ok, len(FRAME_MS)))
        print('  %s -> %s  (%s, %d B)' % (key, letter, svg.name, svg.stat().st_size))

    (private / 'MAPPING.json').write_text(json.dumps(
        {'round': args.round, 'seed': args.seed, 'arm_to_letter': mapping,
         'absent_arms': absent,
         'complete_set': not absent,
         'decision_rule': DECISION_RULE,
         'note': 'private: never readable from the reviewer packages'}, indent=2), encoding='utf-8')

    use_render = bool(found) and rendered == len(found)
    by_topic = {}
    for (topic, arm, _svg), letter in zip(found, letters):
        by_topic.setdefault(topic, []).append(letter)

    goals = []
    topics_for = ([[one] for one in args.topics] if args.per_topic else [args.topics])
    slate = [(n, set(ts)) for ts in topics_for for n in range(1, args.reviewers + 1)]
    for n, only in slate:
        body = [
            "You are an independent reviewer, not the mission owner. You have no CTT tools and need",
            "none. You are judging visual artifacts against written briefs, and only against them.",
            "",
            "You do not know and must not guess which run produced which artifact. Do not name any",
            "arm, tool, method or model in your answer, and do not look at any file not listed below.",
            "",
        ]
        if use_render:
            body += ["Each artifact comes as its SVG source and three stills taken from the same",
                     "renderer at 0.1 s, 1.5 s and 3 s of its own timeline. Compare the three stills:",
                     "where they differ, something moves; where they are identical, nothing does. Judge",
                     "what moves and whether the motion is the one the brief asked for, not just how",
                     "the picture looks frozen. The SVG is there so you can check a detail.", ""]
        else:
            body += ["Each artifact is an SVG and there is no render: judge the source.", ""]
        for topic in args.topics:
            if topic not in only:
                continue
            letters_here = sorted(by_topic.get(topic, []))
            if len(letters_here) < 2:
                continue
            body.append("## Topic: %s" % topic)
            brief = COHORT / 'briefs' / topic / 'BRIEF.md'
            body.append("Brief (verbatim):")
            body.append(brief.read_text(encoding='utf-8') if brief.is_file() else '(missing)')
            body.append("")
            body.append("Artifacts:")
            for letter in letters_here:
                d = out / ('%s-%s' % (topic, letter))
                entry = "- %s: %s" % (letter, d / ('artifact-%s.svg' % letter))
                if use_render:
                    entry += " (frames at 0.1 s, 1.5 s, 3 s: %s)" % ", ".join(
                        str(d / ('frame-%d-%s.png' % (i, letter))) for i in range(1, 4))
                body.append(entry)
            body.append("")
        body += [
            "## What to return",
            "",
            "For each topic, rank its artifacts best to worst, score each 1-5 on requirements (does it",
            "meet what the brief asks for), craft (does it read as considered visual work) and",
            "inspection (would it survive a careful reader looking closely), and say why.",
            "",
            "Return only this JSON:",
            '{"topics":{"<topic>":{"ranking":["<best letter>","<next>"],'
            '"scores":{"<letter>":{"requirements":1,"craft":1,"inspection":1}},'
            '"why":{"<letter>":"<one paragraph>"}}}}',
        ]
        goals.append({'reviewer': n, 'only': sorted(only), 'goal': NL.join(body)})

    (private / 'REVIEWER-GOALS.json').write_text(json.dumps(goals, indent=2), encoding='utf-8')
    print(NL + '%d packages, %d rendered, %d reviewer goals -> %s'
          % (len(found), rendered, len(goals), private / 'REVIEWER-GOALS.json'))
    print('decision rule: %s' % DECISION_RULE['means'])
    return 0 if goals else 1


if __name__ == '__main__':
    raise SystemExit(main())
