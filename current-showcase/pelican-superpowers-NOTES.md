Visual intent
A warm, late-afternoon storybook print: cream paper and feathers, a marigold sun, deep blue-green outlines, a teal bicycle, and an orange bill, pouch and webbed feet. The bird's long bill and hanging pouch, curved neck, stout body, and webbed toes are kept as distinct readable shapes. Its forward-reaching wing meets the handlebar grip; its legs meet the pedals.

Animation
Both wheel-spoke groups, the crank with its two pedals/webbed feet, and both bird-leg paths share a four-second, linear loop. The wheel spokes and crank use SVG animateTransform; the leg paths use synchronized SMIL path interpolation. The frame, body and background remain fixed.

Verification
Parsed as well-formed XML and opened directly from a local file in Chromium. Structural checks found no image, script, foreignObject, base64 payload, external href, CSS import, or URL dependency. Five SVG SMIL animations share a four-second loop; browser samples at 0s and 1s showed synchronized 90-degree spoke/crank turns, and at 0.5s both animated leg endpoints aligned with the turning pedals. Screenshot review confirmed the pelican and bicycle read clearly with no canvas-edge clipping.
