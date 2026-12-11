# Measurement corrections before another CTT comparison

The previous reports made causal claims that their evidence did not support. Their original text is
retained with correction notices. This note records the actual source and runtime checks that replace
those claims; it does not declare the goal complete or the revised workflow superior.

## 1. Three different time limits were conflated

All three benchmark profiles (`bmnonesol`, `bmspowersol`, `bmskillsol`) contained
`agent.run_budget_seconds: 1800`. The launcher recorded `--budget 5400` in its receipt but passed neither
`--run-budget` nor `--max-turns` to the Hermes child. The child inherited its own 1800-second budget and
200-iteration profile limit. The requested 100 turns existed only in the receipt.

The running source establishes:

- `agent/conversation_loop.py`, `RUN_BUDGET_WRAPUP_NOTICE`: after 80% of the internal run budget,
  instruct the agent to stop new discovery/verification and produce the final deliverable.
- `agent/chat_completion_helpers.py`, `cap_to_run_budget`: cap an implicit provider stale timeout to
  half the remaining internal budget, with a 60-second floor.
- `gateway/run_turn.py`, `_run_agent_start_turn_worker`: `gateway_timeout` is an inactivity watchdog,
  not a total wall-clock ceiling.

Actual profile logs corroborate the internal budget:

- r525 pelican: `Run budget wrap-up notice injected (budget=1800s, elapsed=1441s)`;
  its final text response arrived soon afterwards, with only four completed records.
- r525 village: wrap-up at elapsed 1536s, then five stale stream attempts at thresholds
  132s, 64s, 60s, 60s and 60s with approximately 112,488 context tokens.
- r525 harbour: wrap-up at elapsed 1595s; subsequent stale thresholds shrank to 60s.

These observations support a budget/timeout interaction. They do not prove a provider-wide outage,
a fixed 1950-second kill timer, or that every early final answer was voluntary workflow abandonment.
`WinError 10058` after the watchdog shuts down a socket is not independent proof the server caused it.

The global gateway timeout has been restored to its previous 1800s value. Only the three explicitly
used benchmark profiles now have `agent.run_budget_seconds: 5400`. The launcher explicitly supplies
`chat --oneshot --max-turns <requested> --run-budget <requested>` so the child and receipt agree.
A fresh gpt-6-luna-silicloud/ultra CLI smoke returned `OK` using both explicit limits. A full revised
round is still needed to verify long-run behavior; a smoke is not that verification.

## 2. A patch call is not necessarily an artwork repair

Reading assistant `tool_calls.function.arguments`, rather than counting tool-result names, shows
r524 village CTT's fourteen patch calls comprised twelve mission-file patches, one SVG patch and one
NOTES patch. None made two SVG patch calls. CTT looked once; none looked three times.

The earlier `1 look / 14 repairs` ratio is withdrawn. It counted planning and bookkeeping as edits to
the illustration. One coherent artifact-repair batch needs a fresh inspection; a numerical ratio of
unclassified tool calls does not establish visual verification.

Message indices are not elapsed time or allowed budget. Timestamp-based readings for the same sessions:

- none: first artwork write call about 296.5s into a 565.5s conversation (52.4% of that conversation).
- CTT: first artwork write call about 1329.5s into a 1478.7s conversation (89.9%).

CTT did build later and inspect fewer times. This supports investigating planning overhead, not the
claim that it spent exactly 83% of its allowed budget or had no time remaining under the stated 5400s.

## 3. The village comparison used a cropped CTT picture

All three files declare `viewBox="0 0 1200 800"`. CTT additionally declares fixed `width="1200"` and
`height="800"`. The earlier 600×400 viewport scaled responsive files but cropped this fixed-size SVG;
a higher device scale improved sharpness without increasing the visible document extent.

The three final files were captured in identical 1200×800 viewports. Ten fresh reviewers returned
valid JSON on anonymous A/B/C images without the mapping or author notes. CTT received four first-place
votes, `none` five and `superpowers` one. Their means are 4.60, 4.57 and 3.80 respectively. The earlier
single-rater ranking and all-topic win claim remain withdrawn; the large-margin rule is not met.
Missing artifacts remain missing, not losses in a completed three-arm visual comparison.

## 4. Rendering instructions contained an incorrect timeline recipe

Changing SMIL `begin="0.37s"` delays the animation; it does not seek to that phase. The replacement
recipe pauses the loaded SVG and calls `setCurrentTime`, with an explicitly controlled motion preference.

Exercised on the unmodified r525 pelican: sampled t=0, 0.37 and 0.83 seconds in one browser session,
with `prefers-reduced-motion: no-preference`; all three captures had different SHA-256 digests.
This establishes distinct sampled frames, not biomechanical correctness or aesthetic quality.

Assertions that virtual-time flags always deadlock SMIL and that headless mode always sets reduced
motion are withdrawn. Capture failures need observed diagnostics; preferences must be measured or set.

## 5. Guidance contradictions were real, but earlier fixes added more

The entry skill still described old row numbers and heading-only checkpoints, conflicting with the
selected workflow. The input-review page both capped at two rounds and suggested a third. The
build-write page jumped directly to output review despite its workflow placing verification first.
Those instructions have been aligned in place, without a code gate or a new state machine.

Shared guidance no longer carries task-specific failed bicycle examples, benchmark tables mistaken
for universal thresholds, or a looks/patches counter that includes mission edits.

## Next acceptance

Freeze corrected source, run one fresh CTT arm with actual 5400s/100-turn settings, read real hierarchy
selection, every mandatory record, both independent reviews and final artifact evidence. Preserve any
partial result. Then obtain the remaining same-condition comparators and repeat the three-topic panel.
The standing goal remains unmet until all four requested conditions are supported, including the final
CTT-guided performance-improvement task.
