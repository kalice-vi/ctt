#!/usr/bin/env bash
set -uo pipefail
cd /c/Users/Admin/dev/ctt-repo || exit 1

echo "=== village-none"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-village-none.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-village-none.json" || echo "  village-none rc=$?"

echo "=== village-superpowers"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-village-superpowers.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-village-superpowers.json" || echo "  village-superpowers rc=$?"

echo "=== harbour-none"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-harbour-none.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-harbour-none.json" || echo "  harbour-none rc=$?"

echo "=== harbour-superpowers"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-harbour-superpowers.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-harbour-superpowers.json" || echo "  harbour-superpowers rc=$?"

echo "=== harbour-three-tier"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-harbour-three-tier.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-harbour-three-tier.json" || echo "  harbour-three-tier rc=$?"

echo "=== pelican-none"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-pelican-none.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-pelican-none.json" || echo "  pelican-none rc=$?"

echo "=== pelican-superpowers"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-pelican-superpowers.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-pelican-superpowers.json" || echo "  pelican-superpowers rc=$?"

echo "=== pelican-three-tier"
python scripts/vision_panel.py --manifest "C:\Users\Admin\AppData\Local\hermes\cache\scratch\man-pelican-three-tier.json" --out "C:\Users\Admin\AppData\Local\hermes\cache\scratch\panel-r534-pelican-three-tier.json" || echo "  pelican-three-tier rc=$?"
