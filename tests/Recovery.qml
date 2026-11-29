import QtQuick
import Quickshell
import "../components"

ShellRoot {
    FloatingWindow {
        visible: true
        implicitWidth: 640
        implicitHeight: 480
        ModuleFrame {
            id: frame
            anchors.fill: parent
            anchors.margins: 24
            moduleSource: 'missing-test-panel.qml'
        }
        Timer {
            property int phase: 0
            property int attempts: 0
            interval: 100
            running: true
            repeat: true
            onTriggered: {
                attempts++;
                if (attempts > 40) {
                    console.error('NOTHING_SHELL_RECOVERY_FAIL timeout');
                    Qt.exit(1);
                    return;
                }
                if (phase === 0 && frame.failed) {
                    if (frame.item !== null) {
                        console.error('NOTHING_SHELL_RECOVERY_FAIL stale item');
                        Qt.exit(1);
                        return;
                    }
                    frame.moduleSource = '../modules/Preferences.qml';
                    frame.retry();
                    phase = 1;
                } else if (phase === 1 && frame.item !== null && !frame.failed) {
                    frame.active = false;
                    phase = 2;
                } else if (phase === 2 && frame.item === null) {
                    frame.active = true;
                    phase = 3;
                } else if (phase === 3 && frame.item !== null) {
                    console.log('NOTHING_SHELL_RECOVERY_PASS failed module, retry and unload');
                    Qt.quit();
                }
            }
        }
    }
}
