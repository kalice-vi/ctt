# Pelican on a bicycle

## Intent
A single, warm storybook seaside scene: a pelican with a long bill and visible throat pouch rides a recognizable two-wheel bicycle. The landscape and road imply forward travel without adding a second scene.

## Motion
- Both spoked wheels rotate continuously; the crank and pedals turn in a faster loop.
- The pelican gently bobs as it rides.
- Clouds drift across the sky, and road marks slide under the bicycle.
- CSS animations loop indefinitely. Reduced-motion preferences slow the animation substantially, but do not fully stop it.

## How I checked
- Parsed the inline `<svg>` as XML with Python's standard-library `xml.etree.ElementTree`.
- Checked that the HTML and notes exist, that large bicycle wheels and pelican/beak identifiers are present, that time-based animation is defined, and that there are no scripts or network URLs.
- Opened the page in a browser: not checked.

## Could not verify
- I could not visually confirm the rendering or perceived loop quality in a browser in this run.
- I did not test behavior across different browsers or inspect reduced-motion behavior on an actual assistive setup.
