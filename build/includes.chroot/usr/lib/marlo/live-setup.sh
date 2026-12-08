#!/bin/sh
# Runs only when booted from the live ISO (see marlo-live.service condition).
U=$(getent passwd 1000 | cut -d: -f1)
[ -n "$U" ] || exit 0
mkdir -p /etc/sddm.conf.d
printf '[Autologin]\nUser=%s\nSession=plasmax11.desktop\nRelogin=false\n' "$U" > /etc/sddm.conf.d/marlo-live.conf
H=$(getent passwd "$U" | cut -d: -f6)
mkdir -p "$H/Desktop"
cp /usr/share/marlo-os/live/install-marlo.desktop "$H/Desktop/"
chmod +x "$H/Desktop/"*.desktop
chown -R "$U":"$U" "$H/Desktop"
