"""Hardware detection and automatic performance profile selection."""
import os, re, shutil, subprocess

PROFILES = {
    "full":     {"blur": 8, "blur_on": True,  "anim": 3, "backend": "OpenGL",  "baloo": True},
    "balanced": {"blur": 4, "blur_on": True,  "anim": 4, "backend": "OpenGL",  "baloo": False},
    "lite":     {"blur": 0, "blur_on": False, "anim": 6, "backend": "XRender", "baloo": False},
}
SOFTWARE = ("llvmpipe", "softpipe", "swrast", "software")

def detect_gpu():
    """Return the OpenGL renderer string, or '' when it cannot be determined."""
    if shutil.which("glxinfo"):
        try:
            out = subprocess.run(["glxinfo", "-B"], capture_output=True, text=True, timeout=8).stdout
            m = re.search(r"OpenGL renderer string:\s*(.+)", out)
            if m:
                return m.group(1).strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return ""

def hardware(root="/"):
    def rd(p):
        try:
            with open(os.path.join(root, p.lstrip("/"))) as f:
                return f.read()
        except OSError:
            return ""
    mem = re.search(r"MemTotal:\s+(\d+)", rd("/proc/meminfo"))
    cores = len(re.findall(r"^processor\s*:", rd("/proc/cpuinfo"), re.M)) or (os.cpu_count() or 1)
    return {"cores": cores, "ram_mb": int(mem.group(1)) // 1024 if mem else 0}

def decide_profile(cores, ram_mb, renderer=""):
    """Pick full / balanced / lite. Software rendering or very little RAM always means lite."""
    if renderer and any(s in renderer.lower() for s in SOFTWARE):
        return "lite"
    if ram_mb and ram_mb < 2048:
        return "lite"
    if cores <= 2 and ram_mb < 3072:
        return "lite"
    if ram_mb < 4096 or cores <= 2:
        return "balanced"
    return "full"

def apply_profile(name, run=False):
    p = PROFILES[name]
    kw = ["kwriteconfig5", "--file", "kwinrc"]
    cmds = [
        kw + ["--group", "Plugins", "--key", "blurEnabled", "true" if p["blur_on"] else "false"],
        kw + ["--group", "Effect-Blur", "--key", "BlurStrength", str(p["blur"])],
        kw + ["--group", "Compositing", "--key", "AnimationSpeed", str(p["anim"])],
        kw + ["--group", "Compositing", "--key", "Backend", p["backend"]],
        ["kwriteconfig5", "--file", "baloofilerc", "--group", "Basic Settings",
         "--key", "Indexing-Enabled", "true" if p["baloo"] else "false"],
        ["qdbus", "org.kde.KWin", "/KWin", "reconfigure"],
    ]
    if run:
        for c in cmds:
            if shutil.which(c[0]):
                subprocess.run(c, check=False, timeout=15)
    return cmds

def auto(run=False):
    hw = hardware()
    name = decide_profile(hw["cores"], hw["ram_mb"], detect_gpu())
    return name, apply_profile(name, run)
