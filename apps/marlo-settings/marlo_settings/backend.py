"""MARLO Settings backend: pure Python, no Qt, fully testable.

Every apply_* function returns the shell commands it would run, and only runs
them when run=True. That keeps tests safe and works on machines without KDE.
"""
import configparser, os, re, shutil, subprocess

CONF = os.path.expanduser("~/.config/marlo/settings.ini")
DEFAULTS = {"hue": "205", "glass": "38", "blur": "8", "lite": "false", "transparency": "true",
            "theme": "glass-blue", "wallpaper": "", "profile": "auto",
            "decoration": "breeze"}

def _run(cmds, run):
    if run:
        for c in cmds:
            if shutil.which(c[0]):
                subprocess.run(c, check=False, timeout=15)
    return cmds

# ---------- stored preferences ----------
def load(path=CONF):
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_dict({"marlo": DEFAULTS})
    cp.read(path)
    return dict(cp["marlo"])

def save(values, path=CONF):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cp = configparser.ConfigParser(interpolation=None)
    cp["marlo"] = {k: str(v) for k, v in values.items()}
    with open(path, "w") as f:
        cp.write(f)

# ---------- personalization / display ----------
def hue_to_rgb(hue):
    h = (int(hue) % 360) / 60.0
    x = 1 - abs(h % 2 - 1)
    r, g, b = [(1,x,0),(x,1,0),(0,1,x),(0,x,1),(x,0,1),(1,0,x)][int(h) % 6]
    return tuple(int(40 + 200 * c) for c in (r, g, b))

def apply_appearance(hue, glass, blur, lite=False, run=False):
    blur = 0 if lite else max(0, min(20, int(blur)))
    kw = ["kwriteconfig5", "--file", "kwinrc"]
    cmds = [
        kw + ["--group", "Effect-Blur", "--key", "BlurStrength", str(blur)],
        kw + ["--group", "Plugins", "--key", "blurEnabled", "false" if blur == 0 else "true"],
        kw + ["--group", "Compositing", "--key", "AnimationSpeed", "5" if lite else "3"],
        ["kwriteconfig5", "--file", "kdeglobals", "--group", "General",
         "--key", "AccentColor", "%d,%d,%d" % hue_to_rgb(hue)],
        ["qdbus", "org.kde.KWin", "/KWin", "reconfigure"],
    ]
    return _run(cmds, run)

# ---------- sound ----------
def parse_volume(pactl_text):
    m = re.search(r"(\d+)%", pactl_text)
    return int(m.group(1)) if m else None

def get_volume():
    try:
        out = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
                             capture_output=True, text=True, timeout=5).stdout
        return parse_volume(out)
    except (OSError, subprocess.SubprocessError):
        return None

def set_volume(percent, run=False):
    p = max(0, min(150, int(percent)))
    return _run([["pactl", "set-sink-volume", "@DEFAULT_SINK@", "%d%%" % p]], run)

# ---------- network ----------
def parse_nmcli(text):
    """Parse `nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device` output."""
    rows = []
    for line in text.strip().splitlines():
        parts = re.split(r"(?<!\\):", line)
        if len(parts) >= 4:
            dev, typ, state, conn = [p.replace("\\:", ":") for p in parts[:4]]
            rows.append({"device": dev, "type": typ, "state": state,
                         "connection": "" if conn == "--" else conn})
    return rows

def get_network():
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"],
                             capture_output=True, text=True, timeout=5).stdout
        return [r for r in parse_nmcli(out) if r["type"] in ("wifi", "ethernet")]
    except (OSError, subprocess.SubprocessError):
        return []

