import QtQuick
import "../themes"

ParallelAnimation {
    id: motion
    required property Item surface
    property bool shown: false
    onShownChanged: {
        if (shown && Theme.motion) restart();
        else settle();
    }
    function settle() {
        stop();
        surface.opacity = 1;
        surface.scale = 1;
    }
    NumberAnimation { target: motion.surface; property: 'opacity'; from: 0; to: 1; duration: Theme.duration }
    NumberAnimation { target: motion.surface; property: 'scale'; from: .965; to: 1; duration: Theme.duration; easing.type: Easing.OutCubic }
    property Connections preferences: Connections {
        target: Theme
        function onMotionChanged() { if (!Theme.motion) motion.settle(); }
    }
}
