import QtQuick
import QtQuick.Window
import QtTest
import Quickshell
import "../modules"
import "../services"
import "../services/PanelLayout.js" as PanelLayout

ShellRoot {
    id: root
    property int stage: 0
    property int attempts: 0
    property var sizes: [480, 640, 800, 1024, 1280, 1920, 3840]
    property int sizeIndex: 0
    property bool secondPass: false
    property bool launched: false
    property int chosenWorkspace: 0
    property int pickerCloses: 0
    Connections {
        target: Apps
        function onLaunchSucceeded(appId) {
            root.launched = true;
        }
    }
    function check(value, message) {
        if (!value) {
            console.error('NOTHING_SHELL_PANEL_FAIL ' + message);
            Qt.exit(1);
            throw new Error(message);
        }
    }
    FloatingWindow {
        id: window
        implicitWidth: 1280
        implicitHeight: 800
        visible: true
        TestCase {
            id: inputDriver
            name: 'PanelInput'
            when: false
            optional: true
        }
        Item {
            anchors.fill: parent
            DesktopSurface {
                id: desktop
                anchors.fill: parent
            }
            BarContent {
                id: bar
                width: 1280
                height: 60
                hostWindow: window
                workspace: ({
                        id: 8
                    })
            }
            Loader {
                id: preferences
                x: 10
                y: 90
                width: 600
                height: 300
                source: '../modules/Preferences.qml'
            }
        }
        Timer {
            interval: 100
            repeat: true
            running: true
            onTriggered: {
                root.attempts++;
                if (root.attempts > 100) {
                    root.check(false, 'timeout stage ' + root.stage);
                    return;
                }
                if (!Settings.loaded || Settings.pending || Apps.entries.length < 2)
                    return;
                if (root.stage === 0) {
                    root.check(JSON.stringify(PanelLayout.workspaceIds(10, 5)) === '[6,7,8,9,10]', 'workspace 10 visible');
                    root.check(JSON.stringify(PanelLayout.workspaceIds(1, 3)) === '[1,2,3]', 'first workspace');
                    root.check(PanelLayout.workspaceIds(6, 3).indexOf(6) >= 0, 'workspace 6 visible');
                    root.check(PanelLayout.panelTimePattern('12h', true, false).indexOf('AP') >= 0, '12 hour format');
                    root.check(PanelLayout.panelTimePattern('24h', true, true) === 'hh:mm', 'compact clock');
                    Settings.setValue('favorites', ['nothing-alpha']);
                    root.stage = 1;
                } else if (root.stage === 1) {
                    root.check(Apps.pinned.length === 1 && Apps.idOf(Apps.pinned[0]) === 'nothing-alpha', 'pinned entries from favorites');
                    bar.systemStatus = {
                        audioReady: true,
                        muted: false,
                        volume: 1,
                        hasBattery: true,
                        batteryPercent: 100,
                        network: 'Online'
                    };
                    const tray = [], pins = [];
                    for (let i = 0; i < 24; i++) {
                        tray.push({
                            status: 1,
                            id: 'test-' + i,
                            title: 'Test tray',
                            tooltipTitle: 'Test tray',
                            icon: Qt.resolvedUrl('../assets/icons/grid-dark.svg')
                        });
                        pins.push({
                            id: 'test-' + i,
                            name: 'Test favorite',
                            icon: ''
                        });
                    }
                    bar.trayItems = tray;
                    bar.favoriteApps = pins;
                    bar.width = root.sizes[0];
                    root.stage = 2;
                } else if (root.stage === 2) {
                    root.check(bar.workspaceIds.indexOf(8) >= 0, 'active workspace hidden at width ' + bar.width);
                    for (const item of bar.layoutItem.children) {
                        if (item.visible && item.width > 0)
                            root.check(item.x >= -.5 && item.x + item.width <= bar.layoutItem.width + .5, 'panel overflow width ' + bar.width + ' x ' + item.x + ' item ' + item.width + ' row ' + bar.layoutItem.width);
                    }
                    const active = inputDriver.findChild(bar, 'nothing-workspace-8');
                    root.check(active !== null && active.selected, 'active workspace selected at width ' + bar.width);
                    root.sizeIndex++;
                    if (root.sizeIndex < root.sizes.length)
                        bar.width = root.sizes[root.sizeIndex];
                    else if (!root.secondPass) {
                        root.secondPass = true;
                        root.sizeIndex = 0;
                        Settings.setValue('clockFormat', '12h');
                        bar.width = root.sizes[0];
                    } else {
                        bar.favoriteApps = Qt.binding(() => Apps.pinned);
                        Settings.setValue('showDesktopClock', false);
                        root.stage = 3;
                    }
                } else if (root.stage === 3) {
                    root.check(!desktop.clockVisible, 'desktop clock toggle');
                    const pin = inputDriver.findChild(bar, 'nothing-pinned-nothing-alpha');
                    root.check(pin !== null && pin.visible, 'pinned application visible');
                    inputDriver.mouseClick(pin);
                    Settings.setValue('showPinnedApps', false);
                    Settings.setValue('showPanelDate', false);
                    root.stage = 4;
                } else if (root.stage === 4) {
                    root.check(!Settings.values.showPinnedApps && !Settings.values.showPanelDate, 'panel settings persistence');
                    root.check(preferences.status === Loader.Ready, 'preferences on short window');
                    root.check(root.launched && !Apps.error, 'pinned button launches app');
                    const scroll = inputDriver.findChild(preferences.item, 'nothing-preferences-scroll');
                    root.check(scroll.contentHeight > scroll.availableHeight, 'short preferences page scrolls');
                    const scrollBar = inputDriver.findChild(preferences.item, 'nothing-options-scrollbar');
                    root.check(scrollBar.visible && scrollBar.height > 200 && scrollBar.width >= 4, 'scrollbar has usable viewport geometry');
                    scroll.contentItem.contentY = scroll.contentHeight - scroll.availableHeight;
                    root.stage = 5;
                } else if (root.stage === 5) {
                    const reset = inputDriver.findChild(preferences.item, 'nothing-preferences-advanced');
                    const position = reset.mapToItem(preferences.item, 0, 0);
                    root.check(position.y >= 0 && position.y + reset.height <= preferences.height + .5, 'bottom preference reachable');
                    preferences.source = '../modules/WorkspacePicker.qml';
                    root.stage = 6;
                } else if (root.stage === 6 && preferences.status === Loader.Ready) {
                    root.check(!preferences.item.available, 'workspace picker handles missing compositor');
                    preferences.item.controller = {
                        connected: true,
                        active: {
                            id: 8
                        },
                        workspace: number => root.chosenWorkspace = number
                    };
                    preferences.item.closeRequested.connect(() => root.pickerCloses++);
                    const tile = inputDriver.findChild(preferences.item, 'nothing-select-workspace-10');
                    inputDriver.mouseClick(tile);
                    root.stage = 7;
                } else if (root.stage === 7) {
                    root.check(root.chosenWorkspace === 10 && root.pickerCloses === 1, 'workspace click dispatch and close');
                    preferences.item.forceActiveFocus();
                    inputDriver.keyClick(Qt.Key_7);
                    root.check(root.chosenWorkspace === 7 && root.pickerCloses === 2, 'workspace number-key dispatch');
                    console.log('NOTHING_SHELL_PANEL_PASS responsive widths active-workspace favorites clock preferences picker');
                    Qt.quit();
                }
            }
        }
    }
}
