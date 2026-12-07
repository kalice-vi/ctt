# Round 45: the projection rule reached the model and changed nothing

Round 45 tested whether moving the projection rule into `authority` — the only page every run
reads before it writes — would raise the perspective score. It did not.

## What the run did

`village-ctt`, model `gpt-6-luna-silicloud`, round 45, brief hash `e686891e`.

| row | event |
|---|---|
| 20310 | **`write_file village.svg`** — first artifact written |
| 20319 | `authority` page delivered, **containing the new projection section** (12162B payload, rule text confirmed present) |
| 20344-20417 | artifact written **nine more times** |

The rule was delivered. The model had it in context. It re-wrote the artifact nine times after
reading it and never applied it.

## The measurement

Searched every assistant message after row 20319 for the words the rule is built from:

```
assistant reasoning mentioning projection after reading rule: 0
```

Zero. The model did not consider projection once, with the rule in context.

Final artifact, `round45/runs/village-ctt/village.svg`, 12067 bytes:

```
skew=0   matrix=0   rotate=0   <rect>=12
```

No transform of any kind. Twelve flat rectangles. The graders scored it 1/10 for perspective —
the same score as before the patch, and they named the same fault: top-down ground, front-facing
buildings.

## What this establishes

The earlier diagnosis was right about ordering and wrong about sufficiency. Ordering was one
problem: in `city-ctt` (round 44) the SVG existed 117 messages before `build-write` was opened.
Fixing the ordering put the rule in front of the model at row 20319.

The rule still did nothing. So the failure is not reachability. Prose in a guide page is not a
constraint: a model that has read a paragraph about projection will still emit twelve flat
rectangles if nothing in its toolchain refuses them. The superpowers arm scored 8/10 perspective
on all three scenes, and it did so with no CTT pages at all — which points the same way: the
difference is whether the construction process forces a single transform, not whether the
requirement is documented.

## What is actually true about the goal

Condition 1 of the standing goal — "CTT's two SVGs and one animated SVG must clearly beat the
other two arms" — **is not met and this change did not move it**. Measured, CTT is last:

| treatment | mean of 9 axes | perspective |
|---|---|---|
| superpowers | 20.3 / 30 | 8.0 / 10 |
| none | 12.3 / 30 | 3.7 / 10 |
| ctt | 9.2 / 30 | 2.0 / 10 |

Conditions 2 and 3 hold: all 8 required pages open in order in the best run, input and output
reviewers both present, 22 catalog tests green, `validate_catalog` clean.

Condition 4 is not started, and starting it would be measuring speed on an artifact that is
already worse than both baselines.

## What would actually be needed

A guide page cannot carry this. The two options that could:

1. **A deterministic transform gate.** If the artifact is SVG, require one shared `transform` or
   `viewBox` projection applied to every element, and fail the build step when zero transforms
   appear alongside more than N axis-aligned rects. This is checkable in code, and it is what the
   superpowers arm appears to be doing by construction rather than by instruction.
2. **Accept the finding and restate the goal.** If CTT is a guidance layer, it cannot be expected
   to beat a construction discipline on construction quality. The honest comparison is on
   something a guidance layer can affect — whether it catches defects the other arms ship. On
   that axis the one positive result so far is real: `review-visual` at message 159 of
   `city-ctt` caught a path that terminated in open space, which neither baseline arm checked.

Neither is a decision this report should make alone, and option 2 changes the goal rather than
meeting it, so it needs the user.

## Reproduce

```
python scripts/run_arm.py village-ctt --round 45
python scripts/render_arms.py --round 45
```

Ordering evidence, round 44 `city-ctt` (190 messages): svg at msg 18, `build-write` at msg 135.
Round 45 `village-ctt`: svg at row 20310, `authority`-with-rule at 20319, nine rewrites after.
