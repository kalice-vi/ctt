"""Local, lossless action/target projection for fixed-label workflow evidence.

This parser is deliberately conservative: it recognizes explicit work events and
keeps the original goal out of the decision packet. It does not authorize work,
set risk flags or attempt unrestricted natural-language understanding.
"""
from dataclasses import dataclass
import re
import unicodedata

_ACTION = r'(?:improve|refine|rebuild|modify|update|fix|debug|repair|integrate|connect|implement|research|investigate|compare|write|draft|create|build|make|generate|transform|convert|clean|export|deliver|teach|design|summari[sz]e|read|verify|test|check|render|publish|save|develop)'
_QUOTE = re.compile(r'(?P<q>["\'`“‘])(?P<body>[^"\'`”’]*?)(?P<end>["\'`”’])')
_CODE_FILE = re.compile(r'(?<![\w.])[\w./-]+\.(?:html?|js|jsx|ts|tsx|py|css)\b')
_SOFTWARE = re.compile(r'\b(?:html|javascript|js|frontend|backend|website|webpage|web\s+app|codebase|source\s+code|application|app|ui)\b')
_NONCODE_OBJECT = re.compile(r'\b(?:application form|code of conduct|dress code|postal code|source data|html\s+(?:lesson|curriculum|tutorial|worksheet)|ui\s+design\s+for\s+(?:a\s+)?(?:printed|poster|pitch|slides?|presentation))\b')
_DOC = re.compile(r'\b(?:document|draft|letter|policy|handbook|article|note)\b')
_RESEARCH = re.compile(r'\b(?:research|investigate|compare|sources|citations|documentation|source links)\b')
_DATA = re.compile(r'\b(?:json|csv|dataset|data|spreadsheet|xlsx|excel|report)\b')
_CREATIVE = re.compile(r'\b(?:image|video|film|animation|poster|pitch deck|storyboard|audio|creative|design|asset)\b')

@dataclass(frozen=True)
class Event:
    verb: str
    object: str
    clause: str
    role: str = 'work'


def normalize(value):
    """Fold accents and spaces but retain sentence/newline boundaries."""
    value = unicodedata.normalize('NFKD', str(value)).lower()
    value = ''.join(ch for ch in value if not unicodedata.combining(ch))
    return '\n'.join(' '.join(part.split()) for part in value.splitlines())


def _quoted_projection(clause):
    """Only a formatted direct object/format survives; quotations are examples."""
    def replace(match):
        body = match.group('body')
        before = clause[:match.start()]
        if re.search(r'\b(?:quoting|quote|example|sample|instruction|containing)\b', before):
            return ' '
        if re.search(r'\b'+_ACTION+r'\s+(?:(?:the|this|existing|current)\s+)?$', before) and _CODE_FILE.fullmatch(body):
            return body
        if re.search(r'\bas\s*$', before) and re.fullmatch(r'csv|json|html|xlsx|pdf|txt', body):
            return body
        return ' '
    return _QUOTE.sub(replace, clause)


def _parts(raw):
    # File extensions remain intact; punctuation, semicolon and newline mark
    # independent clauses even when a preceding negative clause was present.
    for sentence in re.split(r'(?<!\w)\.(?=\s|$)|\.(?=\s|$)|[;!?\n]+', normalize(raw)):
        sentence = _quoted_projection(sentence).strip(' ,.:')
        if not sentence:
            continue
        # Quoted/sample instructions have their own provenance, not work events.
        marker = re.search(r'\b(?:quoting|quote|example|sample instruction|containing the example)\b', sentence)
        if marker:
            sentence = sentence[:marker.start()].strip(' ,.:')
        if not sentence:
            continue
        neg = re.search(r'\b(?:do not|don\'t|never)\s+', sentence)
        if neg:
            prefix = sentence[:neg.start()].strip(' ,')
            if prefix:
                yield prefix
            tail = sentence[neg.end():]
            # An explicit contrasting clause is independent of the negation.
            contrast = re.search(r'\bbut\s+(?='+_ACTION+r'\b)', tail)
            if contrast:
                yield tail[contrast.end():].strip(' ,')
            else:
                first = re.match(r'\s*(\w+)\b', tail)
                # Coordinated prohibition over an edit is ambiguous; a separate
                # constraint about another action can precede one positive edit.
                independent = first and first.group(1) in ('upload', 'delete', 'remove', 'change')
                boundary = re.search(r'(?:,\s*|\band\s+(?:then\s+)?)(?='+_ACTION+r'\b)', tail)
                if independent and boundary and not re.search(r'\bor\s+'+_ACTION+r'\b', tail[boundary.end():]):
                    yield tail[boundary.end():].strip(' ,')
            continue
        yield sentence


