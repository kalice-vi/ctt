# Review: how to run an objective review

Read this when an artifact exists and before you claim the work is done.

## Confirm against the actual criteria

Confirm scope, claim support and residual gaps against each actual user criterion and the
final artifact. Look for a plausible disconfirming case even after tests pass; a checked
procedure is not necessarily a successful user outcome.

On substantial work, trace the whole chain: criterion -> actual observation -> concrete
weakness or evidence-backed no-change -> bounded repair -> fresh observation of changed
bytes. A review comment or a passing syntax check cannot itself prove the user's perceived
quality.

Distinguish essential repairs from optional polish. Stop only when the real outcome is
supported, or the remaining gap is reported honestly.

Repair only defects you can name from the evidence: if a part already meets the criteria,
leave it unchanged. Gratuitous edits to a passing artifact are a regression risk.

A claim that a measurable defect class is absent needs the measurement output, not an
impression from looking.

Refuse to certify unavailable evidence: label the affected criterion unverified and blocking
if essential, then list a permitted alternative check or the exact unblock condition.

## Two reviewers, two different questions

An **input reviewer** checks the plan before any artifact exists; its findings are about
criteria. An **output reviewer** checks the finished artifact; its findings are about the
artifact. Neither substitutes for the other.

Give the output reviewer: the brief verbatim, the approved plan including the Tier 3 items
the user accepted, and the artifact with rendered evidence — images for stills, the running
page or player for interactive work. Never your notes, the plan commentary, or any earlier
review.

Then prompt it verbatim, after those inputs. The sentence stays in its original Vietnamese:

    Không bắt buộc nhưng nếu có thể thì bạn hãy thêm tiêu chí cho tầng 1 và
    tầng 2, hãy khách quan, cầu toàn nhất có thể, nhưng mục đích là để task
    tốt hơn chứ không phải chặn hẳn tiến trình task.

It may add criteria, never modify or remove one already agreed. Grade Tier 3 only for the
items the user approved; an unapproved item is not a defect.

Split its additions into two lists, or the loop never converges:

- `apply_now` — criteria derivable from the brief and the approved plan. These judge this
  artifact.
- `carry_forward` — good criteria invented while looking at this artifact. Record them for
  the next run; they do not fail this one.

A reviewer that sees the artifact and only then writes the criteria has moved the goalposts.
The split is what keeps "add criteria" from becoming "fail forever".

## Keep the reviewer read-only

Make it answer in structured findings: what it saw, where (coordinates, frame or metric),
which criterion breaks, severity (blocking or polish), and a final PASS / PASS WITH POLISH /
FAIL.

Ask it to assume failure, to look for the disconfirming case before granting a pass, and to
report anything that feels wrong but is uncovered as a candidate criterion with a reason —
instead of inventing a requirement.

The builder must answer every finding — repair, or rebut with evidence — and may keep a
revision only if the findings strictly decrease; otherwise restore the previous snapshot.
