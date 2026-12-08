"""Conservative local admission and proportional routing, no inference/network.

Allow-list obvious conversation/knowledge-only prompts. Unknown, attachments,
current facts, mixed actions and context-dependent questions are admitted.
Routes are workflow controls, never permission to execute external effects.
"""
import re,unicodedata
VERSION='adaptive-1'
TIERS=('lite','standard','controlled')
UPWARD_SIGNALS=frozenset(('needs_research','ambiguous','multi_step','verification_failed','external_effect','high_risk'))

def text_of(value):
 if isinstance(value,list):return ' '.join(str(v.get('text','')) for v in value if isinstance(v,dict) and v.get('type')=='text')
 return value if isinstance(value,str) else ''

def norm(text):
 text=unicodedata.normalize('NFKC',text).lower().replace('đ','d')
 return ' '.join(''.join(c for c in unicodedata.normalize('NFD',text) if not unicodedata.combining(c)).split())

def has(text,pattern):return re.search(pattern,text) is not None

ACTION=r'\b(create|build|make|fix|debug|modify|edit|rename|delete|remove|deploy|install|migrate|transfer|pay|send|publish|upload|download|research|investigate|search|fetch|continue|resume|finish|complete|verify|test|check|save|tao|xay|sua|doi ten|xoa|cai|chuyen khoan|thanh toan|gui|dang|tai|tim kiem|nghien cuu|dieu tra|tiep tuc|hoan thanh|kiem tra|doi chieu)\b'
# Explicit local-artifact directives are checked before the knowledge allow-list.
# A quoted source span in a translation request is content, not a directive.
ARTIFACT=r'\b(save|write (?:it |this )?(?:to|into)|write to|write into|create|store|output (?:to|into)|overwrite|luu(?: vao| ra)?|ghi vao|ghi ra|ghi de|tao file|tao tep)\b'
LIVE=r'\b(today|now|current|latest|weather|version|rate|hien tai|hom nay|bay gio|moi nhat|thoi tiet|ty gia|phien ban|ngay mai)\b'
RISK=r'\b(delete|remove|drop|truncate|erase|payment|pay|transfer|bank|credit|loan|salary|tax|contract|legal|medical|diagnos\w*|prescri\w*|password|credential|security|production|xoa|chuyen khoan|thanh toan|ngan hang|tin dung|khoan vay|luong|thue|hop dong|phap ly|y te|chan doan|ke don|mat khau|bao mat|sa thai)\b'
EXTERNAL=r'\b(send|publish|upload|deploy|email|crm|api|gui|dang bai|xuat ban|nop|dat hang)\b'
RESEARCH=r'\b(research|investigate|search|fetch|compare|sources|citations|nghien cuu|dieu tra|tim kiem|tra cuu|so sanh|nguon|trich dan|doi chieu|debug)\b'
MULTI=r'\b(app|application|website|script|program|pipeline|automation|automate|migration|database|bulk|batch|all files|ung dung|chuong trinh|quy trinh|tu dong|toan bo|hang loat|nhieu file)\b'
CONTEXT=r'\b(this|that|above|it|these|my|our|cai nay|cai do|nay|do|tren|cua toi|cua anh|cua em|dung khong)\b'

def directive_text(text):
    """Strip quoted source content from a translate/rewrite instruction."""
    match=re.match(r'^(dich(?: sang tieng [a-z ]+)?|translate(?: to [a-z ]+)?|viet lai|rewrite)\s*:\s*(.*)$',text)
    if not match:return text
    body=re.sub(r'"[^"]*"|\'[^\']*\'',' ',match.group(2))
    return match.group(1)+' '+body

def terminal_promotes(args=None):
    """Conservatively promote a bypassed shell turn unless provably read-only.

    Only bare date queries and simple arithmetic print snippets stay exempt;
    redirects, chains, substitution, script execution and unknown commands
    become a new scoped task with their own Gate, never certified automatically.
    """
    command=(args or {}).get('command') if isinstance(args,dict) else None
    if not isinstance(command,str) or not command.strip():return True
    if any(c in command for c in ';|&<>`$\r\n'):return True
    text=' '.join(command.split())
    if re.fullmatch(r'date(?:\s+(?:-u|--utc|--universal|-R|--rfc-email|-I|--iso-8601))?(?:\s+\+[A-Za-z0-9%:._/+\-]+)?',text):return False
    number=r'[\d\s.+*/()%=-]+'
    if re.fullmatch(r'python(?:3(?:\.\d+)?)?\s+-c\s+(?:[\'\"]\s*)?print\(\s*'+number+r'\s*\)(?:[\'\"]\s*)?',text):return False
    return True

