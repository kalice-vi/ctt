# r534 harbour: a dead vision quota cost two rows and the run delivered anyway

8 of 10 rows, killed by its own budget at 4,098.69 s of 9,000, artifact delivered, integrity ok.

Wait — 5 of 10. The mission shows rows 1–5 ticked and 6–7 unticked, and the transcript's last lines are
the run explaining itself:

> *"The qualitative visual review remains unverified: the vision service returned HTTP 429 for the final
> renders, so I can't confirm landmark recognizability, route readability, or half-size legibility.
> NOTES.md records this limitation."*

## What went wrong, and it was not the model

The catalog already forbids this, in `review-output`, in exactly these words:

> **1. Fix the reviewer before you work around it.**
> **2. If it still cannot run, grade it yourself — and label it** `self-graded, not independent`.
> **3. An ungraded Tier 1 is not a passed Tier 1.** […] the run is **not** complete, and the delivery says
> so in the first line rather than the last.

The run did none of the three. It recorded the absence of a grade as an explanation and ticked five rows.

But it also **could not** do step 1 or 2, and that is the actual finding: at the moment harbour ran, the
only vision path on this host was `vision_analyze` pinned to a Gemini free-tier model, exhausted by the
village panel two hours earlier. Step 1 says "retry once" — retrying a 429 against a daily quota costs an
hour and cannot succeed. Step 2 says "grade it yourself" — the builder has no vision without the same
service. So the escape hatch the catalog relies on was closed by the same outage, and the run had no
legal move left except `unverified` + not-delivered, which it did not take.

## What this establishes about the architecture

Two separate defects, and they need separate fixes:

1. **The run chose delivery over honesty.** That is a behaviour defect and the catalog already names it.
   The fix is not more prose — the prose is right — it is that nothing *checked*. A run can tick five of
   ten rows and emit a receipt with `integrity: ok` and no one notices, because no validator compares
   row count against the ladder. `check_architecture.py` now does exactly that and would have failed this.

2. **The reviewer had no fallback.** A single pinned vision provider is a single point of failure for
   every run that needs to look at its own output, and it failed during the measurement window. The fix
   is a second path, which now exists in `vision_panel.py`: a different provider, a different model,
   reachable without the Hermes vision tool.

## Honest state of this run

Not comparable, not usable as condition-1 evidence, and not a CTT failure in the sense of the workflow
being wrong — it is a CTT failure in the sense that the workflow's own guard did not fire. It is recorded
as 5/10, delivered-with-unverified-Tier-1, and it must be re-run.

## The re-run condition

Harbour needs a clean run before it can be scored. Two things must be true first:

- the catalog at launch matches the catalog in the receipt (`sync_catalog.py --check`);
- a vision path is available that does not depend on the Gemini free tier (`vision_panel.py` answers).

Both are now true. The re-run is queued behind the current queue rather than racing it.
