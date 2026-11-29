import QtQuick
import QtTest
import QtQuick.Window
import Quickshell
import Quickshell.Io
import "../modules"
import "../services"
import "../themes"
import "../services/Search.js" as Search

ShellRoot {
    id: root
    property int phase: 0
    property int closes: 0
    property int failedLaunches: 0
    property bool recordedOnLaunch: false
    Connections {
        target: Apps
        function onLaunchFailed(appId, message) {
            root.failedLaunches++;
        }
        function onLaunchSucceeded(appId) {
            root.recordedOnLaunch = Settings.values.recents.indexOf(appId) >= 0;
        }
    }

    property int attempts: 0
    function check(value, message) {
        if (!value) {
            console.error('NOTHING_SHELL_TEST_FAIL ' + message);
            Qt.exit(1);
            throw new Error(message);
        }
    }
    FloatingWindow {
        id: window
        implicitWidth: 1280
        implicitHeight: 800
        visible: true
        color: Theme.background
        TestCase {
            id: inputDriver
            name: 'NothingInput'
            when: false
            optional: true
        }
        Item {
            id: view
            anchors.fill: parent
            DesktopSurface {
                anchors.fill: parent
            }
            BarContent {
                x: 12
                y: 8
                width: parent.width - 24
                height: 60
                hostWindow: window
            }
            Loader {
                id: page
                x: 300
                y: 85
                width: 640
                height: 620
                source: '../modules/Launcher.qml'
                onLoaded: item.closeRequested.connect(() => root.closes++)
            }
        }
        Timer {
            interval: 100
            repeat: true
            running: true
            onTriggered: {
                root.attempts++;
                if (root.attempts > 90) {
                    root.check(false, 'timed out phase ' + root.phase);
                    return;
                }
                if (!Settings.loaded || Apps.entries.length < 2 || !page.item)
                    return;
                if (root.phase === 0) {
                    root.check(Apps.search('alpha', 'All').length === 1, 'search');
                    root.check(Apps.search('', 'Development').length === 1, 'categories');
                    root.check(Apps.search('hidden', 'All').length === 0, 'hidden entry');
                    root.check(Apps.search('alpha nothing', 'All').length === 1, 'multiword search');
                    const accented = {
                        name: 'Café Studio',
                        genericName: '',
                        keywords: ['graphics'],
                        comment: ''
                    };
                    root.check(Search.score(accented, 'CAFE') >= 0, 'case and diacritic folding');
                    root.check(Search.score(accented, 'cafe studio') > Search.score(accented, 'graphics'), 'name relevance over keywords');
                    root.check(Search.score(accented, 'unmatched') === -1, 'unmatched token excluded');
                    page.item.searchField.text = 'alpha';
                    root.check(page.item.results.length === 1, 'launcher results binding');
                    page.item.searchField.text = '';
                    page.item.focusSearch();
                    view.Window.window.requestActivate();
                    inputDriver.keyClick(Qt.Key_Down);
                    root.check(page.item.currentIndex === 1, 'keyboard down');
                    inputDriver.keyClick(Qt.Key_Up);
                    root.check(page.item.currentIndex === 0, 'keyboard up');
                    inputDriver.keyClick(Qt.Key_PageDown);
                    root.check(page.item.currentIndex === page.item.results.length - 1, 'page down');
                    inputDriver.keyClick(Qt.Key_PageUp);
                    root.check(page.item.currentIndex === 0, 'page up');
                    inputDriver.keyClick(Qt.Key_Escape);
                    root.check(root.closes === 1, 'escape closes launcher');
                    root.closes = 0;
                    inputDriver.keyClick(Qt.Key_2, Qt.ControlModifier);
                    root.check(page.item.category === 'Favorites', 'favorites keyboard shortcut');
                    inputDriver.keyClick(Qt.Key_3, Qt.ControlModifier);
                    root.check(page.item.category === 'Recent', 'recent keyboard shortcut');
                    inputDriver.keyClick(Qt.Key_1, Qt.ControlModifier);
                    root.check(page.item.category === 'All', 'all keyboard shortcut');
                    page.item.searchField.text = 'alpha';
                    root.check(Theme.dark, 'initial theme');
                    Settings.setValue('theme', 'light');
                    root.phase = 1;
                } else if (root.phase === 1 && !Theme.dark) {
                    root.check(Theme.text.toString() === '#17181b', 'light palette');
                    Settings.setValue('reducedMotion', true);
                    root.phase = 2;
                } else if (root.phase === 2 && Theme.duration === 0) {
                    page.item.focusSearch();
                    inputDriver.keyClick(Qt.Key_D, Qt.ControlModifier);
                    root.phase = 3;
                } else if (root.phase === 3 && Apps.search('', 'Favorites').length === 1) {
                    page.source = '../modules/Preferences.qml';
                    root.phase = 4;
                } else if (root.phase === 4 && page.status === Loader.Ready) {
                    page.source = '../modules/StatusPanel.qml';
                    root.phase = 5;
                } else if (root.phase === 5 && page.status === Loader.Ready) {
                    root.check(!SystemStatus.audioReady || SystemStatus.volume >= 0, 'audio readiness');
                    page.source = '../modules/Launcher.qml';
                    root.phase = 6;
                } else if (root.phase === 6 && page.status === Loader.Ready) {
                    Apps.launch({
                        id: 'nothing-missing'
                    });
                    root.phase = 7;
                } else if (root.phase === 7 && !Apps.launching) {
                    root.check(root.failedLaunches === 1 && !!Apps.error, 'launch error feedback');
                    root.check(root.closes === 0, 'failed launch must not close launcher');
                    page.item.searchField.text = 'alpha';
                    page.item.focusSearch();
                    inputDriver.keyClick(Qt.Key_Return);
                    Settings.setValue('theme', 'dark');
                    Settings.setValue('rememberRecents', false);
                    root.phase = 8;
                } else if (root.phase === 8 && !Settings.pending && !Apps.launching) {
                    root.check(!Apps.error, 'desktop launch: ' + Apps.error);
                    root.check(root.closes === 1, 'successful launch closes exactly once');
                    root.check(root.recordedOnLaunch, 'recent recorded before next queued setting');
                    root.check(Theme.dark && !Settings.values.rememberRecents && Settings.values.recents.length === 0, 'queued launch/settings/privacy order');
                    Settings.setValue('panelHeight', 999);
                    Settings.setValue('panelPosition', 'bottom');
                    root.phase = 9;
                } else if (root.phase === 9 && !Settings.pending) {
                    root.check(Settings.values.panelHeight === 60 && Settings.values.panelPosition === 'bottom', 'invalid setting preserved previous state and queue recovered');
                    root.check(!Settings.error, 'valid setting clears previous error');
                    const before = JSON.stringify(Settings.values);
                    for (const bad of ['null', '[]', 'not-json']) {
                        Settings.activeRequest = {
                            args: ['config', 'get'],
                            done: null
                        };
                        Settings.response = bad;
                        Settings.finish(0);
                        root.check(!!Settings.error && Settings.activeRequest === null, 'malformed response releases queue');
                        root.check(JSON.stringify(Settings.values) === before, 'malformed response preserves settings');
                    }
                    Settings.refresh();
                    root.phase = 10;
                } else if (root.phase === 10 && !Settings.pending) {
                    root.check(!Settings.error, 'queue recovers after malformed response');
                    console.log('NOTHING_SHELL_TEST_PASS search categories favorites persistence palette reduced-motion modules gio-launch keyboard errors queue privacy');
                    Qt.quit();
                }
            }
        }
    }
}