# ---------- system information ----------
def parse_meminfo(text):
    kb = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(\w+):\s+(\d+)", text, re.M)}
    total, avail = kb.get("MemTotal", 0), kb.get("MemAvailable", 0)
    return {"total_mb": total // 1024, "used_mb": (total - avail) // 1024}

def parse_os_release(text):
    m = re.search(r'^PRETTY_NAME="?([^"\n]+)"?', text, re.M)
    return m.group(1) if m else "Unknown"

def sysinfo(root="/"):
    def rd(p):
        try:
            with open(os.path.join(root, p.lstrip("/"))) as f:
                return f.read()
        except OSError:
            return ""
    cpu = re.search(r"model name\s*:\s*(.+)", rd("/proc/cpuinfo"))
    return {"os": "MARLO OS 0.2", "base": "Debian " + (rd("/etc/debian_version").strip() or parse_os_release(rd("/etc/os-release"))),
            "kernel": os.uname().release, "cpu": cpu.group(1).strip() if cpu else "Unknown",
            **parse_meminfo(rd("/proc/meminfo"))}


# ---------- themes and wallpapers ----------
THEMES = {
    "glass-blue":  {"name": "Glass Blue",  "scheme": "MarloGlass",      "hue": 205},
    "glass-dark":  {"name": "Glass Night", "scheme": "MarloGlass",      "hue": 265},
    "glass-light": {"name": "Glass Light", "scheme": "MarloGlassLight", "hue": 200},
}
WALLPAPER_DIRS = ["/usr/share/wallpapers/MARLO", os.path.expanduser("~/.local/share/wallpapers/MARLO"),
                  os.path.expanduser("~/Pictures")]

def list_themes():
    return [{"id": k, "name": v["name"]} for k, v in THEMES.items()]

def list_wallpapers(dirs=None):
    out = []
    for d in (dirs or WALLPAPER_DIRS):
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    out.append({"path": os.path.join(d, f), "name": os.path.splitext(f)[0]})
    return out

def apply_theme(theme_id, run=False):
    t = THEMES.get(theme_id, THEMES["glass-blue"])
    return _run([["plasma-apply-colorscheme", t["scheme"]]], run)

DECORATIONS = {
    "breeze": {"name": "Breeze (stable)", "library": "org.kde.breeze", "theme": "Breeze"},
    "marlo":  {"name": "MARLO Glass (experimental)", "library": "org.kde.kwin.aurorae", "theme": "__aurorae__svg__MarloGlass"},
}

def list_decorations():
    return [{"id": k, "name": v["name"]} for k, v in DECORATIONS.items()]

def apply_decoration(dec_id, run=False):
    d = DECORATIONS.get(dec_id, DECORATIONS["breeze"])
    kw = ["kwriteconfig5", "--file", "kwinrc", "--group", "org.kde.kdecoration2"]
    return _run([kw + ["--key", "library", d["library"]], kw + ["--key", "theme", d["theme"]],
                 ["qdbus", "org.kde.KWin", "/KWin", "reconfigure"]], run)

def apply_panel_theme(transparent, run=False):
    """Glass (translucent) Plasma theme, or the opaque variant when transparency is off."""
    return _run([["plasma-apply-desktoptheme", "marlo-glass" if transparent else "marlo-glass-opaque"]], run)

def apply_wallpaper(path, run=False):
    return _run([["plasma-apply-wallpaperimage", path]] if path else [], run)

def apply_all(prefs, run=False):
    """Re-apply every saved preference (used at login and after changes)."""
    on = str(prefs.get("transparency", "true")).lower() == "true"
    lite = str(prefs.get("lite", "false")).lower() == "true"
    cmds = apply_theme(prefs.get("theme", "glass-blue"), run)
    cmds += apply_panel_theme(on and not lite, run)
    cmds += apply_decoration(prefs.get("decoration", "breeze"), run)
    cmds += apply_wallpaper(prefs.get("wallpaper", ""), run)
    cmds += apply_appearance(prefs.get("hue", 205), prefs.get("glass", 38),
                             prefs.get("blur", 8) if on else 0, lite or not on, run)
    return cmds

# ---------- display ----------
_ANSI = re.compile(r"\x1b\[[0-9;]*m")

def parse_kscreen(text):
    """Parse `kscreen-doctor -o` into [{name, enabled, modes[{id,size,rate,current}], scale}]."""
    outs = []
    for line in _ANSI.sub("", text).splitlines():
        m = re.match(r"\s*Output:\s*\d+\s+(\S+)\s+(enabled|disabled)", line)
        if not m:
            continue
        modes = [{"id": mm.group(1), "size": mm.group(2), "rate": float(mm.group(3)), "current": "*" in mm.group(4)}
                 for mm in re.finditer(r"(\d+):(\d+x\d+)@([\d.]+)([*!]*)", line)]
        sc = re.search(r"Scale:\s*([\d.]+)", line)
        outs.append({"name": m.group(1), "enabled": m.group(2) == "enabled", "modes": modes,
                     "scale": float(sc.group(1)) if sc else 1.0})
    return outs

def parse_xrandr(text):
    outs, cur = [], None
    for line in text.splitlines():
        m = re.match(r"(\S+) connected", line)
        if m:
            cur = {"name": m.group(1), "enabled": True, "modes": [], "scale": 1.0}
            outs.append(cur)
        elif cur and re.match(r"\s+(\d+x\d+)\s+([\d. *+]+)", line):
            mm = re.match(r"\s+(\d+x\d+)\s+([\d. *+]+)", line)
            cur["modes"].append({"id": mm.group(1), "size": mm.group(1),
                                 "rate": float(re.findall(r"[\d.]+", mm.group(2))[0]), "current": "*" in mm.group(2)})
        elif line and not line.startswith(" "):
            cur = None
    return outs

def get_displays():
    for cmd, parser in ((["kscreen-doctor", "-o"], parse_kscreen), (["xrandr"], parse_xrandr)):
        if shutil.which(cmd[0]):
            try:
                r = parser(subprocess.run(cmd, capture_output=True, text=True, timeout=8).stdout)
                if r:
                    return r
            except (OSError, subprocess.SubprocessError):
                pass
    return []

def set_mode(output, mode_id, run=False):
    if shutil.which("kscreen-doctor") and re.fullmatch(r"\d+", str(mode_id)):
        return _run([["kscreen-doctor", "output.%s.mode.%s" % (output, mode_id)]], run)
    return _run([["xrandr", "--output", output, "--mode", str(mode_id)]], run)

def set_scale(output, scale, run=False):
    s = max(1.0, min(3.0, float(scale)))
    return _run([["kscreen-doctor", "output.%s.scale.%s" % (output, s)]], run)

# ---------- wifi ----------
def _split(line):
    return [p.replace("\\:", ":") for p in re.split(r"(?<!\\):", line)]

def parse_wifi(text):
    nets = {}
    for line in text.strip().splitlines():
        p = _split(line)
        if len(p) >= 4 and p[1]:
            n = {"active": p[0] == "*", "ssid": p[1], "signal": int(p[2] or 0), "secure": p[3] not in ("", "--")}
            if p[1] not in nets or n["signal"] > nets[p[1]]["signal"]:
                nets[p[1]] = n
    return sorted(nets.values(), key=lambda n: (not n["active"], -n["signal"]))

def get_wifi():
    try:
        return parse_wifi(subprocess.run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
                                         capture_output=True, text=True, timeout=15).stdout)
    except (OSError, subprocess.SubprocessError):
        return []

