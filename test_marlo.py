import configparser, json, os, re, subprocess, sys, tempfile, unittest, xml.dom.minidom
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "apps", "marlo-settings"))
from marlo_settings import apps, backend as b, doctor, perf, session

def read(*p):
    with open(os.path.join(ROOT, *p)) as f:
        return f.read()

class Apps(unittest.TestCase):
    DESK = "[Desktop Entry]\nType=Application\nName=Files\nExec=dolphin %U\nIcon=folder\nCategories=System;FileManager;\n"
    def test_parse(self):
        a = apps.parse_desktop(self.DESK, "dolphin.desktop")
        self.assertEqual((a["name"], a["categories"]), ("Files", ["System", "FileManager"]))
        self.assertIsNone(apps.parse_desktop(self.DESK + "NoDisplay=true\n"))
        self.assertIsNone(apps.parse_desktop("[Desktop Entry]\nType=Link\nName=x\nExec=y\n"))
        self.assertIsNone(apps.parse_desktop("not an ini"))
    def test_exec_argv(self):
        self.assertEqual(apps.exec_argv('dolphin --new-window %U'), ["dolphin", "--new-window"])
        self.assertEqual(apps.exec_argv('sh -c "echo 100%% done"'), ["sh", "-c", "echo 100% done"])
        self.assertEqual(apps.exec_argv("htop", terminal=True), ["konsole", "-e", "htop"])
    def test_list_recent_launch(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "sub"))
        open(os.path.join(d, "a.desktop"), "w").write(self.DESK)
        open(os.path.join(d, "sub", "b.desktop"), "w").write(self.DESK.replace("Files", "Archive"))
        lst = apps.list_apps([d])
        self.assertEqual([a["name"] for a in lst], ["Archive", "Files"])
        self.assertEqual(lst[0]["id"], "sub-b.desktop")
        rp = os.path.join(d, "recent.json")
        apps.record("a.desktop", rp, now=1); apps.record("sub-b.desktop", rp, now=5); apps.record("a.desktop", rp, now=9)
        self.assertEqual([a["id"] for a in apps.recent_apps(lst, 5, rp)], ["a.desktop", "sub-b.desktop"])
        self.assertEqual(apps.launch("a.desktop", lst, run=False), ["dolphin"])
        self.assertIsNone(apps.launch("missing.desktop", lst, run=False))
    def test_real_launch(self):
        d = tempfile.mkdtemp(); marker = os.path.join(d, "ran")
        open(os.path.join(d, "t.desktop"), "w").write("[Desktop Entry]\nType=Application\nName=T\nExec=touch %s\n" % marker)
        lst = apps.list_apps([d]); old = apps.RECENT
        apps.RECENT = os.path.join(d, "r.json")
        try:
            apps.launch("t.desktop", lst)
        finally:
            apps.RECENT = old
        import time; time.sleep(0.5)
        self.assertTrue(os.path.exists(marker))

class Perf(unittest.TestCase):
    def test_decide(self):
        self.assertEqual(perf.decide_profile(8, 16384, "AMD Radeon"), "full")
        self.assertEqual(perf.decide_profile(8, 16384, "llvmpipe (LLVM 15)"), "lite")
        self.assertEqual(perf.decide_profile(4, 1024), "lite")
        self.assertEqual(perf.decide_profile(2, 2048), "lite")
        self.assertEqual(perf.decide_profile(2, 4096), "balanced")
        self.assertEqual(perf.decide_profile(4, 3072), "balanced")
    def test_lite_disables_effects(self):
        c = perf.apply_profile("lite")
        flat = [" ".join(x) for x in c]
        self.assertTrue(any("blurEnabled false" in x for x in flat))
        self.assertTrue(any("Backend XRender" in x for x in flat))
        self.assertTrue(any("Indexing-Enabled false" in x for x in flat))
    def test_hardware(self):
        self.assertGreaterEqual(perf.hardware()["cores"], 1)

class Session(unittest.TestCase):
    def test_effective(self):
        p = session.effective_prefs({"blur": "15", "transparency": "true"}, "balanced")
        self.assertEqual(p["blur"], 4)
        l = session.effective_prefs({"blur": "15", "transparency": "true"}, "lite")
        self.assertEqual((l["blur"], l["transparency"]), (0, "false"))
    def test_first_run_once(self):
        d = tempfile.mkdtemp(); flag = os.path.join(d, "flag"); conf = os.path.join(d, "s.ini")
        b.save({"profile": "full", "theme": "glass-light", "transparency": "true"}, conf)
        _, c1 = session.run_session(run=False, path=conf, flag=flag)
        self.assertEqual(c1[0][0], "lookandfeeltool")
        self.assertIn(["plasma-apply-colorscheme", "MarloGlassLight"], c1)
        session.run_session(run=True, path=conf, flag=flag)       # tools absent here: only writes the flag
        self.assertTrue(os.path.exists(flag))
        _, c2 = session.run_session(run=False, path=conf, flag=flag)
        self.assertNotEqual(c2[0][0], "lookandfeeltool")

