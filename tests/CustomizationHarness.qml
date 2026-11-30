import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../components"
import "../services"
import "../themes"

ShellRoot {
    FloatingWindow {
        implicitWidth: 700; implicitHeight: 740; visible: true
        DeskTools { id: tools; width: 640; height: 650; tab: 'focus' }
        TestCase { id: input; name: 'CustomizationInput'; when: false; optional: true }
        property int completions: 0
        Connections { target: FocusTimer; function onCompleted() { ++window.completions; } }
        id: window
        Timer {
            interval: 40; repeat: true; running: true
            property int stage: 0
            property int attempts: 0
            property bool handling: false
            function check(value,message) { if (!value) {console.error('CUSTOM_FAIL '+message);Qt.exit(1);throw new Error(message);} }
            onTriggered: {
                if (handling) return;
                handling=true;
                try {
                    if (++attempts>180) {check(false,'timeout');return;}
                    if (!Settings.loaded || Settings.pending) return;
                    if (stage===0) {
                        check(!FocusTimer.choose(0) && !FocusTimer.choose(60.5),'invalid durations');
                        check(FocusTimer.choose(60),'choose one minute');
                        FocusTimer.start();const deadline=FocusTimer.deadline;
                        FocusTimer.start();check(FocusTimer.deadline===deadline,'start idempotent');
                        FocusTimer.update(deadline-30000);check(FocusTimer.remaining===30,'deadline countdown');
                        FocusTimer.deadline=Date.now()+30000;FocusTimer.pause();
                        check(!FocusTimer.running && FocusTimer.remaining===30,'pause stores remaining');
                        FocusTimer.start();tools.tab='calendar';
                        check(FocusTimer.running,'survives panel unload');
                        FocusTimer.update(FocusTimer.deadline+1000);
                        FocusTimer.update(FocusTimer.deadline+2000);
                        check(FocusTimer.finished && !FocusTimer.running && window.completions===1,'completion exactly once after suspend');
                        tools.tab='focus';
                    } else if (stage===1) {
                        input.mouseClick(input.findChild(tools,'nothing-focus-reset'));
                        check(FocusTimer.remaining===60 && !FocusTimer.finished,'reset via UI');
                        tools.tab='custom';
                    } else if (stage===2) {
                        const eco=input.findChild(tools,'nothing-eco');check(!!eco,'tiles loaded');
                        input.mouseClick(eco);
                    } else if (stage===3) {
                        check(Theme.eco && !Theme.motion && Theme.duration===0 && Theme.imageLimit===2048,'eco live properties');
                        check(!Desktop.windowAction('floating') && !Desktop.windowAction('exec anything'),'offline actions guarded');
                        Settings.setValue('performance','balanced');
                    } else {
                        check(!Theme.eco && Theme.imageLimit===4096,'restores decode quality');
                        check(Settings.values.animations==='balanced','eco preserves motion preference');
                        console.log('CUSTOM_PASS');Qt.quit();
                    }
                    ++stage;
                } finally {handling=false;}
            }
        }
    }
}
