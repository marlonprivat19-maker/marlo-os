#!/bin/bash
# Safely write a MARLO OS ISO to a USB stick.
#   sudo ./tools/make-usb.sh dist/MARLO-OS-0.2-amd64.iso /dev/sdX
# Refuses anything that is not a whole USB/removable disk, is your system disk, or has mounted partitions.
# Asks you to type the device name and the word ERASE before it writes anything.
set -euo pipefail
ISO="${1:-}"; DEV="${2:-}"
die() { echo "ERROR: $*" >&2; exit 1; }
[[ -n "$ISO" && -n "$DEV" ]] || die "usage: $0 <file.iso> </dev/sdX>"
[[ $EUID -eq 0 ]] || die "run with sudo"
[[ -f "$ISO" ]] || die "ISO not found: $ISO"
[[ -b "$DEV" ]] || die "$DEV is not a block device"
[[ "$(lsblk -dno TYPE "$DEV")" == "disk" ]] || die "$DEV is not a whole disk (use /dev/sdX, not /dev/sdX1)"
RM="$(lsblk -dno RM "$DEV" | tr -d ' ')"; TRAN="$(lsblk -dno TRAN "$DEV" | tr -d ' ')"
[[ "$RM" == "1" || "$TRAN" == "usb" ]] || die "$DEV does not look like a USB/removable disk; refusing"
ROOTSRC="$(findmnt -n -o SOURCE / || true)"
ROOTDISK="$(lsblk -no PKNAME "$ROOTSRC" 2>/dev/null | head -n1 || true)"
[[ "/dev/$ROOTDISK" != "$DEV" ]] || die "$DEV is your system disk"
if lsblk -nro MOUNTPOINT "$DEV" | grep -q .; then die "$DEV has mounted partitions; unmount them first"; fi
SUMFILE="$ISO.sha256"
if [[ -f "$SUMFILE" ]]; then ( cd "$(dirname "$ISO")" && sha256sum -c "$(basename "$SUMFILE")" ) || die "checksum mismatch"; else echo "No .sha256 file next to the ISO, skipping checksum."; fi
echo; lsblk -o NAME,SIZE,MODEL,TRAN,MOUNTPOINT "$DEV"
echo; echo "ALL DATA ON $DEV WILL BE DESTROYED."
read -r -p "Type the device name again ($DEV): " a; [[ "$a" == "$DEV" ]] || die "device mismatch, aborted"
read -r -p "Type ERASE to continue: " b; [[ "$b" == "ERASE" ]] || die "aborted"
[[ "${MARLO_USB_DRYRUN:-0}" == "1" ]] && { echo "Dry run: stopping before dd."; exit 0; }
dd if="$ISO" of="$DEV" bs=4M status=progress conv=fsync
sync
echo "Done. You can now boot from $DEV."
