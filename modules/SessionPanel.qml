import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import "../services"
import "../components"
import "../themes"

Item {
    id: root
    signal closeRequested
    signal pageRequested(string page)
    property var caps: ({})
    property string pending: ''
    property string error: ''
    function execute(action, confirmed) {
        if (worker.running)
            return;
        worker.command = ['python3', Settings.helper, 'session', action].concat(confirmed ? ['--confirm'] : []);
        worker.running = true;
    }
    Process {
        id: worker
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const data = JSON.parse(text);
                    if (data.capabilities)
                        root.caps = data.capabilities;
                    if (data.error)
                        root.error = data.error;
                    else if (data.okay)
                        root.closeRequested();
                } catch (e) {
                    root.error = 'Invalid session response.';
                }
            }
        }
    }
    Timer {
        interval: 125000
        running: worker.running
        onTriggered: {
            root.error = 'Session action timed out.';
            worker.signal(9);
        }
    }
    Component.onCompleted: execute('capabilities', false)
    ColumnLayout {
        anchors.fill: parent
        spacing: 16
        RowLayout {
            Heading {
                text: 'Session'
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Close session menu'
                onClicked: root.closeRequested()
            }
        }
        Caption {
            Layout.fillWidth: true
            text: root.caps.nested ? 'Test session: power actions are disabled; locking affects only this nested display.' : 'Nothing Shell standalone session. Suspend stays disabled until lock-before-sleep integration is verified. Save work before ending the session.'
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: [
                    {
                        id: 'lock',
                        name: 'Lock screen'
                    },
                    {
                        id: 'logout',
                        name: 'End session'
                    },
                    {
                        id: 'suspend',
                        name: 'Suspend'
                    },
                    {
                        id: 'reboot',
                        name: 'Restart computer'
                    },
                    {
                        id: 'poweroff',
                        name: 'Power off'
                    }
                ]
                NButton {
                    required property var modelData
                    text: modelData.name
                    enabled: !!root.caps[modelData.id] && !worker.running
                    onClicked: {
                        if (['logout', 'reboot', 'poweroff'].indexOf(modelData.id) >= 0)
                            root.pending = modelData.id;
                        else
                            root.execute(modelData.id, false);
                    }
                }
            }
        }
        RowLayout {
            visible: root.pending !== ''
            Caption {
                text: 'Confirm: ' + root.pending + '?'
                Layout.fillWidth: true
            }
            NButton {
                text: 'Cancel'
                onClicked: root.pending = ''
            }
            NButton {
                text: 'Confirm'
                enabled: !worker.running
                onClicked: root.execute(root.pending, true)
            }
        }
        NButton {
            text: 'Notifications'
            onClicked: root.pageRequested('notifications')
        }
        Caption {
            Layout.fillWidth: true
            text: root.error
            visible: root.error !== ''
            color: Theme.accent
        }
        Item {
            Layout.fillHeight: true
        }
    }
}
