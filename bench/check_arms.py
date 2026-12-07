"""Structural checks for every arm's SVG, run with one harness.

Prints numbers so a verdict can be argued from measurement rather than impression:
geometry counts, animation elements and their periods, whether the file is
self-contained, and how much of the brief's required vocabulary is actually present.

Deliberately conservative: a missing required term is reported, an unusual one is not
guessed at. The animated-artifact checks are separate because a static map has no
business carrying `<animate>` and an animated one does.
"""
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET

SVGNS = '{http://www.w3.org/2000/svg}'

REQUIRED = {
    # Aliases are not leniency, they are correctness: the brief names the *function* a site
    # must serve, so a healer drawn as an apothecary and labelled "Sage & Sorrel" with
    # "herbalist" in the copy satisfies it. village was the only topic graded on bare
    # keywords, so the CTT arm's Sage & Sorrel + Tinker's Market were scored absent in
    # round33 (5/7) while the same vocabulary scored the none arm 7/7. city and harbour
    # already used alias groups; village did not.
    'village': ['inn|tavern', 'smithy|forge', 'healer|herbalist|apothecary',
                'merchant|market|stall|shop', 'forest|wood|grove', 'path|road|trail',
                'legend|key'],
    'city': ['street', 'square', 'café|diner|coffee', 'workshop', 'clinic', 'market',
             'waterfront|park', 'transit|station|stop'],
    'harbour': ['harbour|harbor|quay', 'boat', 'lighthouse', 'market', 'inn',
                'smithy|workshop', 'chapel|shrine', 'road'],
}


def text_of(root):
    return ' '.join(t.strip() for t in root.itertext() if t and t.strip())


def analyse(path, topic):
    raw = path.read_text(encoding='utf-8', errors='replace')
    out = {'file': path.name, 'bytes': len(raw.encode('utf-8')),
           'parses': False, 'error': None}
    try:
        root = ET.fromstring(raw.encode('utf-8'))
        out['parses'] = True
    except ET.ParseError as exc:
        out['error'] = str(exc)
        return out

    elements = list(root.iter())
    shapes = [e for e in elements
              if e.tag in {f'{SVGNS}path', f'{SVGNS}polygon', f'{SVGNS}polyline',
                           f'{SVGNS}rect', f'{SVGNS}circle', f'{SVGNS}ellipse', f'{SVGNS}line'}]
    anim_tags = {f'{SVGNS}animate', f'{SVGNS}animateTransform', f'{SVGNS}animateMotion',
                 f'{SVGNS}set'}
    anims = [e for e in elements if e.tag in anim_tags]
    styles = ''.join(e.text or '' for e in elements if e.tag == f'{SVGNS}style')

    periods = []
    for anim in anims:
        dur = (anim.get('dur') or '').strip()
        if dur:
            periods.append(dur)
    for dur in re.findall(r'dur\s*:\s*([0-9.]+m?s)', styles):
        periods.append(dur)

    scene_text = (text_of(root) + ' ' + raw).lower()
    required = REQUIRED.get(topic, [])
    found = {term: bool(re.search(term, scene_text)) for term in required}

    out.update({
        'shapes': len(shapes),
        'groups': len([e for e in elements if e.tag == f'{SVGNS}g']),
        'animations': len(anims),
        'anim_kinds': sorted({e.tag.replace(SVGNS, '') for e in anims}),
        'periods': periods,
        'has_style_block': bool(styles.strip()),
        'css_keyframes': len(re.findall(r'@keyframes', styles, re.I)),
        'prefers_reduced_motion': 'prefers-reduced-motion' in raw,
        'external_refs': len(re.findall(r'(?:href|src|xlink:href)\s*=\s*"(?!data:|#)', raw)),
        'has_script': '<script' in raw,
        'text_nodes': len([e for e in elements if e.tag == f'{SVGNS}text']),
        'required_terms': found,
        'required_score': sum(found.values()),
        'required_total': len(required),
    })
    return out


def main(renders_root, topics):
    results = {}
    for topic in topics:
        rows = []
        for path in sorted((Path(renders_root) / topic).glob('*.svg')):
            rows.append(analyse(path, topic))
        results[topic] = rows
    print(json.dumps(results, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:] or ['village', 'city', 'harbour'])
