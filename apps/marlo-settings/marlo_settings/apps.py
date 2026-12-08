"""Application discovery, launching and recent-app tracking for the MARLO start menu."""
import configparser, json, os, shlex, subprocess, time

RECENT = os.path.expanduser("~/.local/share/marlo/recent.json")

def desktop_dirs():
    data = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    return [os.path.join(d, "applications") for d in [data] + dirs if d]

def parse_desktop(text, app_id=""):
    """Return an app dict, or None when the entry must not appear in a menu."""
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    try:
        cp.read_string(text)
    except configparser.Error:
        return None
    if not cp.has_section("Desktop Entry"):
        return None
    e = cp["Desktop Entry"]
    if e.get("Type", "Application") != "Application":
        return None
    if e.get("NoDisplay", "false").lower() == "true" or e.get("Hidden", "false").lower() == "true":
        return None
    if not e.get("Name") or not e.get("Exec"):
        return None
    return {"id": app_id, "name": e["Name"], "exec": e["Exec"], "icon": e.get("Icon", "application-x-executable"),
            "comment": e.get("Comment", ""), "categories": [c for c in e.get("Categories", "").split(";") if c],
            "terminal": e.get("Terminal", "false").lower() == "true"}

def list_apps(dirs=None):
    seen, apps = set(), []
    for d in (dirs or desktop_dirs()):
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                if not f.endswith(".desktop"):
                    continue
                app_id = os.path.relpath(os.path.join(root, f), d).replace(os.sep, "-")
                if app_id in seen:
                    continue
                seen.add(app_id)
                try:
                    with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                        a = parse_desktop(fh.read(), app_id)
                except OSError:
                    continue
                if a:
                    a["path"] = os.path.join(root, f)
                    apps.append(a)
    return sorted(apps, key=lambda a: a["name"].lower())

def exec_argv(exec_line, terminal=False):
    """Turn an Exec= line into an argv list (drops %f/%U/... field codes)."""
    out = []
    for tok in shlex.split(exec_line):
        if tok in ("%%",):
            out.append("%")
        elif len(tok) == 2 and tok[0] == "%" and tok[1] in "fFuUdDnNickvm":
            continue
        else:
            out.append(tok.replace("%%", "%"))
    return (["konsole", "-e"] + out) if terminal else out

def load_recent(path=RECENT):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def record(app_id, path=RECENT, now=None):
    data = load_recent(path)
    entry = data.get(app_id, {"count": 0})
    data[app_id] = {"count": entry["count"] + 1, "last": now or time.time()}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)

def recent_apps(apps, limit=6, path=RECENT):
    data = load_recent(path)
    used = [a for a in apps if a["id"] in data]
    used.sort(key=lambda a: data[a["id"]]["last"], reverse=True)
    return used[:limit]

def launch(app_id, apps=None, run=True):
    apps = apps if apps is not None else list_apps()
    app = next((a for a in apps if a["id"] == app_id), None)
    if not app:
        return None
    argv = exec_argv(app["exec"], app["terminal"])
    if run:
        subprocess.Popen(argv, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        record(app_id)
    return argv
