import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../themes"
import "../services"

ScrollView {
    id: root
    contentWidth: availableWidth
    clip: true
    ColumnLayout {
    width: root.availableWidth
    spacing: 14
    FocusDial { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 210; Layout.preferredHeight: 210 }
    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        Repeater {
            model: [5,15,25,50]
            NButton { required property int modelData; text: modelData+' хв'; selected: FocusTimer.duration===modelData*60; enabled: !FocusTimer.running; onClicked: FocusTimer.choose(modelData*60) }
        }
    }
    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        NButton { objectName: 'nothing-focus-start'; text: FocusTimer.running ? 'Пауза' : 'Почати'; selected: true; onClicked: FocusTimer.running ? FocusTimer.pause() : FocusTimer.start() }
        NButton { objectName: 'nothing-focus-reset'; text: 'Скинути'; onClicked: FocusTimer.reset() }
    }
    CheckBox { text: 'Показувати кільце на робочому столі'; checked: Settings.values.showFocusWidget; onToggled: Settings.setValue('showFocusWidget',checked); palette.windowText: Theme.text }
    NButton { text: Settings.values.doNotDisturb ? 'Тиша увімкнена' : 'Увімкнути тишу'; selected: Settings.values.doNotDisturb; onClicked: Settings.setValue('doNotDisturb',!Settings.values.doNotDisturb) }
    Caption { text: 'Таймер працює після закриття панелі, враховує сон комп’ютера й не змінює режим тиші самостійно. Після перезапуску оболонки відлік скидається.'; Layout.fillWidth: true }
    }
}
