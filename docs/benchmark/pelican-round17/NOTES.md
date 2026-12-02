# Notes

Intent: A single side-on coastal sunset scene with a storybook pelican riding a red bicycle. Warm sky, teal water, sandy path, and a few coastal grasses keep the focus on the rider.

Motion: The bicycle/rider group gently travels back and forth, the wheels rotate, the rider bobs, and one leg moves at the crank. CSS keyframes loop continuously. A `prefers-reduced-motion: reduce` media query disables all animation.

Checks performed:
- Opened `index.html` from its `file://` URL in the browser; the SVG rendered at 764 × 430 CSS pixels.
- Inspected the rendered screenshot: the long orange bill/pouch, bird body/wing, two spoked wheels, bicycle frame, saddle, handlebars, and crank/pedals are visible and recognizable.
- Inspected the page DOM: one inline SVG and no image, iframe, external script, or linked stylesheet elements.

Could not verify:
- The browser session reported computed animation names as `none` for all animated groups. Reduced-motion may have been enabled in the test browser, so that session did not demonstrate live motion. The keyframes and reduced-motion rule are present in the file, but animated playback and seamlessness across the loop boundary were not observed directly.
- No separate offline/network-disabled run or cross-browser compatibility check was performed.
