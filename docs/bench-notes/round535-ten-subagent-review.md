# Round 535 — ten isolated subagents, and condition 1 still not met

Ten real Hermes children (`deleg_0e92902a`), one per reviewer, each given neutral lettered packages: the
SVG, three full-size frames, and the verbatim brief. No arm names, no author notes, no mapping, no
receipts. Every child wrote its own raw JSON; all ten parsed, all ten cover all three topics, all scores
are integers inside 1–5, no ballot was lost.

The rule was fixed before these answers existed, and it is unchanged from round 534: on a topic the CTT
arm is ranked first by at least 7 of 10, its mean `requirements` leads the next-best arm by at least 1.0,
and no rival takes 4 or more first places.

## Result: not established, on all three topics

| Topic | Arm | first places | requirements | craft | inspection | mean |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| village | Hermes only | **9** | **4.80** | **4.70** | 4.00 | **4.50** |
| village | + CTT | 1 | 4.30 | 4.20 | 4.00 | 4.17 |
| village | + Superpowers | 0 | 3.70 | 3.80 | 3.00 | 3.50 |
| harbour | + Superpowers | 1 | **3.40** | **4.20** | **3.40** | **3.67** |
| harbour | Hermes only | **7** | 3.10 | 4.10 | 3.20 | 3.47 |
| harbour | + CTT | 2 | 3.20 | 3.80 | 3.30 | 3.43 |
| pelican | + CTT | **7** | **3.50** | **4.50** | **3.60** | **3.87** |
| pelican | Hermes only | 3 | 3.40 | 3.90 | 3.20 | 3.50 |
| pelican | + Superpowers | 0 | 3.00 | 3.40 | 2.70 | 3.03 |

- village: 1 of 10 firsts, requirements −0.50. Fails all three clauses.
- harbour: 2 of 10 firsts, requirements −0.20, and a rival holds 7 firsts. Fails all three.
- pelican: 7 of 10 firsts **met**, but the requirements lead is +0.10 against a required +1.0. Fails.

Pelican is the only topic where CTT wins the plurality, and it still misses the margin by 0.90.

## Supplementary pairwise judgments

Each reviewer also answered three unordered pairs per topic with a preference, a margin and a reason.
These are diagnostic only; they do not replace the rule and are not a second chance to pass.

| Topic | Pair | CTT wins | loses | ties |
|:---|:---|:---:|:---:|:---:|
| village | CTT vs Hermes only | 0 | 9 | 1 |
| village | CTT vs Superpowers | 9 | 1 | 0 |
| harbour | CTT vs Hermes only | 3 | 7 | 0 |
| harbour | CTT vs Superpowers | 5 | 4 | 1 |
| pelican | CTT vs Hermes only | 7 | 2 | 1 |
| pelican | CTT vs Superpowers | 10 | 0 | 0 |

The pairwise picture agrees with the score picture and sharpens it: CTT is clearly ahead of Superpowers on
village and pelican, clearly behind Hermes-only on village, and tied-ish with both on harbour. That is not
"markedly better than the other two arms" on any topic — it is one arm beaten decisively, one arm roughly
level, and one arm ahead.

Harbour is the weakest result: CTT behind Hermes-only 3–7 pairwise while Hermes-only also takes 7 firsts.

## What the reviewers said they could not see

Nine of ten flagged the same limitation without being prompted to agree — three sampled stills are not
continuous playback:

> "Three timepoint samples are not continuous playback and cannot establish seamless full-cycle closure,
> whole-cycle mooring-line attachment, or renderer behaviour."

Reviewer 1 and 9 also noted the pelican samples looked identical frame to frame and limited their motion
judgment to what the SVG source declares. Reviewer 7 had its full-size read of one harbour artifact
rate-limited and graded from the contact sheet. Reviewer 5 inspected contact sheets only.

So the pelican result — the one topic where CTT wins the plurality — rests on craft and composition that
is visible in stills, not on verified motion. The brief asks for a loop. Nobody verified a loop.

## Limits of this round, stated plainly

- **The comparators are round 534, the CTT candidate is round 535.** This is candidate selection against
  saved artifacts, not nine synchronized runs under one catalog. A win or loss here is not a causal
  estimate of the two guide edits.
- **One frame set, three samples.** Motion, loop closure and reduced-motion behaviour are unverified
  across all nine artifacts, for every arm equally.
- **Runtime model routing is asserted, not proven.** The batch header reports `gpt-6-luna-silicloud` on
  provider `vilao`; the child transcripts carry no independent session or model record, so "ten
  subagents ran on the intended model" is a configuration claim, not an observed one.
- **Repeated model judgments are not human judges.** Ten children of one model share training and bias.
  Agreement among them is weaker evidence than ten independent humans would be.

## Consequence

Condition 1 is not met. The honest summary is that after two rounds of catalog work — a paint-order rule
and a furniture-proportion rule — the CTT arm still does not draw markedly better than a bare Hermes run
on two of three subjects, and on the third it wins the ranking but not by the required margin.

Neither rule is therefore shown to have fixed anything measurable. They remain defensible as engineering
(the painted-over join is a real defect; the furniture rule describes a real failure mode reviewers named),
but this round does not credit them with a score improvement, and no such credit is claimed.
