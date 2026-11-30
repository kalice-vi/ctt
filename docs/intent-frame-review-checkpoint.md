# Intent-frame review checkpoint — not approved for installation

This development branch is **work in progress, not a release or benchmark treatment**. The corrected HTML-only Hermes-only and Superpowers comparators are frozen and linked from the public CTT README; no CTT creative iteration has been run. The original provider-failed comparison remains historical and is not scored.

The parser/source revision at SHA-256 `ctt_intent_frames.py=5bbc3308afb4ce4934140f55b98adcecd873ff67dfa417a67403f9f74a437009`, `ctt_workflow_service.py=5ba71223f9be9be7bbcd83ca8deee946ee8c42af5b0fdb314eda2a4f0ae3bd00` passed the bounded per-file suite (**90 files, 664 tests, zero failures/timeouts**, receipt `film-video-benchmark/ctt-suite-frames-v4-per-file.jsonl` in the local benchmark workspace). Independent adversarial review of those same source bytes nevertheless returned **`passed=false`** (`ctt-independent-review-frames-v4.json`). Its seven new examples were then reproduced as actual packet misroutes, committed as RED tests in `a501abd`; the current tests therefore fail by design until repaired. The review's custom probes were blocked, so its predictions alone were not treated as execution evidence.

Current failure classes cross task domains, not benchmark subjects:

- Code-file edits can be overridden by education or incidental research nouns; an incidental path extension can instead override a document target.
- Explanatory or sample instructions can become independent work after semicolons or `then`, while genuine commands must be kept outside example scope.
- A delivered format can be lost to a later explanatory format or to an earlier working artifact (`deliver CSV`).
- Raw helper labels and sanitized decision packets must agree **without** leaking private path text. The previous policy redaction removed explicit targets; raw classification can overreact to incidental paths.
- Separate pre-existing defense-in-depth concern: receipt-level `needs_review` and confidence checks in `_check_choice` deserve their own test/fix; the bundled canonical helper already guards its own response and no bypass has been demonstrated.

**Release gate remains closed:** redesign the action/target/format scope representation without one-off Tea Ride/village/city keywords; run all packet/direct-helper RED cases, full final-hash suite, package/privacy/doctor checks, and independent adversarial review on the **same exact bytes**. Do not install a rejected revision or launch CTT film/SVG treatments until those gates pass. A green suite on superseded source hashes is archival evidence, not current approval. The maximum of five CTT-only creative cycles remains unspent.
