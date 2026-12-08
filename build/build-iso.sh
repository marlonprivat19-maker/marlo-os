#!/bin/bash
# Build the bootable MARLO OS ISO with Debian live-build.
# Requires: a Debian 12 / Ubuntu 22.04+ machine, root, ~15 GB free disk, internet.
#   sudo ./build/build-iso.sh            -> amd64 (UEFI + legacy BIOS)
#   sudo ARCH=i386 ./build/build-iso.sh  -> 32-bit (i686 CPUs, BIOS)
# Writes only inside build/work/. Never touches your disks or partitions.
set -euo pipefail
ARCH="${ARCH:-amd64}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$HERE/build/work"
[[ $EUID -eq 0 ]] || { echo "Run as root (live-build needs it)"; exit 1; }
command -v lb >/dev/null || { echo "Install first: apt install live-build debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin mtools dosfstools"; exit 1; }

case "$ARCH" in
  amd64) FLAVOUR=amd64;   BOOTLOADERS="syslinux,grub-efi" ;;
  i386)  FLAVOUR=686-pae; BOOTLOADERS="syslinux" ;;
  *) echo "ARCH must be amd64 or i386"; exit 1 ;;
esac

rm -rf "$WORK"; mkdir -p "$WORK"; cd "$WORK"
lb config \
  --distribution bookworm --architectures "$ARCH" --linux-flavours "$FLAVOUR" \
  --archive-areas "main contrib non-free non-free-firmware" \
  --binary-images iso-hybrid --bootloaders "$BOOTLOADERS" \
  --debian-installer none --apt-recommends false \
  --iso-application "MARLO OS" --iso-publisher "MARLO OS Project" --iso-volume "MARLO_OS" \
  --bootappend-live "boot=live components quiet splash username=marlo hostname=marlo-os locales=en_US.UTF-8 keyboard-layouts=us" \
  --memtest none

grep -v '^#' "$HERE/build/marlo.list.chroot" > config/package-lists/marlo.list.chroot
if [[ "${SKIP_MISSING_PACKAGES:-0}" == "1" ]]; then
  CORE=" kde-plasma-desktop plasma-workspace kwin-x11 sddm network-manager live-boot live-config calamares calamares-settings-debian "
  while read -r pkg; do
    if apt-cache show "$pkg" >/dev/null 2>&1 || [[ "$CORE" == *" $pkg "* ]]; then echo "$pkg"; else echo "WARNING: skipping unavailable package $pkg" >&2; fi
  done < config/package-lists/marlo.list.chroot > config/package-lists/marlo.filtered && mv config/package-lists/marlo.filtered config/package-lists/marlo.list.chroot
fi
if [[ "$ARCH" == i386 ]]; then sed -i '/amd64/d;/shim-signed/d' config/package-lists/marlo.list.chroot; echo grub-pc >> config/package-lists/marlo.list.chroot; fi

mkdir -p config/includes.chroot/opt
cp -r "$HERE/build/includes.chroot/." config/includes.chroot/
rsync -a --exclude build/work --exclude .git --exclude '*.pyc' "$HERE/" config/includes.chroot/opt/marlo-os/ 2>/dev/null \
  || { mkdir -p config/includes.chroot/opt/marlo-os; cp -r "$HERE"/theme "$HERE"/plasmoids "$HERE"/apps "$HERE"/profiles "$HERE"/build "$HERE"/install.sh config/includes.chroot/opt/marlo-os/; rm -rf config/includes.chroot/opt/marlo-os/build/work; }

mkdir -p config/hooks/live
cat > config/hooks/live/0100-marlo.hook.chroot <<'HOOK'
#!/bin/bash
set -e
bash /opt/marlo-os/install.sh
chmod +x /etc/skel/Desktop/*.desktop /usr/lib/marlo/live-setup.sh
systemctl enable marlo-live.service
systemctl enable sddm.service || true
systemctl enable NetworkManager.service || true
# Sanity check of everything MARLO installed (warns only; full check runs on a real system with marlo-doctor).
PATH="$PATH:/usr/local/bin" marlo-doctor --build || echo 'WARNING: marlo-doctor reported missing MARLO files'
# Installer branding (Calamares): use the MARLO branding if Calamares settings exist.
if [ -f /etc/calamares/settings.conf ]; then
  sed -i 's/^branding:.*/branding: marlo/' /etc/calamares/settings.conf
fi
# Branding: keep ID=debian so tools keep working, change what users see.
sed -i 's/^PRETTY_NAME=.*/PRETTY_NAME="MARLO OS 0.2 (based on Debian 12)"/' /etc/os-release
echo "MARLO OS 0.2 \n \l" > /etc/issue
echo "marlo-os" > /etc/hostname
# Keep the installed system light: no file indexing unless the profile enables it.
systemctl disable --global plasma-baloorunner.service 2>/dev/null || true
HOOK
chmod +x config/hooks/live/0100-marlo.hook.chroot

lb build 2>&1 | tee "$HERE/build/build.log"
ISO="$(ls -1 "$WORK"/*.iso | head -n1)"
mkdir -p "$HERE/dist"; mv "$ISO" "$HERE/dist/MARLO-OS-0.2-$ARCH.iso"
( cd "$HERE/dist" && sha256sum "MARLO-OS-0.2-$ARCH.iso" > "MARLO-OS-0.2-$ARCH.iso.sha256" )
echo "Done: $HERE/dist/MARLO-OS-0.2-$ARCH.iso"