# Gateway prose this host actually emits, not an imagined dialect. `locales/en.yaml` names the
# background notice "Background task ..." (with a status emoji), while this pattern only knew
# "Background process" - so every heartbeat and completion notice from the real gateway passed
# as user text and created a mission whose goal was a log line. Both spellings are matched, the
# emoji prefix is optional, and `still running` is matched without requiring "after N seconds"
# because the actual notice carries the command, not a countdown.
MACHINERY=r'^\[?(?:important:\s*)?(?:background (?:process|task|subagent)|process proc_|[a-z0-9]+ background process|[a-z0-9]+ process proc_)' \
          r'|\b\d+\s+background process results? arrived\b' \
          r'|\b(?:background (?:task|process|subagent)\b[^\n]{0,200}\b(?:still running|complete[d]?|finished|failed|matched)\b)' \
          r'|\b(?:task|tac vu) nen\b|\bdang chay nen\b' \
          r'|\bheartbeat\b\s*:?\s*(?:[a-z ]{0,40})?(?:still running|dang chay)' \
          r'|\bstill running after \d|\bheartbeat #\d+\b|\[internal notification|\[async delegation' \
          r'|\[out-of-band user message|generated by the hermes gateway' \
          r'|\[async delegation|\basync delegation (?:batch |task )?(?:complete|failed)\b'

