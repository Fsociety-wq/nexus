import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../services"

ShellRoot {
    id: root
    property int closes: 0
    property int activations: 0
    property var remembered: null
    property var lastActivation: null
    property bool closeBeforeActivate: false
    QtObject {
        id: manager
        property bool connected: true
        property var active: ({id:1})
        property var windows: [
            {title:'Editor <plain text>',activated:true,urgent:false,workspace:{id:1,name:'1'},wayland:{appId:'org.kde.kate'}},
            {title:'Firefox Docs',activated:false,urgent:false,workspace:{id:3,name:'3'},wayland:{appId:'firefox'}},
            {title:'Kitty',activated:false,urgent:false,workspace:{id:1,name:'1'},wayland:{appId:'kitty'}}
        ]
        function activate(window) { root.closeBeforeActivate=root.closes>root.activations;root.activations++;root.lastActivation=window; }
    }
    FloatingWindow {
        implicitWidth: 700; implicitHeight: 740; visible: true
        WindowSearch { id: picker; controller: manager; width: 640; height: 650; onCloseRequested: root.closes++ }
        ShortcutGuide { id: guide; width: 640; height: 650; visible: false }
        TestCase { id: input; name: 'WindowInput'; when: false; optional: true }
        Timer {
            running: true; repeat: true; interval: 40
            property int stage: 0
            property bool handling: false
            function check(value,message) { if (!value) { console.error('WINDOW_TOOLS_FAIL '+message);Qt.exit(1);throw new Error(message); } }
            onTriggered: {
                if (handling || !Settings.loaded || Settings.pending) return;
                handling=true;
                try {
                    if (stage===0) {
                        check(picker.results.length===3,'native-shaped model');picker.searchField.text='@3 firefox';
                    } else if (stage===1) {
                        check(picker.results.length===1,'workspace/title search');picker.searchField.forceActiveFocus();input.keyClick(Qt.Key_Return);
                        check(root.activations===1 && root.lastActivation.wayland.appId==='firefox' && root.closeBeforeActivate,'keyboard focus request after close');
                        picker.searchField.text='';picker.currentOnly=true;
                    } else if (stage===2) {
                        check(picker.results.length===2,'current workspace filter');picker.searchField.text='@3';
                    } else if (stage===3) {
                        check(picker.results.length===1,'explicit workspace overrides current-only');
                        const closed=picker.results[0];manager.windows=manager.windows.filter(window => window!==closed);picker.choose(closed);
                        check(root.activations===1,'closed window cannot activate');
                        picker.searchField.text='';picker.currentOnly=false;
                    } else if (stage===4) {
                        picker.move(1);root.remembered=picker.selectedWindow;
                        root.remembered.workspace={id:4,name:'4'};manager.windows=manager.windows.slice();
                    } else if (stage===5) {
                        check(picker.selectedWindow===root.remembered,'selection retained across workspace update');
                        picker.searchField.forceActiveFocus();input.keyClick(Qt.Key_Return);
                        check(root.activations===2 && root.lastActivation===root.remembered,'selected live object activated');
                        picker.visible=false;guide.visible=true;
                        input.findChild(guide,'nothing-shortcut-search').text='Super+F11';
                    } else if (stage===6) {
                        check(guide.results.length===1,'key chord search');input.findChild(guide,'nothing-shortcut-search').text='розмір';
                    } else if (stage===7) {
                        check(guide.results.length>=2,'description search');input.findChild(guide,'nothing-shortcut-search').text='Ctrl Shift Right';
                    } else if (stage===8) {
                        check(guide.results.length===1,'direction and modifier search');input.findChild(guide,'nothing-shortcut-search').text='$(not executed)';
                    } else {
                        check(guide.results.length===0 && root.activations===2,'queries cannot execute');manager.connected=false;picker.choose(root.remembered);
                        check(picker.results.length===0 && root.activations===2,'disconnected guard');console.log('WINDOW_TOOLS_PASS');Qt.quit();
                    }
                    ++stage;
                } finally { handling=false; }
            }
        }
    }
}
