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
            fade.to = shown ? 1 : 0;
            zoom.to = shown ? 1 : .98;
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
    onFinished: {
        surface.opacity = shown ? 1 : 0;
        surface.scale = shown ? 1 : .98;
        if (!shown) { fullyConcealed = true; concealed(); }
    }
    NumberAnimation { id: fade; target: motion.surface; property: 'opacity'; duration: Theme.duration }
    NumberAnimation { id: zoom; target: motion.surface; property: 'scale'; duration: Theme.duration; easing.type: Theme.easing }
    property Connections preferences: Connections {
        target: Theme
        function onMotionChanged() { if (!Theme.motion) motion.settle(); }
    }
}
