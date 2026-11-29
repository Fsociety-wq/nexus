import QtQuick
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Surface {
    id: root
    property bool expanded: false
    property var entry: ({})
    implicitHeight: content.implicitHeight + 24
    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 12
        spacing: 8
        RowLayout {
            Layout.fillWidth: true
            Caption {
                text: root.entry.app || ''
                Layout.fillWidth: true
                maximumLineCount: 1
                elide: Text.ElideRight
            }
            NButton {
                glyph: 'close'
                implicitHeight: 28
                implicitWidth: 28
                Accessible.name: 'Dismiss notification'
                onClicked: Notices.dismiss(root.entry.id)
            }
        }
        Text {
            text: String(root.entry.ref?.summary || root.entry.summary || '').slice(0, 300)
            textFormat: Text.PlainText
            color: Theme.text
            font.family: Theme.sans
            font.pixelSize: 15
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
        Caption {
            text: String(root.entry.ref?.body || root.entry.body || '').slice(0, 2000)
            Layout.fillWidth: true
            maximumLineCount: root.expanded ? 100 : 3
            elide: Text.ElideRight
        }
        Flow {
            Layout.fillWidth: true
            spacing: 4
            Repeater {
                model: root.entry.ref ? root.entry.ref.actions.slice(0, 5) : []
                NButton {
                    required property var modelData
                    required property int index
                    text: String(modelData.text).slice(0, 80)
                    implicitWidth: Math.min(280, Math.max(38, contentItem.implicitWidth + 24))
                    onClicked: Notices.invoke(root.entry.id, index)
                }
            }
        }
    }
}
