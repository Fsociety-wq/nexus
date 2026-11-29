import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    property var controller: Desktop
    readonly property bool available: controller.connected
    signal closeRequested
    focus: true
    function activate(number) {
        if (!available || !Number.isInteger(number) || number < 1 || number > 10)
            return;
        controller.workspace(number);
        closeRequested();
    }
    Keys.onPressed: event => {
        if (event.key >= Qt.Key_1 && event.key <= Qt.Key_9) {
            activate(event.key - Qt.Key_0);
            event.accepted = true;
        } else if (event.key === Qt.Key_0) {
            activate(10);
            event.accepted = true;
        } else if (event.key === Qt.Key_Escape) {
            closeRequested();
            event.accepted = true;
        }
    }
    Component.onCompleted: Qt.callLater(() => root.forceActiveFocus())
    ColumnLayout {
        anchors.fill: parent
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            Heading {
                text: 'Workspaces'
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Close workspace picker'
                onClicked: root.closeRequested()
            }
        }
        Caption {
            text: root.available ? 'Choose a workspace or press 1–9 / 0 for 10.' : 'Hyprland is not connected. Workspace controls are unavailable.'
            Layout.fillWidth: true
        }
        ScrollView {
            id: scroller
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            palette.window: Theme.surface
            palette.base: Theme.background
            palette.text: Theme.text
            palette.highlight: Theme.accent
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical: NScrollBar {
                objectName: 'nothing-options-scrollbar'
                parent: scroller
                x: scroller.width - width
                y: 0
                height: scroller.height
            }
            rightPadding: 12
            Flow {
                width: scroller.availableWidth
                spacing: 8
                Repeater {
                    model: 10
                    NButton {
                        required property int index
                        objectName: 'nothing-select-workspace-' + (index + 1)
                        text: String(index + 1).padStart(2, '0')
                        implicitWidth: 96
                        implicitHeight: 52
                        enabled: root.available
                        selected: root.controller.active !== null && root.controller.active.id === index + 1
                        Accessible.name: 'Switch to workspace ' + (index + 1)
                        onClicked: root.activate(index + 1)
                    }
                }
            }
        }
        Caption {
            text: 'Hyprland manages workspace placement and window tiling.'
            Layout.fillWidth: true
        }
    }
}
