# Catalog submission guide

Source repository: `https://github.com/kalice-vi/ctt`. Catalog admission
requires a separate pinned-entry PR and human maintainer review; publication
of this repository does not constitute approval.

## Entry to propose

One file added to `NousResearch/hermes-agent`:
`plugin-catalog/ctt.yaml`. Illustrative shape — the SHA is a placeholder and
must be replaced with a real 40-character commit SHA resolved from the public
repository, never guessed:

```yaml
name: ctt
repo: https://github.com/kalice-vi/ctt
sha: <40-hex-commit-sha>
description: "Evidence-linked Hermes mission workflow with hierarchical gates and reusable source-only nodes."
maintainer: kalice-vi
tier: community
category: automation
requires_hermes: ">=0.23.2"
version: "3.4.10"
readme: true
platforms: [linux, macos, windows]
capabilities:
  provides_tools: [ctt_task, ctt_context, ctt_workflow]
  provides_hooks:
    - pre_llm_call
    - subagent_start
    - pre_tool_call
    - post_tool_call
    - transform_tool_result
  provides_middleware: []
  requires_env: []
  optional_env: [GEMINI_API_KEY, GOOGLE_API_KEY]
```

Resolve a tag to a commit SHA through the public API, then verify the pin is
reachable. Branches, tags and short SHAs are rejected by the loader.

```bash
gh api repos/kalice-vi/ctt/commits/<tag> --jq .sha
```

## Checklist before opening the PR

- [ ] Public repository exists and the pinned commit is reachable.
- [ ] `hermes plugins validate <checkout> --install-deps` passes; declared
      capabilities match the registrations at that exact commit.
- [ ] `requires_hermes` floor is truthful in both `plugin.yaml` and the entry.
- [ ] `version` label matches the pinned code.
- [ ] Security scan has no `dangerous` findings; all cautions read and accepted.
- [ ] Disclosure lines below are reproduced in the PR description.
- [ ] Source-only packaging check and privacy scan pass locally.
- [ ] A maintainer reviews and merges; no self-service listing is assumed.
- [ ] The bundled Decision helper uses public Hermes `secret_scope` only;
      the validator reports no credential-source warning.
- [ ] `scripts/privacy_scan.py --include-tests` passes on every packaged file;
      synthetic fixture keys are constructed at runtime, not stored as keys.

## Disclosure lines

- Native typed Decisions use the Google API; legacy phases can use an
  attributed host-model fallback marked for review. Approved public context
  selection may also use native Decisions; private/unknown context stays local.
  No telemetry.
- No key is bundled or required at install. With no key, workflow gates report
  `unavailable`.
- Plugin state uses the active profile's `plugin-data/ctt`; validated passive
  learning writes new source inside the plugin's local nodes/workflows pool.
  The host supplies credentials through its public secret scope; no credential
  store, browser profile or keychain is opened by runtime plugin code.
- Workflow guides invoke ordinary host-approved tools/commands. Candidate
  executable source is prepared only; no autonomous execution, daemon,
  approval bypass or reviewed-core replacement is performed.
- No self-updater and no runtime override of Hermes core. Updates arrive only
  through a reviewed SHA-bump PR.

## After listing

Pin bumps are new PRs reviewed over the commit range. Keep the `version` label
in sync and re-pin any embedded image URLs. Owners keep control of their entry.
