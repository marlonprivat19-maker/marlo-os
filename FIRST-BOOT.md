# First boot checklist

1. Boot the ISO (VM or USB). The live desktop should start automatically as user `marlo`.
2. Open a terminal and run:
   ```
   marlo-doctor --report ~/marlo-report.txt
   cat ~/.cache/marlo/session.log
   ```
   `marlo-doctor` lists missing commands/files and shows the real output of `kscreen-doctor`, `nmcli`, `pactl` and `glxinfo`, so the parsers can be checked against actual formats.
3. Check by eye: panel at the bottom with centered start button, start menu opens and lists apps, MARLO Settings opens, shutdown/restart/logout buttons work.
4. If something is wrong, send `marlo-report.txt`, the session log and a screenshot (Spectacle).
5. Window frames look broken? Settings → Personalization → Window frames → Breeze.
6. Only then try **Install MARLO OS** on the desktop. Use a VM or a spare disk first; the installer asks before changing any disk.
