# Source packaging and privacy scan

Both tools are standard-library Python and are used by CI on Linux and Windows.

## Source-only packaging

```bash
python scripts/package_source.py --check
python scripts/package_source.py --out dist/ctt-source.zip
```

The output archive is deterministic: sorted paths, fixed timestamps, no file
ownership fields. The allowlist is explicit:

- root source/manifest/doc files (`plugin.yaml`, engine modules, `README.md`,
  `AGENTS.md`, `LICENSE`, notices, git attributes)
- directories `skills/`, `nodes/`, `workflows/`, `scripts/`, `docs/`, `tests/`,
  `.github/`
- reviewable text suffixes only (`.py`, `.md`, `.json`, `.yaml`, `.yml`,
  `.txt`, `.toml`)

Refused, not silently dropped: bytecode, native binaries (magic-number
detection), archives, caches, `plugin-data/`, logs, eval reports, `dist/`,
secrets and credential files, and any `learned-*` local source. `--check`
writes nothing and fails on any refusal.

## Privacy scan

```bash
python scripts/privacy_scan.py
python scripts/privacy_scan.py --format json
```

The standalone scanner skips tests unless `--include-tests` is set. The
package builder always scans tests too, because tests ship in the archive.
Synthetic secret fixtures are constructed at runtime, not committed as keys.
Use `--include-tests` to scan them explicitly. The scan reports forbidden
file names, credential-shaped strings,
encoded secrets, private home paths and session/mission identifiers.
Matched values are never printed — excerpts are always `[REDACTED]`.

Optional secret values can be supplied without exposing them:

```bash
python scripts/privacy_scan.py --secret-env <ENV_NAME>
python scripts/privacy_scan.py --secret-file /path/outside/repo/secret.txt
```

The tool reads the named environment variable or out-of-repo file, compares it
locally against repository text, reports only a line/rule finding, and never
echoes the value. No secret is required for a normal scan.

## Catalog readiness

```bash
python scripts/validate_catalog.py          # warnings only reported
python scripts/validate_catalog.py --strict # warnings become failures
```

This is a lightweight stdlib preflight, not a replacement for
`hermes plugins validate`. It checks manifest shape, optional-key policy,
source-only rules and obvious core-override/self-updater patterns in Python
source. Documentation may describe those patterns in prose without failing.

## Local artifacts that must never be committed

Runtime journals and receipts, derived state projections, learned source
candidates, logs, evaluation reports, caches, credentials and any user-specific
paths or identifiers. `.gitignore` and the allowlists above enforce this in
both git and the release archive.
