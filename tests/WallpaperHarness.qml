import QtQuick
import QtTest
import Quickshell
import "../modules" as Modules
import "../services"

ShellRoot {
    FloatingWindow {
        implicitWidth: 800; implicitHeight: 700; visible: true
        Modules.DesktopSurface { id: desktop; anchors.fill: parent }
        Modules.Wallpapers { id: page; width: 640; height: 600; visible: false }
        TestCase { id: input; name: 'WallpaperInput'; when: false; optional: true }
        Timer {
            running: true; repeat: true; interval: 40
            property int stage: 0
            property int attempts: 0
            function check(value,message) {
                if (!value) { console.error('WALLPAPER_FAIL '+message); Qt.exit(1); throw new Error(message); }
            }
            onTriggered: {
                if (++attempts > 180) { check(false,'timeout'); return; }
                if (!Settings.loaded || Settings.pending) return;
                if (stage === 0) {
                    check(!desktop.imageLoaded,'initial motif');
                    page.importFile(Quickshell.env('NOTHING_SHELL_TEST_WALLPAPER'));
                } else if (stage === 1) {
                    if (!desktop.imageLoaded) return;
                    check(Settings.wallpaperUrl.indexOf('file:') === 0,'local cache URL');
                    page.visible=true;
                } else if (stage === 2) {
                    const slider=input.findChild(page,'nothing-wallpaper-dim');
                    slider.forceActiveFocus();input.keyClick(Qt.Key_Right);
                } else if (stage === 3) {
                    check(Settings.values.wallpaperDim===30,'dim keyboard control');
                    Settings.setValue('wallpaperFit','fit');
                } else if (stage === 4) {
                    check(Settings.values.wallpaperFit==='fit','fit setting');
                    Settings.execute(['wallpaper','clear']);
                } else {
                    check(!desktop.imageLoaded && Settings.wallpaperUrl==='','clear restores motif');
                    check(desktop.clockVisible,'clock retained');
                    console.log('WALLPAPER_PASS');Qt.quit();
                }
                ++stage;
            }
        }
    }
}
