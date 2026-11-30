pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "../themes"
import "GlyphLevels.js" as Levels

Singleton {
    id: root
    readonly property bool wanted: Quickshell.screens.length>0 && Settings.loaded && Settings.values.glyphEnabled && Theme.motion
    property var levels: [0,0,0,0,0,0,0,0]
    property string error: ''
    property bool halted: false
    property double lastFrame: 0
    readonly property bool capturing: worker.running && !halted
    onWantedChanged: { halted=false;levels=[0,0,0,0,0,0,0,0];error=''; }
    function retry() { error='';halted=false; }
    Process {
        id: worker
        command: ['python3','-u',(Quickshell.env('NOTHING_SHELL_ROOT') || Quickshell.env('NEXUS_ROOT'))+'/scripts/glyph-audio']
        running: root.wanted && !root.halted
        onStarted: root.lastFrame=Date.now()
        stdout: SplitParser {
            onRead: data => {
                const parsed=Levels.parse(data);
                if (parsed) {
                    root.lastFrame=Date.now();
                    const smooth=parsed.map((value,i) => Math.abs(value-root.levels[i])<.005 ? value : root.levels[i]+(value-root.levels[i])*.35);
                    if (JSON.stringify(smooth)!==JSON.stringify(root.levels)) root.levels=smooth;
                }
            }
        }
        stderr: SplitParser { onRead: data => { if (data.trim()) root.error=data.trim().slice(0,220); } }
        onExited: {
            root.levels=[0,0,0,0,0,0,0,0];
            if (root.wanted) {root.halted=true;if (!root.error) root.error='Аудіопотік зупинився. Перевір PipeWire/CAVA і натисни Повторити.';}
        }
    }
    Timer {
        interval: 2000;repeat: true;running: worker.running
        onTriggered: if (Date.now()-root.lastFrame>6000) {root.error='Немає даних від PipeWire/CAVA. Перевір аудіосеанс.';root.halted=true;root.levels=[0,0,0,0,0,0,0,0];}
    }
}
