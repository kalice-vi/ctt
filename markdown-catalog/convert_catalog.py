"""One-off importer behind the frozen JSON catalog. NOT the source of md-catalog.

Running this today writes zero workflow files: it keys on `workflows/*/workflow.json`, whose
pages name nodes (`design`, `review`, `test`) that md-catalog does not have, so every workflow
is skipped at the `if not steps: continue` guard. It last produced output before the markdown
catalog was hand-edited into its current 17-workflow / 22-node shape, and md-catalog is now
maintained by hand.

That matters because `build-app` has been missing its `build-verify` row twice, and the
temptation is to fix the generator. Do not: this file does not generate md-catalog, so a
patch here changes nothing about what the model reads. Fix `md-catalog/workflows/*.md`
directly, and let `tests/test_catalog_contract.py` hold it.

Kept, not deleted, because markdown-catalog/CODE-FROZEN.md preserves this tree as a rollback
and comparison point. See that file.
"""

import json
import os
import pathlib
import shutil
import sys

# When is opening this node actually necessary? These are the real decision points; a
# node without a condition would be read every time, which is the token problem the
# step table exists to avoid.
CONDITIONS = {
    'contract': 'always — first',
    'design': 'the deliverable is visual or spatial (illustration, map, poster, scene, UI)',
    'research': 'you need external sources or facts you cannot verify locally',
    'research-unavailable': 'a source you need is blocked or missing',
    'source-work': 'the inputs are existing files or an external interface you must read first',
    'data-work': 'data must be transformed, reconciled, or written out as JSON',
    'marketing': 'the deliverable is audience-facing copy rather than an artifact',
    'build': 'always — you are about to write the artifact',
    'build-write': 'always — you are about to write the artifact',
    'build-verify': 'always before claiming the artifact works',
    'test': 'the artifact has behaviour that can be exercised, not just looked at',
    'test-unverified': 'the decisive check is unavailable on every permitted route',
    'debugging': 'something fails and the cause is not yet known',
    'review': 'always when an artifact now exists to look at',
    'review-process': 'always when an artifact now exists',
    'review-visual': 'the deliverable is meant to be seen — review it at real display size',
    'reflection': 'a pass finished and the approach itself is in question',
    'delivery': 'always — last',
    'delivery-emit': 'always — last, when you present the result',
}


# A monolithic node is split into the pieces that are actually read independently, each
# behind its own condition. This is the whole point: an agent planning a data transform
# never needs the projection rules, and an agent writing a poster needs them.
SPLIT = {
    'build': [
        ('build-write',  'always — you are about to write the artifact'),
        ('build-verify', 'always before claiming the artifact works'),
    ],
    'design': [
        ('design-plan',       'always — you are planning before building'),
        ('design-visual',     'the deliverable is meant to be looked at (illustration, map, poster, scene, UI)'),
        ('design-projection', 'the deliverable is spatial: a scene, map or playfield with a ground plane'),
    ],
    'build': [
        ('build-write',  'always — you are about to write the artifact'),
        ('build-verify', 'always before claiming the artifact works'),
    ],
    'test': [
        ('test',            'the artifact has behaviour that can be exercised'),
        ('test-unverified', 'a decisive check is unavailable on every permitted route'),
    ],
    'research': [
        ('research',             'you need external sources or facts you cannot verify locally'),
        ('research-unavailable', 'a source you need is blocked or missing'),
    ],
    'delivery': [
        ('delivery',      'always — last'),
        ('delivery-emit', 'always — when you present the result to the user'),
    ],
    'review': [
        ('review-process', 'always when an artifact now exists'),
        ('review-visual',  'the deliverable is meant to be seen — review it at real display size'),
    ],
}

# Nodes that were merged INTO another node. Copying them back would resurrect the one-line
# stubs beside the section that absorbed them.
MERGED_INTO = {
    'data-transform': 'data-work',
    'reconciliation': 'data-work',
    'json-data': 'data-work',
    'api-mapping': 'source-work',
    'source-analysis': 'source-work',
}

# Every substantial task starts here, once, and never needs it again.
LEAD_NODE = ('authority', 'always — first, once per task: who decides and what a gate may do')

NOTE_HEAD = ("\n## Also covers\n\n"
             "These entries had this exact plan. Use this file for them; "
             "do not create a second copy.\n\n")

FRONT = """---
id: {id}
title: {title}
tiers: [{tiers}]
risk: {risk}
---
"""

BODY = """
# {title}

{summary}

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and
the condition that makes it worth opening. **Open a node only when its condition is true,
and at the moment you reach that step** — do not load the rest of the plan in advance. A
node opened early is tokens spent on advice for work not yet done, and it crowds out the
artifact itself.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
"""

FOOT = """
## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.
"""


