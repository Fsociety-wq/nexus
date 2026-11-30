import QtQuick
import QtTest
import Quickshell
import "../modules"
import "../components"
import "../services"

ShellRoot {
    FloatingWindow {
        implicitWidth:700;implicitHeight:740;visible:true
        Appearance {id: appearance;width:640;height:620}
        Preferences {id: settings;width:640;height:320;visible:false}
        ModuleFrame {id: frame;width:640;height:300;visible:false;canGoBack:true;onBackRequested:window.backs++}
        id: window
        property int backs:0
        property string destination:''
        Connections {target:settings;function onPageRequested(page){window.destination=page;} }
        TestCase {id:input;name:'UsabilityInput';when:false;optional:true}
        Timer {
            interval:40;repeat:true;running:true
            property int stage:0
            property int attempts:0
            property bool handling:false
            property string initialTheme:''
            function check(value,message){if(!value){console.error('USABILITY_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered:{
                if(handling)return;handling=true;
                try{
                    if(++attempts>220){check(false,'timeout');return;}
                    if(!Settings.loaded || Settings.pending || appearance.entries.length<24)return;
                    if(stage===0){
                        initialTheme=Settings.values.theme;
                        const paper=input.findChild(appearance,'appearance-paper');
                        if (paper.width<=paper.implicitWidth) return; // Wait for the grid layout before synthesizing input.
                        input.mouseClick(paper);
                    }else if(stage===1){
                        check(appearance.proposal && appearance.preview.theme==='light','preview selected '+appearance.chosen+' '+appearance.message);
                        check(Settings.values.theme===initialTheme,'selection never applies');
                        check(input.findChild(appearance,'nothing-appearance-preview').values.theme==='light','miniature matches proposal');
                        input.mouseClick(input.findChild(appearance,'nothing-appearance-apply'));
                    }else if(stage===2){
                        check(Settings.values.theme==='light' && Settings.appearanceUndoAvailable,'apply and undo available');
                        input.mouseClick(input.findChild(appearance,'nothing-appearance-undo'));
                    }else if(stage===3){
                        check(Settings.values.theme===initialTheme && !Settings.appearanceUndoAvailable,'undo restores appearance');
                        appearance.visible=false;settings.visible=true;
                        input.mouseClick(input.findChild(settings,'nothing-settings-appearance'));
                        check(window.destination==='design','clear settings route');
                        check(!input.findChild(settings,'nothing-preferences-reset'),'no destructive reset on home');
                        frame.visible=true;
                        const buttons=frame.children.filter(item=>item.text==='‹ Назад');
                        check(buttons.length===1,'back control exists');input.mouseClick(buttons[0]);
                        check(window.backs===1,'back signal');settings.width=320;
                    }else{
                        const scroll=input.findChild(settings,'nothing-preferences-scroll');
                        check(scroll.contentHeight>scroll.availableHeight,'small home scrollable');
                        appearance.width=320;appearance.height=320;
                        check(appearance.children.length>0,'narrow appearance remains loaded');
                        console.log('USABILITY_PASS');Qt.quit();
                    }
                    ++stage;
                }finally{handling=false;}
            }
        }
    }
}
