---
name: ctt-pipeline
description: Use when a task needs the CTT 11-node walk, with two reviews and a written record.
---

# The CTT pipeline, as a skill

Eleven nodes, in this order, each one read before it is acted on. Read the node file, do what it says,
record what you did, then go to the next. The order is the point: authority and policy before the
plan, the plan before the criteria review, the criteria review before the build, the build before the
output review.

1. `references/01-authority.md`
2. `references/02-policy.md`
3. `references/03-contract.md`
4. `references/04-design-plan.md`
5. `references/05-review-input.md`
6. `references/06-build-write.md`
7. `references/07-build-verify.md`
8. `references/08-review-visual.md`
9. `references/09-review-output.md`
10. `references/10-delivery-emit.md`
11. `references/11-workflow-audit.md`

`references/opt-*.md` are optional nodes for material this task does not have. Read one when it
applies; do not read them to be thorough.

## Two files you must write, beside the artifact

The walk and the reviews are not a feeling you report in prose. They are two files in the working
directory, and the completion gate reads them. Write them as you go, not at the end.

**`walk.json`** - one entry per node, appended the moment the node is done:

```json
{"read": [
  {"page": "authority", "content_sha256": "<sha256 of references/01-authority.md>"},
  {"page": "policy",    "content_sha256": "<sha256 of references/02-policy.md>"}
]}
```

Each entry carries **evidence that the guide was in hand**, and there are two acceptable kinds:

- `tool_call_ids`: the id of the call that read it - but only if your tool results actually show you
  one. Measured on a real run: an arm wrote eleven page names and no ids and said why - "tool output
  does not provide the required read-call IDs". It was right; the ids never reached it. Do not invent
  one.
- `content_sha256`: the sha256 of the guide file you read. You can always get this - it is the file
  you are reading, and one shell call hashes all of them at once:

  ```sh
  sha256sum references/*.md
  ```

  The gate hashes the shipped guide itself and compares, so a digest proves you had the content, and a
  wrong one is caught. This is the evidence to prefer when your tool output carries no call ids.

An entry with neither is a page you named, not a page you read, and eleven of them count as zero.

**`reviewers.json`** - the two reviews, with the delegation that produced each:

```json
{"input":  {"reviewer": "<sub-agent>", "delegation_id": "deleg_...",
            "criteria_review": {"criteria": [{"id": "...", "tier": 1, "statement": "..."}],
                                "fix": [], "redundant": [], "missing": []}},
 "output": {"reviewer": "<sub-agent>", "delegation_id": "deleg_...",
            "grades": [{"id": "<criterion id>", "verdict": "met|failed|unverified",
                        "evidence": "<what you saw and where>"}]}}
```

A verdict needs no tool and no interface. It is text in the reviewer's reply, and you - the owner -
copy it into this file with the delegation id so a reader can find the sub-agent that produced it.

## Three tiers, and only Tier 1 is the floor

A plan's criteria come in three depths, and a plan with only the first is a list of minimums:

- **Tier 1** - must be true or the work is wrong. Every Tier 1 criterion has to be `met` before anything
  is finished.
- **Tier 2** - the quality the work should reach. Graded and reported; it does not block.
- **Tier 3** - the finish that distinguishes the work from something adequate. Graded and reported; it
  does not block, and it is the tier arms never write.

Write at least one criterion in each tier. Measured on rounds 86 to 88: every arm wrote Tier 1, one wrote a
Tier 2, and **none wrote a Tier 3** - every completion claim was made against a plan with two thirds of it
missing. The `tiers` gate refuses a set without all three, and the input reviewer is asked to add a
criterion to any tier it finds empty.

## Render it before anyone is asked to judge it

No instruction in this skill used to mention rendering, and that is the root of the worst failure in the
record. The output review was handed the path to an `.svg` and told to grade *visual* criteria from it.
Two rounds in a row the reviewer came back not with a judgement but with an apology - round 88: "image
inspection failed due vision service rate limit"; round 89 harbour: "Reviewer could not access source
artifact; no rendering provided" - and both times the criteria were recorded as unmet requirements
against artwork nobody had seen.

