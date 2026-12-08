#!/bin/bash
# Run on a Debian 12 machine: checks that every package in the list exists in the archive.
cd "$(dirname "$0")"
bad=0
for p in $(grep -v '^#' marlo.list.chroot); do
  apt-cache show "$p" >/dev/null 2>&1 || { echo "MISSING: $p"; bad=1; }
done
[[ $bad -eq 0 ]] && echo "All packages found." || exit 1
