import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root
    property var entries: []
    property string category: 'all'
    readonly property var results: entries.filter(entry => {
        const matches = category === 'all' || (category === 'mine' ? entry.personal === true : category === 'calm' ? entry.settings.reducedMotion : entry.settings.theme === category);
        const text = (entry.name + ' ' + entry.description + ' ' + entry.aliases.join(' ')).toLocaleLowerCase();
        return matches && text.indexOf(search.text.trim().toLocaleLowerCase()) >= 0;
    })
    signal presetPicked(string presetId)
    signal removalRequested(string presetId)
    property var pendingRemoval: null
    signal closeRequested
    Keys.onEscapePressed: closeRequested()
    Component.onCompleted: Qt.callLater(() => search.forceActiveFocus())
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Готові стилі'; Layout.fillWidth: true }
            NButton { text: 'Назад'; onClicked: root.closeRequested() }
        }
        Caption { text: root.entries.length + ' оригінальні стилі · вибір відкриває перегляд, а не застосовує'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        TextField {
            id: search
            objectName: 'nothing-preset-search'
            Layout.fillWidth: true
            implicitHeight: 42
            placeholderText: 'Знайти стиль…'
            color: Theme.text
            placeholderTextColor: Theme.muted
            font.family: Theme.sans
            selectByMouse: true
            leftPadding: 14
            background: Rectangle { color: Theme.background; radius: Theme.smallCorner; border.color: search.activeFocus ? Theme.accent : Theme.border }
            onTextChanged: grid.currentIndex = 0
            Keys.onDownPressed: { grid.forceActiveFocus(); grid.currentIndex = 0; }
            Keys.onReturnPressed: { if (root.results.length) root.presetPicked(root.results[0].id); }
        }
        Flow {
            Layout.fillWidth: true
            spacing: 5
            Repeater {
                model: [{id:'all',name:'Усі'},{id:'mine',name:'Мої'},{id:'dark',name:'Темні'},{id:'light',name:'Світлі'},{id:'calm',name:'Мінімум руху'}]
                NButton {
                    required property var modelData
                    text: modelData.name
                    selected: root.category === modelData.id
                    onClicked: { root.category = modelData.id; grid.currentIndex = 0; }
                }
            }
        }
        GridView {
            id: grid
            objectName: 'nothing-preset-grid'
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            cellWidth: width / Math.max(1, Math.floor(width / 190))
            cellHeight: 174
            model: root.results
            reuseItems: true
            cacheBuffer: 174
            keyNavigationEnabled: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: NScrollBar {}
            Keys.onReturnPressed: { if (currentIndex >= 0 && currentIndex < root.results.length) root.presetPicked(root.results[currentIndex].id); }
            delegate: AbstractButton {
                id: tile
                required property var modelData
                required property int index
                objectName: 'preset-' + modelData.id
                width: grid.cellWidth - 8
                height: grid.cellHeight - 8
                hoverEnabled: true
                Accessible.name: modelData.name + '. ' + modelData.description
                onClicked: root.presetPicked(modelData.id)
                background: Rectangle {
                    color: tile.hovered ? Theme.hover : Theme.surface
                    radius: Theme.smallCorner
                    border.color: tile.activeFocus || (grid.activeFocus && tile.GridView.isCurrentItem) ? Theme.accent : Theme.border
                }
                NButton {
                    anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 9
                    z: 2
                    objectName: 'remove-' + tile.modelData.id
                    visible: tile.modelData.personal === true
                    glyph: 'close'; implicitWidth: 28; implicitHeight: 28
                    Accessible.name: 'Видалити стиль '+tile.modelData.name
                    onClicked: { root.pendingRemoval=tile.modelData; removeDialog.open(); }
                }
                contentItem: ColumnLayout {
                    spacing: 6
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 78
                        Layout.margins: 8
                        radius: Math.min(18, tile.modelData.settings.roundness / 2)
                        color: tile.modelData.settings.theme === 'dark' ? '#101112' : '#f0f0ed'
                        clip: true
                        Rectangle {
                            visible: tile.modelData.settings.desktopMotif === 'orbit'
                            width: 56; height: 56; radius: 28
                            anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                            color: 'transparent'; border.color: tile.modelData.settings.accent; opacity: .5
                        }
                        Repeater {
                            model: tile.modelData.settings.desktopMotif === 'grid' ? 12 : 0
                            Rectangle {
                                required property int index
                                width: 2; height: 2; radius: 1
                                x: parent.width * .65 + (index % 4) * 9
                                y: 24 + Math.floor(index / 4) * 9
                                color: tile.modelData.settings.accent
                                opacity: .65
                            }
                        }
                        Text {
                            x: 12; anchors.verticalCenter: parent.verticalCenter
                            visible: tile.modelData.settings.showDesktopClock
                            text: tile.modelData.settings.clockStyle === 'dots' ? '● : ●' : '12:48'
                            color: tile.modelData.settings.theme === 'dark' ? '#f4f4f0' : '#17181b'
                            font.family: Theme.mono; font.pixelSize: 14
                        }
                        Rectangle {
                            x: 8; width: parent.width - 16; height: 6; radius: 3
                            y: tile.modelData.settings.panelPosition === 'bottom' ? parent.height - 13 : 7
                            color: tile.modelData.settings.accent; opacity: .7
                        }
                    }
                    Text {
                        text: tile.modelData.name
                        color: Theme.text; font.family: Theme.sans; font.pixelSize: 13
                        Layout.fillWidth: true; Layout.leftMargin: 10; Layout.rightMargin: 10
                        elide: Text.ElideRight; textFormat: Text.PlainText
                    }
                    Caption {
                        text: tile.modelData.description
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.leftMargin: 10; Layout.rightMargin: 10; Layout.bottomMargin: 8
                        wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
                    }
                }
            }
            Caption { anchors.centerIn: parent; visible: grid.count === 0; text: root.entries.length ? 'Нічого не знайдено.' : 'Завантаження стилів…' }
        }
        Caption { text: root.results.length + ' стилів · ↑ ↓ ← → вибір · Enter перегляд · Esc назад'; font.pixelSize: 10; Layout.fillWidth: true; wrapMode: Text.WordWrap }
    }
    Dialog {
        id: removeDialog
        objectName: 'nothing-remove-style-dialog'
        title: 'Видалити збережений стиль?'
        modal: true
        anchors.centerIn: parent
        width: Math.min(400,root.width-24)
        standardButtons: Dialog.Yes | Dialog.No
        onAccepted: { if (root.pendingRemoval) root.removalRequested(root.pendingRemoval.id); root.pendingRemoval=null; }
        onRejected: root.pendingRemoval=null
        contentItem: Label { text: root.pendingRemoval ? 'Стиль «'+root.pendingRemoval.name+'» буде прибрано з галереї. Поточне оформлення не зміниться.' : ''; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
    }

}