def convert(root: pathlib.Path, out: pathlib.Path) -> None:
    wf_dir = out / 'workflows'
    wf_dir.mkdir(parents=True, exist_ok=True)
    gate_dir = out / 'gates'
    gate_dir.mkdir(parents=True, exist_ok=True)

    index = ['# Workflow index', '',
             'Open **one** workflow file, not several. Rank is not proof of fit: read the',
             'highest-ranked summary first and stop as soon as one genuinely matches the',
             'goal. If none match, compose from nodes instead.', '',
             '| workflow | use it when | tiers |', '|---|---|---|']

    produced = {}
    for wf_path in sorted((root / 'workflows').glob('*/workflow.json')):
        meta = json.loads(wf_path.read_text(encoding='utf-8'))
        steps = []
        for page_path in sorted(wf_path.parent.glob('*.json')):
            if page_path.stem == 'workflow':
                continue
            page = json.loads(page_path.read_text(encoding='utf-8'))
            node = page.get('node_id')
            if not node:
                continue
            steps.append((page.get('page_id') or page_path.stem, node))

        if not steps:
            continue

        tiers = ', '.join(meta.get('tiers') or ['standard'])
        text = FRONT.format(id=meta['workflow_id'], title=meta['title'],
                            tiers=tiers, risk=meta.get('risk', 'local'))
        text += BODY.format(title=meta['title'],
                            summary=meta.get('summary') or '')
        rows = [LEAD_NODE]
        for page_id, node in steps:
            # a merged node resolves to the section that absorbed it; consecutive repeats
            # collapse so the plan never says "read data-work" twice in a row.
            node = MERGED_INTO.get(node, node)
            for part, cond in SPLIT.get(node, [(node, CONDITIONS.get(node,
                    'you are at this step and it applies'))]):
                if rows and rows[-1][0] == part:
                    continue
                rows.append((part, cond))
        for i, (node, cond) in enumerate(rows, 1):
            text += f'| {i} | {node} | `nodes/{node}` | {cond} |\n'
        text += FOOT
        (wf_dir / f"{meta['workflow_id']}.md").write_text(text, encoding='utf-8')

        # the flat form the plugin tree needs: front matter + the same step table, nothing else
        flat_front = ('---\nid: %s\ntitle: %s\ntiers: [%s]\nrisk: %s\nsummary: %s\n---\n\n'
                      % (meta['workflow_id'], meta['title'], tiers,
                         meta.get('risk', 'local'), meta.get('summary') or ''))
        flat = (flat_front + "| step | node | open when |\n|---|---|---|\n")
        for i, (node, cond) in enumerate(rows, 1):
            flat += '| %s | `%s` | %s |\n' % (node, node, cond)
        # The .steps.md mirror is not read by any loader (ctt_workflows_md keys on '<id>.md'), so
    # writing it produced 25 files that looked authoritative and drifted from the real plan - one
    # claimed 17 steps for a workflow that loads seven. Off by default; set CTT_EMIT_STEPS=1 only
    # when you actually want a flattened copy for reading.  See docs/catalog-map.json.
    if os.environ.get("CTT_EMIT_STEPS") == "1":
        (wf_dir / f"{meta['workflow_id']}.steps.md").write_text(flat, encoding='utf-8')

        produced[meta['workflow_id']] = (meta, tuple(rows), text)

    _collapse(wf_dir, gate_dir, produced)

    # nodes travel with the plan: same files, no rewriting needed.
    # A node listed in SPLIT has been replaced by its parts; copying it back would leave
    # the monolith beside its own pieces and re-introduce the block we just split.
    # Hand-authored nodes live beside this script and are copied in, so the output tree is
    # always reproducible: rm -rf nodes && convert must give the same 21 files.
    authored = pathlib.Path(__file__).parent / 'authored-nodes'
    if authored.is_dir():
        for src in sorted(authored.glob('*/guide.md')):
            dst = out / 'nodes' / src.parent.name
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst / 'guide.md')

    replaced = set(SPLIT) | set(MERGED_INTO)
    for src in sorted((root / 'nodes').glob('*/guide.md')):
        if src.parent.name in replaced:
            continue
        dst = out / 'nodes' / src.parent.name
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst / 'guide.md')



def _collapse(wf_dir, gate_dir, produced):
    """One file per distinct plan.

    Seven pairs/triples in the source catalog shared an identical step sequence and
    differed only in title and summary. Eight files with the same plan is eight chances to
    drift apart; one file with an "Also covers" note is one. The trigger sentence survives.
    """
    groups = {}
    for wid, (meta, rows, text) in produced.items():
        groups.setdefault(rows, []).append(wid)

    kept = {}
    merged = 0
    for rows, wids in groups.items():
        if len(wids) == 1:
            kept[wids[0]] = produced[wids[0]]
            continue
        wids = sorted(wids, key=lambda w: (bool(produced[w][0].get('fallback')), w))
        home = wids[0]
        meta, rows_, text = produced[home]
        notes = []
        for other in wids[1:]:
            om = produced[other][0]
            # the id must be in the note: a gate choice names the id, and an alias that
            # only carries a title cannot resolve it.
            notes.append("- `{i}` **{t}** - {s}".format(
                i=other, t=om['title'],
                s=(om.get('summary') or 'same plan').rstrip('.')))
            victim = wf_dir / (other + '.md')
            if victim.exists():
                victim.unlink()
            merged += 1
        body = text.replace(FOOT, NOTE_HEAD + "\n".join(notes) + "\n" + FOOT)
        kept[home] = (meta, rows_, body)

    for wid, (meta, rows_, body) in kept.items():
        (wf_dir / (wid + '.md')).write_text(body, encoding='utf-8')

    idx = ['# Workflow index', '',
           'Open **one** workflow file, not several. Rank is not proof of fit: read the',
           'highest-ranked summary first, and stop as soon as one genuinely matches the',
           'goal. If none match, compose steps from nodes instead.', '',
           '| workflow | use it when | tiers |', '|---|---|---|']
    for wid in sorted(kept):
        meta = kept[wid][0]
        idx.append('| [{t}](workflows/{i}.md) | {s} | {tr} |'.format(
            t=meta['title'], i=wid,
            s=(meta.get('summary') or '').replace('|', '/')[:110],
            tr=', '.join(meta.get('tiers') or ['standard'])))
    (gate_dir / 'index.md').write_text("\n".join(idx) + "\n", encoding='utf-8')
    print('collapsed %d duplicate workflows; %d files remain' % (merged, len(kept)))


if __name__ == '__main__':
    convert(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
    print('converted')
