# The loop, and where it is

The standing instruction, verbatim in intent:

> after the bench finishes, loop the procedure: spawn 10 sub-agent reviews (to surface every lingering
> defect) -> fix -> bench, until the goal is met. At most 20 loops.

So each loop is: **bench -> 10 independent defect reviews -> fix -> bench**, and the loop ends only when
the goal's four conditions hold or the count reaches 20.

## What counts as a defect, and what does not

A finding counts when it names a file and a line and says what goes wrong. "This could be cleaner",
"consider adding tests", and "the design might not scale" are not defects and are returned to the
reviewer. So is anything a gate already reports by itself - the loop exists to find what the gates and
the reviewers have both missed so far.

## The four conditions, as the loop's exit

1. the CTT artifacts are notably better than the other arms', on a blind review that cannot see which
   is which;
2. the three tiers ran, with an input reviewer and an output reviewer, both recorded;
3. no structural defects and no serious defects remain;
4. the CTT workflow itself was used to improve the speed and completeness of the work, and that run
   passed.

Condition 4 cannot start before 1-3 hold. Claiming it out of order is the one thing this loop must not
do, because it is the condition that says the whole thing works.

## Loop log

Every loop appends a section: what the bench showed, what the ten reviews found, which findings were
accepted and fixed, which were rejected and why, and the commit that carries the fixes. A finding that
is rejected needs a reason with evidence, not a preference - and a finding that is accepted and not
fixed needs the same.

### Loop 1 - the first `cttskill` arm, and what it settled

`village-cttskill` finished in **277.39 s** with an 10,712 B artifact, and wrote both record files
itself, as the skill told it to:

```
walk.json        11 entries        tool_call_ids: 0 of 11
reviewers.json   input  reviewer "independent sub-agent"  delegation deleg_3219af78  criteria 0
                 output reviewer "independent sub-agent"  grades 3
```

and the gates read that:

```
pages      fail - 11 transitions carry no tool_call_id
tier1      fail - no input reviewer's criteria_review
reviewers  PASS - two separate reviewers, both with a resolvable delegation id
```

Put beside the plugin arm, which has run eleven times across six rounds:

| | plugin arm | skill arm |
|---|---|---|
| finishes inside the budget | never (all 1800 s, killed) | **277 s** |
| two independent reviewers, ids resolvable | never | **yes, first time** |
| pages with the call that read them | yes, when the walk is read from the mission store | no - page names only |
| an accepted criteria review | once (pelican r80, input PASS) | no |

Each approach gets a different half right and neither has both. The skill arm did the half the plugin
never managed - two real delegations - in a sixth of the time. What it lost is the half the plugin
records automatically: the call id behind each page, and the criteria the input review accepted.

That is a text defect, not an architecture defect, and it is the exact shape of fix this loop exists
to make: the SKILL.md already says to record the id and to paste the criteria review, and the arm
recorded page names and an empty review. Vague-followed instructions are the defect.

### Loop 1 - in progress

- bench: round 81, running (`proc_e23e95fafac5`). Contrast arms finished in ~166 s each; the three
  `cttskill` arms are the test, since the plugin arm cannot finish inside 1800 s and the skill arm can.
- the ten reviews: dispatched against the current state, read-only, each with a distinct scope. The
  scopes are stable while round 81 runs, so the hunt does not depend on its result and is not wasted by
  a moving target.
- fixes: none yet.
