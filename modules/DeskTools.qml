import QtQuick
import QtQuick.Layouts
import "../components"

Item {
    id: root
    signal closeRequested
    property string tab: 'calendar'
    ColumnLayout {
        anchors.fill: parent
        spacing: 14
        RowLayout {
            Heading { text: 'Календар і нотатки'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити календар і нотатки'; onClicked: root.closeRequested() }
        }
        RowLayout {
            NButton { objectName: 'nothing-calendar-tab'; text: 'Календар'; selected: root.tab==='calendar'; onClicked: root.tab='calendar' }
            NButton { objectName: 'nothing-notes-tab'; text: 'Нотатки'; selected: root.tab==='notes'; onClicked: root.tab='notes' }
        }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CalendarPane { anchors.fill: parent; visible: root.tab==='calendar'; focus: visible }
            Loader { anchors.fill: parent; active: root.tab==='notes'; source: 'QuickNotes.qml' }
        }
    }
}
