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
            Heading { text: 'Твій простір'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити календар і нотатки'; onClicked: root.closeRequested() }
        }
        Flow {
            Layout.fillWidth: true
            Layout.preferredHeight: childrenRect.height
            spacing: 6
            NButton { objectName: 'nothing-calendar-tab'; text: 'Календар'; selected: root.tab==='calendar'; onClicked: root.tab='calendar' }
            NButton { objectName: 'nothing-notes-tab'; text: 'Нотатки'; selected: root.tab==='notes'; onClicked: root.tab='notes' }
            NButton { text: 'Музика'; selected: root.tab==='music'; onClicked: root.tab='music' }
            NButton { objectName: 'nothing-glyph-tab'; text: 'Світло'; selected: root.tab==='glyph'; onClicked: root.tab='glyph' }
            NButton { objectName: 'nothing-focus-tab'; text: 'Фокус'; selected: root.tab==='focus'; onClicked: root.tab='focus' }
            NButton { objectName: 'nothing-custom-tab'; text: 'Плитки'; selected: root.tab==='custom'; onClicked: root.tab='custom' }
        }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CalendarPane { anchors.fill: parent; visible: root.tab==='calendar'; focus: visible }
            Loader { anchors.fill: parent; active: root.tab==='notes'; source: 'QuickNotes.qml' }
            Loader { anchors.fill: parent; active: root.tab==='music'; source: 'MusicPane.qml'; onLoaded:item.showHeader=false }
            Loader { anchors.fill: parent; active: root.tab==='glyph'; source: 'GlyphPane.qml' }
            Loader { anchors.fill: parent; active: root.tab==='focus'; source: 'FocusPane.qml' }
            Loader { anchors.fill: parent; active: root.tab==='custom'; source: 'CustomTiles.qml' }
        }
    }
}
