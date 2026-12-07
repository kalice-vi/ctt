# Village and city, re-graded on clean renders

The earlier numeric pass was taken on screenshots that carried browser chrome: the viewport was
654x535 for a 1200x800 artwork, so every image was clipped and the right and bottom edges had
scrollbars. One reviewer named it outright — "scrollbars are visible and map content is clipped" —
and scored CTT 4/10 for technical defects that were my capture, not the artifact. Those numbers are
void and are not used here.

Re-rendered properly: each SVG inlined at `viewBox="0 0 1200 800"` with a fixed
`width/height`, `Emulation.setDeviceMetricsOverride` at exactly 1200x800, `overflow:hidden`,
`page_info()` asserted `w:1200 h:800` before every capture. Nine captures, nine succeeded, and a
vision spot-check of `village-ctt` confirms no scrollbar, no gutter, no clipping at any edge.

Ten reviewers, one blind axis each, no arm labels beyond the file name.

## Perspective consistency — the axis that decides the brief

| topic | none | superpowers | ctt |
|---|---|---|---|
| village | 3 | **4** | 2 |
| city | 2 | **3** | 2 |
| harbour* | 4 | **5** | 3 |

Superpowers wins this axis on all three. CTT is last on two and tied-last on the third. Every
reviewer independently describes the same defect: top-down roads and a top-down green carrying
front-facing facades and gabled roofs. This is the projection clash the design and review nodes
exist to prevent, and it is present in all three arms, worst in CTT.

## Overall craft, art-director ranking

| topic | none | superpowers | ctt |
|---|---|---|---|
| village | **7.5** | 6.0 | 7.0 |
| city | **8.5** | 6.8 | 5.4 |
| harbour* | **7.5** | 4.5 | 5.0 |

CTT is second on village, last on city by a wide margin ("typography collides with graphic
elements and loses contrast against the roads").

## Density and detail

| topic | none | superpowers | ctt |
|---|---|---|---|
| village | 6.5 (40 elem) | 5.5 (30) | **7.5 (50)** |
| city | 7.8 (155) | **8.6 (175)** | 7.4 (125) |

CTT produces the densest village and the thinnest city. Its one clear win in this whole pass is
village element count.

## Per-brief verdict

| brief | winner | note |
|---|---|---|
| village | superpowers | "distinctive buildings, clear village layout, polished and cohesive" |
| city | ctt | "well-structured district, legible labels, integrated transit and services" |

Mixed. No arm dominates.

\* `harbour` is an internal harness topic (`scripts/run_arm.py`, since 2026-12-05). It is not one of
the three subjects README.md publishes — those are fantasy village, city district, and the pelican
on a bicycle. Its numbers are recorded above only because the same capture fix applies, and they
are excluded from any conclusion about the goal.

## What this establishes

Condition 1 asks for the CTT artifacts to be clearly better than both comparator arms. On the
published subjects, with clean renders and blind independent reviewers:

- **village**: CTT wins density and only density. It loses perspective and loses to `none` on craft.
- **city**: CTT wins one holistic vote, and loses perspective, density and craft to different arms.

CTT is never clearly better. It is competitive on density, last on perspective, and inconsistent on
craft — first to second on one topic, last on the other. The reviewers disagree about which arm is
best, which is what a close field looks like, not what a clear win looks like.

The honest reading: **condition 1 is not met**, and it is not met on the axis that matters most for
these briefs — projection. Nothing in this pass shows CTT ahead of superpowers on perspective on any
topic, and superpowers wins that axis on all three.