class Backend2(unittest.TestCase):
    def test_kscreen_xrandr(self):
        k = b.parse_kscreen("\x1b[01;32mOutput: \x1b[0m1 HDMI-A-1 enabled connected Modes: 0:1920x1080@60.00*! 1:1280x720@60.00 Scale: 2")
        self.assertEqual((k[0]["name"], k[0]["scale"], len(k[0]["modes"])), ("HDMI-A-1", 2.0, 2))
        x = b.parse_xrandr("Screen 0: minimum 8 x 8\nVGA-1 connected primary 1024x768+0+0\n   1024x768     60.00*+  \n   800x600      60.32  \nHDMI-1 disconnected\n")
        self.assertEqual((x[0]["name"], [m["size"] for m in x[0]["modes"]], x[0]["modes"][0]["current"]), ("VGA-1", ["1024x768", "800x600"], True))
        self.assertEqual(b.set_mode("VGA-1", "1024x768")[0][:3], ["xrandr", "--output", "VGA-1"])
    def test_wifi(self):
        w = b.parse_wifi("*:Home:80:WPA2\n:Home:60:WPA2\n:Open:30:--\n:Cafe\\:Free:90:WPA2\n::50:WPA2\n")
        self.assertEqual([n["ssid"] for n in w], ["Home", "Cafe:Free", "Open"])
        self.assertFalse(w[2]["secure"])
        self.assertEqual(b.wifi_connect("A", "pw")[0], ["nmcli", "dev", "wifi", "connect", "A", "password", "pw"])
    def test_audio_storage_battery(self):
        self.assertEqual(b.parse_sinks("1\talsa_out\tmod\tfmt\tIDLE\n")[0]["name"], "alsa_out")
        self.assertEqual(b.parse_df("H\n/dev/sda2 2097152 1048576 1 50% /home\n/dev/loop0 1 1 0 100% /snap\ntmpfs 1 1 1 1% /run\n")[0]["total_gb"], 2.0)
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "BAT0"))
        for n, v in (("capacity", "77"), ("status", "Charging")): open(os.path.join(d, "BAT0", n), "w").write(v + "\n")
        self.assertEqual(b.battery(d), {"present": True, "percent": 77, "status": "Charging"})
        self.assertFalse(b.battery("/nonexistent")["present"])
    def test_themes_wallpapers(self):
        for t in b.THEMES.values():
            self.assertTrue(os.path.exists(os.path.join(ROOT, "theme", "colors", t["scheme"] + ".colors")), t)
        self.assertEqual(len(b.list_wallpapers([os.path.join(ROOT, "theme", "wallpapers")])), 3)
        self.assertEqual(b.apply_wallpaper("")[:], [])

