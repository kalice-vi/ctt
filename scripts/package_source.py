#!/usr/bin/env python3
"""Build a deterministic, source-only ZIP of the CTT plugin.

Standard library only. The allowlist is explicit: only reviewable text source
is packaged. Bundled binaries, bytecode, caches, runtime metadata, local
learned-* sources, secrets and log/eval artifacts are refused, not silently
dropped. Run with --check to validate the tree without writing an archive.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ALLOWED_ROOT_FILES = {
    "__init__.py",
    "context_config.json",
    "contracts.json",
    "ctt_context.py",
    "ctt_goal.py",
    "ctt_host.py",
    "ctt_policy.py",
    "ctt_retrieval.py",
    "ctt_runtime.py",
    "ctt_workflows.py",
    "ctt_workflows_md.py",
    "ctt-goal.md",
    "catalog_contract.py",
    "ctt_workflow_service.py",
    "ctt_intent_frames.py",
    "plugin.yaml",
    "README.md",
    "AGENTS.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    ".gitignore",
    ".gitattributes",
}
ALLOWED_DIRS = {"skills", "nodes", "workflows", "md-catalog", "scripts", "docs", "tests", ".github"}
ALLOWED_SUFFIXES = {".py", ".md", ".json", ".yaml", ".yml", ".txt", ".toml"}
BINARY_MAGIC = (b"\x7fELF", b"MZ", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xfe",
                b"\xfe\xed\xfa\xce", b"\x00asm", b"PK\x03\x04")
FORBIDDEN_NAMES = {
    ".env", ".env.local", ".env.production", "auth.json", "credentials.json",
    "credentials.yaml", "id_rsa", "id_ed25519", ".npmrc", ".netrc",
}
FORBIDDEN_SUFFIXES = {".pyc", ".pyo", ".pyd", ".so", ".dll", ".dylib",
                      ".exe", ".bin", ".pem", ".key", ".p12", ".pfx",
                      ".log", ".zip", ".tar", ".gz", ".db", ".sqlite",
                      ".sqlite3", ".parquet"}
FORBIDDEN_PARTS = {"__pycache__", ".git", ".cache", ".pytest_cache",
                   "plugin-data", "dist", "logs", "eval-reports", "node_modules"}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def is_learned(part: str) -> bool:
    return part.startswith("learned-")


def classify(root: Path, path: Path) -> tuple[bool, str]:
    """Return (allowed, reason). Reason is a refusal reason when not allowed."""
    rel = path.relative_to(root)
    parts = rel.parts
    name = path.name

    if path.is_symlink():
        return False, "symlink"
    if name in FORBIDDEN_NAMES or name.startswith(".env."):
        return False, "forbidden file name"
    if any(is_learned(p) for p in parts):
        return False, "local learned-* source"
    if any(p in FORBIDDEN_PARTS for p in parts):
        return False, "runtime/cache/artifact path"

    if len(parts) == 1:
        if name not in ALLOWED_ROOT_FILES:
            return False, "not in root allowlist"
    else:
        if parts[0] not in ALLOWED_DIRS:
            return False, "directory not in allowlist"

    if path.suffix.lower() in FORBIDDEN_SUFFIXES:
        return False, "forbidden suffix"
    if path.suffix.lower() not in ALLOWED_SUFFIXES and name not in ALLOWED_ROOT_FILES:
        return False, "not reviewable source text"

    try:
        head = path.read_bytes()[:4096]
    except OSError as exc:
        return False, f"unreadable: {type(exc).__name__}"
    if any(head.startswith(magic) for magic in BINARY_MAGIC):
        return False, "binary header"
    if b"\x00" in head:
        return False, "binary content"
    return True, ""


def collect(root: Path) -> tuple[list[tuple[str, Path]], list[dict]]:
    allowed: list[tuple[str, Path]] = []
    refusals: list[dict] = []
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file() and not path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        parts = path.relative_to(root).parts
        # Git internals and generated caches are pruned, not reported as refusals.
        if any(p in {"__pycache__", ".git", ".cache", ".pytest_cache", "dist",
                     "node_modules"} for p in parts[:-1]) or rel == ".git":
            # A linked worktree stores .git as a file pointing at the real repo,
            # so pruning directories alone leaves it in the package as a refusal.
            continue
        ok, reason = classify(root, path)
        if ok:
            allowed.append((rel, path))
        else:
            refusals.append({"path": rel, "reason": reason})
    return allowed, refusals


def build(root: Path, out: Path, check_only: bool) -> dict:
    allowed, refusals = collect(root)
    # Filename allowlists cannot catch a credential embedded in source.
    import importlib.util
    spec = importlib.util.spec_from_file_location("ctt_package_privacy", Path(__file__).with_name("privacy_scan.py"))
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)
    privacy = scanner.scan(root, [], include_tests=True)
    refusals.extend({"path": f["file"], "reason": "privacy:" + f["rule"]}
                    for f in privacy["findings"])
    report = {
        "ok": not refusals,
        "mode": "check" if check_only else "write",
        "file_count": len(allowed),
        "refusals": refusals,
        "paths": [rel for rel, _ in allowed],
    }
    if refusals or check_only:
        return report

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, path in allowed:
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 3
            zf.writestr(info, path.read_bytes())
    data = out.read_bytes()
    import hashlib
    report.update({"archive": out.name, "bytes": len(data),
                   "sha256": hashlib.sha256(data).hexdigest()})
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="plugin repository root (default: parent of scripts/)")
    parser.add_argument("--out", type=Path, default=None,
                        help="output ZIP (default: <root>/dist/ctt-source.zip)")
    parser.add_argument("--check", action="store_true", help="validate only, write nothing")
    args = parser.parse_args()

    root = args.root.resolve()
    out = (args.out or root / "dist" / "ctt-source.zip").resolve()
    report = build(root, out, args.check)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
