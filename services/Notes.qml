pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: root
    property string text: ''
    property string savedText: ''
    property string revision: 'missing'
    property string error: ''
    property bool loaded: false
    property bool busy: false
    property bool hasPrevious: false
    readonly property bool dirty: text !== savedText
    readonly property int limit: 8192
    function edit(value) {
        if (value.length > limit) { error='Ліміт — 8192 символи. Завеликий текст не вставлено.'; return false; }
        text=value;return true;
    }
    function accept(data) {
        text=data.notes.text;savedText=text;revision=data.notes.revision;hasPrevious=data.notes.hasPrevious;loaded=true;
    }
    function load(force) {
        if (busy) return;
        if (dirty && !force) { error='Є незбережена чернетка. Збережи її або підтвердь перечитування.'; return; }
        busy=true;error='';
        Settings.execute(['notes','get'],(okay,data,message) => {
            if (okay) accept(data); else error=message;
            busy=false;
        });
    }
    function save() {
        if (!loaded || busy || !dirty) return;
        busy=true;error='';
        Settings.execute(['notes','set',JSON.stringify({text:text,base:revision})],(okay,data,message) => {
            if (okay) accept(data); else error=message;
            busy=false;
        });
    }
    function previous() {
        if (!loaded || busy || dirty || !hasPrevious) return;
        busy=true;error='';
        Settings.execute(['notes','restore',revision],(okay,data,message) => {
            if (okay) accept(data); else error=message;
            busy=false;
        });
    }
}
