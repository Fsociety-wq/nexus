import QtQuick
import Quickshell
import "../modules"
import "../services"
import "../themes"

ShellRoot {
    // Demonstration windows exist only in this offscreen test harness.
    QtObject {
        id: demoWindows
        property bool connected: true
        property var active: ({id:1})
        property var windows: [
            {title:'Nothing Shell · Main.qml',activated:true,urgent:false,workspace:{id:1,name:'Простір 1'},wayland:{appId:'org.kde.kate'}},
            {title:'Документація · Firefox',activated:false,urgent:false,workspace:{id:3,name:'Простір 3'},wayland:{appId:'firefox'}},
            {title:'Проєкт · Kitty',activated:false,urgent:false,workspace:{id:1,name:'Простір 1'},wayland:{appId:'kitty'}}
        ]
        function activate(window) {}
    }
    // Synthetic media exists only for reproducible screenshots, never in the shell.
    MediaController {
        id: demoMedia
        players: [{dbusName:'org.mpris.MediaPlayer2.demo',identity:'Демонстраційний програвач',trackTitle:'Сигнал вечора',trackArtist:'Nothing Shell · тестові дані',isPlaying:false,canControl:true,canTogglePlaying:true,canGoNext:true,canGoPrevious:true,shuffleSupported:true,shuffle:false,positionSupported:true,lengthSupported:true,canSeek:true,position:74,length:218,uniqueId:1,volumeSupported:true,volume:.6,togglePlaying:function(){},next:function(){},previous:function(){}}]
    }
    FloatingWindow {
        id: window
        implicitWidth: 1280
        implicitHeight: 800
        visible: true
        color: Theme.background
        Item {
            id: view
            anchors.fill: parent
            DesktopSurface {
                anchors.fill: parent
            }
            BarContent {
                id: bar
                x: 12
                y: 8
                width: parent.width - 24
                height: 60
                hostWindow: window
            }
            Rectangle {
                id: card
                width: Quickshell.env('NOTHING_SHELL_HARNESS_PAGE')==='stirner'?parent.width*.9:680
                height: Quickshell.env('NOTHING_SHELL_HARNESS_PAGE')==='stirner'?parent.height*.66:Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'workspaces' ? 380 : 640
                anchors.centerIn: parent
                color: Theme.surface
                radius: 20
                border.color: Theme.border
                Loader {
                    id: page
                    anchors.fill: parent
                    anchors.margins: 24
                    onLoaded: {
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'music') item.controller=demoMedia;
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'windows') item.controller=demoWindows;
                        if (['notes','focus','custom','glyph'].indexOf(Quickshell.env('NOTHING_SHELL_HARNESS_PAGE'))>=0) item.tab=Quickshell.env('NOTHING_SHELL_HARNESS_PAGE');
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'wallpapers') item.importFile(Quickshell.env('NOTHING_SHELL_TEST_WALLPAPER'));
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'tweaks') item.tweaking=true;
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'presets') item.browsePresets();
                        if (Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'design') { item.promptField.text = 'Orbit, панель знизу, м’які кути'; item.inspect(); }
                    }
                    source: Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'stirner' ? '../modules/StirnerPane.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'appearance' ? '../modules/Appearance.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'music' ? '../modules/MusicPane.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'windows' ? '../modules/WindowSearch.qml' : ['calendar','notes','focus','custom','glyph'].indexOf(Quickshell.env('NOTHING_SHELL_HARNESS_PAGE')) >= 0 ? '../modules/DeskTools.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'wallpapers' ? '../modules/Wallpapers.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'shortcuts' ? '../modules/ShortcutGuide.qml' : ['design','presets','tweaks'].indexOf(Quickshell.env('NOTHING_SHELL_HARNESS_PAGE')) >= 0 ? '../modules/DesignLab.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'settings' ? '../modules/Preferences.qml' : Quickshell.env('NOTHING_SHELL_HARNESS_PAGE') === 'workspaces' ? '../modules/WorkspacePicker.qml' : '../modules/Launcher.qml'
                }
            }
        }
        Timer {interval:700;running:Quickshell.env('NOTHING_SHELL_HARNESS_PAGE')==='appearance';onTriggered:page.item.choose('paper')}
        Timer {
            interval: 1500
            running: true
            onTriggered: {
                console.log('NOTHING_SHELL_HARNESS_READY apps=' + Apps.entries.length + ' theme=' + Theme.dark);
                if (Quickshell.env('NOTHING_SHELL_CAPTURE'))
                    view.grabToImage(result => {
                        result.saveToFile(Quickshell.env('NOTHING_SHELL_CAPTURE'));
                        Qt.quit();
                    });
                else
                    Qt.quit();
            }
        }
    }
}