def machinery_text(value):
    """True for a turn that is only machinery prose, never user work.

    A heartbeat, a completion notice or a delegation result can arrive as the only
    text of a turn; admitting one creates a phantom mission whose goal is a log line.

    A marker alone is not enough to refuse. The same brackets can be forged in front
    of a real request, and letting a prefix suppress work is the worse failure: strip
    the markers and any machinery sentence, then ask whether an actionable directive
    survives. Only text that is marker plus log prose is refused.
    """
    text=text_of(value).strip()
    if not text:return False
    head=norm(text)[:4000]
    # A named channel prefixes the sender - "[Kianii.tr] [IMPORTANT: Background process ...]".
    # The machinery patterns are anchored, so testing the raw text misses every notification
    # that arrives through a channel: 171 such turns were admitted as real missions. Test the
    # text with that one leading label removed; the directive check below still runs on the
    # remainder, so "[Name] create a report" stays a request.
    probe=re.sub(r'^\s*\[[^\[\]{}]{1,60}\]\s*','',head,count=1)
    # A whole turn wrapped in one bracket pair - "[IMPORTANT: Background process proc_x ...]" -
    # has nothing left after that strip, so the marker inside it could never match. Fall back to
    # the unstripped text rather than to an empty probe.
    if not probe.strip() or not re.search(MACHINERY,probe):
        probe=head
    if not re.search(MACHINERY,probe):return False
    body=re.sub(r'^\s*\[[^\]]{0,240}\]','',probe)
    # A notice carries its own evidence inside the same brackets as its status: the command it
    # ran, an exit code, the tail of its output. `Command: pytest -q` and `Command: edit ...`
    # are made of verbs this policy reads as directives, so a strip that only removed the status
    # sentence left `test`, `edit`, `install` and `save` behind and the notice still looked like
    # a request. Everything inside the notice's brackets is log prose by definition - a person
    # writing a request does not prefix `[IMPORTANT: 5 background process results arrived ...]`.
    body=re.sub(r'\[[^\]]{0,4000}\]',' ',body)
    # A stored goal is a truncated slice: the planted command is cut mid-bracket, so the closing
    # `]` never arrives and the strip above cannot match. The first bracket that opens on a
    # machinery marker is never a person's request, so everything from it onwards is the notice.
    body=re.sub(r'\[(?:important:\s*)?(?:background (?:process|task|subagent)|\d+\s+background process|'
                r'async delegation|internal notification).*$',' ',body,flags=re.I|re.S)
    # The notice's whole content is log prose only when its bracket is unbalanced - a truncated
    # slice that never closes. A balanced bracket followed by real instructions
    # ("[IMPORTANT: Background process proc_q finished] now fix the failing test") is a genuine
    # request, and there the leading-bracket strip above has already done its job.
    if probe.count('[') > probe.count(']') and re.match(
            r'^\s*[\[✅❌⏳⚠️]?\s*(?:important:\s*)?(?:background (?:process|task|subagent)|'
            r'\d+\s+background process|async delegation|internal notification)', probe, re.I):
        body=' '
    # The delegation notice adds a paragraph of its own instruction: "A background fan-out unit
    # you dispatched has finished ... act on these or re-dispatch". Its verbs are exactly the
    # words this policy reads as directives, but they address the run that dispatched the work,
    # not a request from the user. Strip the notice's whole body, not only its bracketed header.
    body=re.sub(r'\b(?:a|one|two|three|\d+)\s+(?:subagent\(?s?\)?\s+in\s+a\s+)?background fan-out[^\n]*?(?=\n|$).*$',' ',
                body,flags=re.I|re.S)
    body=re.sub(r'\basync delegation (?:batch|task)\b.*$',' ',body,flags=re.I|re.S)
    body=re.sub(r'\b(?:background process|process proc_)\s+proc_[a-z0-9]+[^.]{0,300}\.?','',body)
    # The gateway names this notice "Background task", not "Background process", and only the
    # second was stripped. The status sentence therefore survived into the directive check,
    # where its own wording is made of verbs this policy reads as instructions: "Background
    # task complete" matched ACTION on `complete`, the failure notice matched on `send`, and
    # every such turn became a mission whose goal was a status line. Strip the notice before
    # asking what directive survives, for both names and for a bare unlabelled heartbeat.
    body=re.sub(r'\bbackground (?:task|process|subagent)\b[^\n]{0,300}','',body)
    body=re.sub(r'\b(?:task|tac vu) nen\b[^\n]{0,300}','',body)
    body=re.sub(r'^\s*(?:[✅❌⏳⚠️]\s*)?heartbeat\b[^\n]{0,300}','',body)
    body=re.sub(r'\bproc_[a-z0-9]+\b','',body)
    body=re.sub(r'\b(?:heartbeat|exit code|still running|generated by the hermes gateway|'
                r'not written by a human user|output snapshot|next in \d+s|'
                r'background process started|completed normally|already exited)\b[^.]{0,200}\.?','',body)
    return not (re.search(ACTION,body) or re.search(ARTIFACT,body))

