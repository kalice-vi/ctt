# Notes

Visual intent: A coastal storybook travel-poster in a restrained seafoam, cream, petrol-teal, ochre and coral palette. Thick blue-green outlines and simple layered shapes keep the pelican and bicycle legible without default black strokes or busy scenery.

Animation: SMIL rotates both spoked wheel groups and the crank/pedal group on the same 2.4-second indefinite cycle. The feet rotate with the pedals; two cream-edged ankle joints rotate in the same cycle to keep each leg visually seated in its webbed foot. A dashed chain has a matching dash-offset loop to suggest chain travel. The body, frame, saddle, handlebar and background remain static.

Verified: `pelican.svg` parses as XML with viewBox `0 0 400 400`. It contains five `animateTransform` elements plus three `animate` elements (two leg paths and the dashed chain); all use a 2.4-second duration and indefinite repeat. A local `file://` browser render at 400×400 showed the bill/pouch, stout pelican body, two wheels, connected bicycle frame, saddle under the rider, two webbed feet on separate pedals, and wing-to-grip contact. Independent visual review of opening, quarter- and half-cycle frames found no blocking defect; the reviewer observed both ankle/foot assemblies meeting pedal plates and a stable body/frame. At 0 s, 0.6 s and 1.2 s, wheel, crank, feet and ankle-joint transforms were respectively 0°, 90° and 180°; browser geometry samples showed the body and frame bounds unchanged while leg bounds changed. The SVG has no `<image>`, `<script>`, base64 data, external references or external-font rule. No network resources are used.

## Workflow audit

records: 10 of 10; skipped: none.
delegation: no abstentions; output review needed fresh images after cleanup, then passed on retry.
contradiction: `ctt-3tier/SKILL.md` says anchor checkpoints on the previous unique tick; `nodes/optional/design-visual/guide.md:95-98` says anchor on the last line. Used the unique previous tick as the consistent checkpoint rule.
blocker: browser daemon permission/timeouts interrupted a capture; recovered with a fresh browser session. No unresolved blocker.
cost: repeated render/review cycles for leg and saddle contacts were the most expensive work and caught concrete contact/readability defects; exact repair-batch count was not tracked.

