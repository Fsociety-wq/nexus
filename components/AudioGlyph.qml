import QtQuick
import "../services"
import "../themes"

Canvas {
    id: root
    implicitWidth: 260; implicitHeight: 260
    property var levels: GlyphAudio.levels
    property string style: Settings.values.glyphStyle
    property color ink: Settings.values.glyphColor === 'accent' ? Theme.accent : Theme.text
    opacity: Settings.values.glyphOpacity/100
    Accessible.role: Accessible.Indicator
    Accessible.name: 'Світловий візуалізатор системного звуку'
    onLevelsChanged: requestPaint()
    onStyleChanged: requestPaint()
    onInkChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    onPaint: {
        const c=getContext('2d');c.reset();
        const size=Math.min(width,height),step=size/16;
        c.fillStyle=ink;c.strokeStyle=ink;c.lineCap='round';
        function level(i) {return Math.max(0,Math.min(1,Number(levels[i])||0));}
        if (style==='arcs') {
            for (let i=0;i<8;i++) {
                c.globalAlpha=.10+.9*level(i);c.lineWidth=size*.025;
                const start=-Math.PI*.9+i*Math.PI*.21;
                c.beginPath();c.arc(width/2,height*.46,size*.32,start,start+Math.PI*.16);c.stroke();
            }
            c.globalAlpha=.12+.88*level(0);c.lineWidth=size*.035;
            c.beginPath();c.moveTo(width*.5,height*.78);c.lineTo(width*.5,height*.92);c.stroke();
        } else {
            for (let i=0;i<8;i++) for (let j=0;j<10;j++) {
                c.globalAlpha=j<Math.ceil(level(i)*10) ? 1 : .08;
                const x=width/2+(i-3.5)*step*1.5,y=height*.8-j*step;
                if (style==='matrix') {c.beginPath();c.arc(x,y,step*.27,0,Math.PI*2);c.fill();}
                else c.fillRect(x-step*.4,y-step*.35,step*.8,step*.7);
            }
        }
        c.globalAlpha=1;
    }
}
