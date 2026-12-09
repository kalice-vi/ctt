"""Make the skill's copies of the guide pages byte-identical to the catalogue.

The skill carries the same pages the plugin does, because it is the same guidance in a different
carrier - that is the experiment. A digest is only evidence if the bytes on both ends are the same
bytes, and on round 83 they were not: two pages had been edited in `md-catalog` and not in
`skill-pipeline/ctt-pipeline/references`, so two arms hashed the old text and the gate hashed the new
one and reported a mismatch that was entirely the harness's fault.

This script makes that impossible to do by accident: the skill's copies are *derived* from the
catalogue, one direction only, and it refuses to write if a reference has no page to come from.

    python scripts/sync_skill_references.py            # check
    python scripts/sync_skill_references.py --write    # update
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CATALOG = REPO / 'md-catalog' / 'nodes'
REFERENCES = REPO / 'skill-pipeline' / 'ctt-pipeline' / 'references'
norm = lambda b: b.replace(b'\r\n', b'\n')


def catalogue() -> dict:
    pages = {}
    for bucket in ('required', 'optional'):
        for guide in (CATALOG / bucket).glob('*/guide.md'):
            pages[guide.parent.name] = guide
    return pages


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args(argv)

    pages = catalogue()
    if not pages:
        print('no catalogue at %s' % CATALOG)
        return 1

    missing, drifted, same = [], [], 0
    for ref in sorted(REFERENCES.glob('*.md')):
        page = ref.name.split('-', 1)[1].rsplit('.', 1)[0]
        guide = pages.get(page)
        if guide is None:
            missing.append((ref.name, page))
            continue
        a, b = norm(ref.read_bytes()), norm(guide.read_bytes())
        if a == b:
            same += 1
            continue
        drifted.append(page)
        if args.write:
            ref.write_bytes(b)
    for name, page in missing:
        print('no catalogue page for %s (looked for "%s")' % (name, page))
    if args.write and drifted:
        print('updated %d: %s' % (len(drifted), ', '.join(drifted)))
        drifted, same = [], same + len(drifted)
    print('%d identical, %d drifted%s' % (same, len(drifted),
                                          (', %d without a page' % len(missing)) if missing else ''))
    return 1 if (missing or (drifted and not args.write)) else 0


if __name__ == '__main__':
    sys.exit(main())