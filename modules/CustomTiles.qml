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
        NButton { text: 'Nothing Studio · ефекти та шпалери'; glyph: 'settings'; Layout.fillWidth: true; enabled: !Apps.launching; onClicked: Apps.launch(Apps.entries.find(app=>Apps.idOf(app)==='nothing-studio')) }
        Caption { text: 'ШВИДКИЙ КАСТОМ'; font.family: Theme.mono }
        GridLayout {
            columns: 2; Layout.fillWidth: true
            NButton { text: Theme.dark ? 'Світла тема' : 'Темна тема'; glyph: 'sun'; Layout.fillWidth: true; implicitHeight: 58; onClicked: Settings.setValue('theme',Theme.dark ? 'light':'dark') }
            NButton { text: Settings.values.doNotDisturb ? 'Тиша: так' : 'Тиша: ні'; glyph: 'bell'; selected: Settings.values.doNotDisturb; Layout.fillWidth: true; implicitHeight: 58; onClicked: Settings.setValue('doNotDisturb',!Settings.values.doNotDisturb) }
            NButton { text: 'Крапкові іконки'; glyph: 'grid'; selected: Settings.values.iconStyle==='dots'; Layout.fillWidth: true; implicitHeight: 58; onClicked: Settings.setValue('iconStyle',Settings.values.iconStyle==='dots' ? 'symbolic':'dots') }
            NButton { text: 'Годинник на столі'; glyph: 'sun'; selected: Settings.values.showDesktopClock; Layout.fillWidth: true; implicitHeight: 58; onClicked: Settings.setValue('showDesktopClock',!Settings.values.showDesktopClock) }
        }
        RowLayout {
            Repeater {
                model: ['#ef655b','#91caff','#9cdeb9','#c7b5f4','#e0dfda']
                NButton {
                    required property string modelData
                    text: '●'; Accessible.name: 'Акцент '+modelData
                    selected: Settings.values.accent===modelData
                    contentItem: Text { text: '●'; color: parent.modelData; font.pixelSize: 24; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    onClicked: Settings.setValue('accent',modelData)
                }
            }
        }
        Caption { text: 'ПРОДУКТИВНІСТЬ І РУХ'; font.family: Theme.mono }
        RowLayout {
            NButton { objectName: 'nothing-eco'; text: 'Ощадний'; selected: Theme.eco; onClicked: Settings.setValue('performance','eco') }
            NButton { text: 'Звичайний'; selected: !Theme.eco; onClicked: Settings.setValue('performance','balanced') }
        }
        RowLayout {
            Repeater {
                model: [{id:'off',name:'Без руху'},{id:'balanced',name:'Плавно'},{id:'enhanced',name:'Виразно'}]
                NButton { required property var modelData; text: modelData.name; enabled: !Theme.eco; selected: Settings.values.animations===modelData.id; onClicked: Settings.setValue('animations',modelData.id) }
            }
        }
        Caption { Layout.fillWidth: true; text: 'Ощадний режим прибирає рух оболонки та обмежує декодування шпалер до 2048 px. Тіні й анімації Hyprland вимикаються при наступному вході. Частоту монітора та налаштування програм не змінює.' }
        Caption { text: 'АКТИВНЕ ВІКНО'; font.family: Theme.mono }
        GridLayout {
            columns: 2; Layout.fillWidth: true
            Repeater {
                model: [{id:'floating',name:'Плаваюче ↔ тайл'},{id:'split',name:'Змінити поділ'},{id:'fullscreen',name:'Повний екран'},{id:'maximized',name:'Розгорнути'},{id:'pseudo',name:'Псевдотайл'}]
                NButton { required property var modelData; text: modelData.name; implicitHeight: 58; Layout.fillWidth: true; enabled: Desktop.hasActiveWindow; onClicked: Desktop.windowAction(modelData.id) }
            }
        }
        Caption { visible: !Desktop.hasActiveWindow; text: 'Дії доступні, коли в Hyprland є активне вікно програми.'; Layout.fillWidth: true }
        Caption { text: 'УЛЮБЛЕНІ ПРОГРАМИ'; font.family: Theme.mono }
        GridLayout {
            columns: Math.max(1,Math.min(3,Math.floor(root.availableWidth/160))); Layout.fillWidth: true
            Repeater {
                model: Apps.pinned
                NButton {
                    id: favorite
                    required property var modelData
                    text: modelData.name; Layout.fillWidth: true; implicitHeight: 68
                    enabled: !Apps.launching
                    contentItem: RowLayout {
                        AppIcon { desktopId: Apps.idOf(favorite.modelData); appIcon: favorite.modelData.icon || ''; implicitWidth: 32; implicitHeight: 32 }
                        Text { text: favorite.text; color: Theme.text; font.family: Theme.sans; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true; textFormat: Text.PlainText }
                    }
                    onClicked: Apps.launch(modelData)
                }
            }
        }
        Caption { Layout.fillWidth: true; text: 'Додавай програми зірочкою в меню застосунків — вони з’являться тут. Запуск використовує звичайні desktop entries.' }
        Caption { visible: Settings.error!=='' || Apps.error!==''; text: Settings.error || Apps.error; color: Theme.accent; Layout.fillWidth: true }
    }
}
