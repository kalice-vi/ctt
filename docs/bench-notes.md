# The progress count in the note is a benchmark stand-in

`CTT_BENCH_PROGRESS=1` turns on a page/criteria/review count inside the open-page note:

    Page 4 of 8. Still to read: build-write -> review-output.
    Criteria recorded 3 (tier 1: 2, tier 2: 1). Reviews recorded 0 of 2.

It is **off by default** and belongs to the benchmark only. Hermes already has the real mechanism
for continuing a stopped run: a persistent goal, judged after each turn by an auxiliary model, whose
continuation arrives as an ordinary user message. That needs more than one turn, and the benchmark
arms run `hermes chat --oneshot`, so the goal loop cannot be measured there. The count is the
nearest single-turn equivalent: it restates the position on every tool call and leaves the decision
to the model.

When an arm can run multi-turn, prefer the goal loop and leave this switch off.
