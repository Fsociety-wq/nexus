import QtQuick
import QtQuick.Controls
import "../themes"

ScrollBar {
    id: control
    policy: ScrollBar.AsNeeded
    active: true
    minimumSize: .06
    implicitWidth: 6
    implicitHeight: 6
    contentItem: Rectangle {
        implicitWidth: 6
        implicitHeight: 6
        radius: 3
        color: control.pressed ? Theme.accent : Theme.muted
        opacity: control.hovered ? .9 : .6
    }
    background: Rectangle {
        radius: 3
        color: Theme.background
        opacity: .5
    }
}
