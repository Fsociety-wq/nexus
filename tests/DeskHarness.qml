import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../services"

ShellRoot {
    FloatingWindow {
        implicitWidth: 700; implicitHeight: 740; visible: true
        DeskTools { id: tools; width: 640; height: 650 }
        TestCase { id: input; name: 'DeskInput'; when: false; optional: true }
        Timer {
            running: true; repeat: true; interval: 40
            property bool handling: false
            property int stage: 0
            property int attempts: 0
            function check(value,message) { if (!value) { console.error('DESK_TOOLS_FAIL '+message);Qt.exit(1);throw new Error(message); } }
            onTriggered: {
                if (handling) return;
                handling=true;
                try {
                if (++attempts>200) { check(false,'timeout');return; }
                if (!Settings.loaded || Settings.pending || Notes.busy) return;
                if (stage===0) {
                    check(!Notes.loaded,'calendar does not read notes');
                    const calendar=input.findChild(tools,'nothing-calendar-pane');
                    calendar.choose(new Date(2024,1,28,12));calendar.forceActiveFocus();input.keyClick(Qt.Key_Right);
                    check(calendar.selected.getDate()===29,'leap-day keyboard '+calendar.selected.toString()+' focused='+calendar.activeFocus);calendar.moveMonth(1);check(calendar.month===2,'next month');
                    input.mouseClick(input.findChild(tools,'nothing-notes-tab'));
                } else if (stage===1) {
                    if (!Notes.loaded) return;
                    check(!Notes.dirty,'initial empty note');
                    const editor=input.findChild(tools,'nothing-quick-note');editor.text='First note <plain>';editor.forceActiveFocus();input.keyClick(Qt.Key_S,Qt.ControlModifier);
                } else if (stage===2) {
                    check(!Notes.dirty && Notes.savedText==='First note <plain>','Ctrl+S saves');
                    input.findChild(tools,'nothing-quick-note').text='Unsaved draft';
                    input.mouseClick(input.findChild(tools,'nothing-calendar-tab'));
                } else if (stage===3) {
                    check(Notes.dirty && Notes.text==='Unsaved draft','draft survives unload');
                    input.mouseClick(input.findChild(tools,'nothing-notes-tab'));
                } else if (stage===4) {
                    check(input.findChild(tools,'nothing-quick-note').text==='Unsaved draft','draft survives reopening');
                    input.mouseClick(input.findChild(tools,'nothing-note-reload'));
                } else if (stage===5) {
                    input.findChild(tools,'nothing-note-discard').reject();check(Notes.text==='Unsaved draft','cancel preserves draft');
                    input.mouseClick(input.findChild(tools,'nothing-note-reload'));
                } else if (stage===6) {
                    input.findChild(tools,'nothing-note-discard').accept();
                } else if (stage===7) {
                    check(Notes.text==='First note <plain>' && !Notes.dirty,'confirmed reload');
                    input.findChild(tools,'nothing-quick-note').text='Second note';input.mouseClick(input.findChild(tools,'nothing-note-save'));
                } else if (stage===8) {
                    check(Notes.savedText==='Second note','button saves');
                    input.mouseClick(input.findChild(tools,'nothing-note-previous'));
                } else {
                    check(Notes.text==='First note <plain>' && !Notes.dirty,'restore previous note');
                    console.log('DESK_TOOLS_PASS');Qt.quit();
                }
                ++stage;
                } finally { handling=false; }
            }
        }
    }
}
