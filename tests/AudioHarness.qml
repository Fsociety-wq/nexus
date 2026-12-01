import QtQuick
import QtTest
import Quickshell
import "../services"
import "../modules"

ShellRoot {
    QtObject {id:speakerAudio;property real volume:.5;property bool muted:false}
    QtObject {id:headphoneAudio;property real volume:.7;property bool muted:false}
    QtObject {id:microphoneAudio;property real volume:.6;property bool muted:false}
    QtObject {id:usbAudio;property real volume:.6;property bool muted:true}
    QtObject {id:captureAudio;property real volume:.8;property bool muted:false}
    QtObject {id:streamAudio;property real volume:.4;property bool muted:false}
    QtObject {id:speakers;property var audio:speakerAudio;property bool isSink:true;property bool isStream:false;property bool ready:true;property string description:'Test speakers';property string name:'test.speakers';property string nickname:'';property var properties:({})}
    QtObject {id:headphones;property var audio:headphoneAudio;property bool isSink:true;property bool isStream:false;property bool ready:true;property string description:'Test headphones';property string name:'test.headphones';property string nickname:'';property var properties:({})}
    QtObject {id:microphone;property var audio:microphoneAudio;property bool isSink:false;property bool isStream:false;property bool ready:true;property string description:'Test microphone';property string name:'test.microphone';property string nickname:'';property var properties:({})}
    QtObject {id:usbMic;property var audio:usbAudio;property bool isSink:false;property bool isStream:false;property bool ready:true;property string description:'USB microphone';property string name:'test.usb-mic';property string nickname:'';property var properties:({})}
    QtObject {id:playback;property var audio:streamAudio;property bool isSink:false;property bool isStream:true;property bool ready:true;property string description:'Test playback';property string name:'test.app';property string nickname:'';property var properties:({'application.name':'<b>Plain app</b>'})}
    QtObject {id:capture;property var audio:captureAudio;property bool isSink:true;property bool isStream:true;property bool ready:true;property string description:'Capture';property string name:'test.capture'}
    QtObject {id:fakeBackend;property bool ready:true;property var defaultAudioSink:speakers;property var defaultAudioSource:microphone;property var preferredDefaultAudioSink:null;property var preferredDefaultAudioSource:null}
    AudioController {id:audio;backend:fakeBackend;nodes:[speakers,headphones,microphone,usbMic,playback,capture]}
    FloatingWindow {
        visible:true;implicitWidth:700;implicitHeight:740
        SoundPane {id:pane;width:640;controller:audio}
        TestCase {id:input;name:'AudioInput';when:false;optional:true}
        Timer {
            interval:60;repeat:true;running:true
            property int stage:0
            property bool handling:false
            property int tries:0
            function check(value,message){if(!value){console.error('AUDIO_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered:{
                if(handling)return;handling=true;
                try{
                    if(++tries>100){check(false,'timeout');return;}
                    if(stage===0){
                        if(pane.height<200)return;
                        check(audio.outputs.length===2 && audio.inputs.length===2 && audio.streams.length===1,'correct node groups');
                        input.findChild(pane,'nothing-audio-output').popup.open();
                        check(audio.label(playback)==='<b>Plain app</b>','stream label');
                        check(audio.prefer(headphones,'sink') && fakeBackend.preferredDefaultAudioSink===headphones,'preferred request');
                        check(audio.busy && audio.sink===speakers,'preference is not actual route');
                        check(!audio.prefer(microphone,'sink'),'wrong kind rejected');
                        fakeBackend.defaultAudioSink=headphones;
                    }else if(stage===1){
                        input.findChild(pane,'nothing-audio-output').popup.close();
                        check(!audio.busy && audio.sink===headphones,'server confirms route');
                        const controls=input.findChild(pane,'nothing-output-controls');
                        input.mouseClick(input.findChild(controls,'nothing-audio-mute'));
                        check(headphoneAudio.muted,'mute via UI');
                        const slider=input.findChild(controls,'nothing-audio-level');slider.forceActiveFocus();input.keyClick(Qt.Key_Left);
                        check(Math.abs(headphoneAudio.volume-.65)<.001 && headphoneAudio.muted,'keyboard volume preserves mute');
                        check(!audio.volume(headphones,NaN),'NaN rejected');
                        audio.volume(headphones,2);check(headphoneAudio.volume===1,'100 percent cap');
                        const mic=input.findChild(pane,'nothing-input-controls');input.mouseClick(input.findChild(mic,'nothing-audio-mute'));check(microphoneAudio.muted,'microphone mute');
                        input.mouseClick(input.findChild(pane,'nothing-audio-mixer'));check(pane.mixerOpen,'mixer expands');
                        audio.volume(playback,.25);check(streamAudio.volume===.25 && captureAudio.volume===.8,'playback-only stream volume');
                        check(audio.prefer(usbMic,'source') && fakeBackend.preferredDefaultAudioSource===usbMic && audio.source===microphone,'microphone preference awaits confirmation');
                        fakeBackend.defaultAudioSource=usbMic;check(!audio.busy && usbAudio.muted,'source switch preserves mute');
                        controls.commit(.1,speakers);check(speakerAudio.volume===.5,'stale drag cannot hit new default');
                        audio.prefer(speakers,'sink');audio.expire();check(!audio.busy && audio.message.length>0,'unconfirmed route reports timeout');
                        audio.prefer(speakers,'sink');audio.nodes=[headphones,microphone,playback];check(!audio.busy,'removed pending target clears');
                        check(!audio.mute(speakers) && !audio.volume(speakers,.1),'stale removed nodes guarded');
                    }else if(stage===2){
                        headphones.ready=false;check(!audio.volume(headphones,.2),'unready guarded');headphones.ready=true;
                        pane.width=320;fakeBackend.defaultAudioSink=null;
                        check(audio.sink===null,'transient null default');
                        fakeBackend.ready=false;
                    }else{
                        check(!audio.available && !audio.mute(microphone),'server failure disables actions');
                        console.log('AUDIO_PASS');Qt.quit();
                    }
                    ++stage;
                }finally{handling=false;}
            }
        }
    }
}
