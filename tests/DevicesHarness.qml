import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../services"

ShellRoot {
    FloatingWindow {
        implicitWidth:700;implicitHeight:740;visible:true
        DevicesPane {id:page;width:640;height:640}
        TestCase {id:input;name:'DeviceInput';when:false;optional:true}
        Timer {
            interval:80;repeat:true;running:true
            property int stage:0
            property int attempts:0
            property bool handling:false
            function check(value,message){if(!value){console.error('DEVICES_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered:{
                if(handling)return;handling=true;
                try{
                    if(++attempts>180){check(false,'timeout '+stage+' '+page.message);return;}
                    if(Settings.pending || !page.available)return;
                    if(stage===0){
                        check(page.monitors.length===1,'monitors loaded');
                        page.tab='input';page.patch('keyboardLayout','us,pl');page.patch('pointerSpeed',25);
                    }else if(stage===1){
                        check(page.dirty,'draft separate');
                        input.mouseClick(input.findChild(page,'nothing-input-apply'));
                    }else if(stage===2){
                        check(page.inputValues.keyboardLayout==='us,pl' && page.inputValues.pointerSpeed===25 && !page.dirty,'input persists through helper');
                        page.tab='display';
                    }else if(stage===3){
                        input.mouseClick(input.findChild(page,'nothing-display-preview'));
                    }else if(stage===4){
                        check(page.phase==='pending' && page.remaining>0,'independent preview armed');
                        input.mouseClick(input.findChild(page,'nothing-display-keep'));
                    }else if(stage===5){
                        if(page.phase==='confirming' || page.phase==='pending')return;
                        check(page.phase==='kept','confirmation completes');
                        page.width=320;page.height=320;
                        page.phase='pending';page.expires=Date.now()/1000-20;
                    }else{
                        if(page.phase==='pending')return;
                        check(page.phase==='unknown','stale transaction stops polling');
                        check(!page.previewing,'poll stops after finish');
                        console.log('DEVICES_PASS');Qt.quit();
                    }
                    ++stage;
                }finally{handling=false;}
            }
        }
    }
}
