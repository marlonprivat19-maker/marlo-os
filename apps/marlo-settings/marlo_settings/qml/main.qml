import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

ApplicationWindow {
    id: win
    visible: true; width: 860; height: 560; minimumWidth: 700; minimumHeight: 460
    title: "MARLO Settings"; color: "#101c2e"
    property color fg: "#f0f6ff"
    property color dim: "#b9c7da"
    property color accent: Qt.hsla(hue.value / 360, 0.9, 0.6, 1)
    property var sysinfo: ({})

    function applyLook() { backend.setAppearance(hue.value, glass.value, blur.value, transp.checked) }
    function refresh(page) {
        if (page === 1) displayRepeater.model = backend.displays()
        if (page === 2) { wifiList.model = backend.wifi(); ethRepeater.model = backend.network() }
        if (page === 3) { sinkBox.model = backend.sinks(); vol.value = Math.max(0, backend.volume()) }
        if (page === 4) { sysinfo = backend.system(); storageRepeater.model = backend.storage() }
    }

    RowLayout {
        anchors.fill: parent; spacing: 0
        ListView {
            id: nav
            Layout.preferredWidth: 200; Layout.fillHeight: true
            model: ["Personalization", "Display", "Network", "Sound", "System"]
            currentIndex: 0
            onCurrentIndexChanged: win.refresh(currentIndex)
            delegate: ItemDelegate {
                width: nav.width; text: modelData; highlighted: ListView.isCurrentItem
                onClicked: nav.currentIndex = index
            }
        }
        StackLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.margins: 24
            currentIndex: nav.currentIndex

            // ---- 0 Personalization ----
            ScrollView { clip: true
                ColumnLayout { width: win.width - 280; spacing: 12
                    Label { text: "Personalization"; font.pixelSize: 24; color: fg }
                    Label { text: "Theme"; color: fg }
                    ComboBox { id: themeBox; Layout.fillWidth: true; model: backend.themes(); textRole: "name"
                        Component.onCompleted: { for (var i = 0; i < model.length; i++) if (model[i].id === backend.pref("theme")) currentIndex = i }
                        onActivated: backend.setTheme(model[index].id) }
                    Label { text: "Window frames"; color: fg }
                    ComboBox { id: decBox; Layout.fillWidth: true; model: backend.decorations(); textRole: "name"
                        Component.onCompleted: { for (var i = 0; i < model.length; i++) if (model[i].id === backend.pref("decoration")) currentIndex = i }
                        onActivated: backend.setDecoration(model[index].id) }
                    Label { text: "Wallpaper"; color: fg }
                    GridView { id: wpGrid; Layout.fillWidth: true; Layout.preferredHeight: 140
                        cellWidth: 170; cellHeight: 120; clip: true; model: backend.wallpapers()
                        delegate: Image { width: 160; height: 110; fillMode: Image.PreserveAspectCrop
                            source: "file://" + modelData.path; sourceSize.width: 320; asynchronous: true
                            MouseArea { anchors.fill: parent; onClicked: backend.setWallpaper(modelData.path) } } }
                    Label { text: "Accent colour"; color: fg }
                    Slider { id: hue; Layout.fillWidth: true; from: 0; to: 360; value: Number(backend.pref("hue")); onMoved: win.applyLook() }
                    Switch { id: transp; text: "Transparency and blur"; checked: backend.pref("transparency") !== "false"; onToggled: win.applyLook() }
                    Label { text: "Glass opacity"; color: fg }
                    Slider { id: glass; Layout.fillWidth: true; from: 5; to: 85; value: Number(backend.pref("glass")); onMoved: win.applyLook() }
                    Label { text: "Blur strength"; color: fg }
                    Slider { id: blur; Layout.fillWidth: true; from: 0; to: 20; value: Number(backend.pref("blur")); onMoved: win.applyLook() }
                }
            }

            // ---- 1 Display ----
            ScrollView { clip: true
                ColumnLayout { width: win.width - 280; spacing: 12
                    Label { text: "Display"; font.pixelSize: 24; color: fg }
                    Label { visible: displayRepeater.count === 0; color: dim; text: "No display information available (kscreen-doctor / xrandr not found)." }
                    Repeater { id: displayRepeater
                        delegate: ColumnLayout { Layout.fillWidth: true
                            property var out: modelData
                            Label { text: out.name; color: fg; font.bold: true }
                            ComboBox { Layout.fillWidth: true; model: out.modes; textRole: "size"
                                Component.onCompleted: { for (var i = 0; i < out.modes.length; i++) if (out.modes[i].current) currentIndex = i }
                                displayText: out.modes.length ? currentText + " @ " + out.modes[currentIndex].rate + " Hz" : ""
                                onActivated: backend.setMode(out.name, out.modes[index].id) }
                            RowLayout { Label { text: "Scale"; color: fg }
                                ComboBox { model: ["1", "1.25", "1.5", "2"]
                                    Component.onCompleted: currentIndex = Math.max(0, find(String(out.scale)))
                                    onActivated: backend.setScale(out.name, Number(currentText)) } } } }
                    Button { text: "Advanced monitor layout…"; onClicked: Qt.openUrlExternally("systemsettings://kcm_kscreen") }
                }
            }

            // ---- 2 Network ----
            ScrollView { clip: true
                ColumnLayout { width: win.width - 280; spacing: 10
                    Label { text: "Network"; font.pixelSize: 24; color: fg }
                    Repeater { id: ethRepeater; delegate: Label { color: fg
                        text: modelData.type + " " + modelData.device + ": " + modelData.state + (modelData.connection ? " (" + modelData.connection + ")" : "") } }
                    RowLayout { Label { text: "Wi-Fi"; color: fg; font.bold: true; Layout.fillWidth: true }
                        Button { text: "Rescan"; onClicked: wifiList.model = backend.wifi() }
                        Button { text: "Disconnect"; onClicked: backend.wifiDisconnect() } }
                    Repeater { id: wifiList
                        delegate: RowLayout { Layout.fillWidth: true
                            Label { text: (modelData.active ? "● " : "") + modelData.ssid + (modelData.secure ? " 🔒" : ""); color: fg; Layout.fillWidth: true }
                            Label { text: modelData.signal + "%"; color: dim }
                            TextField { id: pw; visible: modelData.secure && !modelData.active; echoMode: TextInput.Password; placeholderText: "Password"; Layout.preferredWidth: 140 }
                            Button { text: "Connect"; visible: !modelData.active; onClicked: backend.wifiConnect(modelData.ssid, pw.text) } } }
                    Button { text: "Advanced network settings…"; onClicked: Qt.openUrlExternally("systemsettings://kcm_networkmanagement") }
                }
            }

            // ---- 3 Sound ----
            ColumnLayout { spacing: 12
                Label { text: "Sound"; font.pixelSize: 24; color: fg }
                Label { text: "Master volume"; color: fg }
                RowLayout { Slider { id: vol; Layout.fillWidth: true; from: 0; to: 100; onMoved: backend.setVolume(value) }
                    Button { text: "Mute / unmute"; onClicked: backend.toggleMute() } }
                Label { text: "Output device"; color: fg }
                ComboBox { id: sinkBox; Layout.fillWidth: true; textRole: "name"
                    onModelChanged: { for (var i = 0; i < model.length; i++) if (model[i].default) currentIndex = i }
                    onActivated: backend.setSink(model[index].name) }
                Item { Layout.fillHeight: true } }

            // ---- 4 System ----
            ScrollView { clip: true
                ColumnLayout { width: win.width - 280; spacing: 8
                    Label { text: "System"; font.pixelSize: 24; color: fg }
                    Label { color: fg; text: (sysinfo.os || "") + "  ·  based on " + (sysinfo.base || "") }
                    Label { color: fg; text: "Kernel " + (sysinfo.kernel || "") }
                    Label { color: fg; text: "CPU " + (sysinfo.cpu || "") }
                    Label { color: fg; text: "GPU " + (sysinfo.gpu || "") }
                    Label { color: fg; text: "Memory " + (sysinfo.used_mb || 0) + " / " + (sysinfo.total_mb || 0) + " MB" }
                    Label { color: fg; visible: sysinfo.battery ? sysinfo.battery.present : false
                        text: "Battery " + (sysinfo.battery ? sysinfo.battery.percent + "% " + sysinfo.battery.status : "") }
                    Label { text: "Storage"; color: fg; font.bold: true }
                    Repeater { id: storageRepeater; delegate: Label { color: fg
                        text: modelData.mount + "  " + modelData.used_gb + " / " + modelData.total_gb + " GB  (" + modelData.device + ")" } }
                    Label { text: "Performance profile (recommended for this PC: " + (sysinfo.recommended || "?") + ")"; color: fg; font.bold: true }
                    ComboBox { Layout.fillWidth: true; model: ["auto", "full", "balanced", "lite"]
                        Component.onCompleted: currentIndex = Math.max(0, find(backend.pref("profile")))
                        onActivated: backend.setProfile(currentText) }
                }
            }
        }
    }
    Component.onCompleted: refresh(0)
}