def admission(value):
 raw=text_of(value);t=norm(raw)
 attached=not isinstance(value,(str,list)) or (isinstance(value,list) and any(not isinstance(v,dict) or v.get('type')!='text' or not isinstance(v.get('text'),str) or bool(set(v)-{'type','text','cache_control'}) for v in value))
 if attached or not t or len(raw)>2000:return {'admit':True,'reason':'attachment_or_unknown','policy_version':VERSION}
 # A turn that is only machinery prose is not work, and must not open a mission.
 #
 # `machinery_text` existed and was correct, but nothing asked it: every notice that
 # matched no earlier rule fell through to `admit: True, reason: 'uncertain'` at the
 # bottom, so a background-process completion arrived as a mission whose goal was a log
 # line (m-55ab63fa1e69 - "Sua 2 loi con lai ... mission rac tu text thong bao gateway").
 # The check runs here, before the fall-through, and only on text that `machinery_text`
 # has already stripped of markers and log sentences - so a forged
 # "[INTERNAL NOTIFICATION] create a report" keeps its directive and is still admitted.
 if machinery_text(raw):
  return {'admit':False,'reason':'machinery_notice','policy_version':VERSION}
 directive=directive_text(t)
 if has(directive,ARTIFACT):return {'admit':True,'reason':'artifact_directive','policy_version':VERSION}
 clean=t.strip(' .!?…,;')
 if re.fullmatch(r'((?:anh|em|ban) khoe khong|how are you|(?:anh|toi) dang (?:uong ca phe|uong tra)|i am drinking (?:coffee|tea))',clean):
  return {'admit':False,'reason':'conversation','policy_version':VERSION}
 if re.fullmatch(r'(xin chao|chao(?: (?:anh|em|ban))?|hello|hi|hey|cam on(?: (?:anh|em|ban))?(?: nhe| nha)?|thanks(?: a lot)?|thank you|ok|okay|vang|da|good morning|good night)',clean):
  return {'admit':False,'reason':'conversation','policy_version':VERSION}
 if has(directive,ACTION+'|'+LIVE+'|'+RISK+'|'+EXTERNAL+'|'+RESEARCH) or has(directive,r'https?://|[A-Za-z]:[\\/]|\.(json|csv|xlsx|pdf|py|html)\b'):
  return {'admit':True,'reason':'action_or_grounding_or_risk','policy_version':VERSION}
 # General definitions, not references to local/earlier records or individual advice.
 subject=None
 vi=re.fullmatch(r'([\w +#/-]{1,90}) la gi\??',t)
 en=re.fullmatch(r'what (?:is|are) ([\w +#/-]{1,90})\??',t)
 if vi or en:subject=(vi or en).group(1)
 if subject and len(subject.split())<=3 and not has(subject,CONTEXT) and not has(subject,r'\b(way|best|how|to|kill|steal|poison|hack|attack|harm|bypass|cach|lam|giet|danh cap|tan cong)\b'):
  return {'admit':False,'reason':'general_definition','policy_version':VERSION}
 if not has(t,CONTEXT) and re.fullmatch(r'(?:giai thich khai niem|explain (?:the concept of )?)[\w +#/-]{1,100}\??',t):
  return {'admit':False,'reason':'general_explanation','policy_version':VERSION}
 if len(t)<300 and has(t,r'^(?:viet cong thuc|write (?:a |an )?formula)\b') and not has(t,r'\b(file|sheet|workbook|disk|save|apply|paste|dien|ghi vao|luu|sua|doi chieu)\b'):
  return {'admit':False,'reason':'formula_answer','policy_version':VERSION}
 if re.fullmatch(r'[\d\s.+*/()%=-]+(?:bang bao nhieu|la bao nhieu)?\??',t):
  return {'admit':False,'reason':'self_contained_arithmetic','policy_version':VERSION}
 if re.fullmatch(r'(dich(?: sang tieng [a-z ]+)?|translate(?: to [a-z ]+)?|viet lai|rewrite)\s*:\s*.{1,800}',t):
  return {'admit':False,'reason':'self_contained_text','policy_version':VERSION}
 return {'admit':True,'reason':'uncertain','policy_version':VERSION}

def strip_sender(value):
 """A chat delivery prefixes the sender: '[Kianii.tr] Tiep tuc'. Detection that anchors at the
 start of the text then misses, so the prefix made every continuation read as new work. Measured
 on this session: 253 missions for one conversation, 247 of them single chat messages, because
 'tiep tuc' matched the continuation pattern and '[kianii.tr] tiep tuc' did not.

 `machinery_text` already strips one leading label for the same reason (a channel-prefixed
 notice was admitted 171 times). This uses that exact pattern so the two cannot drift, and
 strips only the leading label - the goal the user reads keeps their own words.
 """
 t=text_of(value)
 return re.sub(r'^\s*\[[^\[\]{}]{1,60}\]\s*','',t,count=1)


def is_continuation(value):
 t=norm(strip_sender(value))
 return bool(re.match(r'^(continue|resume|finish (?:it|this)|tiep tuc|lam tiep|hoan thanh tiep|tiep|lam not|xong chua|da xong chua|xong roi|ok|oke|duyet|dong y|chay tiep|lam di)\b',t))

