"""Local, lossless action/target projection for fixed-label workflow evidence.

This parser is deliberately conservative: it recognizes explicit work events and
keeps the original goal out of the decision packet. It does not authorize work,
set risk flags or attempt unrestricted natural-language understanding.
"""
from dataclasses import dataclass
import re
import unicodedata

_ACTION = r'(?:improve|refine|rebuild|modify|update|fix|debug|repair|integrate|connect|implement|research|investigate|compare|write|draft|create|build|make|generate|transform|convert|clean|reconcile|export|deliver|teach|design|summari[sz]e|read|verify|test|check|render|publish|save|develop)'
_QUOTE_END = {'"': '"', "'": "'", '`': '`', '“': '”', '‘': '’'}
_FORMAT = r'(?:csv|json|html|xlsx|excel|workbook|spreadsheet|pdf|document|report|audio|text|txt)'
_FORMAT_MAP = {'xlsx': 'spreadsheet', 'excel': 'spreadsheet', 'workbook': 'spreadsheet',
               'pdf': 'document', 'audio': 'other', 'txt': 'text'}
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
    """Scan balanced quotes without mistaking contractions for quoted spans."""
    out = []
    i = 0
    while i < len(clause):
        ch = clause[i]
        if ch not in _QUOTE_END or (ch == "'" and i and i+1 < len(clause)
                                   and clause[i-1].isalnum() and clause[i+1].isalnum()):
            out.append(ch)
            i += 1
            continue
        end = clause.find(_QUOTE_END[ch], i+1)
        if end < 0:
            out.append(ch)
            i += 1
            continue
        body = clause[i+1:end].strip()
        before = ''.join(out)
        local = re.split(r'\.(?=\s|$)|[;!?\n]|\b(?:but|and then|then)\b', before)[-1]
        example = re.search(r'\b(?:quoting|quote|example|sample|instruction|containing|phrase)\b', local)
        direct = re.search(r'\b'+_ACTION+r'\s+(?:(?:the|this|existing|current)\s+)?$', local)
        output = re.search(r'\b(?:as|to|into|in)\s*$', local)
        if not example and ((direct and _CODE_FILE.fullmatch(body)) or
                            (output and re.fullmatch(_FORMAT, body))):
            out.append(body)
        else:
            out.append(' ')
        i = end + 1
    return ''.join(out)


def _parts(raw):
    # Resolve quotation/example scope before splitting punctuation.
    projected = _quoted_projection(normalize(raw))
    projected = _CODE_FILE.sub(lambda m: m.group().replace('.', '\uFFF0'), projected)
    # A colon introduces quoted/sample instruction data, not a new command.
    # Its scope ends at a sentence boundary, not at a semicolon within it.
    projected = re.sub(r'\b(?:containing\s+the\s+example|with\s+this\s+sample\s+instruction)\s*:[^.!?\n]*(?:\.(?=\s|$)|$)', '. ', projected)
    projected = re.sub(
        r'\b(?:quoting|quote|sample instruction|containing the example|with this example)\b[^.!?;]*(?:\.(?=\s|$)|;|$)',
        '. ', projected)
    pending_example = False
    for sentence in re.split(r'\.(?=\s|$)|[;!?\n]+', projected):
        sentence = sentence.replace('\uFFF0', '.').strip(' ,.:')
        if not sentence:
            continue
        if pending_example:
            pending_example = False
            continue
        if re.search(r'\b(?:this example|sample instruction)\s*:\s*$', sentence):
            pending_example = True
            sentence = re.sub(r'\b(?:with this example|sample instruction)\s*:\s*$', '', sentence).strip(' ,.:')
        if not sentence:
            continue
        neg = re.search(r'\b(?:do not|don\'t|never)\s+', sentence)
        if neg:
            prefix = sentence[:neg.start()].strip(' ,')
            if prefix:
                yield prefix
            tail = sentence[neg.end():]
            contrast = re.search(r'\bbut\s+(?:please\s+)?(?='+_ACTION+r'\b)', tail)
            if contrast:
                yield tail[contrast.end():].strip(' ,')
                continue
            first = re.match(r'\s*(\w+)', tail)
            independent = first and first.group(1) == 'upload' and re.match(r'upload\s+anything\b', tail)
            boundary = re.search(r'(?:,\s*|\band\s+then\s+|\band\s+)(?='+_ACTION+r'\b)', tail)
            if independent and boundary and not re.search(r'\bor\s+'+_ACTION+r'\b', tail[boundary.end():]):
                yield tail[boundary.end():].strip(' ,')
            continue
        yield sentence


