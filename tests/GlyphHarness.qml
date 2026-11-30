import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../components"
import "../services"
import "../themes"
import "../services/GlyphLevels.js" as Levels

ShellRoot {
    FloatingWindow {
        implicitWidth:700;implicitHeight:740;visible:true
        DeskTools { id: tools;width:640;height:650;tab:'glyph' }
        TestCase { id: input; name:'GlyphInput';when:false;optional:true }
        Timer {
            interval:40;repeat:true;running:true
            property int stage:0
            property int attempts:0
            property bool handling:false
            function check(value,message) {if (!value) {console.error('GLYPH_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered: {
                if (handling) return;handling=true;
                try {
                    if (++attempts>220) {check(false,'timeout at '+stage+' '+GlyphAudio.error);return;}
                    if (!Settings.loaded || Settings.pending) return;
                    if (stage===0) {
                        check(Levels.parse('0;20;40;60;80;100;50;25;')[5]===1,'valid frame');
                        for (const bad of ['','0;1;2','101;0;0;0;0;0;0;0;','NaN;0;0;0;0;0;0;0','-1;0;0;0;0;0;0;0;','1;2;3;4;5;6;7;8;9;']) check(Levels.parse(bad)===null,'reject '+bad);
                        check(!GlyphAudio.wanted && !GlyphAudio.capturing,'opt-in only');
                        check(Apps.search('Nothing Studio','All').some(app=>Apps.idOf(app)==='nothing-studio'),'studio discoverable');
                        input.mouseClick(input.findChild(tools,'nothing-glyph-enable'));
                    } else if (stage===1) {
                        if (GlyphAudio.levels[5]!==1) return;
                        check(GlyphAudio.capturing,'real helper pipeline');
                        tools.tab='calendar';check(GlyphAudio.wanted,'capture survives popup unload');
                        Settings.setValue('performance','eco');
                    } else if (stage===2) {
                        if (GlyphAudio.capturing) return;
                        check(!GlyphAudio.wanted && GlyphAudio.levels.every(n=>n===0),'eco stops capture');
                        Settings.setValue('performance','balanced');
                    } else if (stage===3) {
                        if (GlyphAudio.levels[5]!==1) return;
                        Settings.setValue('reducedMotion',true);
                    } else if (stage===4) {
                        if (GlyphAudio.capturing) return;
                        check(!GlyphAudio.wanted && !GlyphAudio.capturing,'reduced motion stops capture');
                        Settings.setValue('glyphEnabled',false);Settings.setValue('reducedMotion',false);
                    } else {
                        check(!GlyphAudio.wanted,'off stays stopped');
                        console.log('GLYPH_PASS');Qt.quit();
                    }
                    ++stage;
                } finally {handling=false;}
            }
        }
    }
}
