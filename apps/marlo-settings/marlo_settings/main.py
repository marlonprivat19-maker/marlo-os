"""Qt entry point: exposes the backend to QML (needs python3-pyqt5)."""
import os, sys
from PyQt5.QtCore import QObject, QUrl, pyqtSlot
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlApplicationEngine
from . import backend, perf, session

class Bridge(QObject):
    def __init__(self):
        super().__init__()
        self.prefs = backend.load()

    def _save(self, **kw):
        self.prefs.update({k: str(v).lower() if isinstance(v, bool) else str(v) for k, v in kw.items()})
        backend.save(self.prefs)

    def _apply(self):
        profile = session.resolve_profile(self.prefs)
        perf.apply_profile(profile, run=True)
        backend.apply_all(session.effective_prefs(self.prefs, profile), run=True)

    @pyqtSlot(str, result=str)
    def pref(self, key):
        return self.prefs.get(key, "")

    # personalization
    @pyqtSlot(result="QVariantList")
    def themes(self): return backend.list_themes()
    @pyqtSlot(result="QVariantList")
    def wallpapers(self): return backend.list_wallpapers()
    @pyqtSlot(str)
    def setTheme(self, t):
        self._save(theme=t, hue=backend.THEMES.get(t, backend.THEMES["glass-blue"])["hue"]); self._apply()
    @pyqtSlot(result="QVariantList")
    def decorations(self): return backend.list_decorations()
    @pyqtSlot(str)
    def setDecoration(self, d):
        self._save(decoration=d); self._apply()
    @pyqtSlot(str)
    def setWallpaper(self, path):
        self._save(wallpaper=path); self._apply()
    @pyqtSlot(int, int, int, bool)
    def setAppearance(self, hue, glass, blur, transparency):
        self._save(hue=hue, glass=glass, blur=blur, transparency=transparency); self._apply()

    # display
    @pyqtSlot(result="QVariantList")
    def displays(self): return backend.get_displays()
    @pyqtSlot(str, str)
    def setMode(self, out, mode): backend.set_mode(out, mode, run=True)
    @pyqtSlot(str, float)
    def setScale(self, out, scale): backend.set_scale(out, scale, run=True)

    # network
    @pyqtSlot(result="QVariantList")
    def network(self): return backend.get_network()
    @pyqtSlot(result="QVariantList")
    def wifi(self): return backend.get_wifi()
    @pyqtSlot(str, str)
    def wifiConnect(self, ssid, pw): backend.wifi_connect(ssid, pw, run=True)
    @pyqtSlot()
    def wifiDisconnect(self): backend.wifi_disconnect(run=True)

    # sound
    @pyqtSlot(result=int)
    def volume(self):
        v = backend.get_volume(); return -1 if v is None else v
    @pyqtSlot(int)
    def setVolume(self, p): backend.set_volume(p, run=True)
    @pyqtSlot()
    def toggleMute(self): backend.toggle_mute(run=True)
    @pyqtSlot(result="QVariantList")
    def sinks(self): return backend.get_sinks()
    @pyqtSlot(str)
    def setSink(self, n): backend.set_default_sink(n, run=True)

    # system / performance
    @pyqtSlot(result="QVariantMap")
    def system(self):
        hw = perf.hardware()
        return {**backend.sysinfo(), "gpu": backend.gpu(), "battery": backend.battery(),
                "recommended": perf.decide_profile(hw["cores"], hw["ram_mb"], perf.detect_gpu())}
    @pyqtSlot(result="QVariantList")
    def storage(self): return backend.get_storage()
    @pyqtSlot(str)
    def setProfile(self, name):
        self._save(profile=name); self._apply()

def main():
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    bridge = Bridge()
    engine.rootContext().setContextProperty("backend", bridge)
    engine.load(QUrl.fromLocalFile(os.path.join(os.path.dirname(__file__), "qml", "main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
