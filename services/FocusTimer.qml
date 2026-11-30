pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: root
    property int duration: 1500
    property int remaining: duration
    property double deadline: 0
    property bool running: false
    property bool finished: false
    readonly property real progress: Math.max(0,Math.min(1,remaining/duration))
    readonly property string display: Math.floor(remaining/60).toString().padStart(2,'0') + ':' + (remaining%60).toString().padStart(2,'0')
    signal completed
    function choose(seconds) {
        if (!Number.isInteger(seconds) || seconds<60 || seconds>7200) return false;
        running=false;duration=seconds;remaining=seconds;finished=false;return true;
    }
    function start() {
        if (running) return;
        if (remaining<=0) remaining=duration;
        finished=false;deadline=Date.now()+remaining*1000;running=true;
    }
    function update(now) {
        if (!running || !Number.isFinite(now)) return;
        remaining=Math.max(0,Math.min(duration,Math.ceil((deadline-now)/1000)));
        if (!remaining) { running=false;finished=true;completed(); }
    }
    function pause() { update(Date.now());running=false; }
    function reset() { running=false;remaining=duration;finished=false; }
    Timer { interval: 1000; repeat: true; running: root.running; onTriggered: root.update(Date.now()) }
}
