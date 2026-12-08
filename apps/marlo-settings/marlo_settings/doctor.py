"""marlo-doctor: checks a real system and produces a report that can be sent back for debugging."""
import importlib.util, os, shutil, subprocess, sys

COMMANDS = {
    "kwriteconfig5": "writes KDE settings", "qdbus": "KWin reconfigure, logout/shutdown",
    "lookandfeeltool": "applies the MARLO look-and-feel", "plasma-apply-colorscheme": "colour schemes",
    "plasma-apply-desktoptheme": "glass / opaque panel theme", "plasma-apply-wallpaperimage": "wallpapers",
    "kscreen-doctor": "display settings (Wayland/X11)", "xrandr": "display fallback on X11",
    "nmcli": "Wi-Fi and network", "pactl": "volume and audio devices", "glxinfo": "GPU detection for lite mode",
    "dolphin": "file manager", "konsole": "terminal", "kate": "text editor", "ark": "archive manager",
    "spectacle": "screenshot tool", "plasma-systemmonitor": "system monitor", "plasma-discover": "software manager",
    "calamares": "installer (live ISO only)",
}
FILES = [
    "plasma/plasmoids/org.marlo.startmenu/metadata.json", "plasma/plasmoids/org.marlo.startmenu/contents/ui/main.qml",
    "plasma/look-and-feel/org.marlo.glass/metadata.json", "plasma/desktoptheme/marlo-glass/metadata.json",
    "plasma/desktoptheme/marlo-glass-opaque/metadata.json", "aurorae/themes/MarloGlass/decoration.svg",
    "color-schemes/MarloGlass.colors", "color-schemes/MarloGlassLight.colors", "applications/marlo-settings.desktop",
    "wallpapers/MARLO/marlo-blue.png",
]
SAMPLES = [["kscreen-doctor", "-o"], ["xrandr"], ["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"],
           ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
           ["pactl", "list", "short", "sinks"], ["pactl", "get-sink-volume", "@DEFAULT_SINK@"], ["glxinfo", "-B"]]

def data_dirs(env=None):
    env = env if env is not None else os.environ
    home = env.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return [home] + [d for d in env.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":") if d]

def check_commands(which=shutil.which):
    return [{"name": n, "purpose": p, "found": bool(which(n))} for n, p in COMMANDS.items()]

def check_files(dirs=None):
    dirs = dirs or data_dirs()
    return [{"file": f, "found": any(os.path.exists(os.path.join(d, f)) for d in dirs)} for f in FILES]

def check_python():
    return {"PyQt5": importlib.util.find_spec("PyQt5") is not None,
            "PyQt5.QtQml": importlib.util.find_spec("PyQt5.QtQml") is not None if importlib.util.find_spec("PyQt5") else False}

def sample_outputs(run=subprocess.run, which=shutil.which, lines=12):
    out = []
    for cmd in SAMPLES:
        if not which(cmd[0]):
            out.append((cmd, "(command not installed)")); continue
        try:
            r = run(cmd, capture_output=True, text=True, timeout=15)
            out.append((cmd, "\n".join((r.stdout or r.stderr).splitlines()[:lines])))
        except (OSError, subprocess.SubprocessError) as e:
            out.append((cmd, "(failed: %s)" % e))
    return out

def tail(path, n=40):
    try:
        with open(os.path.expanduser(path)) as f:
            return "".join(f.readlines()[-n:])
    except OSError:
        return "(no log yet)\n"

def build_report(build_mode=False, which=shutil.which, dirs=None, run=subprocess.run):
    cmds, files, py = check_commands(which), check_files(dirs), check_python()
    lines = ["MARLO doctor", "============"]
    lines += ["[%s] %s  (%s)" % ("ok" if c["found"] else "MISSING", c["name"], c["purpose"]) for c in cmds]
    lines += ["[%s] %s" % ("ok" if f["found"] else "MISSING", f["file"]) for f in files]
    lines += ["[%s] python module %s" % ("ok" if v else "MISSING", k) for k, v in py.items()]
    problems = [f["file"] for f in files if not f["found"]]
    if not build_mode:
        problems += [c["name"] for c in cmds if not c["found"] and c["name"] not in ("calamares", "xrandr", "glxinfo")]
        problems += [k for k, v in py.items() if not v]
        lines += ["", "--- sample tool output (shows the real formats our parsers must read) ---"]
        for cmd, text in sample_outputs(run, which):
            lines += ["$ " + " ".join(cmd), text, ""]
        lines += ["--- session log (last lines) ---", tail("~/.cache/marlo/session.log")]
    lines.append("RESULT: " + ("all good" if not problems else "problems: " + ", ".join(problems)))
    return "\n".join(lines), not problems

def main(argv):
    text, ok = build_report(build_mode="--build" in argv)
    if "--report" in argv:
        path = argv[argv.index("--report") + 1]
        with open(path, "w") as f:
            f.write(text + "\n")
        print("Report written to", path)
    else:
        print(text)
    return 0 if ok else 1
