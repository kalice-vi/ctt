# Six simultaneous SVG design sessions — village and city

Two independent briefs, three isolated profiles per brief. Each group received byte-identical `BRIEF.md` text and used `qwen3.8-flash` via the same provider, `--max-turns 100`, `--run-budget 900`. The six processes started within 0.036 seconds. These are unmodified original SVG bytes from `benchmark-311/batch-2`; no single arm was post-processed. The files are visual illustrations, not a statistically meaningful ranking. Source: [CTT commit b7d00f5](https://github.com/kalice-vi/ctt/commit/b7d00f53f8bce8b2fb8f0407f22c583a793d203b) (plugin 3.1.1 source, not a public 3.1.1 release).

## Fantasy starter village

| Hermes-only | Superpowers | CTT |
|:---:|:---:|:---:|
| [![Briarhollow](village-none.svg)](village-none.svg) | [![Bramblewick](village-superpowers.svg)](village-superpowers.svg) | [![Mossford](village-ctt.svg)](village-ctt.svg) |
| `3ed8900b228fa150c1346c74ca886a9c3d57ec3baeb158c63d6b2722ed95cfec` | `c70528dd899c8719b9dfc900d869a06652d5e933ac2986aa3c46b36acae46f29` | `7f5e0c6889447a54bd3786f9bdfc1cba3659f833fb2db141ee47b482206117f9` |

Shared village brief SHA-256: `e686891e3dc2441e57e7a6927564f458a5b7c7af8d0d1ad3a5d3c07b68bf53ed`.

## Contemporary city district

| Hermes-only | Superpowers | CTT |
|:---:|:---:|:---:|
| [![Lumen Quarter](city-none.svg)](city-none.svg) | [![Lantern Quay](city-superpowers.svg)](city-superpowers.svg) | [![Lantern Quarter](city-ctt.svg)](city-ctt.svg) |
| `5bcce10d7411a44d0f41c8edcc2108e5739f632be441d0e10d1c5d0953574c7b` | `095c42376eedee1b9da5e20ea31992fb55f1f00827f04cd133d6a812832a990b` | `f9f6d903eae232fed35befc03a399fae82cbd16c2c447a77eff221504913c64c` |

Shared city brief SHA-256: `9c054701605d44de34420eb6fd84df940c87a441d60076a473404e6a3ef3a409`.

## Evidence and limits

Each child process returned zero; all six original SVGs parsed with `viewBox="0 0 1200 800"`, had no external image/script/foreignObject or remote href, and rendered from disk in Chromium. Their original `NOTES.md` and receipts are held in local benchmark records; they are **not** published because one notes file contains a private local machine path. This page deliberately does not substitute edited SVGs or sanitized notes for originals.

**CTT workflow status: partial for both subjects.** Their artifacts passed verification, but root gate `general` only advanced to the next menu; the subsequent selection receipts had confidence below the configured `0.65` threshold and `needs_review=true`. No workflow was selected (`pyramid.selection={}`), so these are *not* CTT workflow passes. `needs_review` is an automated refusal, not evidence that a human has reviewed or approved it. A separate earlier village CTT attempt failed for provider HTTP 402 and is excluded from this six-arm batch.

Qualitative visual inspection found legible landmarks and routes in all six; precise collision maps, player movement and playthrough were not tested. Do not infer a general visual-quality winner from one sample per arm.
