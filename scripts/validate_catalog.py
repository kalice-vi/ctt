#!/usr/bin/env python3
"""Lightweight stdlib catalog-readiness validation for the CTT plugin.

This is NOT a replacement for `hermes plugins validate`. It checks the
manifest shape and the source-only / no-core-override / no-self-updater
rules that are cheap to check without a Hermes install. --strict promotes
warnings (integration TODOs) to failures.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.\-]+)?$")
FLOOR = re.compile(r"^>=\d+\.\d+\.\d+$")
NAME = re.compile(r"^[a-z0-9_-]{1,64}$")
BINARY_MAGIC = (b"\x7fELF", b"MZ", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xce", b"\x00asm")
SKIP_DIRS = {".git", "__pycache__", ".cache", ".pytest_cache", "dist", "plugin-data"}
SOURCE_SUFFIXES = {".py", ".md", ".json", ".yaml", ".yml", ".txt", ".toml"}


def tiny_yaml(text: str) -> dict:
    """Parse the simple manifest subset (scalars + block/inline lists)."""
    out: dict = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        stripped = line.strip()
        if stripped.startswith("- ") and current:
            out.setdefault(current, [])
            if isinstance(out[current], list):
                out[current].append(_scalar(stripped[2:]))
            continue
        if ":" not in stripped or stripped.startswith(" "):
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if not value:
            current = key
            out[key] = []
        else:
            current = None
            out[key] = (_scalar(value[1:-1]) if value[:1] == value[-1:] and value[:1] in "\"'"
                        else _list(value) if value.startswith("[") and value.endswith("]")
                        else _scalar(value))
    return out


def _scalar(value: str) -> str:
    value = value.split(" #", 1)[0].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _list(value: str) -> list[str]:
    inner = value[1:-1].strip()
    if not inner:
        return []
    return [_scalar(part) for part in inner.split(",")]


def source_files(root: Path):
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        if set(path.relative_to(root).parts[:-1]) & SKIP_DIRS:
            continue
        if path.suffix.lower() in SOURCE_SUFFIXES:
            yield path


def validate(root: Path) -> dict:
    checks: list[dict] = []
    warnings: list[dict] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    manifest_path = root / "plugin.yaml"
    if not manifest_path.is_file():
        return {"ok": False, "checks": [{"name": "plugin.yaml", "ok": False,
                                         "detail": "missing"}], "warnings": []}
    m = tiny_yaml(manifest_path.read_text(encoding="utf-8"))

    add("manifest fields", all(m.get(k) for k in ("name", "version", "description", "author")),
        "name, version, description, author present")
    add("name", bool(NAME.fullmatch(str(m.get("name", "")))), f"value={m.get('name')}")
    add("version", bool(SEMVER.fullmatch(str(m.get("version", "")))), f"value={m.get('version')}")
    add("requires_hermes", bool(FLOOR.fullmatch(str(m.get("requires_hermes", "")))),
        f"value={m.get('requires_hermes')} (SemVer floor, not CalVer)")
    add("license", bool(m.get("license")), f"value={m.get('license')}")
    add("homepage", str(m.get("homepage", "")).startswith("https://"),
        f"value={m.get('homepage')}")
    platforms = m.get("platforms") if isinstance(m.get("platforms"), list) else []
    add("platforms", bool(platforms) and set(platforms) <= {"windows", "linux", "macos"},
        f"value={platforms}")
    # The plugin is guidance, not machinery: it registers no tool and installs no hook, and
    # that emptiness is the design, not a missing declaration. What has to hold is the
    # reverse of the old check - a declared tool would mean a capability came back.
    for field in ("provides_tools", "provides_hooks"):
        values = m.get(field) if isinstance(m.get(field), list) else []
        add(field, values == [], f"count={len(values)} (must be 0: the plugin is markdown)")
    add("no runtime surface", not (m.get("provides_tools") or m.get("provides_hooks")),
        "no tool and no hook is the design; a declared one would be a capability the nodes cannot steer")
    add("no required provider key", not m.get("requires_env"),
        "requires_env empty: Decision key is optional, not an install gate")

    readme = (root / "README.md")
    readme_text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    for tool in m.get("provides_tools") if isinstance(m.get("provides_tools"), list) else []:
        add(f"documented:{tool}", tool in readme_text, f"{tool} mentioned in README.md")


    binary: list[str] = []
    env_reads: list[str] = []
    updater: list[str] = []
    override: list[str] = []
    for path in source_files(root):
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        if path.suffix.lower() in {".pyc", ".pyo"} or any(data.startswith(x) for x in BINARY_MAGIC):
            binary.append(rel)
        text = data.decode("utf-8", errors="replace")
        # Only executable source is meaningful for these checks; documentation
        # legitimately describes forbidden patterns in prose. Unit fixtures and
        # the checker contract are source too but carry intentional examples.
        rel = path.relative_to(root).as_posix()
        if path.suffix.lower() == ".py" and not rel.startswith("tests/") and rel != "scripts/validate_catalog.py":
            if re.search(r"(?:open|read_text|Path)\([^\n]*(?:['\"][^'\"]*\.env(?:['\"]|[./])|auth\.json|credentials\.json)", text):
                env_reads.append(rel)
            if re.search(r"(?i)(self[-_ ]?updat|check for updates|download.*(?:plugin|release))", text):
                updater.append(rel)
            if re.search(r"setattr\(\s*(?:server|agent|ctx)\s*,|(?:AIAgent|Agent)\.\w+\s*=", text):
                override.append(rel)

    add("source-only", not binary, f"binary/bytecode files: {binary or 'none'}")
    add("no self-updater", not updater, f"matches: {updater or 'none'}")
    add("no core override", not override, f"matches: {override or 'none'}")
    if env_reads:
        warnings.append({"name": "credential-source", "ok": False,
                         "detail": f"direct .env reads remain in: {env_reads}; "
                                   "migrate to secret_scope before catalog submission"})

    ok = all(c["ok"] for c in checks) and not warnings
    return {"ok": ok, "checks": checks, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = parser.parse_args()
    report = validate(args.root.resolve())
    ok = report["ok"] if args.strict else all(c["ok"] for c in report["checks"])
    report["ok"] = ok
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