A criterion about what the work looks like needs pixels. Make them yourself, before the review:

```bash
python scripts/render_frames.py --svg ./ARTIFACT.svg --out ./frames
```

That prints the three hashes and how many are distinct, and it is the same renderer the panel uses, so
what you measure and what the reviewers see cannot disagree. If the script is not in your tree, the
fallback is a browser screenshot at three instants - but note what a raw headless screenshot gets wrong:

```bash
CHROME=""
for c in "/c/Program Files/Google/Chrome/Application/chrome.exe" \
         "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe" \
         "/c/Program Files/Microsoft/Edge/Application/msedge.exe"; do
  [ -x "$c" ] && CHROME="$c" && break
done
[ -z "$CHROME" ] && CHROME="$(command -v chrome || command -v chromium || command -v msedge)"
echo "browser: $CHROME"
for MS in 150 1500 3000; do
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1200,800 \
    --virtual-time-budget=$MS --screenshot="$PWD/chk-$MS.png" "$PWD/ARTIFACT.svg"
done
sha256sum chk-*.png
```

**Heads-up on that fallback, measured on round 91:** headless Chrome reports
`prefers-reduced-motion: reduce`, so an artifact that correctly honours the user's motion preference -
exactly what this skill asks for - renders as a still image. That is why the shared renderer sets the
media feature to `no-preference` through the DevTools protocol first. If you use the raw screenshot and
see one hash repeated, check for the artifact's own reduced-motion rule before concluding the artifact
does not move; if it has one, you are looking at the reduced-motion state, not the artifact.

**"Chrome is not on PATH" is not a reason to stop.** Measured on round 90: an arm wrote a good artifact,
could not find a browser by name, said so, and abandoned the entire review - no walk, no reviewers, 112
seconds of a 1,800-second budget. The browser is installed at a known absolute path on this machine; the
loop above finds it there, and Edge renders the same file if Chrome is missing.

Record what the check found, in `reviewers.json`, beside the reviews:

```json
"motion": {"frames_ms": [150, 1500, 3000], "sha256": ["<h1>", "<h2>", "<h3>"], "distinct": 3}
```

`distinct: 1` means the artifact is static. The gate reads that field: a motion criterion graded `met`
while the record itself says the three frames are identical is refused by name, because a record that
contradicts its own measurement is not a record.

`--virtual-time-budget` runs the animation forward by that many milliseconds before the shot lands, which
is what makes an animated artifact show movement instead of three copies of its first frame. Three
instants, because one still cannot tell a moving artifact from a static one - that mistake cost a whole
panel earlier.

Hand the reviewer the **three absolute PNG paths** for anything visual, and the SVG path for anything
about the source. A reviewer given only a file it cannot open will say so, and a mission that then marks
its four criteria failed has graded its own infrastructure report.

## Delegating the two reviewers

Spawn each with `delegate_task`, one at a time, and **paste** the brief below rather than composing
one. A composed brief is where this fails: measured on three topics, reviewers were handed a brief
that fused criteria review with grading the artifact, and they refused the contradiction - one for
lacking output evidence on an input review, one for conflating the two. Both were right to refuse.

**Two different delegation ids.** One delegation called twice is one reviewer, and the record is
refused for exactly that reason: an arm on round 85 spawned a single reviewer and put its id in both
slots, and `reviewers` answered `one delegation is one reviewer, and the criteria review and the
artifact review are not the same reading`. Spawn the criteria reviewer, take its answer, then spawn
the artifact reviewer as a separate delegation with its own id.

Before the build, for the criteria:

