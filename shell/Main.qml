import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import "../modules"
import "../services"
import "../themes"
import "../components"

ShellRoot {
    id: root
    readonly property bool glyphRunning: GlyphAudio.wanted
    readonly property bool timerRunning: FocusTimer.running
    property var navigation:[]
    function navigate(name) { if(page && page!==name) navigation=navigation.concat([page]);page=name; }
    function back() { if(navigation.length) {const previous=navigation[navigation.length-1];navigation=navigation.slice(0,-1);page=previous;} else page=''; }
    property string page: ''
    property string displayPage: ''
    onPageChanged: { if (page !== '') displayPage = page; else navigation=[]; }
    property var activeScreen: Quickshell.screens[0] ?? null
    function toggle(name, screen) {
        navigation=[];
        activeScreen = screen || activeScreen;
        page = page === name ? '' : name;
    }
    IpcHandler {
        target: 'nothing'
        function launcher(): void {
            root.toggle('launcher', Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused) || root.activeScreen);
        }
        function stirner(): void {root.toggle('stirner',Quickshell.screens.find(s=>Hyprland.monitorFor(s)?.focused) || root.activeScreen);}
        function session(): void { root.toggle('session', root.activeScreen); }
        function windows(): void { root.toggle('windows',Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused) || root.activeScreen); }
        function shortcuts(): void { root.toggle('shortcuts', Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused) || root.activeScreen); }
        function style(): void {
            root.toggle('design', Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused) || root.activeScreen);
        }
        function preferences(): void {
            root.toggle('settings', root.activeScreen);
        }
        function health(): string {
            return JSON.stringify({
                screens: Quickshell.screens.length,
                settingsReady: Settings.loaded,
                settingsPending: Settings.pending,
                page: root.page,
                apps: Apps.entries.length,
                windows: Desktop.windows.length,
                hyprland: Desktop.connected,
                error: Settings.error
            });
        }
        function close(): void {
            root.page = '';
        }
        function quit(): void {
            Qt.quit();
        }
    }
    // One background + one exclusive-zone panel per connected display.
    Variants {
        model: Quickshell.screens
        Scope {
            required property var modelData
            PanelWindow {
                screen: modelData
                anchors {
                    top: true
                    bottom: true
                    left: true
                    right: true
                }
                exclusionMode: ExclusionMode.Ignore
                WlrLayershell.layer: WlrLayer.Background
                WlrLayershell.namespace: 'nothing-desktop'
                WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
                DesktopSurface {
                    anchors.fill: parent
                }
            }
            PanelWindow {
                id: panel
                screen: modelData
                color: 'transparent'
                implicitHeight: Settings.values.panelHeight
                anchors {
                    left: true
                    right: true
                    top: Settings.values.panelPosition === 'top'
                    bottom: Settings.values.panelPosition === 'bottom'
                }
                margins {
                    left: 12
                    right: 12
                    top: 8
                    bottom: 8
                }
                WlrLayershell.layer: WlrLayer.Top
                WlrLayershell.namespace: 'nothing-panel'
                WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
                BarContent {
                    anchors.fill: parent
                    hostWindow: panel
                    onOpenRequested: page => root.toggle(page, panel.screen)
                }
            }
        }
    }
    PanelWindow {
        id: popup
        visible: root.displayPage !== '' && root.activeScreen !== null
        screen: root.activeScreen
        color: 'transparent'
        anchors {
            top: true
            bottom: true
            left: true
            right: true
        }
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: 'nothing-popup'
        WlrLayershell.keyboardFocus: root.page === '' ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
        Rectangle {
            anchors.fill: parent
            color: '#60000000'
            MouseArea {
                anchors.fill: parent
                onClicked: root.page = ''
            }
        }
        Surface {
            id: card
            width: root.displayPage==='stirner'?parent.width*.9:Math.min(680, parent.width - 40)
            height: root.displayPage==='stirner'?parent.height*.66:Math.min(root.displayPage === 'workspaces' ? 380 : 680, parent.height - 80)
            anchors.centerIn: parent
            focus: true
            Keys.onEscapePressed: root.back()
            MouseArea {
                anchors.fill: parent
                onClicked: {}
            }
            RevealMotion {
                surface: card
                shown: root.page !== '' && root.activeScreen !== null
                onConcealed: { if (root.page === '' || root.activeScreen === null) root.displayPage = ''; }
            }
            ModuleFrame {
                anchors.fill: parent
                anchors.margins: 24
                active: popup.visible
                moduleSource: root.displayPage === 'stirner' ? '../modules/StirnerPane.qml' : root.displayPage === 'launcher' ? '../modules/Launcher.qml' : root.displayPage === 'settings' ? '../modules/Preferences.qml' : root.displayPage === 'workspaces' ? '../modules/WorkspacePicker.qml' : root.displayPage === 'session' ? '../modules/SessionPanel.qml' : root.displayPage === 'notifications' ? '../modules/NotificationCenter.qml' : root.displayPage === 'design' ? '../modules/Appearance.qml' : root.displayPage === 'style-editor' ? '../modules/DesignLab.qml' : root.displayPage === 'advanced' ? '../modules/AdvancedPreferences.qml' : root.displayPage === 'shortcuts' ? '../modules/ShortcutGuide.qml' : root.displayPage === 'wallpapers' ? '../modules/Wallpapers.qml' : root.displayPage === 'devices' ? '../modules/DevicesPane.qml' : root.displayPage === 'wifi' ? '../modules/WifiPanel.qml' : root.displayPage === 'music' ? '../modules/MusicPane.qml' : root.displayPage === 'calendar' ? '../modules/DeskTools.qml' : root.displayPage === 'windows' ? '../modules/WindowSearch.qml' : '../modules/StatusPanel.qml'
                onCloseRequested: root.page = ''
                canGoBack:root.navigation.length>0
                onBackRequested:root.back()
                onPageRequested: page => root.navigate(page)
            }
        }
    }
    PanelWindow {
        id: noticePopup
        visible: Notices.latest !== null && root.activeScreen !== null
        screen: root.activeScreen
        color: 'transparent'
        anchors {
            top: true
            right: true
        }
        margins {
            top: Settings.values.panelPosition === 'top' ? Settings.values.panelHeight + 20 : 20
            right: 16
        }
        implicitWidth: Math.min(380, (root.activeScreen?.width || 400) - 32)
        implicitHeight: toast.implicitHeight
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: 'nothing-notification'
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
        NotificationCard {
            id: toast
            anchors.fill: parent
            entry: Notices.latest || ({})
            RevealMotion { surface: toast; shown: noticePopup.visible }
        }
    }
    Connections {
        target: Quickshell
        function onScreensChanged() {
            if (Quickshell.screens.indexOf(root.activeScreen) < 0) {
                root.page = '';
                root.activeScreen = Quickshell.screens[0] ?? null;
            }
        }
    }
}
