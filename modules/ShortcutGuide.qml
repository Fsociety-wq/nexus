import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../themes"

Item {
    id: root
    signal closeRequested
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Клавіші'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити довідку'; onClicked: root.closeRequested() }
        }
        Caption { text: 'Super — клавіша Windows. Довідка: Super+F1.'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                width: parent.width
                spacing: 8
                Repeater {
                    model: [
                        ['Super + Q / Enter', 'Термінал Kitty'],
                        ['Super + C', 'Закрити активне вікно'],
                        ['Super + R / Space', 'Програми'],
                        ['Super + E', 'Файли · Dolphin'],
                        ['Super + V', 'Плаваюче вікно'],
                        ['Super + F / F11', 'Повний екран · повторно для повернення'],
                        ['Super + Shift + F', 'Розгорнути вікно зі збереженням панелі'],
                        ['Super + P / J', 'Псевдотайлінг / зміна поділу'],
                        ['Super + 1…0', 'Перейти на робочий простір'],
                        ['Super + Shift + 1…0', 'Перемістити вікно на простір'],
                        ['Super + стрілки', 'Фокус між вікнами'],
                        ['Super + S', 'Спеціальний простір'],
                        ['Super + Shift + S', 'Надіслати вікно на спеціальний простір'],
                        ['Super + коліщатко', 'Наступний / попередній простір'],
                        ['Super + перетягування ЛКМ / ПКМ', 'Перемістити / змінити розмір вікна'],
                        ['Super + Shift + Space', 'Style lab'],
                        ['Super + ,', 'Налаштування'],
                        ['Super + M', 'Меню сеансу'],
                        ['Super + L', 'Заблокувати · потрібен hyprlock'],
                        ['Super + Ctrl + R', 'Перезапустити інтерфейс Nothing Shell'],
                        ['Super + Shift + Escape', 'Завершити сеанс без підтвердження'],
                        ['Esc', 'Закрити відкрите меню']
                    ]
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Text { text: modelData[0]; color: Theme.text; font.family: Theme.mono; font.pixelSize: 11; Layout.preferredWidth: 260; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
                        Caption { text: modelData[1]; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                    }
                }
            }
        }
        Caption {
            Layout.fillWidth: true
            text: 'У вкладеному тесті KDE або інший батьківський композитор може перехоплювати клавіші. Мультимедійні кнопки потребують wpctl / brightnessctl / playerctl.'
            wrapMode: Text.WordWrap
        }
    }
}