def wifi_connect(ssid, password="", run=False):
    cmd = ["nmcli", "dev", "wifi", "connect", ssid] + (["password", password] if password else [])
    return _run([cmd], run)

def wifi_disconnect(run=False):
    return _run([["nmcli", "dev", "disconnect", "wlan0"]], run)

def ethernet_ip(dev):
    try:
        return subprocess.run(["nmcli", "-g", "IP4.ADDRESS", "dev", "show", dev], capture_output=True,
                              text=True, timeout=5).stdout.strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        return ""

# ---------- audio ----------
def parse_sinks(text):
    sinks = []
    for line in text.strip().splitlines():
        p = line.split("\t")
        if len(p) >= 2:
            sinks.append({"id": p[0], "name": p[1]})
    return sinks

def get_sinks():
    try:
        sinks = parse_sinks(subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True, text=True, timeout=5).stdout)
        d = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=5).stdout.strip()
        for s in sinks:
            s["default"] = s["name"] == d
        return sinks
    except (OSError, subprocess.SubprocessError):
        return []

def set_default_sink(name, run=False):
    return _run([["pactl", "set-default-sink", name]], run)

def toggle_mute(run=False):
    return _run([["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]], run)

# ---------- storage, battery, hardware ----------
def parse_df(text):
    rows = []
    for line in text.strip().splitlines()[1:]:
        p = line.split()
        if len(p) >= 6 and p[0].startswith("/dev/"):
            rows.append({"device": p[0], "total_gb": round(int(p[1]) / 1048576, 1),
                         "used_gb": round(int(p[2]) / 1048576, 1), "mount": p[5]})
    return rows

def get_storage():
    try:
        return parse_df(subprocess.run(["df", "-P", "-k"], capture_output=True, text=True, timeout=5).stdout)
    except (OSError, subprocess.SubprocessError):
        return []

def battery(root="/sys/class/power_supply"):
    try:
        for d in sorted(os.listdir(root)):
            if d.startswith("BAT"):
                def rd(n):
                    with open(os.path.join(root, d, n)) as f:
                        return f.read().strip()
                return {"present": True, "percent": int(rd("capacity")), "status": rd("status")}
    except (OSError, ValueError):
        pass
    return {"present": False, "percent": 0, "status": ""}

def parse_lspci_gpu(text):
    m = re.search(r"(?:VGA compatible controller|3D controller|Display controller):\s*(.+)", text)
    return m.group(1).strip() if m else "Unknown"

def gpu():
    try:
        return parse_lspci_gpu(subprocess.run(["lspci"], capture_output=True, text=True, timeout=5).stdout)
    except (OSError, subprocess.SubprocessError):
        return "Unknown"
