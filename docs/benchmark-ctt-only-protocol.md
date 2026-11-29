# CTT-only comparative follow-up (provisional protocol)

This protocol records evaluation boundaries, not a claim that CTT outperforms another workflow. The four comparator SVGs and two comparator film clips are frozen. No comparator agent is rerun or reworked. The film and its subject repository remain separate from this results repository.

## Frozen inputs and public evidence

- Static SVG briefs: fantasy starter village SHA-256 `e686891e3dc2441e57e7a6927564f458a5b7c7af8d0d1ad3a5d3c07b68bf53ed`; contemporary city district SHA-256 `9c054701605d44de34420eb6fd84df940c87a441d60076a473404e6a3ef3a409`. The four Hermes-only/Superpowers SVGs were generated with `qwen3.8-flash` and the same original per-subject brief and limits. Original artifacts are linked in the README.
- Browser-film brief SHA-256 `bd1cfc3ef9de519fae1447b8d435572ad975058bf9f1ffd9b5f1a9614a5fc3c3`, source `ChetasLua/the-tea-ride` at `84912273179ebe54d8a4746a3e83845cfaf4e4d8`, segment 43.8–60.0 s. Two frozen H.264/AAC comparator clips are linked in README; both passed the same 9/9 independent machine checks. Their agent model was `gpt-6.1-sol`.
- The original Superpowers film attempt failed before edits; one explicitly approved infrastructure recovery yielded the frozen comparator. Retain both receipts and do not substitute another sample.

## At most five treatment cycles

Only after a CTT revision passes regression/full-suite checks and independent adversarial review, install that exact revision in the isolated CTT profile and run exactly **one new village SVG**, **one new city SVG**, and **one new film** per cycle, each from fresh original inputs. Keep byte-identical briefs, prompts and ceilings; use the original model per subject **if available**. A provider/model change, profile change or infrastructure retry must be recorded; it weakens causal attribution to the plugin and must not be silently treated as matched.

For every cycle, retain the build/source diff, original SVGs/MP4, receipt, elapsed time, model/provider, brief and plugin hashes, workflow journal, unsuccessful attempts and QA results. Do not select a better sample inside a cycle or recut the film. The QA renderer stays outside agent workspaces; the two comparator agents and their outputs remain unchanged. A later correction to a shared evaluator is applied to all frozen artifacts, not to their creating sessions.

## Separate technical and artistic judgments

1. Technical gate: each SVG parses and renders offline with self-contained vector geometry and required navigable destinations. The browser film builds from source, plays in a real browser, preserves full runtime/audio/controls, and its independent 16.2-s final MP4 has valid streams, frame count, motion, nonblank imagery and nonsilent audio. Record CTT Gate, route, Verify and Close status separately; `needs_review` or unfinished workflow remains partial, even when files pass QA.
2. Blind quality review: anonymize arm names; present all three SVGs for each subject at equal full and reduced sizes, and all three full motion clips with audio at the same timeline. Review map navigation, landmark legibility, composition, lighting and polish; review film storytelling, motion continuity, coherent lighting, transition, score relationship and fidelity to the existing film. Document pairwise ratings, rationale, artifact IDs and reviewer independence. Still frames alone do not decide film quality. The user may inspect artifacts and overrule the aesthetic call.
3. A *substantial* win is accepted only if **both** CTT SVGs are clearly preferred to **both** corresponding frozen SVG comparators, **and** its film is clearly preferred to **both** frozen film clips, with no technical/workflow regression. Close calls, mixed outcomes, ambiguous reviewer scores or a different main model are not evidence of plugin superiority. An unmatched model can show artifact quality, but not isolate a causal CTT effect.

If all conditions are not met and a concrete, generalizable plugin deficiency is evidenced, fix/test/review a CTT revision and run the next CTT-only cycle. Stop at five cycles, or sooner on a verified clear win or a blocker; never lower the rubric, hide failures, specialize the plugin to these subjects, or claim success by repetition. Publish progress commits on a development branch; promote verified plugin code and the complete honest comparison to `main` only after checks. The public README may link partial comparator artifacts before treatment succeeds.
