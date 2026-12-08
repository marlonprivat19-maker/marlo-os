import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps", "marlo-settings"))
from marlo_settings import backend as b

class T(unittest.TestCase):
    def test_hue_rgb_range(self):
        for h in range(0, 361, 15):
            self.assertTrue(all(40 <= c <= 240 for c in b.hue_to_rgb(h)), h)
        self.assertEqual(b.hue_to_rgb(0), b.hue_to_rgb(360))

    def test_save_load_roundtrip(self):
        p = os.path.join(tempfile.mkdtemp(), "x", "s.ini")
        b.save({"hue": 120, "glass": 50, "blur": 10, "lite": "true"}, p)
        v = b.load(p)
        self.assertEqual((v["hue"], v["blur"], v["lite"]), ("120", "10", "true"))
        self.assertEqual(b.load("/nonexistent")["hue"], "205")

    def test_appearance_commands(self):
        c = b.apply_appearance(205, 38, 8)
        self.assertIn(["kwriteconfig5", "--file", "kwinrc", "--group", "Effect-Blur",
                       "--key", "BlurStrength", "8"], c)
        lite = b.apply_appearance(205, 38, 8, lite=True)
        self.assertIn("0", [x for x in lite[0]][-1])
        self.assertIn("false", lite[1])
        self.assertEqual(b.apply_appearance(0, 0, 99)[0][-1], "20")

    def test_volume(self):
        self.assertEqual(b.parse_volume("Volume: front-left: 39321 /  60% / -13.30 dB"), 60)
        self.assertIsNone(b.parse_volume("garbage"))
        self.assertEqual(b.set_volume(999)[0][-1], "150%")
        self.assertEqual(b.set_volume(-5)[0][-1], "0%")

    def test_nmcli(self):
        t = "wlan0:wifi:connected:MARLO\\:NET\neth0:ethernet:unavailable:--\nlo:loopback:unmanaged:--"
        r = b.parse_nmcli(t)
        self.assertEqual(r[0]["connection"], "MARLO:NET")
        self.assertEqual(r[1]["connection"], "")
        self.assertEqual(len(r), 3)

    def test_sysinfo_parsers(self):
        self.assertEqual(b.parse_meminfo("MemTotal: 4194304 kB\nMemAvailable: 3145728 kB\n"),
                         {"total_mb": 4096, "used_mb": 1024})
        self.assertEqual(b.parse_os_release('PRETTY_NAME="Debian GNU/Linux 12 (bookworm)"\n'),
                         "Debian GNU/Linux 12 (bookworm)")
        s = b.sysinfo()
        self.assertEqual(s["os"], "MARLO OS 0.2")
        self.assertTrue(s["base"].startswith("Debian"))
        self.assertGreater(s["total_mb"], 0)

if __name__ == "__main__":
    unittest.main()
