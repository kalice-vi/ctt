# Round 524 village, corrected blind panel: 10 independent reviewers

This replaces the single-rater ranking in `round524-matrix.md`. That ranking was made on a cropped
CTT image: all three files declare `viewBox="0 0 1200 800"`, but CTT also declares fixed
`width="1200" height="800"`, so the 600×400 viewport scaled the responsive files and cut the CTT one.
A higher device scale sharpened the same crop.

## Method

- All three artifacts captured in identical 1200×800 viewports, scale factor 1, one browser.
- Letters randomised from seed 62719; mapping kept in a separate directory and never given to a reviewer.
- Each reviewer received the three full images and the public brief only — no author notes, no arm
  names, no tools. Ten isolated children, one model (`gpt-6-luna-silicloud`), all ten returned valid JSON.
- Scale 1–5 per axis. Decision rule declared before the panel: CTT must be ranked first by at least
  7 of 10 **and** lead the next arm's requirements mean by at least 1.0.

## Result

Mean scores across the ten reviewers:

| arm | requirements | craft | inspection | mean |
|---|---|---|---|---|
| **three-tier (CTT)** | 5.00 | 4.70 | 4.10 | **4.60** |
| none | 4.90 | 4.70 | 4.10 | 4.57 |
| superpowers | 3.90 | 4.10 | 3.40 | 3.80 |

First-place votes: **none 5, three-tier 4, superpowers 1**.

## What this says

**Condition 1 is not met.** CTT's mean is 0.03 above `none` and it was ranked first by 4 of 10, not 7.
The rule required a 1.0 requirements lead for a reason: a 0.03 gap on a ten-reviewer panel is not
distinguishable from noise, and five reviewers put another arm first.

**The earlier conclusion was wrong in both directions.** The old single-rater panel said CTT lost
badly (8.33 vs 8.67) — it was grading a cropped image. The corrected panel says CTT and `none` are
statistically level, with `superpowers` clearly behind both.

**What CTT does not get.** It shows no quality advantage to justify spending 2–6× the wall clock. On
this topic, with this model, the guidance layer is producing artifacts a reviewer cannot tell apart
from an untreated session's — while `none` used roughly a sixth of the time.

**One thing it does separate on.** `superpowers` is measurably worse on requirements (3.90) and on
inspection (3.40) — 6 of 10 reviewers placed it last. Whatever the superpowers bundle does, on this
task it does not help produce a better map.

## Caveat that is not small

This panel grades the r524 CTT artifact, and that artifact was produced by a run that completed only
3 of 10 rows, never reached `build-verify`, never had its output independently reviewed, and was
written under a hidden 1,800-second internal budget. It is not evidence about the workflow as it now
stands; it is evidence about that one artifact. Condition 2 fails for it outright.

The fresh run (r527) is the first with the budget propagated to the child and the corrected guidance.
The same panel must be run against it before any claim about the workflow is made again.
