import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../components"
import "../services"
import "../themes"

Item {
    id: root
    signal closeRequested
    property string message: ''
    function importFile(value) {
        Settings.execute(['wallpaper','import',value],(okay,data,error) => {
            message=okay ? 'Шпалери застосовано. Оригінальний файл не змінено.' : error;
        });
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 10
        RowLayout {
            Heading { text: 'Шпалери'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити шпалери'; onClicked: root.closeRequested() }
        }
        Caption { text: 'Твоє зображення на робочому столі Nothing Shell. PNG / JPG, до 25 МіБ.'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 130
            radius: Theme.corner
            color: Theme.background
            border.color: Theme.border
            clip: true
            WallpaperImage {
                id: thumbnail
                anchors.fill: parent
                source: Settings.wallpaperUrl
                fit: Settings.values.wallpaperFit
                dim: dimSlider.value
            }
            Caption {
                anchors.centerIn: parent
                width: parent.width-32
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: thumbnail.failed ? 'Не вдалося прочитати копію. Обери зображення повторно або поверни фоновий мотив.' : Settings.values.wallpaper && !Settings.wallpaperUrl ? 'Копія шпалер недоступна. Обери файл повторно або поверни фоновий мотив.' : Settings.wallpaperUrl ? 'Завантаження…' : 'Зараз використовується фоновий мотив.'
                visible: !thumbnail.loaded
            }
        }
        RowLayout {
            Layout.fillWidth: true
            NButton { text: 'Вибрати й застосувати'; enabled: !Settings.pending; selected: true; onClicked: picker.open() }
            NButton { text: 'Фоновий мотив'; enabled: !Settings.pending && Settings.values.wallpaper !== ''; onClicked: Settings.execute(['wallpaper','clear'],(okay,data,error) => root.message=okay ? 'Фоновий мотив повернуто.' : error) }
        }
        RowLayout {
            Layout.fillWidth: true
            Caption { text: 'Розміщення'; Layout.fillWidth: true }
            Repeater {
                model: [{id:'fill',name:'Заповнити'},{id:'fit',name:'Вмістити'},{id:'stretch',name:'Розтягнути'}]
                NButton {
                    required property var modelData
                    text: modelData.name
                    selected: Settings.values.wallpaperFit === modelData.id
                    enabled: !Settings.pending
                    onClicked: Settings.setValue('wallpaperFit',modelData.id)
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Caption { text: 'Затемнення · '+Math.round(dimSlider.value)+'%'; Layout.preferredWidth: 145 }
            Slider {
                id: dimSlider
                objectName: 'nothing-wallpaper-dim'
                Layout.fillWidth: true
                palette.highlight: Theme.accent
                from: 0; to: 80; stepSize: 5
                value: Settings.values.wallpaperDim
                enabled: !Settings.pending && Settings.wallpaperUrl !== ''
                function commit() { if (Math.round(value)!==Settings.values.wallpaperDim) Settings.setValue('wallpaperDim',Math.round(value)); }
                onPressedChanged: { if (!pressed) commit(); }
                onMoved: { if (!pressed) commit(); }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            CheckBox { text: 'Годинник на робочому столі'; checked: Settings.values.showDesktopClock; enabled: !Settings.pending; palette.windowText: Theme.text; palette.highlight: Theme.accent; onClicked: Settings.setValue('showDesktopClock',checked) }
            Item { Layout.fillWidth: true }
            NButton { text: 'Очистити старі копії'; enabled: !Settings.pending; onClicked: cleanupDialog.open() }
        }
        Caption { text: root.message; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Caption { text: 'Зберігається локальна копія для цього профілю. Особисті стилі й переносні коди не містять фотографій або шляхів до них.'; Layout.fillWidth: true; wrapMode: Text.WordWrap; font.pixelSize: 11 }
    }
    FileDialog {
        id: picker
        title: 'Вибрати шпалери Nothing Shell'
        fileMode: FileDialog.OpenFile
        nameFilters: ['Зображення (*.png *.jpg *.jpeg)']
        onAccepted: root.importFile(String(selectedFile))
    }
    Dialog {
        id: cleanupDialog
        title: 'Очистити старі копії шпалер?'
        modal: true
        width: Math.min(420,root.width-24)
        anchors.centerIn: parent
        standardButtons: Dialog.Yes | Dialog.No
        onAccepted: Settings.execute(['wallpaper','cleanup'],(okay,data,error) => root.message=okay ? 'Прибрано копій: '+data.removed+'. Поточне тло збережено.' : error)
        contentItem: Label { text: 'Буде видалено неактивні копії з кешу цього профілю. Поточні шпалери й оригінальні файли залишаться. Після очищення старі зображення потрібно обирати знову.'; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
    }
}