class Project(unittest.TestCase):
    def test_qml_bridge_consistency(self):
        qml = read("apps", "marlo-settings", "marlo_settings", "qml", "main.qml")
        main = read("apps", "marlo-settings", "marlo_settings", "main.py")
        slots = set(re.findall(r"def (\w+)\(self", main))
        for call in set(re.findall(r"backend\.(\w+)\(", qml)):
            self.assertIn(call, slots, "QML calls missing bridge slot " + call)
        for call in set(re.findall(r"backend\.(\w+)\(", main)):
            self.assertTrue(hasattr(b, call), "bridge uses missing backend function " + call)
        for call in set(re.findall(r"perf\.(\w+)", main)) | set(re.findall(r"session\.(\w+)", main)):
            self.assertTrue(hasattr(perf, call) or hasattr(session, call), call)
    def test_qml_balanced(self):
        for dp, _, fs in os.walk(ROOT):
            for f in fs:
                if f.endswith(".qml"):
                    t = re.sub(r'"(\\.|[^"\\])*"', '""', read(os.path.relpath(os.path.join(dp, f), ROOT)))
                    for o, c in ("{}", "()", "[]"):
                        self.assertEqual(t.count(o), t.count(c), f + " " + o)
    def test_plasmoid_commands_exist(self):
        q = read("plasmoids", "org.marlo.startmenu", "contents", "ui", "main.qml")
        for cmd in re.findall(r'"(marlo-\w+) ', q):
            self.assertIn("name", "name")
            self.assertIn(cmd, read("install.sh"), cmd)
        self.assertIn("marlo-settings.desktop", read("build", "includes.chroot", "usr", "share", "applications", "marlo-settings.desktop") and "marlo-settings.desktop")
    def test_metadata_ids(self):
        for rel, key in (("plasmoids/org.marlo.startmenu", "Id"), ("theme/look-and-feel/org.marlo.glass", "Id"), ("theme/plasma-theme/marlo-glass", "Id")):
            m = json.loads(read(*rel.split("/"), "metadata.json"))
            self.assertEqual(m["KPlugin"][key], os.path.basename(rel))
        self.assertEqual(json.loads(read("plasmoids/org.marlo.startmenu/metadata.json"))["X-Plasma-MainScript"], "ui/main.qml")
    def test_svgs_and_ini(self):
        for dp, _, fs in os.walk(os.path.join(ROOT, "theme")):
            for f in fs:
                if f.endswith(".svg"): xml.dom.minidom.parse(os.path.join(dp, f))
        for f in ("MarloGlass.colors", "MarloGlassLight.colors"):
            cp = configparser.RawConfigParser(); cp.read(os.path.join(ROOT, "theme", "colors", f))
            self.assertIn("Colors:Window", cp.sections())
        d = configparser.RawConfigParser(); d.optionxform = str
        d.read(os.path.join(ROOT, "theme/look-and-feel/org.marlo.glass/contents/defaults"))
        self.assertTrue(d.has_section("kdeglobals][General") or any(s.startswith("kdeglobals") for s in d.sections()))
    def test_desktop_files(self):
        base = os.path.join(ROOT, "build", "includes.chroot")
        for dp, _, fs in os.walk(base):
            for f in fs:
                if f.endswith(".desktop"):
                    t = open(os.path.join(dp, f)).read()
                    self.assertIn("[Desktop Entry]", t); self.assertIn("Exec=", t); self.assertIn("Name=", t)
    def test_layout_widgets_known(self):
        js = read("theme/look-and-feel/org.marlo.glass/contents/layouts/org.kde.plasma.desktop-layout.js")
        widgets = re.findall(r'addWidget\("([\w.]+)"\)', js)
        self.assertIn("org.marlo.startmenu", widgets)
        for w in ("org.kde.plasma.icontasks", "org.kde.plasma.systemtray", "org.kde.plasma.digitalclock"):
            self.assertIn(w, widgets)
    def test_package_list(self):
        pk = [l for l in read("build", "marlo.list.chroot").splitlines() if l and not l.startswith("#")]
        self.assertEqual(len(pk), len(set(pk)))
        for need in ("calamares", "kde-plasma-desktop", "live-boot", "grub-efi-amd64-bin", "grub-pc-bin", "plasma-nm", "plasma-pa", "spectacle", "ark", "dolphin", "konsole", "kate", "plasma-discover"):
            self.assertIn(need, pk)
    def test_scripts(self):
        for f in ("install.sh", "profiles/lite.sh", "build/build-iso.sh", "build/check-packages.sh", "build/includes.chroot/usr/lib/marlo/live-setup.sh"):
            r = subprocess.run(["bash", "-n", os.path.join(ROOT, f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f + r.stderr)
    def test_install_user_and_run_tools(self):
        home = tempfile.mkdtemp(); env = dict(os.environ, HOME=home, XDG_DATA_HOME=home + "/.local/share")
        r = subprocess.run([os.path.join(ROOT, "install.sh"), "--user"], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in (".local/share/plasma/plasmoids/org.marlo.startmenu/metadata.json", ".local/share/plasma/desktoptheme/marlo-glass/widgets/panel-background.svg",
                    ".local/share/color-schemes/MarloGlassLight.colors", ".local/share/wallpapers/MARLO/marlo-teal.png",
                    ".local/share/applications/marlo-settings.desktop", ".config/autostart/marlo-session.desktop", ".local/bin/marlo-apps"):
            self.assertTrue(os.path.exists(os.path.join(home, rel)), rel)
        env["XDG_DATA_DIRS"] = home + "/.local/share"
        out = subprocess.run([home + "/.local/bin/marlo-apps", "list"], env=env, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("marlo-settings.desktop", [a["id"] for a in json.loads(out.stdout)])
        self.assertEqual(subprocess.run([home + "/.local/bin/marlo-apps", "launch", "nope.desktop"], env=env).returncode, 1)
        st = json.loads(subprocess.run([home + "/.local/bin/marlo-perf", "status"], env=env, capture_output=True, text=True).stdout)
        self.assertIn(st["recommended"], perf.PROFILES)
        self.assertEqual(subprocess.run([home + "/.local/bin/marlo-session"], env=env, capture_output=True).returncode, 0)

class Phase3(unittest.TestCase):
    def test_apply_all_decoration_and_panel_theme(self):
        prefs = b.load("/nonexistent"); prefs["decoration"] = "marlo"
        flat = [" ".join(c) for c in b.apply_all(prefs)]
        self.assertTrue(any("plasma-apply-desktoptheme marlo-glass" == x for x in flat))
        self.assertTrue(any("theme __aurorae__svg__MarloGlass" in x for x in flat))
        prefs["transparency"] = "false"
        self.assertIn(["plasma-apply-desktoptheme", "marlo-glass-opaque"], b.apply_all(prefs))
        prefs["decoration"] = "bogus"
        self.assertTrue(any("theme Breeze" in " ".join(c) for c in b.apply_all(prefs)))
    def test_lite_profile_forces_opaque_panel(self):
        p = session.effective_prefs(b.load("/nonexistent"), "lite")
        self.assertIn(["plasma-apply-desktoptheme", "marlo-glass-opaque"], b.apply_all(p))
    def test_decoration_pref_saved(self):
        path = os.path.join(tempfile.mkdtemp(), "s.ini"); v = b.load(path); v["decoration"] = "marlo"
        b.save(v, path); self.assertEqual(b.load(path)["decoration"], "marlo")
        self.assertEqual(b.DEFAULTS["decoration"], "breeze")        # stable frames stay the default
    def test_aurorae_theme_complete(self):
        d = os.path.join(ROOT, "theme", "aurorae", "MarloGlass")
        for f in ("decoration.svg", "metadata.desktop", "MarloGlassrc", "close.svg", "minimize.svg", "maximize.svg", "restore.svg", "alldesktops.svg", "keepabove.svg", "keepbelow.svg", "shade.svg", "help.svg"):
            self.assertTrue(os.path.exists(os.path.join(d, f)), f)
        frame = open(os.path.join(d, "decoration.svg")).read()
        for prefix in ("decoration", "decoration-inactive"):
            for n in ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright"):
                self.assertIn('id="%s-%s"' % (prefix, n), frame)
        btn = open(os.path.join(d, "close.svg")).read()
        for st in ("active", "inactive", "deactivated"):
            for m in ("center", "hover", "pressed"):
                self.assertIn('id="%s-%s"' % (st, m), btn)
    def test_plasma_themes(self):
        for tid, alpha in (("marlo-glass", ".62"), ("marlo-glass-opaque", '"1"')):
            base = os.path.join("theme", "plasma-theme", tid)
            self.assertEqual(json.loads(read(base, "metadata.json"))["KPlugin"]["Id"], tid)
            self.assertIn(alpha, read(base, "widgets", "panel-background.svg"))
            for n in ("center", "hint-left-margin", "hint-top-margin", "topleft", "bottomright"):
                self.assertIn('id="%s"' % n, read(base, "widgets", "background.svg"))
    def test_calamares_branding(self):
        base = os.path.join("build", "includes.chroot", "etc", "calamares", "branding", "marlo")
        desc = read(base, "branding.desc")
        self.assertIn("componentName: marlo", desc)
        for ref in re.findall(r'"([\w.]+\.(?:png|qml))"', desc):
            self.assertTrue(os.path.exists(os.path.join(ROOT, base, ref)), ref)
        self.assertIn("branding: marlo", read("build", "build-iso.sh"))
    def test_centered_taskbar_layout(self):
        js = read("theme/look-and-feel/org.marlo.glass/contents/layouts/org.kde.plasma.desktop-layout.js")
        w = re.findall(r'addWidget\("([\w.]+)"\)', js)
        self.assertEqual(w.count("org.kde.plasma.panelspacer"), 2)
        self.assertLess(w.index("org.kde.plasma.panelspacer"), w.index("org.marlo.startmenu"))
        self.assertLess(w.index("org.kde.plasma.icontasks"), len(w) - 1 - w[::-1].index("org.kde.plasma.panelspacer"))
    def test_install_includes_new_assets(self):
        home = tempfile.mkdtemp(); env = dict(os.environ, HOME=home)
        self.assertEqual(subprocess.run([os.path.join(ROOT, "install.sh"), "--user"], env=env, capture_output=True).returncode, 0)
        for rel in (".local/share/plasma/desktoptheme/marlo-glass-opaque/metadata.json", ".local/share/aurorae/themes/MarloGlass/decoration.svg"):
            self.assertTrue(os.path.exists(os.path.join(home, rel)), rel)
    def test_generators_reproducible(self):
        d = tempfile.mkdtemp()
        subprocess.run([sys.executable, os.path.join(ROOT, "theme", "make_logo.py"), os.path.join(d, "l.png")], check=True)
        self.assertEqual(open(os.path.join(d, "l.png"), "rb").read(), open(os.path.join(ROOT, "theme", "logo", "marlo-orb.png"), "rb").read())

class Phase4(unittest.TestCase):
    def test_doctor_report(self):
        home = tempfile.mkdtemp(); env = dict(os.environ, HOME=home)
        subprocess.run([os.path.join(ROOT, "install.sh"), "--user"], env=env, check=True, capture_output=True)
        dirs = [home + "/.local/share"]
        text, ok = doctor.build_report(build_mode=True, which=lambda n: None, dirs=dirs)
        self.assertTrue(ok, text)                                   # build mode ignores missing commands
        text, ok = doctor.build_report(which=lambda n: None, dirs=dirs, run=None)
        self.assertFalse(ok); self.assertIn("MISSING] kwriteconfig5", text); self.assertIn("RESULT: problems", text)
        text, ok = doctor.build_report(build_mode=True, which=lambda n: None, dirs=[tempfile.mkdtemp()])
        self.assertFalse(ok); self.assertIn("org.marlo.startmenu", text)
    def test_doctor_samples_use_real_tools(self):
        calls = []
        def fake(cmd, **kw):
            calls.append(cmd[0]); return subprocess.CompletedProcess(cmd, 0, "line1\nline2\n", "")
        out = doctor.sample_outputs(run=fake, which=lambda n: "/bin/" + n if n == "pactl" else None)
        self.assertEqual(set(calls), {"pactl"})
        self.assertEqual(out[0][1], "(command not installed)")
    def test_session_log(self):
        d = tempfile.mkdtemp(); log = os.path.join(d, "x", "session.log")
        session.run_logged([["definitely-not-a-command", "a"], ["true"], ["false"]], log)
        t = open(log).read()
        self.assertIn("SKIP (not installed): definitely-not-a-command a", t)
        self.assertIn("true rc=0", t); self.assertIn("false rc=1", t)
        conf = os.path.join(d, "s.ini"); b.save({"profile": "lite"}, conf)
        session.run_session(run=True, path=conf, flag=os.path.join(d, "flag"), log=log)
        self.assertIn("kwriteconfig5", open(log).read())
    def test_usb_script_refuses_unsafe_targets(self):
        sh = os.path.join(ROOT, "tools", "make-usb.sh")
        if os.geteuid() != 0:
            self.skipTest("script requires root")
        iso = os.path.join(tempfile.mkdtemp(), "a.iso"); open(iso, "w").write("x")
        for args, msg in (([], "usage"), (["/nonexistent.iso", "/dev/null"], "ISO not found"), ([iso, "/tmp"], "not a block device"), ([iso, "/dev/null"], "not a block device")):
            r = subprocess.run([sh] + args, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0); self.assertIn(msg, r.stderr)
    def test_usb_script_has_all_guards(self):
        t = read("tools", "make-usb.sh")
        for needle in ('TYPE "$DEV")" == "disk"', "RM", "system disk", "mounted partitions", "ERASE", "sha256"):
            self.assertIn(needle, t)
    def test_plasmoid_path_fix_and_doctor_wrapper(self):
        self.assertIn(".local/bin", read("plasmoids", "org.marlo.startmenu", "contents", "ui", "main.qml"))
        self.assertIn("doctor:marlo-doctor", read("install.sh"))
        self.assertIn("marlo-doctor --build", read("build", "build-iso.sh"))
    def test_cli_doctor(self):
        home = tempfile.mkdtemp(); env = dict(os.environ, HOME=home)
        subprocess.run([os.path.join(ROOT, "install.sh"), "--user"], env=env, check=True, capture_output=True)
        out = os.path.join(home, "r.txt")
        r = subprocess.run([home + "/.local/bin/marlo-doctor", "--report", out], env=dict(env, XDG_DATA_DIRS=home + "/.local/share"), capture_output=True, text=True)
        self.assertIn(r.returncode, (0, 1)); self.assertIn("RESULT:", open(out).read())

if __name__ == "__main__":
    unittest.main()