def events(raw):
    """Extract independent affirmative imperatives; never emit quoted events."""
    found = []
    for sentence in _parts(raw):
        for part in re.split(r'\band\s+(?:then\s+)?(?='+_ACTION+r'\b)', sentence):
            part = re.sub(r'^\s*(?:please\s+|only\s+|then\s+|but\s+)*', '', part).strip()
            match = re.match(r'('+_ACTION+r')\b\s*(.*)', part)
            if not match:
                continue
            verb, obj = match.groups()
            # Research/explanation of a hypothetical edit is not an edit event.
            if verb in ('write', 'draft', 'research', 'investigate', 'compare', 'summarize', 'summarise'):
                obj = re.split(r'\b(?:explaining|how to|ways? to|about how to|quoting|sample instruction)\b', obj)[0].strip()
            if verb in ('read', 'verify', 'test', 'check'):
                continue
            found.append(Event(verb, obj, part, 'output' if verb in ('export', 'deliver', 'render', 'save') else 'work'))
    return tuple(found)


def _kind(event):
    obj = event.object
    verb = event.verb
    if verb in ('research', 'investigate', 'compare') or (verb in ('write', 'draft', 'create') and re.search(r'\bresearch\b', obj) and _DOC.search(obj)):
        return 'research'
    if _NONCODE_OBJECT.search(obj):
        if re.search(r'\b(?:lesson|curriculum|tutorial|worksheet)\b', obj):
            return 'education'
        if re.search(r'\b(?:design|poster|pitch|slides|presentation)\b', obj):
            return 'creative'
        if re.search(r'\b(?:postal code|source data)\b', obj):
            return 'data'
        return 'documents'
    if verb == 'teach' or re.search(r'\b(?:teach|students|lesson|curriculum)\b', obj):
        return 'education'
    if verb in ('fix', 'debug', 'repair') and _CREATIVE.search(obj) and not (_CODE_FILE.search(obj) or _SOFTWARE.search(obj)):
        return 'creative'
    if verb in ('improve', 'refine', 'rebuild', 'modify', 'update', 'fix', 'debug', 'repair', 'integrate', 'connect', 'implement', 'build', 'create', 'develop'):
        if verb in ('integrate', 'connect', 'implement') and re.search(r'\bapi\b', obj):
            return 'software'
        if _CODE_FILE.search(obj) or _SOFTWARE.search(obj) or re.search(r'\b(?:game\s+code|camera\s+code)\b', obj):
            return 'software'
        if re.search(r'\bgame\b', obj):
            return 'software'
    if _DOC.search(obj):
        return 'documents'
    if _DATA.search(obj):
        return 'data'
    if _CREATIVE.search(obj):
        return 'creative'
    if re.search(r'\b(?:teach|lesson|curriculum)\b', obj):
        return 'education'
    return 'general'


def _artifact(evs, primary):
    # The delivered output format outranks a working target, and quoted
    # format labels survive only as the object of an explicit output event.
    for ev in evs:
        if ev.role == 'output':
            hit = re.search(r'\b(?:csv|json|html|xlsx|excel|spreadsheet|pdf|document|report|audio|text|txt)\b', ev.object)
            if hit:
                return {'xlsx':'spreadsheet','excel':'spreadsheet','pdf':'document','audio':'other','txt':'text'}.get(hit.group(),hit.group())
    if primary == 'software':
        for ev in evs:
            if _kind(ev) == 'software' and re.search(r'\bhtml\b|\.html\b|\b(?:website|webpage)\b', ev.object):
                return 'html'
        return 'app'
    for ev in evs:
        if _kind(ev) in ('research', 'documents') and _DOC.search(ev.object):
            return 'document'
        hit = re.search(r'\b(?:json|csv|html|spreadsheet|xlsx|excel|document|report|audio)\b', ev.object)
        if hit:
            return {'xlsx':'spreadsheet','excel':'spreadsheet','audio':'other'}.get(hit.group(),hit.group())
    return 'none'


def classify(raw):
    """Return only fixed labels; an unrecognized or ambiguous event abstains."""
    evs = events(raw)
    kinds = [_kind(ev) for ev in evs if ev.role == 'work']
    primary = next((k for k in kinds if k == 'software'), kinds[0] if kinds else 'general')
    if primary == 'software':
        task = 'build_app'
        for ev in evs:
            if _kind(ev) != 'software':
                continue
            if ev.verb in ('fix', 'debug', 'repair'):
                task = 'fix_app'; break
            if ev.verb in ('integrate', 'connect', 'implement') and re.search(r'\bapi\b', ev.object):
                task = 'integrate_api'; break
            if re.search(r'\bgame\b', ev.object):
                task = 'design_game'
        domain = 'app-development'
    elif primary == 'research':
        domain, task = 'research', 'research'
    elif primary == 'education':
        domain, task = 'education', 'teach'
    elif primary == 'documents':
        domain, task = 'documents', 'create_document'
    elif primary == 'creative':
        domain, task = 'creative', 'creative'
    elif primary == 'data':
        domain = 'data-processing'
        task = 'create_json' if any(ev.verb in ('create','make','generate') and re.search(r'\bjson\b',ev.object) for ev in evs) else 'transform_data'
    else:
        domain, task = 'general', 'general'
    return domain, task, _artifact(evs,primary)
