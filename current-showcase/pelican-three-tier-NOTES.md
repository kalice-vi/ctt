# Pelican, in motion

Visual intent: A side-on, cream-and-persimmon pelican with a long bill and hanging pouch rides a deep-teal bicycle. Warm paper, sea-glass details, a quiet sun and rounded strokes give it a coastal picture-book feel; the body, wing and webbed feet are drawn as bird forms, not bike parts.

Animation: Embedded SMIL rotates both wheel spokes and the crank/pedals/feet on a shared 3-second repeating cycle. The articulated legs change pose with the pedal circle, and a dashed chain detail moves with the cadence. The frame, bird body and background stay fixed.

Verification performed on an earlier revision: XML parsing passed; a local browser rendered the 400×400 SVG with network access disabled and no resource requests. Samples at 0 s, 0.75 s, 1.5 s, 2.25 s and 2.99 s showed the wheel and crank transforms sharing the same 3-second cycle, with the 2.99 s pose near the start. Source inspection then found 12 embedded SMIL animations, no <image>/<script>, base64, external references or declared font dependency. After those checks, the saddle layering and pedal-contact details were revised; the final browser capture failed before a new SVG root was available, so the current final bytes remain unverified.
