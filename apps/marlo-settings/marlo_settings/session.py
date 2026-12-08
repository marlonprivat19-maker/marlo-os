"""Login-time session setup: pick the performance profile and re-apply saved settings."""
import os, shutil, subprocess, time
from . import backend, perf

FIRST_RUN_FLAG = os.path.expanduser("~/.config/marlo/.first-run-done")

def effective_prefs(prefs, profile):
    p = dict(prefs)
    cap = perf.PROFILES[profile]
    p["blur"] = min(int(p.get("blur", 8)), cap["blur"])
    if profile == "lite":
        p["transparency"], p["lite"] = "false", "true"
    return p

def resolve_profile(prefs):
    name = prefs.get("profile", "auto")
    if name in perf.PROFILES:
        return name
    hw = perf.hardware()
    return perf.decide_profile(hw["cores"], hw["ram_mb"], perf.detect_gpu())

def first_run_commands():
    """Apply the MARLO look-and-feel (theme, panel layout, start menu) once per user."""
    return [["lookandfeeltool", "-a", "org.marlo.glass", "--resetLayout"]]

LOG = os.path.expanduser("~/.cache/marlo/session.log")

def run_logged(cmds, log=LOG, timeout=30):
    """Run commands, appending command, result and output to the log so failures can be diagnosed."""
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "a") as f:
        f.write("--- session %s ---\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
        for c in cmds:
            if not shutil.which(c[0]):
                f.write("SKIP (not installed): %s\n" % " ".join(c)); continue
            try:
                r = subprocess.run(c, capture_output=True, text=True, timeout=timeout)
                f.write("%s rc=%d %s\n" % (" ".join(c), r.returncode, (r.stderr or "").strip()[:200]))
            except (OSError, subprocess.SubprocessError) as e:
                f.write("FAIL %s: %s\n" % (" ".join(c), e))

def run_session(run=True, path=backend.CONF, flag=FIRST_RUN_FLAG, log=LOG):
    cmds = []
    first = not os.path.exists(flag)
    if first:
        cmds += first_run_commands()
    prefs = backend.load(path)
    profile = resolve_profile(prefs)
    cmds += perf.apply_profile(profile, False)
    cmds += backend.apply_all(effective_prefs(prefs, profile), False)
    if run:
        run_logged(cmds, log, timeout=60)
        if first:
            os.makedirs(os.path.dirname(flag), exist_ok=True)
            open(flag, "w").close()
    return profile, cmds
