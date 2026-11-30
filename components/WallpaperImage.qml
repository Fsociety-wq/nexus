import QtQuick
import QtQuick.Window
import "../themes"

Item {
    id: root
    property string source: ''
    property string fit: 'fill'
    property real dim: 25
    readonly property bool loaded: picture.status === Image.Ready
    readonly property bool failed: picture.status === Image.Error
    opacity: loaded ? 1 : 0
    clip: true
    Behavior on opacity { NumberAnimation { duration: Theme.duration } }
    Rectangle { anchors.fill: parent; color: Theme.background }
    Image {
        id: picture
        anchors.fill: parent
        source: root.source
        autoTransform: true
        asynchronous: true
        cache: true
        fillMode: root.fit === 'fit' ? Image.PreserveAspectFit : root.fit === 'stretch' ? Image.Stretch : Image.PreserveAspectCrop
        sourceSize.width: Math.min(Theme.imageLimit,Math.max(1,Math.ceil(root.width*Math.max(1,Screen.devicePixelRatio))))
        sourceSize.height: Math.min(Theme.imageLimit,Math.max(1,Math.ceil(root.height*Math.max(1,Screen.devicePixelRatio))))
    }
    Rectangle { anchors.fill: parent; color: '#000000'; opacity: Math.max(0,Math.min(80,root.dim))/100 }
}
