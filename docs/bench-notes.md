# The open-page note states the goal, not the position

The note used to carry a page/criteria/review **count** behind `CTT_BENCH_PROGRESS=1`:

    Page 4 of 8. Still to read: build-write -> review-output.
    Criteria recorded 3 (tier 1: 2, tier 2: 1). Reviews recorded 0 of 2.

That switch is gone. A count answered *where am I* and never *what do I still owe*, so a run that
opened one page and wrote the artifact looked finished from the inside - four benchmark rounds
ended exactly there. The note now states the internal goal on every turn, without a switch:

    Page 4 of 8. Still to read: build-verify -> review-output -> delivery-emit.
    Tier-1 criteria 1 of 2 met. Tier-1 still unproven: render-shown.
    Tier-2 criteria 0 of 3 met. Tier-2 still open: motion, a11y, contrast.

## The goal

Three parts, in the order that matters:

1. **Pages.** Every page the plan declares has been opened. Distinct pages: re-reading one page is
   not progress.
2. **Tier 1.** Every tier-1 criterion has a recorded verdict. These are the criteria that make the
   artifact count at all, so an unproven tier-1 keeps the goal open no matter how finished the
   artifact looks.
3. **Tier 2.** As many as the artifact honestly carries. The goal is **never** blocked on reaching
   all of them - a goal that demands every optional criterion trades an honest artifact for a
   filled checklist.

The goal is met when pages are done and tier-1 is clear. Tier 2 is then optional depth.

## Where verdicts come from

Verdicts are read from `verification.checks[]` - the one place a verdict is recorded - so there is
no second bookkeeping store to drift. A check settles a criterion only when it names it:

```json
{"criterion_id": "render-shown", "verdict": "pass", "source_tool_call_id": "call_..."}
```

A check recorded before that link existed carries no criterion id and settles nothing: the verdict
was written and nothing could tell which criterion it answered. That is why the note names the
unproven ones explicitly and says to send `criterion_id`.

## Nothing refuses work

The note states what remains and stops naming further calls once the goal is met. It never blocks a
turn and never asks for permission - Hermes' own goal loop remains the mechanism that keeps a run
alive across turns.
