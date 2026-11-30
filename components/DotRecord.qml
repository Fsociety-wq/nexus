import QtQuick
import "../themes"

Item {
    id: root
    property bool playing: false
    implicitWidth: 160; implicitHeight: 160
    Accessible.role: Accessible.Indicator
    Accessible.name: playing ? 'Відтворення музики' : 'Музика на паузі'
    Canvas {
        id: disc
        anchors.fill: parent
        property color ink: Theme.text
        property color dim: Theme.border
        onInkChanged: requestPaint()
        onDimChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c=getContext('2d');c.reset();
            const size=Math.min(width,height);
            for (let row=0;row<3;row++) for (let i=0;i<48;i++) {
                const a=i*Math.PI*2/48,r=size*(.45-row*.095);
                c.fillStyle=i%12<3 ? ink : dim;
                c.beginPath();c.arc(width/2+Math.cos(a)*r,height/2+Math.sin(a)*r,Math.max(1,size*.009),0,Math.PI*2);c.fill();
            }
        }
        RotationAnimator on rotation { from: 0;to: 360;duration:20000;loops:Animation.Infinite;running:root.playing && root.visible && Theme.motion }
    }
    Rectangle { anchors.centerIn: parent; width: parent.width*.22; height:width;radius:width/2;color:Theme.accent }
    Rectangle { anchors.centerIn: parent; width: parent.width*.04; height:width;radius:width/2;color:Theme.background }
}
