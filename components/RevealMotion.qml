import QtQuick
import "../themes"

ParallelAnimation {
    id: motion
    required property Item surface
    property bool shown: false
    property bool fullyConcealed: true
    signal concealed
    onShownChanged: {
        if (Theme.motion) {
            stop();
            // Preserve the current position on rapid direction changes.
            if (shown && fullyConcealed) { surface.opacity = 0; surface.scale = .965; }
            fullyConcealed = false;
            restart();
        } else settle();
    }
    function settle() {
        stop();
        fullyConcealed = !shown;
        surface.opacity = shown ? 1 : 0;
        surface.scale = 1;
        if (!shown) concealed();
    }
    onFinished: { if (!shown) { fullyConcealed = true; concealed(); } }
    NumberAnimation { target: motion.surface; property: 'opacity'; to: motion.shown ? 1 : 0; duration: Theme.duration }
    NumberAnimation { target: motion.surface; property: 'scale'; to: motion.shown ? 1 : .98; duration: Theme.duration; easing.type: Easing.OutCubic }
    property Connections preferences: Connections {
        target: Theme
        function onMotionChanged() { if (!Theme.motion) motion.settle(); }
    }
}