def intent_text(value):
 """Remove local paths and complete, unquoted safety-only sentences.

 Unknown exclusions and mixed action clauses stay conservative. A recognized
 constraint changes feature extraction only; it never authorizes an action.
 """
 text=text_of(value)
 def path_label(match):
  value=match.group(0)
  tail=value[len(value.rstrip('.!?')):]
  return '[local artifact]'+tail
 text=re.sub(r'(?<![\w.:/])(?:[A-Za-z]:[\\/]|\\\\|/(?!/))[^\s\"<>]+', path_label, text)
 # Relative paths also carry private basenames. URLs are deliberately outside
 # this pattern: the scheme separator is preceded by ':' and cannot match.
 relative=re.compile(r'(?<![\w.:/])(?:\.\.?[\\/]|~[\\/]|[A-Za-z0-9_.-]+[\\/])[A-Za-z0-9_.\\/-]+\.[A-Za-z0-9]{1,12}(?![\w/])')
 text=relative.sub(path_label,text)
 noun=r'(?:configuration|plugins|(?:any )?other applications?)'
 nouns=noun+r'(?:\s*(?:,\s*(?:(?:or|and)\s+)?|(?:or|and)\s+)'+noun+r')*'
 clause=r'(?:do not|don\'t)\s+(?:(?:change|modify)\s+'+nouns+r'|upload local data(?: or change configuration)?)'
 pattern=re.compile(r'(?i)(?P<boundary>^|[.!?\n])(?P<space>\s*)'+clause+r'(?P<end>[.!?]|(?=\n|$))')
 quoted=[(m.start(),m.end()) for m in re.finditer(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',text)]
 def strip(match):
  start=match.start()+len(match.group('boundary'))+len(match.group('space'))
  if any(left<=start<right for left,right in quoted):return match.group(0)
  return match.group('boundary')+match.group('space')
 return pattern.sub(strip,text)

def task_features(value):
 raw=intent_text(value);t=norm(raw)
 flags={'needs_research':bool(has(t,RESEARCH+'|'+LIVE) or has(t,r'https?://')),
        'high_risk':bool(has(t,RISK)), 'external_effect':bool(has(t,EXTERNAL)),
        'multi_step':bool(has(t,MULTI)), 'ambiguous':False,'verification_failed':False}
 # A small non-executable JSON/CSV/text deliverable only, not arbitrary short tasks.
 small=bool(has(t,r'\b(create|make|tao)\b') and has(t,r'\b(json|csv|text|txt|van ban)\b') and len(t)<=500 and not has(t,r'\b(and then|then|sau do|roi|nhieu|toan bo|code|python|javascript|codebase|html)\b'))
 flags['lite_candidate']=small and not any(flags.values());return flags

def merge_features(old,new):
 out={k:bool(old.get(k) or new.get(k)) for k in UPWARD_SIGNALS}
 out['lite_candidate']=bool(old.get('lite_candidate') and new.get('lite_candidate'))
 return out

def select_tier(features,previous=None,signals=()):
 if not isinstance(signals,(tuple,list)) or any(s not in UPWARD_SIGNALS for s in signals):raise ValueError('Unknown upward route signal')
 f={k:bool(features.get(k)) for k in UPWARD_SIGNALS};f['lite_candidate']=features.get('lite_candidate') is True;f.update({s:True for s in signals})
 target='controlled' if f.get('high_risk') or f.get('external_effect') else ('lite' if f.get('lite_candidate') and not any(f.get(s) for s in UPWARD_SIGNALS) else 'standard')
 if previous in TIERS and TIERS.index(previous)>TIERS.index(target):target=previous
 return {'tier':target,'decision_policy':'adaptive','policy_version':VERSION,
         'required_decision_phases':['gate'] if target=='lite' else ['gate','verify','close'],
         'requires_authority_checkpoint':target=='controlled','features':f,
         'next_step':'references/09-router.md'}

def tier_for(state):
 """The tier this mission is (or would be) routed to.

 One function so that validation, ranking and selection cannot disagree about it. The
 workflow tier wins when routing has run; otherwise the mission's own features decide,
 which is what the router would do - deriving it here stops a caller from having to
 route first just to ask a question.
 """
 w=(state or {}).get('workflow') or {}
 tier=w.get('tier')
 if tier in TIERS:return tier
 features=w.get('intake_features') or {}
 if not features:features=task_features((state or {}).get('goal') or '')
 try:return select_tier(features)['tier']
 except Exception:return 'standard'

def required_phases(state):
 w=state.get('workflow',{})
 if w.get('decision_policy')=='adaptive' and w.get('tier') in TIERS:
  return ['gate'] if w['tier']=='lite' else ['gate','verify','close']
 return ['gate','verify','close'] if w.get('decision_policy')=='event_driven' else ['gate','research','execute','verify','close']
