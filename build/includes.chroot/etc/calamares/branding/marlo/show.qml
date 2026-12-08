import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation
    Timer { interval: 6000; running: true; repeat: true; onTriggered: presentation.goToNextSlide() }

    Slide {
        Rectangle { anchors.fill: parent; color: "#0b1d33" }
        Text { anchors.centerIn: parent; horizontalAlignment: Text.AlignHCenter; color: "white"
               font.pixelSize: 26; text: "Welcome to MARLO OS\nGlass desktop. Light on old hardware." }
    }
    Slide {
        Rectangle { anchors.fill: parent; color: "#0b1d33" }
        Text { anchors.centerIn: parent; horizontalAlignment: Text.AlignHCenter; color: "white"
               font.pixelSize: 26; text: "MARLO Settings\nPersonalize themes, wallpapers, display, network and sound." }
    }
    Slide {
        Rectangle { anchors.fill: parent; color: "#0b1d33" }
        Text { anchors.centerIn: parent; horizontalAlignment: Text.AlignHCenter; color: "white"
               font.pixelSize: 26; text: "Lite mode\nMARLO turns off heavy effects automatically on weaker PCs." }
    }
}
