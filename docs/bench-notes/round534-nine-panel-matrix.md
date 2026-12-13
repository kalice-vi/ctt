# Round 534 — the full nine-panel matrix, and what the instrument can see

Ninety blind ballots: three subjects, three arms, ten independent reviewers each, same reviewer model,
same briefs, arm names withheld, letter order reshuffled per reviewer. Zero failed ballots.

## The matrix

Mean of three dimensions, 1–5 scale, ten ballots per cell.

| Subject | Arm | requirements | craft | inspection | mean |
|:---|:---|:---:|:---:|:---:|:---:|
| village | Hermes only | **4.50** | 3.90 | 3.10 | **3.83** |
| village | + Superpowers | 3.70 | 3.80 | 2.90 | 3.47 |
| village | + CTT | 4.40 | 3.90 | 3.10 | 3.80 |
| harbour | Hermes only | **2.10** | 3.90 | 3.10 | **3.03** |
| harbour | + Superpowers | 1.90 | 3.60 | 2.80 | 2.77 |
| harbour | + CTT | **2.10** | 3.60 | 2.90 | 2.87 |
| pelican | Hermes only | 2.10 | 2.90 | 2.30 | 2.43 |
| pelican | + Superpowers | 2.00 | **3.80** | **2.90** | **2.90** |
| pelican | + CTT | **2.40** | 3.30 | 2.50 | 2.73 |

## Condition 1: not established

The rule was fixed before these ballots existed: the CTT arm must lead the best comparator by at least
1.00 on the three-dimension mean, must lead on requirements, and must not lose any dimension.

| Subject | CTT | best comparator | gap (mean) | gap (requirements) | verdict |
|:---|:---:|:---:|:---:|:---:|:---|
| village | 3.80 | 3.83 | −0.03 | −0.10 | fail |
| harbour | 2.87 | 3.03 | −0.17 | ±0.00 | fail |
| pelican | 2.73 | 2.90 | −0.17 | **+0.40** | fail |

Zero of three. The CTT arm wins the requirements dimension on two subjects and leads the mean on none.

## Why the numbers cannot settle it either way

Two problems, and both are mine rather than the artifacts'.

**The rule is not satisfiable on this scale.** +1.00 on a 1–5 scale is 20% of the whole instrument. The
highest mean any of the nine arms reached is 3.83, so the rule demanded 4.83 — a score no arm came near,
and one that a strict reviewer reserving 5 for "I would ship it" will not give. A threshold set above the
range the instrument produces does not test the artifact; it guarantees a fail.

**The differences are inside the noise.** Per-ballot standard deviation and the paired standard error at
n = 10:

| Subject | gap | sd | SE of difference | 95% CI on the gap |
|:---|:---:|:---:|:---:|:---|
| village | −0.03 | 0.55 | 0.18 | [−0.38, +0.31] |
| harbour | −0.17 | 0.41 | 0.13 | [−0.42, +0.08] |
| pelican | −0.17 | 1.36 | 0.43 | [−1.01, +0.68] |

Every interval contains zero. The honest reading is not "CTT is worse" — it is **this panel cannot
separate these artifacts**. Detecting a 0.10 difference at 95% confidence with this variance needs about
264 ballots per arm; detecting the 1.00 the rule asked for needs about 3.

**The scale has no headroom where the work is.** Requirements scores span 0–5 and cluster around 2.1 for
harbour and pelican, because those two briefs are harder and every arm misses them. Craft and inspection
never exceed 4 in all 90 ballots. A 4-point effective ceiling with a free-tier vision quadruples the
variance that matters and leaves a 0.2-point real difference indistinguishable from a coin flip.

## What the ballots do say

The scores are uninformative; the complaint text is not. Counting which reviewers named which defect:

| Subject | Arm | seam/join named | label defect named |
|:---|:---|:---:|:---:|
| village | Hermes only | 4 of 10 | 1 of 10 |
| village | + Superpowers | 3 of 10 | **9 of 10** |
| village | + CTT | 5 of 10 | 4 of 10 |

The pelican subject is where the spread is largest and it runs against the CTT arm on craft (3.30 vs
3.80), which is the one dimension where the Superpowers map is unambiguously better.

## What this round establishes

- **Condition 2 is established** for the village run: ten of ten rows ticked, twelve reviewer spawns
  accepted, pre-registered criteria in three tiers, review-input twice and review-output five times.
- **Condition 1 is not established, and the measurement cannot establish it** with this instrument. It
  is not a matter of running more rounds at n = 10; it is a matter of an instrument whose differences
  are smaller than its own error bars.
- **The artifact defects the panel named are real** and each became a catalog rule: the painted-over
  join (`build-verify`) and the furniture outranking the subject (`build-write`).

## What would make condition 1 measurable

Not more rounds of the same panel. One of:

1. **A finer scale with anchors.** 1–10 with a written description per anchor point, so a 7 and an 8 mean
   different things to every reviewer. The current prompt says "a 5 means you would ship it" and leaves
   1–4 undefined.
2. **Forced choice instead of independent scores.** Show two artifacts, ask which is better and why. A
   preference is a single bit and does not suffer scale compression; thirty paired comparisons give a
   usable win rate where thirty independent scores do not.
3. **A reviewer that is allowed to look.** In round 534 the vision service returned 429 on several runs
   and reviewers graded visual criteria from source text. A panel that cannot see the picture is not a
   visual panel, whatever its scores say.

Until one of those is in place, a claim that the CTT arm is "markedly better" is unsupported — and a
claim that it is "worse" is equally unsupported. What the repository can state is the process record,
which is measured directly and does not depend on a reviewer's judgement.
