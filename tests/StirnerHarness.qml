import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../services"

ShellRoot {
    FloatingWindow {
        id:window;visible:true;implicitWidth:1000;implicitHeight:650
        property int closes:0
        StirnerPane {id:egg;anchors.fill:parent;lifetime:3000;onCloseRequested:window.closes++}
        TestCase {id:input;name:'StirnerInput';when:false;optional:true}
        Timer {
            interval:60;repeat:true;running:true
            property int stage:0
            property bool handling:false
            property int tries:0
            function check(value,message){if(!value){console.error('STIRNER_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered:{
                if(handling)return;handling=true;
                try{
                    if(++tries>100){check(false,'timeout');return;}
                    if(!Settings.loaded || Settings.pending || !egg.portraitReady)return;
                    if(stage===0){
                        check(input.findChild(egg,'nothing-stirner-no').text==='NO','exact lettering');
                        egg.forceActiveFocus();input.keyClick(Qt.Key_Escape);check(window.closes===1,'escape dismisses');
                        input.mouseClick(egg,egg.width/2,egg.height/2);check(window.closes===2,'click dismisses');
                        Settings.setValue('reducedMotion',true);egg.visible=false;
                    }else if(stage===1){egg.lifetime=150;egg.visible=true;}
                    else {if(window.closes<3)return;check(window.closes===3,'auto dismissal once with reduced motion');console.log('STIRNER_PASS');Qt.quit();}
                    ++stage;
                }finally{handling=false;}
            }
        }
    }
}
