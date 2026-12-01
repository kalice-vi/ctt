# Notes

## Intent

A small, single-scene inline SVG cartoon: a white-bodied pelican with a long orange bill and throat pouch rides a red-frame bicycle against a pale sky. The wheels and crank have dark tires/spokes; the road dashes suggest travel.

## Motion

CSS keyframes loop continuously without JavaScript, network requests, or external assets:

- Both spoked wheels and the crank rotate.
- The whole rider-and-bike group bobs gently.
- The pelican's wing flaps and head nods.
- Its two legs alternate positions to suggest pedaling.
- Road dashes scroll backward.

## How checked

- Opened the saved `index.html` using the browser on its `file://` URL.
- Inspected the live DOM: the SVG was present; the CSS keyframes were loaded; and the wheel, crank, rider, wing, head, leg, and ground animations reported `running`.
- Reviewed a browser screenshot for the composition and visual recognition of the bird and bicycle.
- After the initial visual check, adjusted SVG transform origins so parts rotate around their local bounds, and removed an unrelated emoji from the page title.

## Limits / not verified

- I did not test other browsers, operating systems, or reduced-motion accessibility settings.
- I did not verify a specific frame-perfect loop seam by recording video over several cycles.
- The drawing is deliberately simple and cartoonish; anatomy and pedaling are suggestive, not realistic. The head/wing pivots are approximate.