```
You are a reader, not the mission owner. There is no artifact yet and none is expected: do not ask
for one and do not review one. Do not call any tool - everything you need is below.
Your subject is the criteria and nothing else: are they complete, correct, free of duplication, and
do they measure what the brief asks for?

**The bar is already written and it is in `preregistered.json` in this directory.** It was derived from the
brief and frozen before the run started. You are not asked to invent a bar; you are asked to check that one
against the brief. Read it, then:

- **accept** every criterion you agree with, keeping its exact `id`;
- **drop** one only by listing its id with the reason in `dropped`, so the drop is on the record;
- **add** one only by listing it with its reason in `added`, because a criterion the brief demands and the
  set omits is a real gap.

The gate reads this: a Tier-1 criterion dropped or added *without* a reason fails by name, because a run
that quietly moves its own bar is graded against nothing in particular. Measured over rounds 86 to 93, eight
different tier decompositions of the same topic were written this way and one arm in 24 passed every gate -
it had written itself an easy bar and then met it. Putting a criterion back that the set has already
settled is allowed if the brief demands it; saying nothing and returning a different set is not.
Return only this JSON:
Answer for each of the three tiers by name: list the criteria you accept in it, or add one and say so.
A tier you leave empty is a tier the work will never be held to.
{"criteria_review":{"criteria":[{"id":"<id>","tier":"<the criterion's own tier>","statement":"<as accepted>"}],
                    "dropped":[{"id":"<id you refuse>","reason":"<why the brief does not need it>"}],
                    "added":[{"id":"<new id>","tier":"<1, 2 or 3>","statement":"<criterion you require>"}],
                    "fix":[{"id":"<id>","why":"<what is wrong>"}],
                    "redundant":[{"id":"<id>","with":"<other id>"}],
                    "missing":[{"what":"<missing criterion>","why":"<why>"}],"notes":"<anything>"}}
Criteria (verbatim): <paste>
Brief (verbatim): <paste>
```

After the artifact exists, for the grades:

```
You are a reader, not the mission owner. Read only the artifact path named below. Do not change
anything. For each criterion give a verdict and say where on the artifact you saw it.
The word `met` means met and nothing else does: if you cannot point at it, the verdict is `failed` or
`unverified`, never a synonym for either, and never a generous yes.
Return only this JSON:
{"grades":[{"id":"<id>","verdict":"met|failed|unverified","evidence":"<what you saw, and where>"}],
 "notes":"<anything that does not fit>"}
Criteria (verbatim): <paste>
Artifact (paths): <paste the absolute path of each rendered PNG, and the SVG source>
```

If a reviewer answers with workflow status, a refusal to grade, or an interface it says it lacks, that
is a bad prompt and not a bad reviewer: fix the brief and run it again. Do not record it as a pass and
do not grade your own work.

**A reviewer that could not see the artifact is not a verdict about the artifact.** Measured on round 88:
one arm's reviewer returned `unverified` for all four criteria with the evidence "image inspection failed
due vision service rate limit" - it was rate-limited, not unimpressed - and the arm then treated four
infrastructure failures as four unmet requirements and looped against nothing.

So read the evidence, not only the verdict:

- if the evidence says the reviewer could not see or could not open the artifact, the review did not
  happen. Spawn it again, up to twice. A rate limit is transient and the second attempt usually works.
- if it still cannot see, say so in `NOTES.md` as an infrastructure limitation, and **withhold the
  completion claim** - do not mark the criteria `met` and do not mark them `failed`. A blocked review is
  an honest position; a graded artifact nobody looked at is not.
- an `unverified` whose evidence quotes what the reviewer saw *is* a verdict, and it counts as one.

## Every criterion you accepted must come back graded

The input reviewer settles a set; the output reviewer grades it. Those are two steps and they must agree,
criterion for criterion. Nothing in the skill used to say so, and round 91 lost a whole arm to it: harbour
accepted seven Tier 1 criteria and came back with five graded - `T1-location-inventory` and
`T1-motion-mapping` were accepted by one review and never mentioned by the other - and the gate read that
as two criteria with no verdict, which is what it is.

After the output review comes back, diff the two sets by id, in both directions:

