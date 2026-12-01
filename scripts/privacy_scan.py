#!/usr/bin/env python3
"""Safety scan for committed secrets, private paths and forbidden file names.

Standard library only. Scans reviewable text in the plugin tree and reports
findings without ever printing a matched secret value. Optional secret values
may be supplied securely through environment variables (--secret-env) or a
file outside the repo (--secret-file); they are compared locally and never
echoed. A finding exits non-zero.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".cache", ".pytest_cache", "plugin-data",
             "dist", "logs", "eval-reports", "node_modules"}
BINARY_MAGIC = (b"\x7fELF", b"MZ", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xce", b"\x00asm")
FORBIDDEN_NAMES = {
    ".env", "auth.json", "credentials.json", "credentials.yaml", "id_rsa",
    "id_ed25519", ".npmrc", ".netrc",
}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".pyc", ".pyo", ".log",
                      ".db", ".sqlite", ".sqlite3", ".parquet"}
RULES = {
    "google-api-key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "github-token": re.compile(r"\bgh[opsu]_[A-Za-z0-9]{30,}\b"),
    "openai-style-key": re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    "private-key-header": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"),
    "assigned-secret": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd|access[_-]?key)\b\s*[:=]\s*"
        r"[\"']?[A-Za-z0-9/+=_\-]{24,}[\"']?"),
    "url-credentials": re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
    "hex-secret": re.compile(
        r"(?i)\b(?:secret|token|api[_-]?key|password)\b[\"']?\s*[:=]\s*[\"']?[0-9a-f]{32,64}\b"),
    "windows-home-path": re.compile(r"(?:[A-Za-z]:\\\\)?Users\\\\([A-Za-z0-9._\-]+)\\\\"),
    "unix-home-path": re.compile(r"(?:/home|/Users)/([A-Za-z0-9._\-]+)/"),
    "session-id": re.compile(r"\b20\d{6}_\d{6}_[0-9a-f]{6,}\b"),
    "mission-id": re.compile(r"\bm-[0-9a-f]{12,}\b"),
    "uuid": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"),
}


def iter_files(root: Path, include_tests: bool = False):
    skip = set(SKIP_DIRS)
    if not include_tests:
        skip.add("tests")
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        parts = set(rel.parts[:-1])
        if parts & skip or any(p.startswith("learned-") for p in parts):
            continue
        if rel.as_posix() == ".git":
            # A linked worktree keeps .git as a file holding the real gitdir path;
            # skipping directories alone leaves that pointer to be scanned as content.
            continue
        yield path


def load_supplied_secrets(args) -> list[str]:
    values: list[str] = []
    for name in args.secret_env:
        value = os.environ.get(name)
        if value:
            values.append(value)
    for raw in args.secret_file:
        path = Path(raw).expanduser()
        if path.is_file():
            values.append(path.read_text(encoding="utf-8", errors="replace").strip())
    return [v for v in values if v]


def scan(root: Path, secrets: list[str], include_tests: bool = False) -> dict:
    findings: list[dict] = []
    scanned = 0
    for path in iter_files(root, include_tests):
        rel = path.relative_to(root).as_posix()
        name = path.name
        if name in FORBIDDEN_NAMES or name.startswith(".env."):
            findings.append({"file": rel, "line": 0, "rule": "forbidden-file-name", "excerpt": "[REDACTED]"})
            continue
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            findings.append({"file": rel, "line": 0, "rule": "forbidden-file-suffix", "excerpt": "[REDACTED]"})
            continue
        data = path.read_bytes()
        if any(data.startswith(m) for m in BINARY_MAGIC) or b"\x00" in data[:4096]:
            findings.append({"file": rel, "line": 0, "rule": "binary-payload", "excerpt": "[REDACTED]"})
            continue
        scanned += 1
        text = data.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            for rule, pattern in RULES.items():
                match = pattern.search(line)
                if match:
                    findings.append({"file": rel, "line": lineno, "rule": rule,
                                     "excerpt": "[REDACTED]"})
                    break  # one finding per line is enough
            for value in secrets:
                if value and value in line:
                    findings.append({"file": rel, "line": lineno,
                                     "rule": "supplied-secret-exposure", "excerpt": "[REDACTED]"})
                    break
    return {"ok": not findings, "scanned_files": scanned, "findings": findings,
            "supplied_secrets_checked": len(secrets)}


def reusable_text_reasons(text, known_secrets=()):
    """Refuse private/credential material without modifying hash-bound source."""
    if not isinstance(text, str):
        return ['non-text reusable source']
    if len(text) > 1024 * 1024 or text.count('\n') > 4096:
        return ['source privacy scan budget exceeded']
    reasons = set()
    for rule, pattern in RULES.items():
        if pattern.search(text):
            reasons.add('source privacy:' + rule)
    # Direct native paths and short credential-shaped literals are covered too.
    if re.search(r'(?i)[a-z]:[\\/](?:users|documents and settings)[\\/]', text):
        reasons.add('source privacy:private home path')
    if re.search(r'(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_\-]{12,}|AIza[0-9A-Za-z_\-]{20,}|ghp_[A-Za-z0-9]{20,})', text):
        reasons.add('source privacy:credential value')
    for secret in known_secrets:
        if isinstance(secret, str) and len(secret) >= 4 and secret in text:
            reasons.add('source privacy:known secret')
    # Sensitive JSON values are private even when they do not look like tokens.
    decoder = json.JSONDecoder()
    sensitive_key = re.compile(r'(pass(word|wd)?|secret|token|api[_-]?key|apikey|authorization|cookie|private[_-]?key)', re.I)
    pending, cursor, attempts = [], 0, 0
    while cursor < len(text):
        match = re.search(r'[\[{]', text[cursor:])
        if match is None:
            break
        start = cursor + match.start(); attempts += 1
        if attempts > 4096:
            reasons.add('source privacy scan budget exceeded'); break
        try:
            value, end = decoder.raw_decode(text, start)
        except (ValueError, TypeError, RecursionError):
            cursor = start + 1; continue
        pending.append(value); cursor = end
    visited = 0
    while pending:
        value = pending.pop(); visited += 1
        if visited + len(pending) > 4096:
            reasons.add('source privacy scan budget exceeded'); break
        if isinstance(value, dict):
            for key, child in value.items():
                if sensitive_key.search(str(key)) and isinstance(child, str) and child.strip():
                    reasons.add('source privacy:sensitive structured value')
                if isinstance(child, (dict, list)):
                    pending.append(child)
        elif isinstance(value, list):
            if len(value) + visited + len(pending) > 4096:
                reasons.add('source privacy scan budget exceeded'); break
            pending.extend(value)
    return sorted(reasons)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--secret-env", action="append", default=[],
                        metavar="NAME", help="env var name to check (value never printed)")
    parser.add_argument("--secret-file", action="append", default=[],
                        metavar="PATH", help="file outside the repo to check (value never printed)")
    parser.add_argument("--include-tests", action="store_true",
                        help="also scan tests/ (unit fixtures use synthetic credential strings)")
    args = parser.parse_args()
    report = scan(args.root.resolve(), load_supplied_secrets(args), args.include_tests)
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"scanned_files={report['scanned_files']} findings={len(report['findings'])} "
              f"supplied_secrets_checked={report['supplied_secrets_checked']}")
        for finding in report["findings"]:
            print(f"  {finding['file']}:{finding['line']} {finding['rule']} {finding['excerpt']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
