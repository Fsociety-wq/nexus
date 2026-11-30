import QtQuick
import QtQuick.Layouts
import "../services"
import "../themes"

Rectangle {
    id: root
    implicitWidth: 210; implicitHeight: 210
    color: Theme.surface; radius: width/2
    border.color: FocusTimer.finished ? Theme.accent : Theme.border
    Accessible.role: Accessible.Indicator
    Accessible.name: 'Таймер фокусу ' + FocusTimer.display
    Canvas {
        id: ring
        anchors.fill: parent; anchors.margins: 16
        property real progress: FocusTimer.progress
        property color ink: Theme.accent
        property color muted: Theme.border
        onProgressChanged: requestPaint()
        onInkChanged: requestPaint()
        onMutedChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c=getContext('2d');c.reset();
            const radius=Math.max(0,Math.min(width,height)/2-4);
            for (let i=0;i<48;i++) {
                const a=i*Math.PI*2/48-Math.PI/2;
                c.fillStyle=i<Math.ceil(progress*48) ? ink : muted;
                c.beginPath();c.arc(width/2+Math.cos(a)*radius,height/2+Math.sin(a)*radius,2,0,Math.PI*2);c.fill();
            }
        }
    }
    ColumnLayout {
        anchors.centerIn: parent; spacing: 5
        Text { text: FocusTimer.finished ? 'ГОТОВО' : FocusTimer.display; color: Theme.text; font.family: Theme.mono; font.pixelSize: Math.max(16,root.width*.13); Layout.alignment: Qt.AlignHCenter }
        Text { text: FocusTimer.running ? 'Ф О К У С' : FocusTimer.finished ? 'Час на перепочинок' : 'Без поспіху'; color: Theme.muted; font.pixelSize: Math.max(9,root.width*.055); Layout.alignment: Qt.AlignHCenter }
    }
}
