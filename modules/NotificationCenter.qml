import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal closeRequested
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading {
                text: 'Notifications'
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Close notifications'
                onClicked: root.closeRequested()
            }
        }
        RowLayout {
            Layout.fillWidth: true
            NButton {
                text: Settings.values.doNotDisturb ? 'DND on' : 'DND off'
                selected: Settings.values.doNotDisturb
                onClicked: Settings.setValue('doNotDisturb', !Settings.values.doNotDisturb)
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                text: 'Clear'
                enabled: Notices.items.length > 0
                onClicked: Notices.clear()
            }
        }
        Caption {
            Layout.fillWidth: true
            text: Notices.enabled ? 'History stays in memory until the shell restarts.' : 'The notification server starts only on a private Nothing Shell session bus.'
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            model: Notices.grouped
            ScrollBar.vertical: NScrollBar {}
            delegate: NotificationCard {
                required property var modelData
                width: ListView.view.width
                entry: modelData
                expanded: true
            }
            Caption {
                anchors.centerIn: parent
                visible: Notices.items.length === 0
                text: 'No notifications.'
            }
        }
    }
}
