import QtQuick
import Quickshell
import "../components"
import "../services"
import "../themes"

ShellRoot {
    FloatingWindow {
        visible: true
        implicitWidth: 440
        implicitHeight: 160
        AppIcon { id: known; desktopId: 'org.kde.dolphin.desktop' }
        AppIcon { id: unknown; desktopId: 'org.example.unfamiliar.desktop'; x: 50 }
        DotClock { id: clock; text: '12:59 PM'; y: 55 }
        Item { id: card; width: 20; height: 20 }
        RevealMotion { id: motion; surface: card }
        Timer {
            running: true
            repeat: true
            interval: 40
            property int stage: 0
            property int tries: 0
            function check(value, message) {
                if (!value) { console.error('VISUAL_FAIL ' + message); Qt.exit(1); }
            }
            onTriggered: {
                if (!Settings.loaded || Settings.pending) { if (++tries > 100) { check(false, 'settings timeout'); } return; }
                if (stage === 0) {
                    check(known.symbol === 'folder', 'known app classification');
                    check(unknown.symbol === '', 'unknown preserves its own icon');
                    Settings.setValue('reducedMotion', false);
                    Settings.setValue('animations', 'enhanced');
                } else if (stage === 1) {
                    motion.shown = true;
                    check(motion.running, 'reveal starts');
                    Settings.setValue('reducedMotion', true);
                } else if (stage === 2) {
                    check(!motion.running && card.scale === 1 && card.opacity === 1, 'reduce motion settles running transition');
                    motion.shown = false;
                    motion.shown = true;
                    check(!motion.running, 'reduce motion prevents reveal');
                    Settings.setValue('theme', 'light');
                    clock.text = '01:00 AM';
                } else {
                    check(!Theme.dark, 'light theme');
                    check(clock.available, 'clock render context');
                    console.log('VISUAL_PASS'); Qt.quit();
                }
                ++stage;
            }
        }
    }
}
