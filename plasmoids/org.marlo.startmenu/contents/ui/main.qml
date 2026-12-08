import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.components 3.0 as PC3

Item {
    id: root
    Plasmoid.preferredRepresentation: Plasmoid.compactRepresentation
    property var allApps: []
    property var recentApps: []
    property var callbacks: ({})

    // Runs a command through Plasma's executable engine and hands stdout to a callback.
    PlasmaCore.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: {
            var cb = root.callbacks[sourceName]
            disconnectSource(sourceName)
            if (cb) { delete root.callbacks[sourceName]; cb(data["stdout"]) }
        }
    }
    // user installs put tools in ~/.local/bin, which plasmashell may not have on PATH
    readonly property string pathFix: "PATH=\"$PATH:$HOME/.local/bin\" "
    function run(cmd, cb) { var c = (cmd.indexOf("marlo-") === 0 ? pathFix : "") + cmd; if (cb) callbacks[c] = cb; exec.connectSource(c) }
    function loadApps() {
        run("marlo-apps list", function (out) { try { allApps = JSON.parse(out) } catch (e) { allApps = [] } })
        run("marlo-apps recent", function (out) { try { recentApps = JSON.parse(out) } catch (e) { recentApps = [] } })
    }
    Component.onCompleted: loadApps()

    readonly property var pinned: [
        { id: "org.kde.dolphin.desktop",        name: "Files",    icon: "system-file-manager" },
        { id: "org.kde.konsole.desktop",        name: "Terminal", icon: "utilities-terminal" },
        { id: "firefox-esr.desktop",            name: "Browser",  icon: "firefox-esr" },
        { id: "marlo-settings.desktop",         name: "Settings", icon: "preferences-system" },
        { id: "org.kde.kate.desktop",           name: "Editor",   icon: "kate" },
        { id: "org.kde.discover.desktop",       name: "Software", icon: "plasmadiscover" },
        { id: "org.kde.spectacle.desktop",      name: "Screenshot", icon: "spectacle" },
        { id: "org.kde.ark.desktop",            name: "Archives", icon: "ark" }
    ]

    Plasmoid.compactRepresentation: MouseArea {
        id: orbArea
        Layout.minimumWidth: PlasmaCore.Units.iconSizes.large
        hoverEnabled: true
        onClicked: { plasmoid.expanded = !plasmoid.expanded; if (plasmoid.expanded) root.loadApps() }
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height) - 6; height: width; radius: width / 2
            border.color: "#99ffffff"
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#7fc4ff" }
                GradientStop { position: 1.0; color: "#0b4a9e" }
            }
            scale: orbArea.containsMouse ? 1.1 : 1.0
            Behavior on scale { NumberAnimation { duration: 120 } }
            Text { anchors.centerIn: parent; text: "M"; color: "white"; font.bold: true; font.pixelSize: parent.height * 0.5 }
        }
    }

    Plasmoid.fullRepresentation: Item {
        id: menu
        Layout.minimumWidth: 460; Layout.minimumHeight: 600
        property string query: ""
        property bool searching: query.length > 0
        // open animation
        opacity: plasmoid.expanded ? 1 : 0
        scale: plasmoid.expanded ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: 160 } }
        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

        function launch(id) { root.run("marlo-apps launch " + id); plasmoid.expanded = false }
        function power(kind) { root.run("qdbus org.kde.ksmserver /KSMServer logout 0 " + kind + " 2") }
        property var results: root.allApps.filter(function (a) {
            var q = query.toLowerCase()
            return a.name.toLowerCase().indexOf(q) >= 0 || (a.comment || "").toLowerCase().indexOf(q) >= 0
        })
        onResultsChanged: appList.currentIndex = 0

        ColumnLayout {
            anchors.fill: parent; anchors.margins: 14; spacing: 8

            PC3.TextField {
                id: search; Layout.fillWidth: true; focus: true
                placeholderText: "Search apps and settings…"
                onTextChanged: menu.query = text
                Keys.onDownPressed: appList.forceActiveFocus()
                onAccepted: {
                    if (menu.results.length > 0) menu.launch(menu.results[0].id)
                    else root.run("qdbus org.kde.krunner /App display")
                }
            }

            // pinned + recent (hidden while searching)
            ColumnLayout { visible: !menu.searching; Layout.fillWidth: true; spacing: 6
                PC3.Label { text: "Pinned"; opacity: 0.7; font.bold: true }
                GridView { id: pins; Layout.fillWidth: true; Layout.preferredHeight: 190
                    cellWidth: width / 4; cellHeight: 92; clip: true; model: root.pinned
                    delegate: MouseArea { width: pins.cellWidth; height: pins.cellHeight; hoverEnabled: true
                        onClicked: menu.launch(modelData.id)
                        Rectangle { anchors.fill: parent; radius: 10; color: "white"; opacity: parent.containsMouse ? 0.15 : 0 }
                        ColumnLayout { anchors.centerIn: parent
                            PlasmaCore.IconItem { source: modelData.icon; Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 40; Layout.preferredHeight: 40 }
                            PC3.Label { text: modelData.name; Layout.alignment: Qt.AlignHCenter } } } }
                PC3.Label { text: "Recent"; opacity: 0.7; font.bold: true; visible: root.recentApps.length > 0 }
                Flow { Layout.fillWidth: true; spacing: 6; visible: root.recentApps.length > 0
                    Repeater { model: root.recentApps
                        delegate: PC3.Button { icon.name: modelData.icon; text: modelData.name; onClicked: menu.launch(modelData.id) } } }
            }

            PC3.Label { text: menu.searching ? "Results" : "All apps"; opacity: 0.7; font.bold: true }
            ListView { id: appList; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                model: menu.results; keyNavigationEnabled: true
                delegate: PC3.ItemDelegate { width: appList.width; text: modelData.name
                    icon.name: modelData.icon; highlighted: ListView.isCurrentItem
                    onClicked: menu.launch(modelData.id) }
                Keys.onReturnPressed: menu.launch(menu.results[currentIndex].id)
            }

            RowLayout { Layout.fillWidth: true
                PlasmaCore.IconItem { source: "user-identity"; Layout.preferredWidth: 32; Layout.preferredHeight: 32 }
                PC3.Label { text: "Marlo User"; Layout.fillWidth: true }
                PC3.ToolButton { icon.name: "preferences-system"; onClicked: menu.launch("marlo-settings.desktop"); PC3.ToolTip.text: "Settings"; PC3.ToolTip.visible: hovered }
                PC3.ToolButton { icon.name: "system-lock-screen"; onClicked: root.run("loginctl lock-session"); PC3.ToolTip.text: "Lock"; PC3.ToolTip.visible: hovered }
                PC3.ToolButton { icon.name: "system-log-out"; onClicked: menu.power(0); PC3.ToolTip.text: "Log out"; PC3.ToolTip.visible: hovered }
                PC3.ToolButton { icon.name: "system-reboot"; onClicked: menu.power(1); PC3.ToolTip.text: "Restart"; PC3.ToolTip.visible: hovered }
                PC3.ToolButton { icon.name: "system-shutdown"; onClicked: menu.power(2); PC3.ToolTip.text: "Shut down"; PC3.ToolTip.visible: hovered }
            }
        }
    }
}
