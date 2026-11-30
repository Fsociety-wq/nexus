import QtQuick
import QtQuick.Layouts
import "../themes"

Item {
    id:root
    signal closeRequested
    property int lifetime:4200
    readonly property bool portraitReady:portrait.status===Image.Ready
    Accessible.name:'Макс Штірнер. NO. Escape або клік, щоб закрити.'
    focus:true
    Keys.onEscapePressed:root.closeRequested()
    Timer {interval:root.lifetime;running:root.visible;onTriggered:root.closeRequested()}
    MouseArea {anchors.fill:parent;onClicked:root.closeRequested()}
    RowLayout {
        anchors.fill:parent;anchors.margins:Math.max(8,root.width*.025);spacing:Math.max(12,root.width*.04)
        ColumnLayout {
            Layout.preferredWidth:root.width*.29;Layout.fillHeight:true;spacing:12
            Image {id:portrait;source:'../assets/easter-eggs/stirner.svg';sourceSize.width:600;sourceSize.height:750;fillMode:Image.PreserveAspectFit;Layout.fillWidth:true;Layout.fillHeight:true}
            Text {text:'MAX STIRNER';color:Theme.muted;font.family:Theme.mono;font.pixelSize:Math.max(10,Math.min(18,root.width*.017));Layout.alignment:Qt.AlignHCenter}
        }
        Text {
            objectName:'nothing-stirner-no'
            text:'NO';textFormat:Text.PlainText;color:Theme.text
            font.family:Theme.sans;font.weight:Font.Black
            font.pixelSize:Math.max(60,root.height*.9);minimumPixelSize:30;fontSizeMode:Text.Fit
            horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter
            Layout.fillWidth:true;Layout.fillHeight:true
        }
    }
    Text {anchors.bottom:parent.bottom;anchors.right:parent.right;text:'ESC';color:Theme.muted;font.family:Theme.mono;font.pixelSize:10}
}
