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
                text: 'Завершення роботи'
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Закрити меню сеансу'
                onClicked: root.closeRequested()
            }
        }
        Caption {
            Layout.fillWidth: true
            text: root.caps.nested ? 'Тест у вікні: вимкнення комп’ютера недоступне; блокування стосується лише тестового екрана.' : 'Збережи роботу перед виходом. Сон поки недоступний: блокування перед сном ще потребує перевірки.'
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: [
                    {
                        id: 'lock',
                        name: 'Заблокувати'
                    },
                    {
                        id: 'logout',
                        name: 'Вийти із сеансу'
                    },
                    {
                        id: 'suspend',
                        name: 'Сон'
                    },
                    {
                        id: 'reboot',
                        name: 'Перезапустити'
                    },
                    {
                        id: 'poweroff',
                        name: 'Вимкнути'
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
                text: ({logout:'Вийти із сеансу?',reboot:'Перезапустити комп’ютер?',poweroff:'Вимкнути комп’ютер?'})[root.pending] || 'Підтвердити дію?'
                Layout.fillWidth: true
            }
            NButton {
                text: 'Скасувати'
                onClicked: root.pending = ''
            }
            NButton {
                text: 'Підтвердити'
                enabled: !worker.running
                onClicked: root.execute(root.pending, true)
            }
        }
        NButton {
            text: 'Сповіщення'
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