def events(raw):
    """Extract independent affirmative imperatives; never emit quoted events."""
    found = []
    for sentence in _parts(raw):
        # A context preamble ("Using public documentation, compare...") is
        # not the command; the following explicit verb is.
        sentence = re.sub(r'^using\b[^,]*,\s*(?='+_ACTION+r'\b)', '', sentence)
        for part in re.split(r'(?:,\s*then\s+|\band\s+then\s+|\band\s+|,\s*|\bthen\s+)(?='+_ACTION+r'\b)', sentence):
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
    target = re.split(r'\b(?:about|for|from|with|that|which|who|and)\b', obj, maxsplit=1)[0].strip(' ,.:')
    full = obj.lower()
    if verb in ('research', 'investigate', 'compare') or re.search(r'\b(?:research\s+(?:note|report)|research note|research report)\b', full):
        return 'research'
    if re.search(r'\b(?:lesson|curriculum|tutorial|worksheet|quiz|students?|syllabus|course|vocabulary)\b', target) or verb == 'teach':
        return 'education'
    # A source-file target outranks incidental domain vocabulary such as an
    # image loader or email validator. Non-code artifacts keep their own kind.
    if _CODE_FILE.search(obj) and verb in ('improve', 'refine', 'rebuild', 'modify', 'update', 'fix', 'debug', 'repair', 'integrate', 'connect', 'implement', 'build', 'create', 'develop'):
        return 'software'
    if re.search(r'\b(?:application form|grant application|brochure|letter|handbook|policy|article|document)\b', target):
        return 'documents'
    if re.search(r'\b(?:poem|storyboard|story|poster|image|illustration|map|audio|video|film|animation|art|knitting|scarf|asset|pitch deck)\b', target):
        return 'creative'
    if re.search(r'\b(?:campaign|newsletter|advert|advertising|brand|audience|promotion|marketing|email)\b', target):
        return 'marketing'
    if re.search(r'\b(?:runbook|incident|sop|workflow|operations?|process|inventory|automation|pipeline)\b', target):
        return 'operations'
    if verb == 'reconcile' or re.search(r'\b(?:ledger|payroll|receivables?|payables?|invoice|tax|bank|accounting|bookkeep|financial|reconciliation)\b', target):
        return 'accounting'
    if re.search(r'\b(?:application form|grant application)\b', target):
        return 'documents'
    if re.search(r'\b(?:html\s+(?:lesson|curriculum|tutorial|worksheet)|ui\s+design\s+for\s+(?:a\s+)?(?:printed|poster|pitch|slides?|presentation))\b', full):
        return 'education' if 'html ' in full else 'creative'
    if verb in ('fix', 'debug', 'repair') and re.search(r'\b(?:audio|film|video|image|poster)\b', target) and not _CODE_FILE.search(target):
        return 'creative'
    if verb in ('improve', 'refine', 'rebuild', 'modify', 'update', 'fix', 'debug', 'repair', 'integrate', 'connect', 'implement', 'build', 'create', 'develop'):
        if _CODE_FILE.search(target) or re.search(r'\b(?:html|javascript|js|typescript|python\s+script|frontend|backend|website|webpage|web app|codebase|source code|application|app|ui|api|game code|game)\b', target):
            return 'software'
    if re.search(r'\b(?:application form|grant application|letter|brochure|document|handbook|policy|article|note|memo|presentation)\b', target):
        return 'documents'
    if re.search(r'\b(?:postal code|source data|dataset|json|csv|spreadsheet|xlsx|excel|records)\b', target):
        return 'data'
    if re.search(r'\b(?:data|report)\b', target):
        return 'data'
    return 'general'


def _artifact(evs, primary):
    # Destination format outranks source/input nouns.
    output = None
    for ev in evs:
        if ev.role == 'output' or ev.verb in ('convert', 'transform'):
            obj = ev.object
            # Explanatory/example qualifiers are not delivery destinations.
            obj = re.split(r'\b(?:with|containing|including)\s+(?:the\s+|an?\s+)?(?:examples?|samples?|quotes?)\b', obj)[0]
            hits = list(re.finditer(r'\b(?:to|into|as|in)\s+(?:a\s+|an\s+|the\s+)?(?:`?)(csv|json|html|xlsx|excel|workbook|spreadsheet|pdf|document|report|audio|text|txt)(?:`)?\b', obj))
            if hits:
                name = hits[-1].group(1)
                output = _FORMAT_MAP.get(name, name)
            elif ev.role == 'output':
                # An explicit delivery with no preposition still names its
                # produced object; source formats following 'from' do not.
                direct = re.split(r'\bfrom\b', obj)[0]
                head = re.match(r'^\s*(?:(?:a|an|the)\s+)?(?:(?:excel|csv|json|html|xlsx|pdf)\s+)?(?:workbook|spreadsheet|document|report|audio|text|file)\b', direct)
                if head:
                    name = re.search(r'\b(?:excel|csv|json|html|xlsx|pdf|workbook|spreadsheet|document|report|audio|text)\b', head.group())
                    if name:
                        output = _FORMAT_MAP.get(name.group(), name.group())
    if output:
        return output
    if primary == 'software':
        software = [ev for ev in evs if _kind(ev) == 'software']
        if any(re.search(r'\bhtml\b|\.html\b|\b(?:website|webpage)\b', ev.object) for ev in software):
            return 'html'
        if any(re.search(r'\bpython\s+script\b|\.py\b', ev.object) for ev in software):
            return 'python-script'
        if any(ev.verb in ('integrate', 'connect', 'implement') and re.search(r'\bapi\b', ev.object) for ev in software) and not any(re.search(r'\b(?:app|application)\b', ev.object) for ev in software):
            return 'api'
        return 'app'
    for ev in evs:
        if _kind(ev) in ('research', 'documents') and re.search(r'\b(?:document|letter|brochure|policy|article|handbook|note|memo|report)\b', ev.object):
            return 'document'
        hit = re.search(r'\b(?:json|csv|html|spreadsheet|xlsx|excel|document|report|audio|text|txt)\b', ev.object)
        if hit:
            return _FORMAT_MAP.get(hit.group(), hit.group())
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
    elif primary == 'accounting':
        domain, task = 'accounting', 'reconcile'
    elif primary == 'marketing':
        domain, task = 'marketing', 'marketing'
    elif primary == 'operations':
        domain, task = 'operations', 'automate'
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
