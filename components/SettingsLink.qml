import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../services"

AbstractButton {
    id: root
    property string description:''
    property string glyph:'settings'
    implicitHeight:76
    hoverEnabled:true
    Accessible.name:text+'. '+description
    background:Rectangle { radius:Theme.smallCorner;color:root.down?Theme.border:root.hovered?Theme.hover:Theme.surface;border.color:root.activeFocus?Theme.accent:Theme.border;border.width:root.activeFocus?2:1;Behavior on color {ColorAnimation {duration:Theme.duration}} }
    contentItem:RowLayout {
        spacing:14
        Image { source:'../assets/icons/'+root.glyph+(Settings.values.iconStyle==='dots'?'-dots':'')+(Theme.dark?'-dark.svg':'-light.svg');sourceSize.width:22;sourceSize.height:22;Layout.preferredWidth:22;Layout.preferredHeight:22;Layout.leftMargin:16 }
        ColumnLayout {
            spacing:4;Layout.fillWidth:true
            Text {text:root.text;color:Theme.text;font.family:Theme.sans;font.pixelSize:16;textFormat:Text.PlainText;elide:Text.ElideRight;Layout.fillWidth:true}
            Text {text:root.description;color:Theme.muted;font.family:Theme.sans;font.pixelSize:12;textFormat:Text.PlainText;elide:Text.ElideRight;Layout.fillWidth:true}
        }
        Text {text:'›';color:Theme.muted;font.pixelSize:24;Layout.rightMargin:18}
    }
}
