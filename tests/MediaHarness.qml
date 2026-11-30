import QtQuick
import QtTest
import Quickshell
import "../services"
import "../components"
import "../modules"

ShellRoot {
    QtObject {
        id: first
        property string dbusName:'org.mpris.MediaPlayer2.test1'
        property string identity:'Test One'
        property string trackTitle:'<b>Plain song</b>'
        property string trackArtist:'Test artist'
        property bool isPlaying:false
        property bool canControl:true
        property bool canTogglePlaying:true
        property bool canGoPrevious:true
        property bool canGoNext:true
        property bool shuffleSupported:true
        property bool shuffle:false
        property bool canSeek:true
        property bool positionSupported:true
        property bool lengthSupported:true
        property real position:12
        property real length:180
        property int uniqueId:1
        property bool volumeSupported:true
        property real volume:.5
        property int nextCount:0
        property int previousCount:0
        function togglePlaying() {isPlaying=!isPlaying;}
        function next() {++nextCount;}
        function previous() {++previousCount;}
    }
    QtObject {
        id: second
        property string dbusName:'org.mpris.MediaPlayer2.test2'
        property string identity:'Test Two'
        property string trackTitle:'Second song'
        property string trackArtist:'Another artist'
        property bool isPlaying:true
        property bool canControl:false
        property bool canTogglePlaying:false
        property bool canGoPrevious:false
        property bool canGoNext:false
        property bool shuffleSupported:false
        property bool shuffle:false
        property bool canSeek:false
        property bool positionSupported:false
        property bool lengthSupported:false
        property real position:0
        property real length:0
        property int uniqueId:2
        property bool volumeSupported:false
        property real volume:0
    }
    MediaController { id: manager;players:[first,second] }
    FloatingWindow {
        visible:true;implicitWidth:700;implicitHeight:740
        MusicPane { id: pane;width:640;height:650;controller:manager }
        TestCase { id: input;name:'MediaInput';when:false;optional:true }
        Timer {
            running:true;repeat:true;interval:50
            property int stage:0
            property bool handling:false
            function check(value,message) {if (!value) {console.error('MEDIA_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered: {
                if (handling) return;handling=true;
                try {
                    if (stage===0) {
                        check(manager.active===second,'auto prefers playing');
                        check(!manager.perform('next') && !manager.seek(20,second,2),'read-only player guarded');
                        check(!manager.select('unknown'),'unknown player rejected');
                        check(manager.select(first.dbusName),'manual selection');
                    } else if (stage===1) {
                        check(manager.active===first,'manual selection retained');
                        check(input.findChild(pane,'nothing-media-seek').value===12,'paused player selection restores slider position');
                        input.mouseClick(input.findChild(pane,'nothing-media-toggle'));
                        check(first.isPlaying,'play via UI');
                        input.mouseClick(input.findChild(pane,'nothing-media-next'));
                        input.mouseClick(input.findChild(pane,'nothing-media-previous'));
                        check(first.nextCount===1 && first.previousCount===1,'track buttons');
                        check(manager.perform('shuffle') && first.shuffle,'shuffle');
                        check(!manager.perform('exec') && !manager.perform('next',second),'unknown/stale actions');
                        check(manager.seek(999,first,1) && first.position===180,'seek bounded');
                        check(!manager.seek(NaN,first,1),'NaN rejected');
                        ++first.uniqueId;check(!manager.seek(10,first,1),'track switched during drag');
                        check(manager.volume(2,first) && first.volume===1,'volume capped');
                        first.position=10;
                        const seek=input.findChild(pane,'nothing-media-seek');seek.forceActiveFocus();input.keyClick(Qt.Key_Right);
                        check(first.position===15,'keyboard seeks in five-second steps');
                        first.canControl=false;check(!manager.volume(.5,first),'control restriction');first.canControl=true;
                        const card=input.findChild(pane,'nothing-media-card');
                        check(card.tracking,'visible playing updates position');
                        pane.visible=false;
                        check(!card.tracking,'hidden cards stop ticks');
                        pane.visible=true;pane.width=320;pane.height=280;
                    } else if (stage===2) {
                        const title=input.findChild(pane,'nothing-media-title');
                        check(title.textFormat===Text.PlainText && title.text==='<b>Plain song</b>','metadata rendered as plain text');
                        const old=manager.active;manager.players=[second];
                        check(manager.active===second && !manager.perform('next',old),'disconnect reselects safely');
                        check(!manager.seek(12,old,2),'stale seek rejected');
                        manager.players=[];
                    } else {
                        check(manager.active===null && !manager.perform('toggle'),'empty player list');
                        check(!input.findChild(pane,'nothing-media-toggle').enabled,'empty state disabled');
                        console.log('MEDIA_PASS');Qt.quit();
                    }
                    ++stage;
                } finally {handling=false;}
            }
        }
    }
}
