import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

ColumnLayout {
    id: root
    signal closeRequested
    spacing: 18
    RowLayout {
        Heading {
            text: 'System'
        }
        Item {
            Layout.fillWidth: true
        }
        NButton {
            glyph: 'close'
            Accessible.name: 'Close system panel'
            onClicked: root.closeRequested()
        }
    }
    Caption {
        text: SystemStatus.network + (SystemStatus.connection ? ' · ' + SystemStatus.connection : '')
        Layout.fillWidth: true
        font.pixelSize: 14
    }
    Caption {
        text: SystemStatus.hasBattery ? 'Battery · ' + SystemStatus.batteryPercent + '%' : 'No battery reported'
        Layout.fillWidth: true
    }
    Caption {
        text: 'Output volume'
        font.pixelSize: 14
    }
    RowLayout {
        Layout.fillWidth: true
        NButton {
            text: SystemStatus.muted ? 'Unmute' : 'Mute'
            enabled: SystemStatus.audioReady
            onClicked: SystemStatus.toggleMute()
        }
        Slider {
            Layout.fillWidth: true
            from: 0
            to: 1
            value: SystemStatus.volume
            enabled: SystemStatus.audioReady
            onMoved: SystemStatus.setVolume(value)
            Accessible.name: 'Output volume'
        }
        Caption {
            text: SystemStatus.audioReady ? Math.round(SystemStatus.volume * 100) + '%' : 'Unavailable'
        }
    }
    Caption {
        text: 'Device status is live. Missing services are shown as unavailable. Network setup, notifications and power actions belong to the next milestone.'
        Layout.fillWidth: true
    }
    Item {
        Layout.fillHeight: true
    }
}
