# Testing report

Environment: Ubuntu 24.04 sandbox, **no network, no Qt/KDE, no qemu, no live-build**.

## Verified here (automated, `make test`, 45 tests passing)
- App discovery, `.desktop` parsing, Exec field-code handling, recent-app tracking, real process launch
- Performance profile decision logic and generated KWin commands
- Settings backend: save/load, themes, wallpapers, display (kscreen/xrandr parsers), Wi-Fi, audio, storage, battery, system info parsers
- Session logic: first-run once, profile caps, re-apply saved settings
- QML ↔ Python bridge consistency (every slot QML calls exists; every backend function the bridge calls exists)
- QML bracket balance, JSON metadata, SVG/INI validity, `.desktop` files, panel layout widget IDs
- Window decoration and panel-theme switching logic (incl. lite profile forcing the opaque panel), Aurorae/Plasma theme file completeness, Calamares branding file references, centered-taskbar layout order
- `marlo-doctor` report logic, session logging (skipped/failed/ok commands), USB script refuses non-block devices, missing ISOs and non-disks; all USB safety checks present
- `bash -n` on all shell scripts; `install.sh --user` into a temp HOME, then the installed `marlo-apps`/`marlo-perf`/`marlo-session` wrappers run

## NOT verified (needs a Debian/KDE machine)
- **ISO build and boot** (live-build run, UEFI/BIOS boot, USB boot): never run
- **Package names** in `build/marlo.list.chroot`: unchecked against the Debian archive (`build/check-packages.sh` does this; `plasma-systemmonitor` and `qdbus-qt5` are the most likely to need changing)
- **Calamares installer** behaviour and branding (uses Debian's default configuration; MARLO branding not done)
- **QML**: not loaded by a real Qt engine (no `qmllint`); runtime errors are possible in the start menu and Settings UI
- **Plasma integration**: look-and-feel defaults, panel layout script, executable data engine calls, `lookandfeeltool --resetLayout`, glass Plasma theme rendering (the SVG element layout follows Plasma's frame convention but was never rendered)
- **kscreen-doctor / nmcli / pactl** output formats on real systems (parsers tested on sample text only)
- Shutdown/restart/logout (`qdbus org.kde.ksmserver`), notifications, audio, tray, persistence across reboots
- Memory use and speed on old AMD hardware

## Added in this round, all untested on a real desktop
- **MARLO Glass window frames** (Aurorae): opt-in in Settings → Personalization → Window frames. Default stays Breeze. The element names follow Aurorae's convention from memory and were never rendered; if windows look wrong, switch back to Breeze.
- **Opaque panel theme** (`marlo-glass-opaque`): used when Transparency is off or the lite profile is active.
- **MARLO-branded Calamares installer**: `branding.desc`, slideshow, logo; selected by a `sed` in the ISO build hook that does nothing if the settings file is missing.
- **Centered taskbar**: two panel spacers put start button and task icons in the middle; tray and clock on the right.

- **tools/make-usb.sh** past the guard rails (actually writing to a real USB stick) was not run

## Known gaps
- Window frames default to Breeze; the MARLO frame is experimental
- Installer wording beyond product name and slideshow is still Debian's Calamares defaults
- Everything under "NOT verified" above remains open until the ISO is built and booted
