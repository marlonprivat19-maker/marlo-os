#!/bin/bash
# Lite profile for older AMD hardware: no blur, fast animations, simple backend.
set -euo pipefail
kw() { kwriteconfig5 --file kwinrc "$@"; }
kw --group Plugins --key blurEnabled false
kw --group Compositing --key Backend XRender
kw --group Compositing --key AnimationSpeed 5
kwriteconfig5 --file baloofilerc --group "Basic Settings" --key Indexing-Enabled false
qdbus org.kde.KWin /KWin reconfigure || true
echo "MARLO Lite profile applied."
