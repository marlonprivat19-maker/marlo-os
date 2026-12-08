#!/bin/bash
# Install MARLO OS theme, start menu, tools and settings onto Debian + KDE Plasma.
#   ./install.sh            system-wide (needs root)
#   ./install.sh --user     current user only (no root)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if [[ "${1:-}" == "--user" ]]; then
  SHARE="$HOME/.local/share"; BIN="$HOME/.local/bin"; AUTOSTART="$HOME/.config/autostart"
else
  [[ $EUID -eq 0 ]] || { echo "Run as root, or use --user"; exit 1; }
  SHARE="/usr/share"; BIN="/usr/local/bin"; AUTOSTART="/etc/xdg/autostart"
fi
INC="$HERE/build/includes.chroot"
install -d "$SHARE/plasma/look-and-feel" "$SHARE/plasma/plasmoids" "$SHARE/plasma/desktoptheme" \
           "$SHARE/color-schemes" "$SHARE/aurorae/themes" "$SHARE/wallpapers/MARLO" "$SHARE/marlo-os" "$SHARE/applications" "$BIN" "$AUTOSTART"
cp -r "$HERE/theme/look-and-feel/org.marlo.glass" "$SHARE/plasma/look-and-feel/"
cp -r "$HERE"/theme/plasma-theme/marlo-glass* "$SHARE/plasma/desktoptheme/"
cp -r "$HERE/theme/aurorae/MarloGlass" "$SHARE/aurorae/themes/"
cp -r "$HERE/plasmoids/org.marlo.startmenu" "$SHARE/plasma/plasmoids/"
cp "$HERE"/theme/colors/*.colors "$SHARE/color-schemes/"
cp "$HERE"/theme/wallpapers/*.png "$SHARE/wallpapers/MARLO/"
rm -rf "$SHARE/marlo-os/marlo_settings"
cp -r "$HERE/apps/marlo-settings/marlo_settings" "$SHARE/marlo-os/"
find "$SHARE/marlo-os" -name __pycache__ -prune -exec rm -rf {} +
cp "$INC/usr/share/applications/marlo-settings.desktop" "$SHARE/applications/"
cp "$INC/etc/xdg/autostart/marlo-session.desktop" "$AUTOSTART/"
for pair in apps:marlo-apps perf:marlo-perf session:marlo-session doctor:marlo-doctor settings:marlo-settings; do
  tool="${pair%%:*}"; name="${pair##*:}"
  printf '#!/bin/sh\nPYTHONPATH="%s/marlo-os${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m marlo_settings.cli %s "$@"\n' "$SHARE" "$tool" > "$BIN/$name"
  chmod +x "$BIN/$name"
done
command -v kbuildsycoca5 >/dev/null && kbuildsycoca5 >/dev/null 2>&1 || true
echo "MARLO OS installed. Log out and in; the look-and-feel is applied on first login."
