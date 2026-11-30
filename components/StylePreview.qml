import QtQuick
import QtQuick.Layouts
import "../services"

Rectangle {
    id: root
    property var values:Settings.values
    readonly property bool dark:values.theme==='dark'
    readonly property color foreground:dark?'#f4f4f0':'#17181b'
    color:dark?'#101112':'#f0f0ed'
    radius:18;clip:true;border.color:dark?'#343537':'#cececa'
    Image {anchors.fill:parent;source:Settings.wallpaperUrl;asynchronous:true;sourceSize.width:800;fillMode:Image.PreserveAspectCrop;opacity:.55}
    Rectangle {visible:!Settings.wallpaperUrl && root.values.desktopMotif==='orbit';width:parent.height*.7;height:width;radius:width/2;anchors.right:parent.right;anchors.rightMargin:35;anchors.verticalCenter:parent.verticalCenter;color:'transparent';border.color:root.dark?'#343537':'#cececa'}
    Rectangle {
        x:12;width:parent.width-24;height:root.values.panelHeight*.45;radius:9
        y:root.values.panelPosition==='bottom'?parent.height-height-12:12
        color:root.dark?'#27292d':'#ffffff'
        Row {anchors.left:parent.left;anchors.leftMargin:10;anchors.verticalCenter:parent.verticalCenter;spacing:7;Repeater {model:4;Rectangle {required property int index;width:5;height:5;radius:3;color:index===0?root.values.accent:root.foreground}}}
        Text {anchors.right:parent.right;anchors.rightMargin:10;anchors.verticalCenter:parent.verticalCenter;text:'12:48';color:root.foreground;font.pixelSize:10}
    }
    Column {
        x:22;y:parent.height*.36;spacing:8
        visible:root.values.showDesktopClock
        DotClock {visible:root.values.clockStyle==='dots';width:155;height:42;text:'12:48';ink:root.foreground}
        Text {visible:root.values.clockStyle==='plain';text:'12:48';font.pixelSize:34;color:root.foreground}
        Row {spacing:8;Repeater {model:['org.kde.dolphin','kitty','firefox'];AppIcon {required property string modelData;desktopId:modelData;iconStyle:root.values.iconStyle;dark:root.dark;color:root.dark?'#1b1c1e':'#ffffff';border.color:root.dark?'#343537':'#cececa';width:30;height:30}}}
    }
}
