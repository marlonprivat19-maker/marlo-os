"""Command-line tools: marlo-apps, marlo-perf, marlo-session, marlo-settings (via launcher scripts)."""
import json, sys
from . import apps, backend, perf, session

def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    tool = a.pop(0) if a else ""
    if tool == "apps":
        cmd = a[0] if a else "list"
        everything = apps.list_apps()
        if cmd == "list":
            print(json.dumps([{k: x[k] for k in ("id", "name", "icon", "comment", "categories")} for x in everything]))
        elif cmd == "recent":
            print(json.dumps([{k: x[k] for k in ("id", "name", "icon")} for x in apps.recent_apps(everything)]))
        elif cmd == "launch" and len(a) > 1:
            return 0 if apps.launch(a[1], everything) else 1
        else:
            return 2
    elif tool == "perf":
        cmd = a[0] if a else "status"
        if cmd == "status":
            hw = perf.hardware(); gpu = perf.detect_gpu()
            print(json.dumps({**hw, "renderer": gpu, "recommended": perf.decide_profile(hw["cores"], hw["ram_mb"], gpu)}))
        elif cmd == "auto":
            name, _ = perf.auto(run=True); print(name)
        elif cmd in perf.PROFILES:
            perf.apply_profile(cmd, run=True); print(cmd)
        else:
            return 2
    elif tool == "session":
        print(session.run_session(run=True)[0])
    elif tool == "doctor":
        from . import doctor
        return doctor.main(a)
    elif tool == "settings":
        from .main import main as gui
        gui()
    else:
        print("usage: marlo-cli apps|perf|session|doctor|settings"); return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
