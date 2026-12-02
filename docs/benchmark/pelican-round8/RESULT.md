# Round 8: identical guidance, two delivery mechanisms, opposite outcomes

Two arms, same brief, same model, same provider, same ceilings, same working-directory shape.
The only difference is how the thirteen node guides are delivered.

**Arm A — `pelican-ctt`.** The CTT plugin live: skill, system prompt section, `ctt_workflow`
tool, thirteen-page markdown catalogue, workflow negotiated through the runtime.

**Arm B — `pelican-none-md`.** Profile `bmnonesol`: no plugin, no CTT tool, no skill. The same
thirteen `guide.md` files copied into the work directory as `01-authority.md` … `13-delivery-emit.md`,
plus a `WORKFLOW.md` index that states the total and the order. Nothing enforces anything.

## Result

| | Arm A (CTT machinery) | Arm B (plain files) |
|---|---|---|
| gates opened | 2 (`root → app-development → build-app`) | n/a |
| workflow chosen | `build-app` | n/a |
| **step guides read** | **1 of 13** | **13 of 13** |
| elapsed | 133.9 s | 155.7 s |
| `index.html` | 4,430 B | 5,785 B |
| `NOTES.md` | 0 B (empty) | 1,495 B |
| motion energy | 4.78 (r6) | 1.34 |
| loop seam | 0.07 (r6) | 1.13 |

Arm B read all thirteen, in order, verified from its own message store — each `read_file`
result begins `# Step N of 13: <node>`:

```
Step  1 authority    Step  6 build-write        Step 11 review-visual
Step  2 contract     Step  7 build-verify       Step 12 delivery
Step  3 design-plan  Step  8 test               Step 13 delivery-emit
Step  4 design-visual Step 9 test-unverified
Step  5 design-projection Step 10 review-process
```

Eighteen step-file reads total: the full thirteen once, then five re-read during the build.

Arm A on the same round opened the gates and read one page, `01-contract`, then wrote 4,430 B
of HTML and an **empty** NOTES.md (0 bytes) — and its previous attempt in this round read zero
pages and produced a 4,430 B file with no notes at all.

## What this proves

The machinery is not what carries the guidance. The text carries it, and the text works — when
it arrives as files the driver reads in order, with a visible count and a stated total.

CTT's runtime has strictly more information than Arm B's flat files: it knows `index`, `total`,
`terminal`, and it emits a `next` string that says in words that the page is not the last and
that closing early is refused. Arm B's files have none of that except a heading. Arm B complied;
Arm A did not.

So the failure is not the guidance, not the catalogue, not the wording, and not the missing
instruction. Three rounds of removing CTT obstacles (round 3 refusal, round 5 required argument,
round 6 positional placement) moved the arm from zero calls to two gates and one page, and it
stops there every time. The cost is in the indirection: the driver will walk a directory of
files it can see, and will not walk a state machine it has to ask.

## Consequence for the goal

Condition 1 — beat both comparators — fails. Arm B, with less machinery, produced more content
(1,495 B of notes against 0 B) and a lighter-motion scene; Arm A produced more motion on a
bicycle with no fork, no saddle and no chain.

Condition 2 — three tiers plus reviewer in and out — fails. Arm A enters the tiers and reads one
page of thirteen; no `next`, no `review`, no `close`. Arm B completes all thirteen steps but has
no runtime to record a close, so it cannot satisfy "the architecture runs" in the sense the goal
means either.

Neither arm closes the goal. But the experiment isolates the cause: CTT's guidance is good
enough for a plain-file driver to finish, and CTT's own runtime is what prevents it.

The next step is therefore not more guidance. It is to make the runtime deliver the node text
the way the flat files do — one page per call, with the page content and its position as the
whole payload, no menu, no selection, no state machine in front of it — or to accept that this
driver cannot hold a multi-page obligation through an indirection and pick a different one.
