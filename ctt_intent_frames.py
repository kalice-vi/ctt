"""Bounded, local action/target/input/output intent projection.

The parser deliberately keeps scope and relationships until the final projection.
It never sends raw goals across a boundary, never authorizes work, and returns
fixed labels (or a safe general abstention) when the local grammar is unsure.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

MAX_CHARS = 4096
MAX_TOKENS = 512
MAX_FRAMES = 16

_ACTIONS = (
    "summarize", "summarise", "investigate", "reconcile", "transform",
    "generate", "implement", "integrate", "compare", "research", "convert",
    "improve", "refine", "rebuild", "modify", "update", "fix", "debug",
    "repair", "connect", "write", "draft", "create", "build", "make",
    "clean", "export", "deliver", "teach", "design", "save", "render",
    "publish", "develop", "read", "verify", "test", "check", "upload",
    "delete", "remove", "edit", "change",
)
_ACTION_RE = re.compile(r"\b(?:" + "|".join(sorted(_ACTIONS, key=len, reverse=True)) + r")\b", re.I)
# Actions that directly affect external state are never inferred as permitted
# merely because another external action is inside a shared prohibition.
_EXTERNAL_ACTIONS = frozenset({"upload", "publish", "delete", "remove", "change", "modify", "edit"})
_CODE_SUFFIXES = ("html", "htm", "js", "jsx", "ts", "tsx", "py", "css")
_FORMATS = ("csv", "json", "html", "xlsx", "excel", "workbook", "spreadsheet", "pdf", "document", "report", "audio", "text", "txt")
_FORMAT_MAP = {"xlsx": "spreadsheet", "excel": "spreadsheet", "workbook": "spreadsheet", "pdf": "document", "audio": "other", "txt": "text"}
_FORMAT_RE = r"(?:" + "|".join(_FORMATS) + r")"
# Common concrete output types without an artifact label in this catalogue.
# This is a capability boundary, not a task-subject vocabulary.
_UNSUPPORTED_FORMATS = ("epub", "docx", "xml", "parquet", "yaml", "yml", "toml", "avif", "odt", "pptx", "ppt", "png", "jpeg", "jpg", "svg", "mp4", "wav", "ods", "webm", "xls", "markdown", "heic", "tiff", "flac", "mov", "bmp", "zip", "webp")
_UNSUPPORTED_RE = r"(?:" + "|".join(_UNSUPPORTED_FORMATS) + r")"
_PATH_RE = re.compile(r"(?<![\w.])(?:[A-Za-z]:[\\/]|/)[^\s\"'`<>]+|(?<![\w.])[\w./-]+\.(?:html?|js|jsx|ts|tsx|py|css|json|csv|xlsx|pdf|txt)\b", re.I)
_QUOTE_PAIRS = {"'": "'", '"': '"', "`": "`", "“": "”", "‘": "’"}


@dataclass(frozen=True)
class Target:
    """Local target relation; ``head`` and paths never leave this module."""

    head: str
    kind: str = "generic"
    file_type: str | None = None
    path_role: str = "unknown"


@dataclass(frozen=True)
class ActionFrame:
    """A bounded action and its locally owned arguments."""

    action: str
    polarity: str = "affirmative"
    mode: str = "directive"
    target: Target = Target("")
    input_format: str | None = None
    output_format: str | None = None
    output_role: str | None = None
    coordination: str = "independent"
    parent_scope: str | None = None


@dataclass(frozen=True)
class ParseResult:
    status: str
    frames: tuple[ActionFrame, ...] = ()
    reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Event:
    """Compatibility view retained for callers that used the old extractor."""

    verb: str
    object: str
    clause: str
    role: str = "work"


def normalize(value):
    """Normalize accents and whitespace without deleting scope boundaries."""
    value = unicodedata.normalize("NFKD", str(value)).lower()
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return "\n".join(" ".join(part.split()) for part in value.splitlines())


def _quote_spans(text):
    spans = []
    i = 0
    depth = 0
    max_depth = 0
    while i < len(text):
        ch = text[i]
        if ch == "'" and i and i + 1 < len(text) and text[i - 1].isalnum() and text[i + 1].isalnum():
            i += 1
            continue
        close = _QUOTE_PAIRS.get(ch)
        if close is None:
            i += 1
            continue
        end = text.find(close, i + 1)
        if end < 0:
            return None, max_depth
        depth += 1
        max_depth = max(max_depth, depth)
        spans.append((i, end + 1, text[i + 1:end]))
        depth -= 1
        i = end + 1
    return spans, max_depth


def _mask(text, spans):
    chars = list(text)
    for start, end, _ in spans:
        for i in range(start, end):
            chars[i] = " "
    return "".join(chars)


def _example_start(masked):
    match = re.search(r"\b(?:this\s+)?(?:example|sample(?:\s+instruction)?|hypothetical\s+exercise)\s*:\s*", masked, re.I)
    return match.end() if match else None


def _split_segments(text, spans, example_start):
    """Split only top-level boundaries; example payload stays one scope."""
    masked = _mask(text, spans)
    cuts = []
    action_names = "|".join(sorted(_ACTIONS, key=len, reverse=True))
    for match in re.finditer(r"\.(?=\s|$)|[;!?\n]+|\b(?:and\s+then|then)\b|,\s*(?=(?:and\s+)?(?:" + action_names + r")\b)", masked, re.I):
        if example_start is not None and match.end() >= example_start:
            continue
        cuts.append((match.start(), match.end(), "coordination" if match.group(0).strip().lower() in {"then", "and then"} else "boundary"))
    out = []
    start = 0
    for cut_start, cut_end, relation in cuts:
        if cut_start > start:
            segment = text[start:cut_start].strip()
            if segment:
                out.append((segment, relation))
        start = cut_end
    tail = text[start:].strip()
    if tail:
        out.append((tail, "independent"))
    return out


def _format_name(value):
    return _FORMAT_MAP.get(value.lower(), value.lower())


def _clean_head(value):
    value = re.sub(r"[\"'`“”‘’]", "", value)
    value = re.sub(r"^\s*(?:a|an|the|this|that|existing|current|live|offline|source)\s+", "", value, flags=re.I)
    return value.strip(" ,.:;\n").lower()


def _target_kind(head, action):
    h = head.lower()
    if action in {"write", "draft"} and re.match(r"summary\b", h) and not re.search(r"\bto\b", h):
        return "documents"
    # An explicit document head outranks incidental subject-matter nouns.
    if re.match(r"(?:(?:legal|technical|project)\s+)?(?:contract|agreement|memorandum|specification|brief)\b", h):
        return "documents"
    if re.search(r"\b(?:application form|grant application|code of conduct|dress code)\b", h):
        return "documents"
    if re.search(r"\b(?:research\s+(?:note|report)|research note)\b", h):
        return "research"
    if re.search(r"\b(?:policy|document|handbook|brochure|letter|article|note|memo|manual|form|report)\b", h) and not re.search(r"\b(?:postal code|dataset|source data|records?|json|csv|spreadsheet|xlsx|excel|data)\b", h):
        return "documents"
    if re.search(r"\b(?:ui\s+design\s+for|storyboard|poem|poster|image|illustration|map|audio|video|film|animation|art|knitting|scarf|asset|pitch deck|creative)\b", h):
        return "creative"
    if re.search(r"\b(?:lesson|curriculum|tutorial|worksheet|quiz|student|students|syllabus|course|vocabulary)\b", h) and not re.search(r"\bapplication\b", h):
        return "education"
    if re.search(r"\b(?:application|app|codebase|source code|website|webpage|web app|frontend|backend|dashboard|script|python|javascript|typescript|html|ui|api|game|cache|loader|validation)\b", h):
        return "software"
    if re.search(r"\b(?:campaign|advert|advertising|brand|audience|promotion|marketing|email campaign)\b", h) and not re.search(r"\bapplication\b", h):
        return "marketing"
    if re.search(r"\b(?:runbook|incident|sop|workflow|operations?|process|inventory|automation|pipeline)\b", h) and not re.search(r"\b(?:script|application|dashboard)\b", h):
        return "operations"
    if re.search(r"\b(?:ledger|receivables?|payables?|invoice|tax|bank|salary|financial|accounting|bookkeep|reconciliation)\b", h) and not re.search(r"\b(?:script|application|code|dashboard)\b", h):
        return "accounting"
    if re.search(r"\b(?:postal code|dataset|source data|records?|json|csv|spreadsheet|xlsx|excel|data)\b", h):
        return "data"
    if re.search(r"\b(?:research|sources|citations|comparison)\b", h) or action in {"research", "investigate", "compare", "summarize", "summarise"}:
        return "research"
    return "generic"


def _target(body, action):
    body = body.strip()
    path_matches = list(_PATH_RE.finditer(body))
    path = path_matches[0].group(0).rstrip(".,;:!?)]") if path_matches else ""
    before_path = body[:path_matches[0].start()] if path_matches else body
    relation = "identity"
    if path_matches and re.search(r"\b(?:at|in|from|attached|stored|located)\s*$", before_path, re.I):
        relation = "storage"
    file_type = None
    if path:
        suffix = path.rsplit(".", 1)[-1].lower() if "." in path else ""
        file_type = suffix if suffix in _CODE_SUFFIXES else None
    head_source = before_path if path_matches else body
    if path_matches:
        head_source = re.sub(r"\bto\s*$", "", head_source, flags=re.I)
    head_source = re.split(r"\b(?:at|in|from|with|about|containing|explaining|quoting|as an? example|as a sample)\b", head_source, maxsplit=1, flags=re.I)[0]
    head_source = re.split(r"\band\s+(?:document|do not|don't|never|write|draft|explain|add|integrate)\b", head_source, maxsplit=1, flags=re.I)[0]
    head = _clean_head(head_source)
    if not head and path:
        head = path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    kind = _target_kind(head, action)
    if file_type in _CODE_SUFFIXES and (kind not in {"documents", "creative"} or re.search(r"\b(?:loader|validation|script|code|cache|reconciliation)\b", head)):
        kind = "software"
    return Target(head=head, kind=kind, file_type=file_type, path_role=relation if path else "unknown")


def _format_body(body):
    """Only directive arguments participate in output binding.

    A filename quoted directly as an edit target is still handled by _target
    on the original body; quoted instructional content is not a destination.
    """
    spans, _ = _quote_spans(body)
    masked = _mask(body, spans or [])
    # A quoted single name in a destination or produced-noun slot is an
    # argument, even if its output format is not in the current catalogue.
    # Quotes in explanatory content remain masked; multiword instructions
    # never become format arguments.
    if spans:
        chars = list(masked)
        for start, end, content in spans:
            named = re.fullmatch(r"[a-z][\w-]{0,31}", content, re.I)
            destination = re.search(r"\b(?:to|into|as|in)\s*$", body[:start], re.I)
            adjective = (re.fullmatch(r"\s*(?:a|an|the)\s+", body[:start], re.I)
                         and re.match(r"\s+(?:image|graphic|audio|video|film|archive|file|document|report|spreadsheet|presentation)\b", body[end:], re.I))
            if named and (destination or adjective):
                chars[start + 1:end - 1] = list(body[start + 1:end - 1])
        masked = "".join(chars)
    masked = re.split(r"\b(?:quoting|explaining(?:\s+how\s+to)?|about\s+how\s+to|with\s+(?:examples?|documentation|docs?))\b",
                      masked, maxsplit=1, flags=re.I)[0]
    return masked


def _formats(body, action=None):
    masked = _format_body(body)
    hits = list(re.finditer(r"\b" + _FORMAT_RE + r"\b", masked, re.I))
    found = [(m.group(0).lower(), m.start()) for m in hits]
    input_format = None
    output_format = None
    for name, pos in found:
        prefix = masked[:pos]
        after = masked[pos + len(name):]
        if re.search(r"\b(?:to|into|as|output|deliver|save)\s*$", prefix, re.I):
            if output_format is None:
                output_format = _format_name(name)
        elif re.search(r"\bfrom\s*$", prefix, re.I) or (
                action in {"convert", "transform", "export", "save"}
                and re.search(r"\bin\s*$", prefix, re.I)
                and re.search(r"\b(?:to|into)\s+\w+", after, re.I)):
            if input_format is None:
                input_format = _format_name(name)
        elif re.search(r"\bin\s*$", prefix, re.I):
            if output_format is None:
                output_format = _format_name(name)
        elif output_format is None and re.match(r"\s*(?:file|format)\b", after, re.I):
            output_format = _format_name(name)
    if action in {"convert", "transform"} and len(found) >= 2:
        input_format = _format_name(found[0][0])
        output_format = _format_name(found[-1][0])
    elif action in {"save", "export"} and len(found) >= 2:
        input_format = _format_name(found[0][0])
        output_format = _format_name(found[-1][0])
    if output_format is None:
        direct = re.search(r"\b(?:deliver|save|render|export|create|make|generate|write)\s+(?:a\s+|an\s+|the\s+)?(?:file\s+as\s+)?(?:`?)(" + _FORMAT_RE + r")(?:`)?\b", masked, re.I)
        if direct:
            output_format = _format_name(direct.group(1))
    if output_format is None and action in {"create", "make", "generate", "write", "draft", "deliver", "save", "render"}:
        direct = re.match(r"\s*(?:a\s+|an\s+|the\s+)?(" + _FORMAT_RE + r")\b", masked, re.I)
        if direct:
            output_format = _format_name(direct.group(1))
    if input_format and output_format == input_format and len(found) >= 2:
        output_format = _format_name(found[-1][0])
    if output_format is None and action in {"write", "draft", "create", "make"}:
        path = _PATH_RE.search(body)
        if path and re.search(r"\bto\s*$", body[:path.start()], re.I) and re.search(r"\.txt\b", path.group(0), re.I):
            output_format = "text"
    return input_format, output_format


def _polarity(segment, action_start, action):
    prefix = segment[:action_start].lower()
    neg = list(re.finditer(r"\b(?:do not|don't|never)\b", prefix))
    if not neg:
        return "affirmative", False
    last = neg[-1]
    between = prefix[last.end():]
    if last.group(0).lower() == "never":
        return "prohibited", False
    if re.search(r"\bbut\b", between, re.I):
        return "affirmative", True
    # The alternative after a prohibited action remains within that ban.
    # This check must precede the narrow-upload exception below.
    if re.search(r"\bor\s*$", between, re.I):
        return "prohibited", False
    # A coordinated configuration mutation after a prohibition remains a
    # constraint; the narrow-upload exemption below is for a distinct task.
    if action in {"change", "modify"} and re.search(r"\band\s*$", between, re.I):
        if re.match(r"\s+(?:the\s+)?configuration\b", segment[action_start + len(action):], re.I):
            return "prohibited", False
    first_action = _ACTION_RE.search(between)
    first = first_action.group(0).lower() if first_action else ""
    narrow = first in {"upload", "change", "modify"} and (first == "upload" or re.search(r"\bconfiguration\b", between))
    if narrow and action != first:
        # Two external actions under a shared 'do not ... and ...' scope
        # are constraints, not an inferred second authorization. The narrow
        # exception still permits explicitly scoped local work afterwards.
        if action in _EXTERNAL_ACTIONS and re.search(r"\band\s*$", between, re.I):
            return "prohibited", False
        return "affirmative", True
    return "prohibited", False


def _multiple_outputs(body, action=None):
    """Reject a format choice/list in one action, not an input-to-output pair."""
    name = r"(?:" + _FORMAT_RE + r"|" + _UNSUPPORTED_RE + r")"
    if re.search(r"\b" + name + r"\b\s*,?\s*(?:files?\s+)?(?:and|or)\s+(?:(?:a|an|the)\s+)?\b" + name + r"\b", body, re.I):
        return True
    if action in {"create", "make", "generate", "write", "draft", "deliver", "export", "save", "render"}:
        # Two independently named results of one production action cannot be
        # represented by the catalogue's single requested-artifact field.
        if re.search(r"\b" + name + r"\b\s+[a-z-]+\s+and\s+(?:an?\s+|the\s+)?\b" + name + r"\b\s+[a-z-]+\b", body, re.I):
            return True
        return re.search(r"\b" + name + r"\b\s+(?:image|graphic|audio|video|film|archive|file|document|report|spreadsheet|presentation)\s+(?:and|or)\s+(?:(?:a|an|the)\s+)?\b" + name + r"\b", body, re.I) is not None
    return False


def _unsupported_output(body, action, original_body=None):
    """Abstain when the requested output names a format without a safe label."""
    unknown = _UNSUPPORTED_RE
    # A research/compare clause can mention a format as subject or note
    # context. Its *deliverable* is owned by a separate producer clause.
    if action not in {"convert", "transform", "create", "make", "generate", "write", "draft", "deliver", "export", "save", "render"}:
        return False
    if original_body is not None and action in {"create", "make", "generate", "write", "draft", "deliver", "export", "save", "render"}:
        # A quoted single word directly modifying the produced artifact is
        # an explicit format claim, not arbitrary quoted subject material.
        quoted = re.match(r"\s*(?:a|an|the)\s+([\"'`])([a-z][\w-]{0,31})\1\s+(?:image|graphic|audio|video|film|archive|file|document|report|spreadsheet|presentation)\b", original_body, re.I)
        if quoted and quoted.group(2).lower() not in _FORMATS:
            return True
        # Opaque type-like modifiers are not ordinary style adjectives. The
        # catalogue cannot label mixed alphanumeric, mixed-script or explicit
        # *fmt output names; do not silently discard them as artifact "none".
        unquoted = re.sub(r"[`\"']", "", original_body)
        modifier = re.match(r"\s*(?:a|an|the)?\s*([\w-]+)\s+(?:text\s+)?(?:image|graphic|audio|video|film|archive|file)\b", unquoted, re.I)
        if modifier:
            name = modifier.group(1)
            alpha = any(c.isalpha() for c in name)
            mixed_alnum = alpha and any(c.isdigit() for c in name)
            mixed_script = any(ord(c) > 127 for c in name) and any(c.isascii() and c.isalpha() for c in name)
            if name.lower() not in _FORMATS and (mixed_alnum and not name[0].isdigit() or mixed_script or name.lower().endswith("fmt")):
                return True
    if re.search(r"\b(?:to|into|as|in|output|format|file|files)\s+(?:an?\s+|the\s+)?\b" + unknown + r"\b", body, re.I):
        return True
    known_or_unknown = r"(?:" + _FORMAT_RE + r"|" + unknown + r")"
    if re.search(r"\b" + known_or_unknown + r"\b\s+(?:files?\s+)?(?:and|or)\s+(?:an?\s+|the\s+)?\b" + unknown + r"\b", body, re.I):
        return True
    if action in {"convert", "transform"}:
        # Conversion has an explicit destination role; a missing catalogue
        # label must not be replaced by the source format.
        destination = re.search(r"\b(?:to|into)\s+(?:an?\s+|the\s+)?([a-z][\w-]*)\b", body, re.I)
        if destination and destination.group(1).lower() not in _FORMATS and destination.group(1).lower() != "file":
            return True
    if action in {"create", "make", "generate", "write", "draft", "deliver", "export", "save", "render"}:
        # An explicit output slot is different from an input or an arbitrary
        # topic noun. Do not project an unrecognized destination as a known
        # target artifact merely because both occur in the same clause.
        destination = re.search(r"\b(?:as|in|to|into)\s+((?:an?\s+|the\s+)?)([a-z][\w-]*)\b", body, re.I)
        if destination:
            word = destination.group(2).lower()
            # A path is a storage/identity argument, while a definite noun is
            # usually a location or recipient. Both differ from format names.
            after = body[destination.start(2):]
            is_path = bool(re.match(r"[\w.-]+[\\/]", after))
            definite_noun = destination.group(1).strip().lower() == "the"
            if not is_path and word not in _FORMATS and word not in {"file", "a", "an", "the"} and not definite_noun:
                return True
    if action in {"convert", "transform"} and re.match(r"\s*(?:an?\s+|the\s+)?" + unknown + r"\b\s+(?:from\s+\S+\s+)?(?:to|into)\b", body, re.I):
        return False  # Unknown input format; the requested output is separate.
    if action in {"create", "make", "generate", "write", "draft", "deliver", "export", "save", "render"}:
        # A format adjective directly before the produced noun is an output,
        # not an incidental subject mention or a source-format argument.
        if re.match(r"\s*(?:an?\s+|the\s+)?" + unknown + r"\b\s+(?:image|graphic|audio|video|film|archive|file|document|report|spreadsheet|presentation)\b", body, re.I):
            return True
    if action in {"create", "make", "generate", "write", "draft", "deliver", "export", "save", "render", "convert", "transform"}:
        return re.match(r"\s*(?:an?\s+|the\s+)?" + unknown + r"\b", body, re.I) is not None
    return False


def parse(raw) -> ParseResult:
    """Parse bounded local frames; no prefix classification on overflow."""
    if not isinstance(raw, str):
        return ParseResult("unsupported", reason_codes=("non_text",))
    if len(raw) > MAX_CHARS:
        return ParseResult("limit_exceeded", reason_codes=("character_limit",))
    if len(re.findall(r"\S+", raw)) > MAX_TOKENS:
        return ParseResult("limit_exceeded", reason_codes=("token_limit",))
    text = normalize(raw)
    spans, depth = _quote_spans(text)
    if spans is None:
        return ParseResult("unsupported", reason_codes=("unbalanced_quote",))
    if depth > 4:
        return ParseResult("limit_exceeded", reason_codes=("nesting_limit",))
    raw_spans, _ = _quote_spans(raw)
    raw_directives = _mask(raw, raw_spans or [])
    # Case survives only here: a type-like uppercase modifier of a produced
    # artifact is a claimed output encoding. If it lacks a catalogue label,
    # resolving to artifact "none" would misrepresent the requested result.
    upper_output = re.search(r"\b(?:create|make|generate|render|export|save|deliver)\s+(?:a|an|the)\s+([A-Z]{2,12})\s+(?:image|graphic|audio|video|film|archive|file)\b", raw_directives, re.I)
    if upper_output and upper_output.group(1).isupper() and upper_output.group(1).lower() not in _FORMATS:
        return ParseResult("unsupported", reason_codes=("unsupported_output_format",))
    masked = _mask(text, spans)
    example_start = _example_start(masked)
    if re.search(r"\b(?:if|unless|whether|depending on)\b", masked, re.I) and not re.search(r"\b(?:research|investigate|compare)\b", masked, re.I):
        return ParseResult("ambiguous", reason_codes=("conditional_scope",))
    alternative_actions = [action for action in _ACTIONS if action not in {"upload", "delete", "remove", "edit", "change"}]
    if re.search(r"\bor\b\s+(?:" + "|".join(alternative_actions) + r")\b", masked, re.I):
        return ParseResult("ambiguous", reason_codes=("alternative_action",))

    frames = []
    mixed_negative_scope = False
    for segment, relation in _split_segments(text, spans, example_start):
        local_spans, _ = _quote_spans(segment)
        segment_masked = _mask(segment, local_spans or [])
        raw_matches = list(_ACTION_RE.finditer(segment_masked))
        matches = []
        for candidate in raw_matches:
            candidate_action = candidate.group(0).lower()
            candidate_prefix = segment_masked[:candidate.start()].lower()
            if re.search(r"\b(?:how\s+to|ways?\s+to|about\s+how\s+to|explaining)\s*$", candidate_prefix):
                continue
            if candidate_action == "design" and re.search(r"\b(?:ui|interface|graphic)\s*$", candidate_prefix):
                continue
            if candidate_action in {"research", "investigate", "compare"} and re.search(r"\b(?:with|attached|as|in)\s*$", candidate_prefix):
                continue
            if candidate_action in {"research", "investigate", "compare"} and re.search(r"\b(?:write|draft|create)\s+(?:a|an|the)\s*$", candidate_prefix):
                continue
            matches.append(candidate)
        segment_example = re.search(r"\b(?:example|sample(?:\s+instruction)?|hypothetical\s+exercise)\s*:\s*", segment_masked, re.I)
        segment_hypothetical = bool(re.search(r"\bhypothetical\b", segment_masked, re.I))

        # A coordinated destructive verb after a prohibition is not a new
        # authorization. Without an explicit boundary or contrast, abstain.
        if (len(matches) >= 2
                and re.search(r"\b(?:do not|don't|never)\b", segment_masked[:matches[0].start()], re.I)
                and matches[1].group(0).lower() in {"delete", "remove"}
                and re.search(r"\band\s*$", segment_masked[matches[0].end():matches[1].start()], re.I)):
            return ParseResult("ambiguous", tuple(frames), ("mixed_negative_scope",))
        if (len(matches) >= 2 and matches[0].group(0).lower() == "build"
                and matches[1].group(0).lower() in {"write", "draft", "create"}
                and re.search(r"\b(?:and|then)\b", segment_masked[matches[0].end():matches[1].start()], re.I)
                and re.search(r"\b(?:script|app|application)\b", segment_masked[matches[0].end():matches[1].start()], re.I)
                and re.search(r"\b(?:guide|report|document|appendix)\b", segment_masked[matches[1].end():], re.I)):
            return ParseResult("ambiguous", tuple(frames), ("multiple_outputs",))
        if (len(matches) > 1 and re.search(r"\bnever\b", segment_masked[:matches[0].start()], re.I)
                and re.search(r"\band\b", segment_masked[matches[0].end():matches[1].start()], re.I)
                and not re.search(r"\bnever\b", segment_masked[matches[0].end():matches[1].start()], re.I)):
            mixed_negative_scope = True
            # Do not guess whether the second action inherits 'never'.
            continue
        for index, match in enumerate(matches):
            action = match.group(0).lower()
            prefix = segment_masked[:match.start()].lower()

            if ((segment_example and match.start() >= segment_example.end()) or
                    (segment_hypothetical and index > 0)):
                continue
            end = matches[index + 1].start() if index + 1 < len(matches) else len(segment)
            body = segment[match.end():end].strip(" ,:;")
            format_body = _format_body(body)
            if _multiple_outputs(format_body, action):
                return ParseResult("ambiguous", tuple(frames), ("multiple_outputs",))
            if _unsupported_output(format_body, action, body):
                return ParseResult("unsupported", tuple(frames), ("unsupported_output_format",))
            mode = "directive"
            if re.search(r"\b(?:example|sample|hypothetical|quoting|containing)\b", prefix, re.I):
                mode = "example"
            if re.search(r"\b(?:explaining|about how to|ways? to)\b", body, re.I) and action not in {"write", "draft", "create"}:
                mode = "explanation"
            if action in {"summarize", "summarise"} and re.search(r"\binstead\b", body, re.I):
                mode = "explanation"
            polarity, _ = _polarity(segment, match.start(), action)
            target = _target(body, action)
            input_format, output_format = _formats(body, action)
            output_role = "requested_result" if output_format else None
            if action in {"export", "deliver", "render", "save"}:
                output_role = output_role or "requested_result"
            coordination = "coordinated" if relation == "coordination" or re.search(r"\b(?:and|then)\b", segment[:match.start()], re.I) else "independent"
            frames.append(ActionFrame(action=action, polarity=polarity, mode=mode, target=target,
                                      input_format=input_format, output_format=output_format,
                                      output_role=output_role, coordination=coordination,
                                      parent_scope=None))
            if len(frames) > MAX_FRAMES:
                return ParseResult("limit_exceeded", reason_codes=("frame_limit",))

    if re.search(r"\bhypothetical\b", masked, re.I) and len(frames) > 1:
        frames = frames[:1]
    if not frames and mixed_negative_scope:
        return ParseResult("ambiguous", reason_codes=("mixed_negative_scope",))
    if not frames:
        return ParseResult("unsupported", reason_codes=("no_directive",))
    affirmative = [f for f in frames if f.polarity == "affirmative" and f.mode == "directive"]
    if not affirmative:
        # Constraints alone are not a work request. A compatibility projection
        # to general/general/none must not authorize singleton selection.
        return ParseResult("unsupported", tuple(frames), ("no_affirmative_directive",))
    output_frames = [f for f in affirmative if f.output_format and f.action in {"export", "deliver", "render", "save"}]
    if re.search(r"\b(?:deliver|export|save|render)\b[^.;!?\n]*\b(" + _FORMAT_RE + r")\b[^.;!?\n]*\band\b[^.;!?\n]*\b(" + _FORMAT_RE + r")\b", masked, re.I):
        return ParseResult("ambiguous", tuple(frames), ("multiple_outputs",))
    if len(output_frames) > 1:
        formats = {f.output_format for f in output_frames}
        if len(formats) > 1 and not any(f.input_format for f in output_frames):
            return ParseResult("ambiguous", tuple(frames), ("multiple_outputs",))
    return ParseResult("resolved", tuple(frames), ())


def _primary_frames(result):
    return [f for f in result.frames if f.polarity == "affirmative" and f.mode == "directive"]


def _kind(frame):
    if frame.action in {"research", "investigate", "compare", "summarize", "summarise"}:
        return "research"
    return frame.target.kind


def _artifact(result, primary_kind):
    frames = _primary_frames(result)
    outputs = [f for f in frames if f.output_format and f.output_role == "requested_result"]
    if primary_kind == "software":
        # Incidental document deliverables must not change a software task's
        # artifact. A software frame may still specify its own encoding.
        outputs = [f for f in outputs if _kind(f) == "software"]
    if outputs:
        return outputs[-1].output_format
    software_frames = [frame for frame in frames if _kind(frame) == "software"]
    if software_frames:
        if any(frame.target.file_type == "html" or re.search(r"\bhtml\b", frame.target.head) for frame in software_frames):
            return "html"
        if any(re.search(r"\b(?:application|app)\b", frame.target.head) for frame in software_frames):
            return "app"
        if any(frame.target.file_type == "py" or re.search(r"\bpython(?:\s+script)?\b|\bscript\b", frame.target.head) for frame in software_frames):
            return "python-script"
        if any(frame.action in {"integrate", "connect", "implement"} and re.search(r"\bapi\b", frame.target.head) for frame in software_frames):
            return "api"
        return "app"
    if primary_kind == "research":
        if any(frame.output_format for frame in frames):
            return [frame.output_format for frame in frames if frame.output_format][-1]
        return "document"
    for frame in frames:
        if re.search(r"\b(?:html|csv|json|spreadsheet|xlsx|excel|document|report|audio|text|txt)\b", frame.target.head):
            hit = re.search(r"\b(?:html|csv|json|spreadsheet|xlsx|excel|document|report|audio|text|txt)\b", frame.target.head)
            return _format_name(hit.group(0))
        if primary_kind == "documents" and frame.target.kind == "documents":
            return "document"
        if primary_kind == "research" and frame.target.kind == "research":
            return "report" if "report" in frame.target.head else "document"
        if primary_kind in {"documents", "research"} and re.search(r"\b(?:document|handbook|policy|letter|note|report|brochure|file)\b", frame.target.head):
            return "report" if primary_kind == "research" and "report" in frame.target.head else "document"
        if frame.target.kind == "creative" and re.search(r"\baudio\b", frame.target.head):
            return "other"
    return "none"


def classify(value):
    """Project a raw goal or ParseResult into fixed catalog labels only."""
    result = value if isinstance(value, ParseResult) else parse(value)
    if result.status != "resolved":
        return "general", "general", "none"
    frames = _primary_frames(result)
    work_frames = [f for f in frames if f.action not in {"export", "deliver", "render", "save"}]
    if not work_frames:
        work_frames = [f for f in frames if f.action in {"export", "deliver", "render", "save"}]
    if not work_frames:
        return "general", "general", "none"
    software = [f for f in work_frames if _kind(f) == "software"]
    if software:
        task = "build_app"
        for frame in software:
            if frame.action in {"fix", "debug", "repair"}:
                task = "fix_app"
                break
            if frame.action in {"integrate", "connect", "implement"} and re.search(r"\bapi\b", frame.target.head):
                task = "integrate_api"
                break
            if re.search(r"\bgame\b", frame.target.head) and not re.search(r"\b(?:do not|don't|never)\b[^.;!?]*\bgame\b", frame.target.head):
                task = "design_game"
        return "app-development", task, _artifact(result, "software")

    kinds = [_kind(f) for f in work_frames]
    # A producer whose concrete result is a document has a document target
    # even when the request names only its format ("create a PDF").
    if (kinds == ["generic"] and work_frames[0].action in {"create", "make", "generate", "write", "draft"}
            and work_frames[0].output_format == "document"):
        kinds = ["documents"]
    primary = next((k for k in ("research", "accounting", "marketing", "operations", "education", "documents", "creative", "data") if k in kinds), kinds[0] if kinds else "generic")
    mapping = {
        "research": ("research", "research"), "accounting": ("accounting", "reconcile"),
        "marketing": ("marketing", "marketing"), "operations": ("operations", "automate"),
        "education": ("education", "teach"), "documents": ("documents", "create_document"),
        "creative": ("creative", "creative"),
    }
    if primary in mapping:
        domain, task = mapping[primary]
    elif primary == "data":
        domain = "data-processing"
        create = any(f.action in {"create", "make", "generate"} and f.output_format == "json" and not f.input_format for f in frames)
        task = "create_json" if create else "transform_data"
    else:
        domain, task = "general", "general"
    return domain, task, _artifact(result, primary)


def events(raw):
    """Compatibility extraction view with fixed labels, never private heads."""
    result = parse(raw)
    return tuple(Event(f.action, f.target.kind, f.target.kind, "output" if f.output_role else "work")
                 for f in result.frames if f.polarity == "affirmative" and f.mode == "directive")
