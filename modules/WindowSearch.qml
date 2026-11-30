import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../services"
import "../services/WindowSearch.js" as WindowSearchModel
import "../themes"

Item {
    id: root
    property var controller: Desktop
    readonly property bool available: controller.connected
    readonly property var query: WindowSearchModel.parse(search.text)
    readonly property var results: available ? WindowSearchModel.results(controller.windows,search.text,onlyCurrent.checked,controller.active?.id ?? -1) : []
    property var selectedWindow: null
    property string message: ''
    property alias searchField: search
    property alias currentOnly: onlyCurrent.checked
    signal closeRequested
    onResultsChanged: Qt.callLater(root.syncSelection)
    function syncSelection() {
        const index=results.indexOf(selectedWindow);
        list.currentIndex=index>=0 ? index : results.length ? 0 : -1;
        selectedWindow=list.currentIndex>=0 ? results[list.currentIndex] : null;
    }
    function move(delta) {
        if (!results.length) return;
        list.currentIndex=Math.max(0,Math.min(results.length-1,list.currentIndex+delta));
        selectedWindow=results[list.currentIndex];list.positionViewAtIndex(list.currentIndex,ListView.Contain);
    }
    function choose(window) {
        if (!available || !window || controller.windows.indexOf(window)<0 || !window.wayland) { message='Вікно вже недоступне. Обери інше.';return; }
        // Release the shell keyboard surface before asking the compositor to focus.
        const target=controller;closeRequested();target.activate(window);
    }
    function focusSearch() { search.forceActiveFocus(); }
    Component.onCompleted: Qt.callLater(root.focusSearch)
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Відкриті вікна'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Закрити пошук вікон'; onClicked: root.closeRequested() }
        }
        TextField {
            id: search
            objectName: 'nothing-window-search'
            Layout.fillWidth: true
            implicitHeight: 46
            maximumLength: 256
            placeholderText: 'Назва, програма або @3 firefox…'
            color: Theme.text; placeholderTextColor: Theme.muted
            font.family: Theme.sans; font.pixelSize: 14
            selectByMouse: true; leftPadding: 14
            background: Rectangle { radius: Theme.smallCorner; color: Theme.background; border.color: search.activeFocus ? Theme.accent : Theme.border }
            onTextChanged: { root.message='';root.selectedWindow=null;root.syncSelection(); }
            Keys.onDownPressed: root.move(1)
            Keys.onUpPressed: root.move(-1)
            Keys.onReturnPressed: root.choose(root.selectedWindow)
            Keys.onEscapePressed: root.closeRequested()
        }
        CheckBox {
            text: root.query.workspace !== null ? 'Простір @'+root.query.workspace+' заданий у пошуку' : 'Лише поточний простір'
            id: onlyCurrent
            enabled: root.query.workspace === null
            palette.windowText: Theme.text
            palette.highlight: Theme.accent
        }
        ListView {
            id: list
            objectName: 'nothing-window-results'
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true; spacing: 6; reuseItems: true
            keyNavigationEnabled: false
            boundsBehavior: Flickable.StopAtBounds
            model: root.results
            ScrollBar.vertical: NScrollBar {}
            delegate: AbstractButton {
                id: row
                required property var modelData
                required property int index
                width: list.width; height: 70
                hoverEnabled: true
                Accessible.name: String(modelData?.title || 'Вікно').slice(0,512)
                onClicked: root.choose(modelData)
                onActiveFocusChanged: { if (activeFocus) { root.selectedWindow=modelData;list.currentIndex=index; } }
                background: Rectangle { radius: Theme.smallCorner; color: row.ListView.isCurrentItem || row.hovered ? Theme.hover : 'transparent'; border.color: row.activeFocus ? Theme.accent : Theme.border; border.width: row.ListView.isCurrentItem ? 1 : 0 }
                contentItem: RowLayout {
                    spacing: 12
                    AppIcon { desktopId: row.modelData?.wayland?.appId || ''; appIcon: desktopId; Layout.preferredWidth: 38; Layout.preferredHeight: 38; Layout.leftMargin: 12 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Text { text: String(row.modelData?.title || 'Вікно').slice(0,512); color: Theme.text; font.family: Theme.sans; font.pixelSize: 14; Layout.fillWidth: true; textFormat: Text.PlainText; elide: Text.ElideRight }
                        Caption { text: (row.modelData?.wayland?.appId || 'Програма')+' · '+(row.modelData?.workspace?.name || 'Простір '+(row.modelData?.workspace?.id ?? '?')); Layout.fillWidth: true; elide: Text.ElideRight; maximumLineCount: 1 }
                    }
                    Caption { text: row.modelData?.activated ? 'Активне' : ''; Layout.rightMargin: 12 }
                }
            }
            Caption { anchors.centerIn: parent; width: parent.width-24; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; text: !root.available ? 'Hyprland не підключений.' : search.text ? 'Не знайдено вікон. Спробуй інший запит.' : 'Поки немає відкритих вікон.'; visible: list.count===0 }
        }
        Caption { text: root.message; color: Theme.accent; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Caption { text: 'Вікон: '+root.results.length+' · ↑ ↓ вибір · Enter перейти · @3 простір 3'; Layout.fillWidth: true; wrapMode: Text.WordWrap; font.family: Theme.mono; font.pixelSize: 10 }
    }
}
