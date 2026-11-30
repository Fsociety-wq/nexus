import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.SystemTray
import "../services"
import "../services/PanelLayout.js" as PanelLayout
import "../themes"
import "../components"

Surface {
    id: bar
    property var hostWindow
    property var workspace: Desktop.workspaceFor(hostWindow?.screen ?? null)
    readonly property bool compact: width < 1180
    readonly property bool narrow: width < 860
    readonly property var workspaceIds: PanelLayout.workspaceIds(workspace?.id ?? 1, width < 600 ? 1 : compact ? 3 : 5)
    property var systemStatus: SystemStatus
    property var mediaController: Media.controller
    property var favoriteApps: Apps.pinned
    property var trayItems: SystemTray.items.values.filter(item => item.status !== Status.Passive)
    readonly property var layoutItem: contentRow
    signal openRequested(string page)
    radius: 17
    RowLayout {
        id: contentRow
        anchors.fill: parent
        anchors.margins: 10
        spacing: bar.narrow ? 3 : 6
        NButton {
            glyph: 'grid'
            text: bar.width > 1500 ? 'Nothing Shell' : ''
            onClicked: bar.openRequested('launcher')
            Accessible.name: 'Open application launcher'
        }
        RowLayout {
            spacing: 3
            Repeater {
                model: bar.workspaceIds
                NButton {
                    id: workspaceButton
                    required property int modelData
                    objectName: 'nothing-workspace-' + modelData
                    text: String(modelData)
                    implicitWidth: 30
                    implicitHeight: 32
                    selected: bar.workspace !== null && bar.workspace.id === modelData
                    enabled: Desktop.connected
                    Accessible.name: 'Workspace ' + modelData
                    hint: 'Workspace ' + modelData + ' · Super+' + (modelData % 10) + ' · Click the active workspace for all'
                    onClicked: {
                        if (selected || bar.workspaceIds.length === 1)
                            bar.openRequested('workspaces');
                        else
                            Desktop.workspace(modelData);
                    }
                    TapHandler {
                        acceptedButtons: Qt.RightButton
                        onTapped: bar.openRequested('workspaces')
                    }
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        width: 4
                        height: 4
                        radius: 2
                        color: Theme.accent
                        visible: workspaceButton.selected
                    }
                }
            }
        }
        RowLayout {
            visible: Settings.values.showPinnedApps && !bar.compact
            spacing: 2
            Repeater {
                model: bar.favoriteApps.slice(0, Math.min(6, Math.max(3, Math.floor((bar.width - 1180) / 220) + 3)))
                NButton {
                    id: pinButton
                    required property var modelData
                    objectName: 'nothing-pinned-' + Apps.idOf(modelData)
                    implicitWidth: 34
                    implicitHeight: 34
                    enabled: !Apps.launching
                    Accessible.name: 'Launch ' + modelData.name
                    hint: modelData.name
                    onClicked: Apps.launch(modelData)
                    AppIcon {
                        anchors.centerIn: parent
                        width: 28
                        height: 28
                        desktopId: Apps.idOf(pinButton.modelData)
                        appIcon: pinButton.modelData.icon || ''
                    }
                }
            }
        }
        Rectangle {
            visible: !bar.narrow
            Layout.preferredWidth: 1
            Layout.preferredHeight: 22
            color: Theme.border
            Layout.leftMargin: 3
            Layout.rightMargin: 3
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 24
            clip: true
            orientation: ListView.Horizontal
            spacing: 4
            model: Desktop.windows
            delegate: NButton {
                required property var modelData
                implicitWidth: Math.min(150, Math.max(60, bar.width * .12))
                implicitHeight: 34
                text: modelData.title || 'Application'
                selected: modelData.activated
                hint: modelData.title || 'Application'
                onClicked: Desktop.activate(modelData)
                Accessible.name: 'Activate ' + (modelData.title || 'application')
            }
        }
        ListView {
            id: trayView
            visible: bar.trayItems.length > 0
            Layout.preferredWidth: Math.min(bar.trayItems.length * 34, bar.narrow ? 34 : bar.compact ? 68 : 102)
            Layout.preferredHeight: 34
            model: bar.trayItems
            clip: true
            orientation: ListView.Horizontal
            spacing: 2
            delegate: NButton {
                id: trayButton
                required property var modelData
                required property int index
                onActiveFocusChanged: if (activeFocus)
                    trayView.positionViewAtIndex(index, ListView.Contain)
                implicitWidth: 32
                implicitHeight: 32
                Accessible.name: modelData.tooltipTitle || modelData.title || modelData.id
                Image {
                    anchors.centerIn: parent
                    source: modelData.icon
                    sourceSize.width: 18
                    sourceSize.height: 18
                }
                onClicked: {
                    if (modelData.onlyMenu)
                        modelData.display(bar.hostWindow, 0, bar.height);
                    else
                        modelData.activate();
                }
                TapHandler {
                    acceptedButtons: Qt.RightButton
                    onTapped: {
                        if (trayButton.modelData.hasMenu)
                            trayButton.modelData.display(bar.hostWindow, 0, bar.height);
                    }
                }
            }
        }
        NButton {
            objectName: 'nothing-fullscreen'
            visible: !bar.compact
            glyph: 'fullscreen'
            enabled: Desktop.connected && Desktop.windows.some(window => window.activated)
            Accessible.name: 'Повний екран активного вікна'
            hint: 'Повний екран · Super+F / Super+F11'
            onClicked: Desktop.toggleFullscreen()
        }
        NButton {
            visible: !bar.narrow
            glyph: 'network'
            text: bar.width > 1600 ? bar.systemStatus.network : ''
            onClicked: bar.openRequested('status')
            Accessible.name: bar.systemStatus.network
        }
        NButton {
            glyph: 'volume'
            text: bar.narrow ? '' : bar.systemStatus.audioReady ? (bar.systemStatus.muted ? 'Muted' : Math.round(bar.systemStatus.volume * 100) + '%') : '—'
            onClicked: bar.openRequested('status')
            Accessible.name: 'Sound controls'
        }
        NButton {
            visible: bar.systemStatus.hasBattery && bar.width >= 520
            glyph: 'battery'
            text: bar.narrow ? '' : bar.systemStatus.batteryPercent + '%'
            onClicked: bar.openRequested('status')
            Accessible.name: 'Battery ' + bar.systemStatus.batteryPercent + ' percent'
        }
        NButton {
            visible: bar.width>=1100 && bar.mediaController.active!==null
            glyph: 'music'
            hint: 'Музика'
            Accessible.name: 'Музичний програвач'
            onClicked: bar.openRequested('music')
        }
        NButton {
            visible: !bar.narrow
            glyph: 'sun'
            onClicked: Settings.setValue('theme', Theme.dark ? 'light' : 'dark')
            Accessible.name: Theme.dark ? 'Use light theme' : 'Use dark theme'
        }
        NButton {
            glyph: 'settings'
            onClicked: bar.openRequested('settings')
            Accessible.name: 'Shell preferences'
            selected: Settings.error !== ''
        }
        NButton {
            visible: !bar.narrow
            glyph: 'bell'
            text: Notices.items.length > 0 ? String(Notices.items.length) : ''
            onClicked: bar.openRequested('notifications')
            Accessible.name: 'Notifications'
        }
        NButton {
            glyph: 'power'
            onClicked: bar.openRequested('session')
            Accessible.name: 'Session and power'
        }
        NButton {
            text: (FocusTimer.running ? (bar.width>=900 ? '◉ ' + FocusTimer.display + ' · ' : '◉ ') : FocusTimer.finished ? '✓ ' : '') + Qt.formatDateTime(clock.date, PanelLayout.panelTimePattern(Settings.values.clockFormat, Settings.values.showPanelDate, bar.compact))
            hint: Qt.formatDateTime(clock.date, 'dddd, d MMMM yyyy') + ' · Календар і нотатки'
            objectName: 'nothing-clock'
            onClicked: bar.openRequested('calendar')
            Accessible.name: 'Календар і нотатки'
        }
    }
    SystemClock {
        id: clock
        precision: SystemClock.Minutes
    }
}