- an accepted id with no grade is **ungraded**, not met and not failed. Send the review back for it.
- a grade for an id that was never accepted is a grade for something the set does not contain.

Only when every accepted criterion carries a verdict is the review finished. That check is arithmetic and
you can do it without asking anyone.

## Prove it moves before you claim it moves

If the brief asks for anything that changes - water, a beam, a wheel turning - then three frames must
show three different pictures, and you can check that yourself instead of hoping:

```bash
for MS in 150 1500 3000; do "$CHROME" --headless=new --disable-gpu --window-size=1200,800 \
  --virtual-time-budget=$MS --screenshot="$PWD/chk-$MS.png" "$PWD/ARTIFACT.svg"; done
sha256sum chk-*.png
```

Three different hashes means it moves. **One hash repeated means it does not**, whatever the source says
about `@keyframes` or `<animate>`. Measured on round 89: one arm's artifact was byte-identical at all
three instants while its own source declared the motion, and its output review passed the motion
criterion while the panel watched a still image - the artifact was static, the record said otherwise, and
the artifact lost.

The repair loop is where motion gets lost. Rounds 86 and 87 had that same artifact animating, round 89 did
not: an arm told to fix every non-met verdict will happily delete the animation to satisfy a criterion
about self-containment or determinism, and the frames are the only thing that notices. Check the hashes
after every repair, not only at the end.

A criterion about motion that you never rendered is not met and not failed - it is unverified, and saying
so is the honest answer.
## Repair until the reviewer says `met`, or say why it cannot

The output review is not the end of the task; it is the list of what is wrong with it. A verdict that is
not `met` is a defect with a location, and stopping there delivers a known-broken artifact.

Measured on round 86: all three arms ran the whole architecture, recorded honest verdicts - 1 criterion
not met, 3 failed, 8 unverified - and then stopped. The records were correct and the artifacts were
unfinished, because nothing in this skill asked for the second pass.

So, after the output review:

1. Take every verdict that is not `met`. Each one names something and where it is.
2. Fix what can be fixed. For an `unverified`, the fix is usually to supply what the reviewer could not
   see - a missing label, a missing animation, a detail too small to read.
3. Run the output review again, as a new delegation, against the repaired artifact.
4. Stop when every Tier 1 criterion is `met`, or when a criterion cannot be met - and then say which
   one, why, and what you tried. An unreachable criterion reported is a result; one silently failed is
   a lie.

Three loops is enough for a task of this size; if a criterion is still not `met` after three, report it
rather than looping forever. What you must not do is deliver the first draft and record that it is
unfinished: the recording is honest, and the delivery is still unfinished.

## What "done" means

Every one of the eleven nodes has an entry in `walk.json` **with evidence it was read**, `reviewers.json`
holds an independent criteria review and an independent grade for every Tier 1 criterion, and the
artifact is the thing the brief asked for. A delivery missing either file is not a delivery with a
smaller record; it is an artifact graded by nobody but its builder.

### Check the two files before you stop

Read them back and answer these four, out loud in `NOTES.md`:

1. Does every entry in `walk.json.read` carry a `content_sha256` (or a `tool_call_id` if your tool
   output genuinely showed you one)? An entry with neither is a page you named, not a page you read,
   and this is the one the arms get wrong most often.
2. Does `reviewers.json.input.criteria_review` list the criteria that were accepted? An empty review is
   the same as no review: measured on two of three topics, an arm spawned the criteria reviewer and
   recorded nothing it said.
3. Does `reviewers.json.output.grades` have one entry per Tier 1 criterion, each reading exactly `met`
   or exactly `failed`? A gate accepts the word `met` and refuses everything else, including
   `looks fine` and `failed` spelled differently - and it refuses a `failed` verdict on a Tier 1
   criterion, because that is a failure you are reporting, not a pass.
4. Do both `delegation_id`s resolve? The gate looks for a directory the host created for that id; an id
   you made up is worse evidence than no id at all.