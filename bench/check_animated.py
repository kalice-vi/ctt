"""Grade an animated map SVG against the harbour brief's named requirements.

The brief asks for things a keyword match cannot see: loop seamlessness, distinct periods,
mooring line that stays attached, no animation crossing a label, a reduced-motion state.
Those are checked structurally where the file allows it, and reported as *unverified* where
it does not - a grader that silently passes what it could not check is worse than no grader.

Usage:  python check_animated.py <dir-with-svgs> [topic]
Writes a JSON report per file to stdout.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG = '{http://www.w3.org/2000/svg}'
ANIM_TAGS = {SVG + t for t in ('animate', 'animateTransform', 'animateMotion', 'set')}
SHAPE_TAGS = {SVG + t for t in ('path', 'polygon', 'polyline', 'rect', 'circle',
                                'ellipse', 'line')}

# The four motions the brief names, and the vocabulary an author would plausibly use for each.
# Matching is on animation target text (element id/class) first, then the whole document for
# CSS-driven motion - an author is not obliged to spell "tide" at all, so a miss here is a
# prompt to look, not proof the motion is absent.
MOTION_FAMILIES = {
    'water': ('water', 'sea', 'wave', 'tide', 'ripple', 'reflect', 'shimmer', 'swell'),
    'boat': ('boat', 'ship', 'hull', 'skiff', 'vessel', 'moor', 'rope', 'line'),
    'time': ('beam', 'lighthouse', 'lantern', 'smoke', 'chimney', 'light', 'fog'),
    'habitation': ('flag', 'gull', 'bird', 'curtain', 'window', 'fire', 'banner', 'cloth'),
}


def _css(text):
    return ''.join(m.group(1) or '' for m in re.finditer(r'<style[^>]*>(.*?)</style>',
                                                         text, re.S))


def _parse_periods(text):
    """Every duration the file declares, in seconds, from both SMIL and CSS.

    The CSS side has to read the ``animation`` shorthand, not just ``animation-duration``:
    the artifact that exposed this declares all six of its motions as
    ``animation: ripples 7s ease-in-out infinite`` with no longhand anywhere, so a
    longhand-only parser reported zero periods for a file with six distinct loops.
    """
    out = []
    for val in re.findall(r'dur\s*=\s*["\']([^"\']+)', text):
        m = re.match(r'^\s*([\d.]+)\s*(s|ms)?\s*$', val)
        if m:
            n = float(m.group(1))
            out.append(n / 1000.0 if m.group(2) == 'ms' else n)
    shorthand = re.findall(r'(?<![\w-])animation\s*:\s*([^;}]+)', text)
    longhand = re.findall(r'animation-duration\s*:\s*([^;}]+)', text)
    for val in shorthand + longhand:
        # A duration token is a number with a time unit; anything else in the shorthand is an
        # easing keyword, a name, an iteration count or a delay.
        for tok in re.findall(r'(?<![\w-])([\d.]+)(m?s)(?![\w-])', val):
            n = float(tok[0])
            out.append(n / 1000.0 if tok[1] == 'ms' else n)
    return out


def _loop_ok(text):
    """Does each animation return to its opening frame?

    Checked by reading the value/from-to pair the author declared. A repeatCount that is not
    'indefinite' on a finite count is not a seamless loop - it plays N times and stops.
    """
    problems = []
    for tag, attrs in re.findall(r'<(animate\w*|set)\b([^>]*)>', text):
        a = dict(re.findall(r'([\w:-]+)\s*=\s*["\']([^"\']*)["\']', attrs))
        rc = (a.get('repeatCount') or '').strip()
        frm, to, vals = a.get('from'), a.get('to'), a.get('values')
        if tag != 'set' and rc and rc != 'indefinite':
            problems.append('%s repeatCount=%r is a finite loop' % (tag, rc))
        if vals:
            seq = [v.strip() for v in vals.split(';') if v.strip()]
            if len(seq) > 1 and seq[0] != seq[-1]:
                problems.append('%s values first=%r last=%r do not match'
                                % (tag, seq[0], seq[-1]))
        elif frm is not None and to is not None:
            # from/to with a calcMode of linear and a finite loop returns by reversing only if
            # the author also declares it; without matching values a from/to pair is not a loop.
            if not (a.get('repeatCount') or '').strip() == 'indefinite':
                problems.append('%s from/to pair with no indefinite repeat' % tag)
    for block, kf in re.findall(r'@keyframes\s+([\w-]+)\s*\{(.*?)\}\s*\}', text, re.S):
        steps = re.findall(r'(?:from|to|\d+%)\s*\{([^}]*)\}', kf)
        if len(steps) >= 2 and steps[0].strip() != steps[-1].strip():
            # An author may write 0% and 100% explicitly; both count as endpoints.
            problems.append('@keyframes %s endpoints differ' % block)
    return problems


def analyse(path):
    raw = path.read_text(encoding='utf-8', errors='replace')
    out = {'file': path.name, 'bytes': len(raw.encode()), 'parses': False, 'error': None}
    try:
        root = ET.fromstring(raw.encode())
        out['parses'] = True
    except ET.ParseError as exc:
        out['error'] = str(exc)
        return out

    elems = list(root.iter())
    out['shapes'] = sum(1 for e in elems if e.tag in SHAPE_TAGS)
    out['groups'] = sum(1 for e in elems if e.tag == SVG + 'g')
    anims = [e for e in elems if e.tag in ANIM_TAGS]
    out['animations'] = len(anims)
    out['anim_kinds'] = sorted({e.tag.replace(SVG, '') for e in anims})
    out['text_nodes'] = sum(1 for e in elems if e.tag == SVG + 'text')
    out['has_script'] = '<script' in raw.lower()
    out['external_refs'] = len(re.findall(r'(?:href|src)\s*=\s*["\'](?:https?:|//|data:)', raw))

    css = _css(raw)
    out['has_style_block'] = bool(css.strip())
    out['css_keyframes'] = len(re.findall(r'@keyframes', css))
    out['prefers_reduced_motion'] = 'prefers-reduced-motion' in raw

    # A CSS animation is an animation. Counting only SMIL elements reported 0 for a harbour
    # map carrying six distinct keyframe loops, which reads as "no motion at all" - the
    # opposite of the truth, and the one number a reviewer looks at first.
    css_rules = len(re.findall(r'(?<![\w-])animation\s*:\s*[^;}]+', raw))
    out['animations'] = len(anims) + css_rules
    out['smil_animations'] = len(anims)
    out['css_animations'] = css_rules

    periods = _parse_periods(raw)
    out['periods'] = sorted({round(p, 3) for p in periods})
    out['period_count'] = len(out['periods'])
    out['distinct_periods'] = out['period_count'] > 1

    # Motion families: look for the vocabulary anywhere in the file - the animation target,
    # a group id, a label, or the notes. Reported as evidence, not as a pass/fail, because
    # "the water moves" is a visual claim only a render settles.
    low = raw.lower()
    out['motion_evidence'] = {fam: [w for w in words if w in low]
                              for fam, words in MOTION_FAMILIES.items()}
    out['motion_families_found'] = sum(1 for v in out['motion_evidence'].values() if v)

    out['loop_problems'] = _loop_ok(raw)
    out['loops_seamless'] = not out['loop_problems']

    # A label crossed by motion is a composition fault the brief forbids. Detecting the
    # crossing needs geometry over time; the honest report is which labels move at all.
    moved = set()
    for tag, attrs in re.findall(r'<(animate\w*)\b([^>]*)>', raw):
        a = dict(re.findall(r'([\w:-]+)\s*=\s*["\']([^"\']*)["\']', attrs))
        for key in ('href', 'xlink:href'):
            tgt = (a.get(key) or '').strip()
            if tgt.startswith('#'):
                moved.add(tgt[1:])
    labels = []
    for t in elems:
        if t.tag != SVG + 'text':
            continue
        body = ''.join(t.itertext()).strip()
        if not body:
            continue
        anc, moved_here = None, False
        labels.append({'text': body[:40], 'id': t.get('id'),
                       'animates': t.get('id') in moved if t.get('id') else False})
    out['labels'] = labels
    out['label_count'] = len(labels)
    out['labels_targeted_by_animation'] = sorted({l['id'] for l in labels
                                                  if l['animates'] and l['id']})
    return out


def main(root_dir, topics=None):
    topics = topics or ['harbour']
    results = {}
    for topic in topics:
        rows = []
        d = Path(root_dir) / topic
        for p in sorted(d.glob('*.svg')) if d.is_dir() else []:
            rows.append(analyse(p))
        results[topic] = rows
    print(json.dumps(results, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:] or None)
