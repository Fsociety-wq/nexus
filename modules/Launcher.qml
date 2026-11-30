import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal closeRequested
    property string category: 'All'
    readonly property var results: Apps.search(search.text, category)
    property alias searchField: search
    property alias currentIndex: list.currentIndex
    readonly property var currentEntry: currentIndex >= 0 && currentIndex < results.length ? results[currentIndex] : null
    function moveSelection(delta) {
        list.currentIndex = list.count ? Math.max(0, Math.min(list.count - 1, list.currentIndex + delta)) : -1;
        if (list.currentIndex >= 0)
            list.positionViewAtIndex(list.currentIndex, ListView.Contain);
    }
    function chooseCategory(value) {
        category = value;
        list.currentIndex = results.length ? 0 : -1;
        search.forceActiveFocus();
    }
    Keys.onEscapePressed: root.closeRequested()
    function activateCurrent() {
        if (currentEntry)
            Apps.launch(currentEntry);
    }
    function focusSearch() {
        search.forceActiveFocus();
    }
    Component.onCompleted: Qt.callLater(focusSearch)
    Connections {
        target: Apps
        function onLaunchSucceeded(appId) {
            root.closeRequested();
        }
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                spacing: 4
                Heading {
                    text: 'Програми'
                }
                Caption {
                    text: 'Знайди програму й натисни Enter.'
                }
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Закрити програми'
                onClicked: root.closeRequested()
            }
        }
        TextField {
            id: search
            Layout.fillWidth: true
            implicitHeight: 48
            placeholderText: 'Знайти програму…'
            color: Theme.text
            placeholderTextColor: Theme.muted
            font.family: Theme.sans
            font.pixelSize: 15
            selectByMouse: true
            leftPadding: 16
            background: Rectangle {
                color: Theme.background
                radius: 13
                border.color: search.activeFocus ? Theme.accent : Theme.border
                border.width: 1
            }
            onTextChanged: list.currentIndex = 0
            Keys.onDownPressed: event => {
                root.moveSelection(1);
                event.accepted = true;
            }
            Keys.onUpPressed: event => {
                root.moveSelection(-1);
                event.accepted = true;
            }
            Keys.onPressed: event => {
                if (event.key === Qt.Key_PageDown) {
                    root.moveSelection(6);
                    event.accepted = true;
                } else if (event.key === Qt.Key_PageUp) {
                    root.moveSelection(-6);
                    event.accepted = true;
                } else if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_D) {
                    if (root.currentEntry)
                        Apps.toggleFavorite(root.currentEntry);
                    event.accepted = true;
                } else if ((event.modifiers & Qt.ControlModifier) && event.key >= Qt.Key_1 && event.key <= Qt.Key_3) {
                    root.chooseCategory(['All', 'Favorites', 'Recent'][event.key - Qt.Key_1]);
                    event.accepted = true;
                }
            }
            Keys.onReturnPressed: root.activateCurrent()
            Keys.onEscapePressed: root.closeRequested()
        }
        Flow {
            Layout.fillWidth: true
            spacing: 4
            Repeater {
                model: ['All', 'Favorites', 'Recent', 'Development', 'Internet', 'Multimedia', 'Utility']
                NButton {
                    required property string modelData
                    text: ({All:'Усі',Favorites:'Улюблені',Recent:'Нещодавні',Development:'Розробка',Internet:'Інтернет',Multimedia:'Медіа',Utility:'Інструменти'})[modelData] || modelData
                    selected: root.category === modelData
                    onClicked: {
                        root.chooseCategory(modelData);
                    }
                }
            }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            model: root.results
            reuseItems: true
            currentIndex: 0
            onCountChanged: {
                if (count === 0)
                    currentIndex = -1;
                else if (currentIndex < 0 || currentIndex >= count)
                    currentIndex = 0;
            }
            keyNavigationEnabled: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: NScrollBar {}
            delegate: Rectangle {
                id: row
                required property var modelData
                required property int index
                width: list.width
                height: 66
                radius: Theme.smallCorner
                Behavior on color { ColorAnimation { duration: Theme.duration } }
                Accessible.role: Accessible.Button
                Accessible.name: modelData.name
                Accessible.onPressAction: Apps.launch(modelData)
                color: ListView.isCurrentItem || mouse.containsMouse ? Theme.hover : 'transparent'
                border.width: ListView.isCurrentItem ? 1 : 0
                border.color: Theme.border
                MouseArea {
                    id: mouse
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        list.currentIndex = row.index;
                        Apps.launch(row.modelData);
                    }
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 14
                    AppIcon {
                        desktopId: Apps.idOf(row.modelData)
                        appIcon: row.modelData.icon || ''
                        Layout.preferredWidth: 42
                        Layout.preferredHeight: 42
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Text {
                            text: row.modelData.name
                            color: Theme.text
                            font.family: Theme.sans
                            font.pixelSize: 14
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                        }
                        Caption {
                            text: row.modelData.genericName || row.modelData.comment || 'Application'
                            maximumLineCount: 1
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                    }
                    NButton {
                        glyph: 'star'
                        enabled: !Settings.pending
                        selected: Apps.favorite(row.modelData)
                        Accessible.name: Apps.favorite(row.modelData) ? 'Remove favorite ' + row.modelData.name : 'Favorite ' + row.modelData.name
                        onClicked: Apps.toggleFavorite(row.modelData)
                    }
                }
            }
            Caption {
                anchors.centerIn: parent
                visible: list.count === 0
                text: 'Нічого не знайдено. Спробуй іншу назву.'
            }
        }
        RowLayout {
            Layout.fillWidth: true
            visible: root.category === 'Recent'
            Caption {
                text: Settings.values.rememberRecents ? 'Історія містить лише назви програм.' : 'Історію вимкнено.'
                Layout.fillWidth: true
            }
            NButton {
                text: 'Очистити історію'
                enabled: !Settings.pending && Settings.values.recents.length > 0
                onClicked: Settings.setValue('recents', [])
            }
        }
        Caption {
            Layout.fillWidth: true
            visible: Apps.error !== ''
            text: Apps.error
            color: Theme.accent
        }
        Caption {
            text: root.results.length + ' програм · ↑ ↓ вибір · Enter відкрити · Esc закрити'
            font.family: Theme.mono
            font.pixelSize: 10
        }
    }
}
