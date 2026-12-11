# The 1,950-second wall

> **Correction: the causal conclusions below are withdrawn.** The profiles supplied an
> internal `agent.run_budget_seconds: 1800` even when the harness receipt said 5400.
> This produces a wrap-up instruction at 80% and caps implicit provider stale timeouts.
> `agent.gateway_timeout` is an inactivity watchdog, not the wall-clock ceiling asserted here.
> See `measurement-corrections.md` for source-backed evidence. Original text is retained for audit.

Five CTT runs died with `returncode 2` and `no_artifact_written`. Every one reported the same message:
`Provider has been unresponsive (no response received) for 5 consecutive stale attempts`. Read
individually that reads as a flaky provider. Read together with the elapsed times it is not.

## The distribution

Every genuine run under the current harness (r512 onward, `timeout: False` in the receipt):

| outcome | n | elapsed range |
|---|---|---|
| artifact produced | **12** | 303 s – **1,676 s** |
| killed, no artifact | **5** | **1,948 s – 2,003 s** |

There is no overlap. No successful run has ever exceeded 1,676 s. Every killed run spent between
1,948 s and 2,003 s — a 55-second band across five runs, mean 1,967 s, standard deviation 20 s.

A provider fault does not produce a 55-second band. Something at a fixed offset from process start
was killing these runs, and the "5 stale attempts" message is what the client printed on the way down.

## The fixed offset

`~/.hermes/config.yaml` carries `agent.gateway_timeout: 1800`.

1,800 s gateway ceiling + process startup + teardown lands in the 1,948–2,003 s band. The receipt's
`elapsed_seconds` measures the child process, which starts before the gateway handshake and finishes
after it, so it always reads a little above 1,800.

`r511` looks like a counter-example at 2,400 s with an artifact — except its receipt says
`timeout: True`. It never completed; the `pelican.svg` its receipt names was on disk from an earlier
step. It is a sixth instance of the same wall, not an exception to it.

## Why this hit CTT and not the other arms

The wall is not arm-specific, it is time-specific. It hit only CTT because CTT is the only arm that
takes longer than 1,800 s:

| arm | typical elapsed | crosses 1,800 s? |
|---|---|---|
| none | 303 – 1,131 s | no |
| superpowers | 646 – 1,473 s | no |
| three-tier | 1,490 – 1,676 s successful, 1,948+ killed | **yes, when it slips** |

Every CTT run that finished its ladder did so under 1,676 s. Every CTT run that slipped past 1,800 s
was killed. The kills are not random and they are not the provider's fault: they are the cost of a
workflow that spends 83% of its run before drawing, occasionally tipping over a configured ceiling.

## What follows

Two independent facts, and they point the same way:

1. **The workflow is too slow.** A CTT run needs 1,490–1,676 s for what the other arms do in 303–1,131 s.
2. **The harness ceiling is 1,800 s.** Slower than that and the run dies, and the death looks like a
   provider fault.

Raising `agent.gateway_timeout` is not the fix for the workflow being slow — but leaving it at 1,800 s
means the measurement instrument fails on exactly the runs it is trying to measure. Both are recorded
here: the workflow needs to get faster (artifact early, which is now a rule), and the ceiling needs to
be high enough that a slow run is measured rather than killed.

## The mistake this note exists to prevent

"Provider has been unresponsive for 5 consecutive stale attempts" was read as a provider fault five
times — including by me, twice, and reported to the operator as such. The elapsed times were in the
receipts the whole time. A failure message names what detected the failure, not what caused it, and the
distribution of when runs died was the evidence that the message was a symptom.
