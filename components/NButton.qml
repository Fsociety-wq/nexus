import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../services"

Button {
    id: control
    property bool selected: false
    property string glyph: ''
    property string hint: ''
    implicitHeight: 38
    implicitWidth: Math.max(38, contentItem.implicitWidth + 24)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text || glyph
    ToolTip.visible: hovered && (hint.length > 0 || text.length === 0)
    ToolTip.text: hint || Accessible.name
    ToolTip.delay: 600
    opacity: enabled ? 1 : .42
    scale: down && Theme.motion ? .96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.duration; easing.type: Easing.OutCubic } }
    background: Rectangle {
        radius: Theme.smallCorner
        color: control.selected ? Theme.hover : control.down ? Theme.border : control.hovered ? Theme.hover : 'transparent'
        border.width: control.activeFocus ? 2 : control.selected ? 1 : 0
        border.color: control.activeFocus ? Theme.accent : Theme.border
        Behavior on color {
            ColorAnimation {
                duration: Theme.duration
            }
        }
    }
    contentItem: RowLayout {
        spacing: 8
        Image {
            visible: control.glyph !== ''
            source: control.glyph ? '../assets/icons/' + control.glyph + (Settings.values.iconStyle === 'dots' ? '-dots' : '') + (Theme.dark ? '-dark.svg' : '-light.svg') : ''
            sourceSize.width: 18
            sourceSize.height: 18
            Layout.preferredWidth: 18
            Layout.preferredHeight: 18
        }
        Text {
            visible: control.text !== ''
            text: control.text
            color: Theme.text
            font.family: Theme.sans
            font.pixelSize: 12
            elide: Text.ElideRight
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText
        }
    }
}
