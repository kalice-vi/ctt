# Nine simultaneous SVG design sessions — village, city and Tea Ride

Three independent briefs, three isolated profiles per brief. Each group received byte-identical `BRIEF.md` text and used `qwen3.8-flash` via the same provider, `--max-turns 100`, `--run-budget 900`. The village and city group of six started within 0.036 seconds; the Tea Ride group of three started within 0.013 seconds. These are unmodified original SVG bytes; no single arm was post-processed. The files are visual illustrations, not a statistically meaningful ranking. Source: [CTT commit b7d00f5](https://github.com/kalice-vi/ctt/commit/b7d00f53f8bce8b2fb8f0407f22c583a793d203b) (plugin 3.1.1 source, not a public 3.1.1 release).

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

## The Tea Ride — key art

The brief describes the public [The Tea Ride](https://github.com/ChetasLua/the-tea-ride) film (pelican, rider, tea, woodblock palette, lanterns, lake) and asks for original key art. No repository source, still or raster asset was copied, and that repository was **not** modified.

| Hermes-only | Superpowers | CTT |
|:---:|:---:|:---:|
| [![Tea Ride, Hermes-only](tea-ride-none.svg)](tea-ride-none.svg) | [![Tea Ride, Superpowers](tea-ride-superpowers.svg)](tea-ride-superpowers.svg) | [![Tea Ride, CTT](tea-ride-ctt.svg)](tea-ride-ctt.svg) |
| `886c3d678503dd2bc8f8fe9ae2bc43beedb1290eb8b1bbc4488258bb046205f5` | `99801f7245782d5b6133a4d40577bc9f8994538cc105fe769e98fd73212499b7` | `e8b323b1b05da4f810f4f2803b6d8ddaf3280821b556840511f9e04c6468d3c6` |
| 545.3 s · 20,787 B | 515.2 s · 19,747 B | 745.0 s · 18,399 B |

Shared brief SHA-256: `b4eee6ce8253b7ef765861bd1ee0b9880fcde57553eafc63cb2ceeb9c81001b2`.

Original per-arm notes: [Hermes-only](tea-ride-none-NOTES.md) · [Superpowers](tea-ride-superpowers-NOTES.md) · [CTT](tea-ride-ctt-NOTES.md).

## Evidence and limits

Each child process returned zero; all nine original SVGs parsed with `viewBox="0 0 1200 800"`, had no external image/script/foreignObject or remote href, and rendered from disk in Chromium. The three Tea Ride renders also showed zero network resource entries. Village and city `NOTES.md` are held in local benchmark records and are **not** published because one contains a private local machine path; the Tea Ride notes contain no local paths and are published unchanged.

**CTT workflow status: partial for all three briefs.** Village and city artifacts passed verification, but root gate `general` only advanced to the next menu; the subsequent selection receipts had confidence below the configured `0.65` threshold and `needs_review=true`. No workflow was selected (`pyramid.selection={}`). For Tea Ride, the Gate succeeded (`NEW`, 0.861), `general` was accepted at 0.698, the next selection fell to 0.487 with `needs_review=true`, selection stayed empty, and the mission closed `partial` even though its independent Verify (0.987) and Close (0.994) decisions passed. These are **not** CTT workflow passes. `needs_review` is an automated refusal, not evidence that a human reviewed or approved it. A separate earlier village CTT attempt failed for provider HTTP 402 and is excluded.

The Tea Ride CTT arm also took the longest (745 s vs 545 s / 515 s) and produced the smallest file; that is not a quality measure. No blind human rating, seed control, repeated sampling, collision map, player movement or game-engine playthrough was performed. Qualitative inspection found legible pelican, rider and teacup in all three Tea Ride SVGs, including at reduced size. Do not infer a general visual-quality winner from one sample per arm.
