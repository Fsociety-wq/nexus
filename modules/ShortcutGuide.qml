import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../themes"

Item {
    id: root
    property var entries: [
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
        ['Super + стрілки', 'Фокус між вікнами', 'left right up down'],
        ['Super + Shift + стрілки', 'Змінити розмір вікна · крок 40', 'left right up down'],
        ['Super + Ctrl + Shift + стрілки', 'Точний розмір вікна · крок 10', 'left right up down'],
        ['Super + Tab', 'Пошук відкритих вікон · @3 простір 3'],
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
    readonly property var results: {
        const tokens=search.text.toLocaleLowerCase().replace(/\+/g,' ').trim().split(/\s+/).filter(Boolean);
        return entries.filter(row => { const text=row.join(' ').toLocaleLowerCase().replace(/\+/g,' ');return tokens.every(token => text.indexOf(token)>=0); });
    }
    function focusSearch() { search.forceActiveFocus(); }
    Component.onCompleted: Qt.callLater(root.focusSearch)
    signal closeRequested
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Клавіші'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити довідку'; onClicked: root.closeRequested() }
        }
        Caption { text: 'Super — клавіша Windows. Довідка: Super+F1.'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        TextField {
            id: search
            objectName: 'nothing-shortcut-search'
            Layout.fillWidth: true
            implicitHeight: 42
            maximumLength: 160
            placeholderText: 'Пошук: повний екран, Super+F11, розмір…'
            color: Theme.text; placeholderTextColor: Theme.muted
            font.family: Theme.sans; selectByMouse: true; leftPadding: 14
            background: Rectangle { radius: Theme.smallCorner; color: Theme.background; border.color: search.activeFocus ? Theme.accent : Theme.border }
        }
        Caption { visible: root.results.length===0; text: 'Не знайдено сполучень. Зміни запит.' }
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                width: parent.width
                spacing: 8
                Repeater {
                    model: root.results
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
