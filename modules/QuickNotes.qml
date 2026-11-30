import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../themes"
import "../services"

Item {
    id: root
    function focusEditor() { if (visible && Notes.loaded) editor.forceActiveFocus(); }
    Component.onCompleted: { if (!Notes.loaded) Notes.load(false); else Qt.callLater(root.focusEditor); }
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Caption { text: Notes.busy ? 'Зачекай…' : Notes.dirty ? 'Є незбережена чернетка' : Notes.loaded ? (Notes.revision==='missing' ? 'Порожня нотатка' : 'Немає незбережених змін') : 'Нотатки ще не завантажено'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
            Caption { text: Notes.text.length+' / '+Notes.limit; font.family: Theme.mono; font.pixelSize: 10 }
        }
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            TextArea {
                id: editor
                objectName: 'nothing-quick-note'
                text: Notes.text
                textFormat: TextEdit.PlainText
                wrapMode: TextEdit.Wrap
                selectByMouse: true
                readOnly: !Notes.loaded || Notes.busy
                placeholderText: 'Ідея, список справ, кілька слів для себе…'
                color: Theme.text
                placeholderTextColor: Theme.muted
                font.family: Theme.sans
                font.pixelSize: 15
                padding: 16
                background: Rectangle { radius: Theme.smallCorner; color: Theme.background; border.color: editor.activeFocus ? Theme.accent : Theme.border }
                onTextChanged: {
                    if (Notes.loaded && !Notes.busy && text!==Notes.text && !Notes.edit(text)) text=Notes.text;
                }
                Keys.onPressed: event => {
                    if ((event.modifiers & Qt.ControlModifier) && event.key===Qt.Key_S) { Notes.save();event.accepted=true; }
                }
            }
        }
        Caption { Layout.fillWidth: true; text: Notes.error; color: Theme.accent; wrapMode: Text.WordWrap }
        RowLayout {
            NButton { objectName: 'nothing-note-save'; text: 'Зберегти'; selected: true; enabled: Notes.loaded && Notes.dirty && !Notes.busy; onClicked: Notes.save() }
            NButton { objectName: 'nothing-note-reload'; text: 'Перечитати'; enabled: !Notes.busy; onClicked: { if (Notes.dirty) discard.open(); else Notes.load(false); } }
            NButton { objectName: 'nothing-note-previous'; text: 'Попередня версія'; enabled: Notes.loaded && Notes.hasPrevious && !Notes.dirty && !Notes.busy; onClicked: Notes.previous() }
        }
        Caption { Layout.fillWidth: true; text: 'Ctrl+S — зберегти. Закриття меню залишає чернетку в пам’яті; перед виходом або перезапуском оболонки збережи її. Одна локальна нотатка для всіх дат.'; wrapMode: Text.WordWrap; font.pixelSize: 11 }
    }
    Connections {
        target: Notes
        function onLoadedChanged() { if (Notes.loaded) Qt.callLater(root.focusEditor); }
        function onTextChanged() { if (editor.text!==Notes.text) editor.text=Notes.text; }
    }
    Dialog {
        id: discard
        objectName: 'nothing-note-discard'
        title: 'Відкинути незбережену чернетку?'
        modal: true
        width: Math.min(410,root.width-24)
        anchors.centerIn: parent
        standardButtons: Dialog.Yes | Dialog.No
        onAccepted: Notes.load(true)
        contentItem: Label { text: 'Замість чернетки буде прочитано збережений файл. Зміни в пам’яті не збережуться.'; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
    }
}
