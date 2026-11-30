import QtQuick
import QtQuick.Layouts
import Quickshell
import "../components"
import "../themes"
import "../services/CalendarModel.js" as CalendarModel

FocusScope {
    id: root
    objectName: 'nothing-calendar-pane'
    property int year: clock.date.getFullYear()
    property int month: clock.date.getMonth()
    property date selected: new Date(clock.date.getFullYear(),clock.date.getMonth(),clock.date.getDate(),12)
    readonly property var days: CalendarModel.cells(year,month)
    function choose(date) { if (!CalendarModel.validMonth(date.getFullYear(),date.getMonth())) return; selected=date;year=date.getFullYear();month=date.getMonth(); }
    function moveMonth(delta) {
        const date=new Date(year,month+delta,1,12);
        if (CalendarModel.validMonth(date.getFullYear(),date.getMonth())) choose(date);
    }
    function moveDay(delta) {
        const date=CalendarModel.shifted(selected,delta);
        if (CalendarModel.validMonth(date.getFullYear(),date.getMonth())) choose(date);
    }
    Keys.onLeftPressed: moveDay(-1)
    Keys.onRightPressed: moveDay(1)
    Keys.onUpPressed: moveDay(-7)
    Keys.onDownPressed: moveDay(7)
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            NButton { text: '‹'; Accessible.name: 'Попередній місяць'; enabled: root.year>1900 || root.month>0; onClicked: root.moveMonth(-1) }
            Text { text: Qt.formatDateTime(new Date(root.year,root.month,1,12),'MMMM yyyy'); color: Theme.text; font.family: Theme.sans; font.pixelSize: 20; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; textFormat: Text.PlainText }
            NButton { text: '›'; Accessible.name: 'Наступний місяць'; enabled: root.year<2200 || root.month<11; onClicked: root.moveMonth(1) }
            NButton { text: 'Сьогодні'; onClicked: root.choose(new Date(clock.date.getFullYear(),clock.date.getMonth(),clock.date.getDate(),12)) }
        }
        RowLayout {
            Layout.fillWidth: true
            Repeater { model: ['Пн','Вт','Ср','Чт','Пт','Сб','Нд']; Caption { required property string modelData; text: modelData; Layout.fillWidth: true; Layout.preferredWidth: 1; horizontalAlignment: Text.AlignHCenter } }
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            columns: 7
            rowSpacing: 6
            columnSpacing: 6
            Repeater {
                model: root.days
                NButton {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: 1
                    enabled: CalendarModel.validMonth(modelData.date.getFullYear(),modelData.date.getMonth())
                    text: String(modelData.day)
                    opacity: modelData.inMonth ? 1 : .4
                    selected: modelData.key === CalendarModel.key(root.selected)
                    Accessible.name: Qt.formatDateTime(modelData.date,'dddd, d MMMM yyyy')
                    onClicked: root.choose(modelData.date)
                    Rectangle { visible: modelData.key === CalendarModel.key(clock.date); anchors.bottom: parent.bottom; anchors.bottomMargin: 3; anchors.horizontalCenter: parent.horizontalCenter; width: 4; height: 4; radius: 2; color: Theme.accent }
                }
            }
        }
        Caption { text: Qt.formatDateTime(root.selected,'dddd, d MMMM yyyy'); font.pixelSize: 15; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Caption { text: '← → день · ↑ ↓ тиждень'; font.family: Theme.mono; font.pixelSize: 10 }
    }
    SystemClock { id: clock; enabled: root.visible; precision: SystemClock.Minutes }
}
