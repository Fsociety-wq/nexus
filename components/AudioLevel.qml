import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"

RowLayout {
    id:root
    required property var controller
    property var node:null
    property string accessibleLabel:'Гучність'
    readonly property bool ready:controller.usable(node)
    readonly property bool muted:ready && node.audio.muted
    function commit(value,target){if(target && target===node)controller.volume(target,value);}
    spacing:10
    NButton {
        objectName:'nothing-audio-mute'
        text:root.muted?'Увімкнути':'Вимкнути'
        Accessible.name:root.accessibleLabel+(root.muted?' · увімкнути звук':' · вимкнути звук')
        selected:root.muted;enabled:root.ready
        onClicked:root.controller.mute(root.node)
    }
    Slider {
        id:slider;objectName:'nothing-audio-level';Layout.fillWidth:true
        from:0;to:1;stepSize:.05;value:root.ready?root.node.audio.volume:0
        enabled:root.ready;Accessible.name:root.accessibleLabel
        property var heldNode:null
        onPressedChanged:{if(pressed)heldNode=root.node;else {root.commit(value,heldNode);heldNode=null;}}
        onMoved:if(!pressed)root.commit(value,root.node)
    }
    Text {
        text:root.ready?Math.round(root.node.audio.volume*100)+'%':'—'
        color:Theme.muted;font.family:Theme.mono;font.pixelSize:12
        Layout.preferredWidth:44;horizontalAlignment:Text.AlignRight
    }
}
